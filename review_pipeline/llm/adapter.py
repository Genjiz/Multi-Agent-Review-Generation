"""LLM adapter with JSON-only output gating."""

from __future__ import annotations

import importlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


@dataclass
class LLMRuntimeConfig:
    adapter: str
    model: str
    base_url: str | None = None
    api_key: str | None = None
    temperature: float | None = None
    max_tokens: int | None = None
    max_retries: int | None = None
    timeout: float | None = None
    extra_body: dict[str, Any] | None = None


class AdapterInitError(RuntimeError):
    """Raised when model adapter cannot be created."""


_MINIMUM_REQUIRED_KEYS_BY_AGENT: dict[str, set[str]] = {
    "planner": {"topic_id", "sections", "coverage_plan", "constraints"},
    "comparator": {"topic_id", "section_matrices", "evidence_bank"},
    "section_writer": {"topic_id", "section_drafts", "claim_citation"},
    "intro_conclusion_writer": {"topic_id", "review_title", "intro_markdown", "conclusion_markdown"},
    "review_editor": {"topic_id", "edited_review_markdown", "edit_notes"},
    "single_agent_review": {"review_title", "review_markdown"},
    "review_absolute_judge": {
        "judge_model",
        "topic_id",
        "candidate_id",
        "scores",
        "dimension_reasons",
        "overall_summary",
        "confidence",
    },
}


def create_model(config: LLMRuntimeConfig) -> Any:
    if "." not in config.adapter:
        raise AdapterInitError(f"Invalid adapter path: {config.adapter}")

    module_name, class_name = config.adapter.rsplit(".", 1)
    try:
        module = importlib.import_module(module_name)
        klass = getattr(module, class_name)
    except Exception as exc:  # pragma: no cover
        raise AdapterInitError(f"Cannot import adapter {config.adapter}: {exc}") from exc

    kwargs: dict[str, Any] = {"model": config.model}
    if config.temperature is not None:
        kwargs["temperature"] = config.temperature
    if config.max_tokens is not None:
        kwargs["max_tokens"] = config.max_tokens
    if config.max_retries is not None:
        kwargs["max_retries"] = config.max_retries
    if config.timeout is not None:
        kwargs["timeout"] = config.timeout
    if config.base_url:
        kwargs["base_url"] = config.base_url
    if config.api_key:
        kwargs["api_key"] = config.api_key
    if config.extra_body:
        kwargs["extra_body"] = config.extra_body

    try:
        return klass(**kwargs)
    except Exception as exc:  # pragma: no cover
        raise AdapterInitError(f"Cannot initialize adapter {config.adapter}: {exc}") from exc


def extract_json_object(text: str, required_keys: set[str] | None = None) -> dict[str, Any]:
    text = text.strip()
    if not text:
        raise ValueError("Empty model response")

    fence_match = re.search(r"```(?:json)?\s*(\{[\s\S]*\})\s*```", text, flags=re.IGNORECASE)
    if fence_match:
        candidate = fence_match.group(1).strip()
        payload = _parse_json_object_with_repairs(candidate)
        if payload is not None and _matches_required_keys(payload, required_keys):
            return payload

    if text.startswith("{") and text.endswith("}"):
        payload = _parse_json_object_with_repairs(text)
        if payload is not None and _matches_required_keys(payload, required_keys):
            return payload

    payload = _extract_best_json_object(text, required_keys=required_keys)
    if payload is not None:
        return payload

    raise ValueError("No JSON object found in model response")


def _extract_best_json_object(text: str, required_keys: set[str] | None = None) -> dict[str, Any] | None:
    decoder = json.JSONDecoder()
    best_payload: dict[str, Any] | None = None
    best_score: tuple[int, int, int] | None = None
    for start, char in enumerate(text):
        if char != "{":
            continue
        try:
            payload, end = decoder.raw_decode(text[start:])
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, dict):
            continue
        if not _matches_required_keys(payload, required_keys):
            continue
        absolute_end = start + end
        score = (len(payload.keys()), absolute_end, -start)
        if best_score is None or score > best_score:
            best_payload = payload
            best_score = score
    return best_payload


def _parse_json_object(candidate: str) -> dict[str, Any]:
    try:
        payload = json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON output: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError("Model output must be a JSON object")
    return payload


def _parse_json_object_with_repairs(candidate: str) -> dict[str, Any] | None:
    try:
        return _parse_json_object(candidate)
    except ValueError:
        repaired_candidate = _repair_unescaped_quotes_in_json_strings(candidate)
        if repaired_candidate == candidate:
            return None
        try:
            return _parse_json_object(repaired_candidate)
        except ValueError:
            return None


def _repair_unescaped_quotes_in_json_strings(text: str) -> str:
    repaired: list[str] = []
    in_string = False
    escape = False
    changed = False

    for index, char in enumerate(text):
        if in_string:
            if escape:
                repaired.append(char)
                escape = False
                continue
            if char == "\\":
                repaired.append(char)
                escape = True
                continue
            if char == '"':
                if _looks_like_string_terminator(text, index):
                    repaired.append(char)
                    in_string = False
                else:
                    # 兼容部分模型在字符串值里输出未转义英文引号的情况。
                    repaired.append('\\"')
                    changed = True
                continue
            repaired.append(char)
            continue

        repaired.append(char)
        if char == '"':
            in_string = True

    return "".join(repaired) if changed else text


def _looks_like_string_terminator(text: str, index: int) -> bool:
    cursor = index + 1
    while cursor < len(text) and text[cursor].isspace():
        cursor += 1
    if cursor >= len(text):
        return True
    return text[cursor] in {":", ",", "}", "]"}


def _matches_required_keys(payload: dict[str, Any], required_keys: set[str] | None) -> bool:
    if not required_keys:
        return True
    return required_keys.issubset(set(payload.keys()))


def _required_keys_for_agent(agent_name: str) -> set[str] | None:
    return _MINIMUM_REQUIRED_KEYS_BY_AGENT.get(str(agent_name).strip())


def build_json_request(
    agent_name: str,
    prompt_text: str,
    payload: dict[str, Any],
    format_instructions: str | None = None,
) -> str:
    request_parts = [prompt_text]
    if format_instructions:
        request_parts.append(format_instructions)
    request_parts.extend(
        [
            f"# Runtime Input ({agent_name})\n{json.dumps(payload, ensure_ascii=False, indent=2)}",
            "Return ONLY one JSON object.",
        ]
    )
    return "\n\n".join(request_parts)


def _dump_text(path: Path | None, text: str) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def invoke_json(
    model: Any,
    agent_name: str,
    prompt_text: str,
    payload: dict[str, Any],
    format_instructions: str | None = None,
    max_retries: int = 2,
    stream: bool = False,
    stream_handler: Callable[[str], None] | None = None,
    request_dump_path: Path | None = None,
    response_dump_path: Path | None = None,
) -> dict[str, Any]:
    request = build_json_request(
        agent_name=agent_name,
        prompt_text=prompt_text,
        payload=payload,
        format_instructions=format_instructions,
    )
    _dump_text(request_dump_path, request)
    last_error: Exception | None = None
    for _ in range(max_retries + 1):
        try:
            if stream:
                text = _invoke_streaming(model=model, request=request, stream_handler=stream_handler)
            else:
                response = model.invoke(request)
                text = _response_to_text(response)
            _dump_text(response_dump_path, text)
            return extract_json_object(text, required_keys=_required_keys_for_agent(agent_name))
        except Exception as exc:  # pragma: no cover
            last_error = exc
    raise RuntimeError(f"{agent_name} failed to return valid JSON after retries: {last_error}")


def invoke_json_with_mock(
    responder: Callable[[str, dict[str, Any]], dict[str, Any]],
    agent_name: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    result = responder(agent_name, payload)
    if not isinstance(result, dict):
        raise ValueError(f"Mock responder for {agent_name} must return dict")
    return result


def _response_to_text(response: Any) -> str:
    if hasattr(response, "content"):
        content = response.content
    else:
        content = str(response)

    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
            else:
                parts.append(str(item))
        return "\n".join(parts)
    return str(content)


def _invoke_streaming(model: Any, request: str, stream_handler: Callable[[str], None] | None = None) -> str:
    if not hasattr(model, "stream"):
        response = model.invoke(request)
        return _response_to_text(response)

    chunks: list[str] = []
    for chunk in model.stream(request):
        piece = _response_to_text(chunk)
        if not piece:
            continue
        chunks.append(piece)
        if stream_handler is not None:
            stream_handler(piece)

    text = "".join(chunks).strip()
    if not text:
        raise ValueError("Empty streaming response")
    return text

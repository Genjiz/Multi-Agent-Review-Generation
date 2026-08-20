"""只扫描 results/ 的纯标准库评分聚合入口。"""

from __future__ import annotations

import argparse
import csv
import json
from html import escape
from pathlib import Path
from typing import Any, Collection, Mapping, Sequence


EVALUATION_TYPE = "statistics"
EVALUATION_UNIT_ID = "experiment_aggregation"

FIVE_POINT_RUBRIC_IDS = frozenset(
    {
        "llm_review_quality_5_point_v1",
        "expert_research_use_value_5_point_v1",
    }
)
SEVEN_POINT_RUBRIC_IDS = frozenset(
    {
        "llm_review_quality_7_point_v1",
        "expert_research_use_value_7_point_v1",
    }
)
SEVEN_POINT_REPEATED_EVALUATION_UNIT_IDS = frozenset(
    {
        "absolute_judge_7_point__deepseek_official__deepseek_reasoner",
        "expert_simulation_7_point__deepseek_official__deepseek_reasoner",
    }
)

ABSOLUTE_DIMENSIONS = (
    ("content_coverage_and_representativeness", "内容覆盖与代表性"),
    ("evidence_fidelity_and_claim_calibration", "证据忠实与论断校准"),
    ("cross_paper_synthesis_and_explanatory_depth", "跨文献综合与解释深度"),
    ("topic_focus_and_boundary_control", "主题聚焦与边界控制"),
    ("critical_analysis_and_gap_validity", "批判性分析与研究空白合理性"),
    ("structural_organization_and_academic_expression", "结构组织与学术表达"),
)

EXPERT_DIMENSIONS = (
    ("literature_understanding_support", "文献理解支持"),
    ("credible_research_inspiration", "可信研究启发"),
    ("research_use_reliability", "科研使用可靠性"),
)

METHOD_LABELS = {
    "highlight_aware_multi_agent__deepseek_official__deepseek_reasoner": "MA-H-Raw",
    "controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner": (
        "MA-H-Controlled"
    ),
    "multi_agent_no_highlight__deepseek_official__deepseek_reasoner": "MA-A",
    "single_agent_no_highlight__deepseek_official__deepseek_reasoner": "SA-A",
    "single_agent_with_highlight__deepseek_official__deepseek_reasoner": "SA-H",
}

METHOD_ORDER = {
    label: index
    for index, label in enumerate(
        ("MA-H-Raw", "MA-H-Controlled", "MA-A", "SA-A", "SA-H")
    )
}


def aggregate(
    *,
    project_root: Path,
    rubric_ids: Collection[str] | None = None,
) -> dict[str, Any]:
    scores: list[float] = []
    evaluation_root = Path(project_root).resolve() / "results" / "evaluation"
    if evaluation_root.is_dir():
        scan_root = _as_io_path(evaluation_root)
        for score_path in scan_root.rglob("score.json"):
            row = json.loads(score_path.read_text(encoding="utf-8"))
            score = row.get("score")
            if (
                rubric_ids is not None
                and isinstance(score, dict)
                and score.get("rubric_id") not in rubric_ids
            ):
                continue
            value = score.get("overall_score") if isinstance(score, dict) else None
            if isinstance(value, (int, float)):
                scores.append(float(value))
    return {
        "score_count": len(scores),
        "mean_overall_score": sum(scores) / len(scores) if scores else None,
    }


def collect_score_records(*, project_root: Path) -> list[dict[str, Any]]:
    evaluation_root = Path(project_root).resolve() / "results" / "evaluation"
    if not evaluation_root.is_dir():
        return []
    scan_root = _as_io_path(evaluation_root)
    records: list[dict[str, Any]] = []
    for score_path in scan_root.rglob("score.json"):
        relative_parts = score_path.relative_to(scan_root).parts
        if len(relative_parts) not in (7, 8):
            continue
        if len(relative_parts) == 8:
            (
                evaluation_type,
                evaluation_unit_id,
                generation_type,
                generation_unit_id,
                topic_id,
                record_id,
                replication_id,
                _filename,
            ) = relative_parts
        else:
            (
                evaluation_type,
                evaluation_unit_id,
                generation_type,
                generation_unit_id,
                topic_id,
                record_id,
                _filename,
            ) = relative_parts
            replication_id = "replication_001"
        row = json.loads(score_path.read_text(encoding="utf-8"))
        score = row.get("score")
        if row.get("status") != "completed" or not isinstance(score, dict):
            continue
        stored_replication_id = row.get("replication_id")
        if len(relative_parts) == 8 and stored_replication_id != replication_id:
            continue
        if (
            len(relative_parts) == 7
            and isinstance(stored_replication_id, str)
        ):
            replication_id = stored_replication_id
        records.append(
            {
                "evaluation_type": evaluation_type,
                "evaluation_unit_id": evaluation_unit_id,
                "generation_type": generation_type,
                "generation_unit_id": generation_unit_id,
                "method_label": METHOD_LABELS.get(
                    generation_unit_id, generation_unit_id
                ),
                "topic_id": topic_id,
                "record_id": record_id,
                "replication_id": replication_id,
                "candidate_key": row.get("candidate_key", ""),
                "rubric_id": score.get("rubric_id", ""),
                "score": score,
            }
        )
    return sorted(
        records,
        key=lambda row: (
            METHOD_ORDER.get(str(row["method_label"]), len(METHOD_ORDER)),
            str(row["method_label"]),
            str(row["topic_id"]),
            str(row["record_id"]),
            str(row["replication_id"]),
            0 if row["evaluation_type"] == "llm_judges" else 1,
            str(row["evaluation_unit_id"]),
        ),
    )


def _as_io_path(path: Path) -> Path:
    """在 Windows 上为超长绝对路径增加扩展路径前缀。"""

    resolved = str(path.resolve())
    if not resolved.startswith("\\\\?\\"):
        resolved = "\\\\?\\" + resolved
    return Path(resolved)


def write_aggregates(*, project_root: Path, summary: dict[str, Any]) -> Path:
    output_root = (
        Path(project_root).resolve()
        / "results"
        / "evaluation"
        / EVALUATION_TYPE
        / EVALUATION_UNIT_ID
    )
    output_root.mkdir(parents=True, exist_ok=True)
    (output_root / "aggregates.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with (output_root / "aggregates.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=("score_count", "mean_overall_score"))
        writer.writeheader()
        writer.writerow(summary)
    records = collect_score_records(project_root=project_root)
    five_point_records = [
        row for row in records if row["rubric_id"] in FIVE_POINT_RUBRIC_IDS
    ]
    seven_point_repeated_records = [
        row
        for row in records
        if row["rubric_id"] in SEVEN_POINT_RUBRIC_IDS
        and row["evaluation_unit_id"]
        in SEVEN_POINT_REPEATED_EVALUATION_UNIT_IDS
    ]
    seven_point_records_by_replication = {
        replication_id: [
            row
            for row in seven_point_repeated_records
            if row["replication_id"] == replication_id
        ]
        for replication_id in sorted(
            {
                str(row["replication_id"])
                for row in seven_point_repeated_records
            }
        )
    }
    grouped = _aggregate_records_by_rubric(records)
    (output_root / "aggregates_by_rubric.json").write_text(
        json.dumps(grouped, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    grouped_by_unit = _aggregate_records_by_evaluation_unit(records)
    (output_root / "aggregates_by_evaluation_unit.json").write_text(
        json.dumps(grouped_by_unit, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (output_root / "all_scores.html").write_text(
        render_html_report(
            summary=summary,
            records=five_point_records,
            scale_label="五分制",
            max_score=5,
        ),
        encoding="utf-8",
    )
    (output_root / "all_scores_7_point.html").write_text(
        render_repeated_seven_point_html(
            records_by_replication=seven_point_records_by_replication,
        ),
        encoding="utf-8",
    )
    method_mean_by_method = aggregate_method_means(seven_point_repeated_records)
    method_mean_by_method_topic = aggregate_method_topic_means(
        seven_point_repeated_records
    )
    (output_root / "method_mean_summary.json").write_text(
        json.dumps(
            {
                "by_method": method_mean_by_method,
                "by_method_topic": method_mean_by_method_topic,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (output_root / "method_mean_summary.html").write_text(
        render_method_mean_summary_html(
            by_method=method_mean_by_method,
            by_method_topic=method_mean_by_method_topic,
        ),
        encoding="utf-8",
    )
    for stale_name in (
        "all_scores_7_point_replication_002.html",
        "all_scores_7_point_repeated_comparison.html",
    ):
        (output_root / stale_name).unlink(missing_ok=True)
    return output_root


def render_html_report(
    *,
    summary: dict[str, Any],
    records: Sequence[dict[str, Any]],
    scale_label: str = "五分制",
    max_score: int = 5,
) -> str:
    absolute_records = [
        row for row in records if row["evaluation_type"] == "llm_judges"
    ]
    expert_records = [
        row for row in records if row["evaluation_type"] == "expert_simulations"
    ]
    candidate_keys = {
        (
            row["generation_type"],
            row["generation_unit_id"],
            row["topic_id"],
            row["record_id"],
        )
        for row in records
    }
    methods = sorted(
        {str(row["method_label"]) for row in records},
        key=lambda label: (METHOD_ORDER.get(label, len(METHOD_ORDER)), label),
    )
    topics = sorted({str(row["topic_id"]) for row in records})
    absolute_mean = _mean(_overall_scores(absolute_records))
    expert_mean = _mean(_overall_scores(expert_records))

    method_summary_rows = "".join(
        _render_method_summary_row(
            method,
            absolute_records=absolute_records,
            expert_records=expert_records,
        )
        for method in methods
    )
    absolute_rows = "".join(
        _render_score_row(
            row,
            dimensions=ABSOLUTE_DIMENSIONS,
            max_score=max_score,
        )
        for row in absolute_records
    )
    expert_rows = "".join(
        _render_score_row(
            row,
            dimensions=EXPERT_DIMENSIONS,
            include_use_willingness=True,
            max_score=max_score,
        )
        for row in expert_records
    )
    method_options = "".join(
        f'<option value="{escape(method)}">{escape(method)}</option>'
        for method in methods
    )
    topic_options = "".join(
        f'<option value="{escape(topic)}">{escape(topic)}</option>'
        for topic in topics
    )
    absolute_headers = "".join(
        f'<th scope="col">{escape(label)}</th>' for _key, label in ABSOLUTE_DIMENSIONS
    )
    expert_headers = "".join(
        f'<th scope="col">{escape(label)}</th>' for _key, label in EXPERT_DIMENSIONS
    )
    combined_mean = summary.get("mean_overall_score")
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>全部大模型评价评分（{escape(scale_label)}）</title>
  <style>
    :root {{
      color-scheme: light;
      --ink: #172033;
      --muted: #667085;
      --line: #d9e0ea;
      --panel: #ffffff;
      --canvas: #f4f7fb;
      --accent: #2457d6;
      --accent-soft: #eaf0ff;
      --shadow: 0 12px 32px rgba(36, 87, 214, .08);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--canvas);
      color: var(--ink);
      font-family: "Segoe UI", "Microsoft YaHei", system-ui, sans-serif;
      line-height: 1.55;
    }}
    .page {{ max-width: 1680px; margin: 0 auto; padding: 32px 24px 56px; }}
    .hero {{
      padding: 32px;
      border-radius: 22px;
      color: white;
      background: linear-gradient(135deg, #183b91 0%, #2457d6 52%, #3e79ef 100%);
      box-shadow: var(--shadow);
    }}
    .eyebrow {{ margin: 0 0 8px; opacity: .78; font-size: 13px; letter-spacing: .12em; }}
    h1 {{ margin: 0; font-size: clamp(28px, 4vw, 46px); line-height: 1.16; }}
    .hero p {{ max-width: 920px; margin: 14px 0 0; opacity: .88; }}
    .cards {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
      margin: 20px 0;
    }}
    .card, .panel {{
      background: var(--panel);
      border: 1px solid rgba(217, 224, 234, .9);
      box-shadow: var(--shadow);
    }}
    .card {{ padding: 20px; border-radius: 16px; }}
    .card .label {{ color: var(--muted); font-size: 13px; }}
    .card .value {{ margin-top: 5px; font-size: 28px; font-weight: 750; }}
    .panel {{ margin-top: 20px; padding: 22px; border-radius: 18px; }}
    .panel-head {{
      display: flex;
      align-items: end;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 14px;
    }}
    h2 {{ margin: 0; font-size: 21px; }}
    .subtle {{ margin: 4px 0 0; color: var(--muted); font-size: 13px; }}
    .filters {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: end;
    }}
    label {{ color: var(--muted); font-size: 12px; font-weight: 650; }}
    select {{
      display: block;
      min-width: 150px;
      margin-top: 4px;
      padding: 9px 34px 9px 10px;
      border: 1px solid var(--line);
      border-radius: 10px;
      background: white;
      color: var(--ink);
    }}
    .table-wrap {{ overflow: auto; border: 1px solid var(--line); border-radius: 12px; }}
    table {{ width: 100%; min-width: 900px; border-collapse: collapse; font-size: 13px; }}
    th, td {{
      padding: 10px 11px;
      border-right: 1px solid var(--line);
      border-bottom: 1px solid var(--line);
      text-align: center;
      white-space: nowrap;
    }}
    th:last-child, td:last-child {{ border-right: 0; }}
    tbody tr:last-child td {{ border-bottom: 0; }}
    th {{
      position: sticky;
      top: 0;
      z-index: 1;
      background: #eef3fb;
      color: #344054;
      font-size: 12px;
    }}
    td.identity, th.identity {{ text-align: left; }}
    tbody tr:hover td {{ background: #f8faff; }}
    .method {{ font-weight: 750; color: #193f9f; }}
    .overall {{ font-weight: 800; background: var(--accent-soft); }}
    .score {{ min-width: 72px; font-weight: 700; }}
    .score-7 {{ color: #075f37; background: #d8f4e6; }}
    .score-6 {{ color: #087047; background: #e1f6ea; }}
    .score-5 {{ color: #08783e; background: #e8f7ef; }}
    .score-4 {{ color: #246b39; background: #f0f7e9; }}
    .score-3 {{ color: #8a5a00; background: #fff5dc; }}
    .score-2 {{ color: #a33b19; background: #fff0e8; }}
    .score-1 {{ color: #b42318; background: #ffebeb; }}
    .legend {{ display: flex; flex-wrap: wrap; gap: 8px 14px; margin-top: 12px; color: var(--muted); font-size: 12px; }}
    .dot {{ display: inline-block; width: 9px; height: 9px; margin-right: 5px; border-radius: 50%; }}
    .hidden {{ display: none; }}
    footer {{ margin-top: 22px; color: var(--muted); font-size: 12px; text-align: center; }}
    @media (max-width: 960px) {{
      .cards {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .panel-head {{ align-items: flex-start; flex-direction: column; }}
    }}
    @media (max-width: 560px) {{
      .page {{ padding: 16px 10px 32px; }}
      .hero {{ padding: 24px 20px; border-radius: 16px; }}
      .cards {{ grid-template-columns: 1fr; }}
      .panel {{ padding: 16px 10px; }}
    }}
    @media print {{
      body {{ background: white; }}
      .page {{ max-width: none; padding: 0; }}
      .hero {{ color: var(--ink); background: white; box-shadow: none; border: 1px solid var(--line); }}
      .filters {{ display: none; }}
      .card, .panel {{ box-shadow: none; break-inside: avoid; }}
      .table-wrap {{ overflow: visible; }}
      table {{ min-width: 0; font-size: 9px; }}
      th, td {{ padding: 5px; white-space: normal; }}
    }}
  </style>
</head>
<body>
  <main class="page">
    <section class="hero">
      <p class="eyebrow">MULTI-AGENT REVIEW GENERATION · EVALUATION REPORT</p>
      <h1>全部大模型评价评分（{escape(scale_label)}）</h1>
      <p>本报告仅汇总正式 results/evaluation 中属于{escape(scale_label)}量表的 completed 评分，不混入其他分制结果。绝对评价和专家模拟评价分别展示；总体使用意愿为专家模拟量表的辅助项，不计入专家总体分。</p>
    </section>

    <section class="cards" aria-label="总体统计">
      {_metric_card("生成候选", str(len(candidate_keys)))}
      {_metric_card("评价记录", str(len(records)))}
      {_metric_card("绝对评分均值", _format_score(absolute_mean))}
      {_metric_card("专家总体分均值", _format_score(expert_mean))}
    </section>

    <section class="panel">
      <div class="panel-head">
        <div>
          <h2>按方法汇总</h2>
          <p class="subtle">方法内对所有 topic 的总体分取算术均值；“使用意愿”是辅助项。</p>
        </div>
        <p class="subtle">全部 {escape(str(summary.get("score_count", 0)))} 条总体分联合均值：{_format_score(combined_mean)}</p>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr>
            <th class="identity">方法</th>
            <th>候选数</th>
            <th>绝对评分均值</th>
            <th>专家总体分均值</th>
            <th>总体使用意愿均值</th>
          </tr></thead>
          <tbody>{method_summary_rows}</tbody>
        </table>
      </div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <div>
          <h2>评分筛选</h2>
          <p class="subtle">筛选会同时作用于下面两张明细表。</p>
        </div>
        <div class="filters">
          <label>方法
            <select id="method-filter"><option value="">全部方法</option>{method_options}</select>
          </label>
          <label>Topic
            <select id="topic-filter"><option value="">全部 Topic</option>{topic_options}</select>
          </label>
        </div>
      </div>
      <div class="legend">{_render_score_legend(max_score)}</div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <div>
          <h2>绝对评分明细</h2>
          <p class="subtle"><span id="absolute-visible">{len(absolute_records)}</span> / {len(absolute_records)} 条记录</p>
        </div>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr>
            <th class="identity">方法</th><th>Topic</th><th>Record</th>
            <th>总体分</th>{absolute_headers}
          </tr></thead>
          <tbody id="absolute-body">{absolute_rows}</tbody>
        </table>
      </div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <div>
          <h2>专家模拟评分明细</h2>
          <p class="subtle"><span id="expert-visible">{len(expert_records)}</span> / {len(expert_records)} 条记录</p>
        </div>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr>
            <th class="identity">方法</th><th>Topic</th><th>Record</th>
            <th>总体分</th>{expert_headers}<th>总体使用意愿</th>
          </tr></thead>
          <tbody id="expert-body">{expert_rows}</tbody>
        </table>
      </div>
    </section>

    <footer>数据源：正式 results/evaluation · 报告由 experiment_aggregation 确定性生成</footer>
  </main>
  <script>
    const methodFilter = document.getElementById("method-filter");
    const topicFilter = document.getElementById("topic-filter");
    function applyFilters() {{
      const method = methodFilter.value;
      const topic = topicFilter.value;
      for (const [bodyId, countId] of [
        ["absolute-body", "absolute-visible"],
        ["expert-body", "expert-visible"],
      ]) {{
        let visible = 0;
        document.querySelectorAll(`#${{bodyId}} tr[data-method]`).forEach((row) => {{
          const show = (!method || row.dataset.method === method)
            && (!topic || row.dataset.topic === topic);
          row.classList.toggle("hidden", !show);
          if (show) visible += 1;
        }});
        document.getElementById(countId).textContent = String(visible);
      }}
    }}
    methodFilter.addEventListener("change", applyFilters);
    topicFilter.addEventListener("change", applyFilters);
  </script>
</body>
</html>
"""


def _render_method_summary_row(
    method: str,
    *,
    absolute_records: Sequence[dict[str, Any]],
    expert_records: Sequence[dict[str, Any]],
) -> str:
    method_absolute = [
        row for row in absolute_records if row["method_label"] == method
    ]
    method_expert = [row for row in expert_records if row["method_label"] == method]
    candidate_count = len(
        {
            (row["topic_id"], row["record_id"])
            for row in (*method_absolute, *method_expert)
        }
    )
    willingness = [
        value
        for row in method_expert
        if (
            value := _nested_score(
                row["score"], "overall_use_willingness", nested=False
            )
        )
        is not None
    ]
    return (
        "<tr>"
        f'<td class="identity method">{escape(method)}</td>'
        f"<td>{candidate_count}</td>"
        f'<td class="overall">{_format_score(_mean(_overall_scores(method_absolute)))}</td>'
        f'<td class="overall">{_format_score(_mean(_overall_scores(method_expert)))}</td>'
        f"<td>{_format_score(_mean(willingness))}</td>"
        "</tr>"
    )


def _render_score_row(
    row: dict[str, Any],
    *,
    dimensions: Sequence[tuple[str, str]],
    include_use_willingness: bool = False,
    max_score: int = 5,
) -> str:
    score = row["score"]
    method = str(row["method_label"])
    topic = str(row["topic_id"])
    cells = [
        f'<td class="identity method">{escape(method)}</td>',
        f"<td>{escape(topic)}</td>",
        f"<td>{escape(str(row['record_id']))}</td>",
        _score_cell(
            score.get("overall_score"),
            overall=True,
            max_score=max_score,
        ),
    ]
    cells.extend(
        _score_cell(_nested_score(score, key), max_score=max_score)
        for key, _label in dimensions
    )
    if include_use_willingness:
        cells.append(
            _score_cell(
                _nested_score(score, "overall_use_willingness", nested=False),
                max_score=max_score,
            )
        )
    return (
        f'<tr data-method="{escape(method)}" data-topic="{escape(topic)}">'
        + "".join(cells)
        + "</tr>"
    )


def _nested_score(
    score: dict[str, Any], key: str, *, nested: bool = True
) -> float | None:
    container = score.get("dimensions") if nested else score
    item = container.get(key) if isinstance(container, dict) else None
    value = item.get("score") if isinstance(item, dict) else None
    return float(value) if isinstance(value, (int, float)) else None


def _overall_scores(records: Sequence[dict[str, Any]]) -> list[float]:
    return [
        float(value)
        for row in records
        if isinstance((value := row["score"].get("overall_score")), (int, float))
    ]


def _mean(values: Sequence[float]) -> float | None:
    return sum(values) / len(values) if values else None


def _format_score(value: object) -> str:
    return f"{float(value):.4f}" if isinstance(value, (int, float)) else "—"


def _score_cell(
    value: object,
    *,
    overall: bool = False,
    max_score: int = 5,
) -> str:
    if not isinstance(value, (int, float)):
        return "<td>—</td>"
    score_class = max(1, min(max_score, round(float(value))))
    classes = "score overall" if overall else f"score score-{score_class}"
    display = _format_score(value) if overall else f"{float(value):g}"
    return f'<td class="{classes}">{display}</td>'


def _metric_card(label: str, value: str) -> str:
    return (
        '<article class="card">'
        f'<div class="label">{escape(label)}</div>'
        f'<div class="value">{escape(value)}</div>'
        "</article>"
    )


def _aggregate_records(records: Sequence[dict[str, Any]]) -> dict[str, Any]:
    scores = _overall_scores(records)
    return {
        "score_count": len(scores),
        "mean_overall_score": _mean(scores),
    }


def _aggregate_records_by_rubric(
    records: Sequence[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    rubric_ids = sorted(
        {
            str(row["rubric_id"])
            for row in records
            if str(row.get("rubric_id", ""))
        }
    )
    return {
        rubric_id: _aggregate_records(
            [row for row in records if row["rubric_id"] == rubric_id]
        )
        for rubric_id in rubric_ids
    }


def _aggregate_records_by_evaluation_unit(
    records: Sequence[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    unit_ids = sorted(
        {
            str(row["evaluation_unit_id"])
            for row in records
            if str(row.get("evaluation_unit_id", ""))
        }
    )
    return {
        unit_id: _aggregate_records(
            [row for row in records if row["evaluation_unit_id"] == unit_id]
        )
        for unit_id in unit_ids
    }


def _summarize_method(records: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """对单一方法下的七分制评价记录计算均值与候选数。

    跨 topic 与跨 replication 求均值；候选数按 (topic, record) 去重统计，
    与现有“按方法汇总”行的口径保持一致。
    """

    absolute_records = [
        row for row in records if row["evaluation_type"] == "llm_judges"
    ]
    expert_records = [
        row for row in records if row["evaluation_type"] == "expert_simulations"
    ]
    candidate_count = len(
        {
            (row["topic_id"], row["record_id"])
            for row in (*absolute_records, *expert_records)
        }
    )
    # 同一方法下绝对与专家评价的 generation_unit_id 应一致；优先取绝对评价的值，
    # 便于在只有专家记录的退化场景下仍能保留可读身份
    generation_unit_id = ""
    for source in (absolute_records, expert_records):
        if source:
            generation_unit_id = str(source[0]["generation_unit_id"])
            break

    absolute_dim_means: dict[str, float | None] = {}
    for key, _label in ABSOLUTE_DIMENSIONS:
        values = [
            value
            for row in absolute_records
            if (value := _nested_score(row["score"], key)) is not None
        ]
        absolute_dim_means[key] = _mean(values)

    expert_dim_means: dict[str, float | None] = {}
    for key, _label in EXPERT_DIMENSIONS:
        values = [
            value
            for row in expert_records
            if (value := _nested_score(row["score"], key)) is not None
        ]
        expert_dim_means[key] = _mean(values)

    willingness_values = [
        value
        for row in expert_records
        if (
            value := _nested_score(
                row["score"], "overall_use_willingness", nested=False
            )
        )
        is not None
    ]

    return {
        "generation_unit_id": generation_unit_id,
        "candidate_count": candidate_count,
        "absolute_overall": _mean(_overall_scores(absolute_records)),
        "absolute_dimensions": absolute_dim_means,
        "expert_overall": _mean(_overall_scores(expert_records)),
        "expert_dimensions": expert_dim_means,
        "overall_use_willingness": _mean(willingness_values),
        "absolute_sample_count": len(_overall_scores(absolute_records)),
        "expert_sample_count": len(_overall_scores(expert_records)),
        "willingness_sample_count": len(willingness_values),
    }


def aggregate_method_means(
    records: Sequence[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """跨 topic + 跨 replication 的方法均值聚合。

    输入应已按七分制重复评价量表过滤；输出按 METHOD_ORDER 排序，每个方法
    返回绝对总体、绝对 6 维度、专家总体、专家 3 维度、使用意愿的均值。
    """

    methods = sorted(
        {str(row["method_label"]) for row in records},
        key=lambda label: (METHOD_ORDER.get(label, len(METHOD_ORDER)), label),
    )
    return {
        method: _summarize_method(
            [row for row in records if row["method_label"] == method]
        )
        for method in methods
    }


def aggregate_method_topic_means(
    records: Sequence[dict[str, Any]],
) -> dict[str, dict[str, dict[str, Any]]]:
    """分 topic + 跨 replication 的方法均值聚合。

    返回嵌套结构：{method_label: {topic_id: 方法在该 topic 下的均值}}。
    与 aggregate_method_means 使用同一 _summarize_method，保证字段一致。
    """

    methods = sorted(
        {str(row["method_label"]) for row in records},
        key=lambda label: (METHOD_ORDER.get(label, len(METHOD_ORDER)), label),
    )
    result: dict[str, dict[str, dict[str, Any]]] = {}
    for method in methods:
        method_records = [
            row for row in records if row["method_label"] == method
        ]
        topics = sorted({str(row["topic_id"]) for row in method_records})
        result[method] = {
            topic: _summarize_method(
                [row for row in method_records if row["topic_id"] == topic]
            )
            for topic in topics
        }
    return result


def _method_mean_cells(summary: Mapping[str, Any]) -> str:
    """把单条方法均值统计展开为表格单元格序列。"""

    cells = [
        _score_cell(summary.get("absolute_overall"), overall=True, max_score=7),
    ]
    absolute_dims = summary.get("absolute_dimensions") or {}
    for key, _label in ABSOLUTE_DIMENSIONS:
        cells.append(_score_cell(absolute_dims.get(key), max_score=7))
    cells.append(
        _score_cell(summary.get("expert_overall"), overall=True, max_score=7)
    )
    expert_dims = summary.get("expert_dimensions") or {}
    for key, _label in EXPERT_DIMENSIONS:
        cells.append(_score_cell(expert_dims.get(key), max_score=7))
    cells.append(_score_cell(summary.get("overall_use_willingness"), max_score=7))
    return "".join(cells)


def render_method_mean_summary_html(
    *,
    by_method: Mapping[str, Mapping[str, Any]],
    by_method_topic: Mapping[str, Mapping[str, Mapping[str, Any]]],
) -> str:
    """渲染跨 replication 的方法均值汇总 HTML。

    包含两张表：不分 topic 的方法均值汇总、分 topic 的方法均值明细；
    同一文件支持按方法筛选分 topic 行。
    """

    absolute_headers = "".join(
        f'<th scope="col">{escape(label)}</th>'
        for _key, label in ABSOLUTE_DIMENSIONS
    )
    expert_headers = "".join(
        f'<th scope="col">{escape(label)}</th>'
        for _key, label in EXPERT_DIMENSIONS
    )

    by_method_rows = "".join(
        f'<tr>'
        f'<td class="identity method">{escape(method)}</td>'
        f'<td>{escape(str(summary.get("candidate_count", 0)))}</td>'
        f'{_method_mean_cells(summary)}'
        f'</tr>'
        for method, summary in by_method.items()
    )

    methods_for_filter = list(by_method_topic.keys())
    by_method_topic_rows = "".join(
        f'<tr data-method="{escape(method)}">'
        f'<td class="identity method">{escape(method)}</td>'
        f'<td>{escape(topic)}</td>'
        f'<td>{escape(str(summary.get("candidate_count", 0)))}</td>'
        f'{_method_mean_cells(summary)}'
        f'</tr>'
        for method, topic_map in by_method_topic.items()
        for topic, summary in topic_map.items()
    )

    method_options = "".join(
        f'<option value="{escape(method)}">{escape(method)}</option>'
        for method in methods_for_filter
    )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>跨 replication 方法均值</title>
  <style>
    :root {{
      color-scheme: light;
      --ink: #172033;
      --muted: #667085;
      --line: #d9e0ea;
      --panel: #ffffff;
      --canvas: #f4f7fb;
      --accent: #2457d6;
      --accent-soft: #eaf0ff;
      --shadow: 0 12px 32px rgba(36, 87, 214, .08);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--canvas);
      color: var(--ink);
      font-family: "Segoe UI", "Microsoft YaHei", system-ui, sans-serif;
      line-height: 1.55;
    }}
    button, select {{ font: inherit; }}
    .page {{ max-width: 1680px; margin: 0 auto; padding: 32px 24px 56px; }}
    .hero {{
      padding: 32px;
      border-radius: 22px;
      color: white;
      background: linear-gradient(135deg, #183b91 0%, #2457d6 52%, #3e79ef 100%);
      box-shadow: var(--shadow);
    }}
    .eyebrow {{ margin: 0 0 8px; opacity: .78; font-size: 13px; letter-spacing: .12em; }}
    h1 {{ margin: 0; font-size: clamp(28px, 4vw, 46px); line-height: 1.16; }}
    .hero p {{ max-width: 1040px; margin: 14px 0 0; opacity: .9; }}
    .panel {{
      margin-top: 20px;
      padding: 22px;
      border-radius: 18px;
      background: var(--panel);
      border: 1px solid rgba(217, 224, 234, .9);
      box-shadow: var(--shadow);
    }}
    .panel-head {{
      display: flex;
      align-items: end;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 14px;
      flex-wrap: wrap;
    }}
    h2 {{ margin: 0; font-size: 21px; }}
    .subtle {{ margin: 4px 0 0; color: var(--muted); font-size: 13px; max-width: 880px; }}
    .filters {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: end; }}
    label {{ color: var(--muted); font-size: 12px; font-weight: 650; }}
    select {{
      display: block;
      min-width: 150px;
      margin-top: 4px;
      padding: 9px 34px 9px 10px;
      border: 1px solid var(--line);
      border-radius: 10px;
      background: white;
      color: var(--ink);
    }}
    .table-wrap {{ overflow: auto; border: 1px solid var(--line); border-radius: 12px; }}
    table {{ width: 100%; min-width: 1100px; border-collapse: collapse; font-size: 13px; }}
    th, td {{
      padding: 10px 11px;
      border-right: 1px solid var(--line);
      border-bottom: 1px solid var(--line);
      text-align: center;
      white-space: nowrap;
    }}
    th:last-child, td:last-child {{ border-right: 0; }}
    tbody tr:last-child td {{ border-bottom: 0; }}
    th {{
      position: sticky;
      top: 0;
      z-index: 1;
      background: #eef3fb;
      color: #344054;
      font-size: 12px;
    }}
    td.identity, th.identity {{ text-align: left; }}
    tbody tr:hover td {{ background: #f8faff; }}
    .method {{ font-weight: 750; color: #193f9f; }}
    .overall {{ font-weight: 800; background: var(--accent-soft); }}
    .score {{ min-width: 72px; font-weight: 700; }}
    .score-7 {{ color: #075f37; background: #d8f4e6; }}
    .score-6 {{ color: #087047; background: #e1f6ea; }}
    .score-5 {{ color: #08783e; background: #e8f7ef; }}
    .score-4 {{ color: #246b39; background: #f0f7e9; }}
    .score-3 {{ color: #8a5a00; background: #fff5dc; }}
    .score-2 {{ color: #a33b19; background: #fff0e8; }}
    .score-1 {{ color: #b42318; background: #ffebeb; }}
    .hidden {{ display: none; }}
    footer {{ margin-top: 22px; color: var(--muted); font-size: 12px; text-align: center; }}
    @media (max-width: 960px) {{
      .panel-head {{ align-items: flex-start; flex-direction: column; }}
    }}
    @media (max-width: 560px) {{
      .page {{ padding: 16px 10px 32px; }}
      .hero {{ padding: 24px 20px; border-radius: 16px; }}
      .panel {{ padding: 16px 10px; }}
    }}
    @media print {{
      body {{ background: white; }}
      .page {{ max-width: none; padding: 0; }}
      .hero {{ color: var(--ink); background: white; box-shadow: none; border: 1px solid var(--line); }}
      .filters {{ display: none; }}
      .panel {{ box-shadow: none; break-inside: avoid; }}
      .table-wrap {{ overflow: visible; }}
      table {{ min-width: 0; font-size: 9px; }}
      th, td {{ padding: 5px; white-space: normal; }}
    }}
  </style>
</head>
<body>
  <main class="page">
    <section class="hero">
      <p class="eyebrow">MULTI-AGENT REVIEW GENERATION · METHOD MEAN SUMMARY</p>
      <h1>跨 replication 方法均值</h1>
      <p>同一方法在多个 replication 的独立评价上取算术均值；候选数按 (topic, record) 去重统计。两表均基于七分制重复评价（绝对评分 6 维度 + 专家模拟 3 维度 + 总体使用意愿）。</p>
    </section>

    <section class="panel" id="by-method">
      <div class="panel-head">
        <div>
          <h2>不分 topic 方法均值</h2>
          <p class="subtle">跨 topic、跨 replication 求均值。每个方法对应一行汇总。</p>
        </div>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr>
            <th class="identity">方法</th>
            <th>候选数</th>
            <th>绝对总体</th>{absolute_headers}
            <th>专家总体</th>{expert_headers}
            <th>总体使用意愿</th>
          </tr></thead>
          <tbody>{by_method_rows}</tbody>
        </table>
      </div>
    </section>

    <section class="panel" id="by-method-topic">
      <div class="panel-head">
        <div>
          <h2>分 topic 方法均值</h2>
          <p class="subtle">每个 topic 内跨 replication 求均值。使用右侧筛选查看指定方法的跨 topic 表现。</p>
        </div>
        <div class="filters">
          <label>方法
            <select id="method-filter"><option value="">全部方法</option>{method_options}</select>
          </label>
        </div>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr>
            <th class="identity">方法</th>
            <th>Topic</th>
            <th>候选数</th>
            <th>绝对总体</th>{absolute_headers}
            <th>专家总体</th>{expert_headers}
            <th>总体使用意愿</th>
          </tr></thead>
          <tbody id="by-method-topic-body">{by_method_topic_rows}</tbody>
        </table>
      </div>
    </section>

    <footer>数据源：正式 results/evaluation · 报告由 experiment_aggregation 确定性生成</footer>
  </main>
  <script>
    const methodFilter = document.getElementById("method-filter");
    function applyFilter() {{
      const method = methodFilter.value;
      let visible = 0;
      document.querySelectorAll("#by-method-topic-body tr[data-method]").forEach((row) => {{
        const show = (!method || row.dataset.method === method);
        row.classList.toggle("hidden", !show);
        if (show) visible += 1;
      }});
    }}
    methodFilter.addEventListener("change", applyFilter);
  </script>
</body>
</html>
"""


def render_repeated_seven_point_html(
    *,
    records_by_replication: Mapping[str, Sequence[dict[str, Any]]],
) -> str:
    replication_ids = sorted(records_by_replication)
    summary_view = _render_dynamic_repeated_summary_view(
        records_by_replication=records_by_replication,
    )
    detail_views = "".join(
        _render_seven_point_detail_view(
            records=records_by_replication[replication_id],
            view_id=replication_id,
            label=f"{_replication_label(replication_id)}详细结果",
        )
        for replication_id in replication_ids
    )
    view_buttons = "".join(
        (
            '<button class="view-button" type="button" role="tab" '
            f'aria-selected="false" aria-controls="view-{escape(replication_id)}" '
            f'data-view-target="{escape(replication_id)}">'
            f"{escape(_replication_label(replication_id))}详细</button>"
        )
        for replication_id in replication_ids
    )
    known_views_json = json.dumps(
        ["summary", *replication_ids],
        ensure_ascii=False,
    )
    filter_setup = "\n".join(
        f'    setupDetailFilters("{replication_id}");'
        for replication_id in replication_ids
    )
    replication_count = len(replication_ids)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>七分制重复评价</title>
  <style>
    :root {{
      color-scheme: light;
      --ink: #172033;
      --muted: #667085;
      --line: #d9e0ea;
      --panel: #ffffff;
      --canvas: #f4f7fb;
      --accent: #2457d6;
      --accent-dark: #183b91;
      --accent-soft: #eaf0ff;
      --shadow: 0 12px 32px rgba(36, 87, 214, .08);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--canvas);
      color: var(--ink);
      font-family: "Segoe UI", "Microsoft YaHei", system-ui, sans-serif;
      line-height: 1.55;
    }}
    button, select {{ font: inherit; }}
    .page {{ max-width: 1680px; margin: 0 auto; padding: 32px 24px 56px; }}
    .hero {{
      padding: 32px;
      border-radius: 22px;
      color: white;
      background: linear-gradient(135deg, #183b91 0%, #2457d6 52%, #3e79ef 100%);
      box-shadow: var(--shadow);
    }}
    .eyebrow {{
      margin: 0 0 8px;
      opacity: .78;
      font-size: 13px;
      letter-spacing: .12em;
    }}
    h1 {{ margin: 0; font-size: clamp(28px, 4vw, 46px); line-height: 1.16; }}
    .hero p {{ max-width: 1040px; margin: 14px 0 0; opacity: .9; }}
    .view-switcher {{
      position: sticky;
      top: 12px;
      z-index: 5;
      display: flex;
      gap: 8px;
      width: fit-content;
      max-width: 100%;
      margin: 20px auto;
      padding: 6px;
      overflow-x: auto;
      border: 1px solid var(--line);
      border-radius: 14px;
      background: rgba(255, 255, 255, .94);
      box-shadow: var(--shadow);
      backdrop-filter: blur(10px);
    }}
    .view-button {{
      min-width: 150px;
      padding: 10px 16px;
      border: 0;
      border-radius: 10px;
      color: #344054;
      background: transparent;
      font-weight: 700;
      cursor: pointer;
    }}
    .view-button:hover {{ background: #f2f5fa; }}
    .view-button.is-active {{
      color: white;
      background: var(--accent);
      box-shadow: 0 6px 16px rgba(36, 87, 214, .22);
    }}
    .view-heading {{
      display: flex;
      align-items: end;
      justify-content: space-between;
      gap: 18px;
      margin: 22px 2px 8px;
    }}
    .view-heading h2 {{ margin: 0; font-size: 26px; }}
    .view-heading p {{ max-width: 880px; margin: 5px 0 0; color: var(--muted); }}
    .cards {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
      margin: 20px 0;
    }}
    .summary-cards {{ grid-template-columns: repeat(7, minmax(0, 1fr)); }}
    .card, .panel {{
      background: var(--panel);
      border: 1px solid rgba(217, 224, 234, .9);
      box-shadow: var(--shadow);
    }}
    .card {{ padding: 18px; border-radius: 16px; }}
    .card .label {{ color: var(--muted); font-size: 13px; }}
    .card .value {{ margin-top: 5px; font-size: 25px; font-weight: 750; }}
    .panel {{ margin-top: 20px; padding: 22px; border-radius: 18px; }}
    .panel-head {{
      display: flex;
      align-items: end;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 14px;
    }}
    h3 {{ margin: 0; font-size: 21px; }}
    .subtle {{ margin: 4px 0 0; color: var(--muted); font-size: 13px; }}
    .filters {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: end; }}
    label {{ color: var(--muted); font-size: 12px; font-weight: 650; }}
    select {{
      display: block;
      min-width: 150px;
      margin-top: 4px;
      padding: 9px 34px 9px 10px;
      border: 1px solid var(--line);
      border-radius: 10px;
      background: white;
      color: var(--ink);
    }}
    .table-wrap {{
      overflow: auto;
      border: 1px solid var(--line);
      border-radius: 12px;
    }}
    table {{ width: 100%; min-width: 900px; border-collapse: collapse; font-size: 13px; }}
    th, td {{
      padding: 10px 11px;
      border-right: 1px solid var(--line);
      border-bottom: 1px solid var(--line);
      text-align: center;
      white-space: nowrap;
    }}
    th:last-child, td:last-child {{ border-right: 0; }}
    tbody tr:last-child td {{ border-bottom: 0; }}
    th {{
      position: sticky;
      top: 0;
      z-index: 1;
      background: #eef3fb;
      color: #344054;
      font-size: 12px;
    }}
    td.identity, th.identity {{ text-align: left; }}
    tbody tr:hover td {{ background: #f8faff; }}
    .method {{ color: #193f9f; font-weight: 750; }}
    .overall {{ background: var(--accent-soft); font-weight: 800; }}
    .score {{ min-width: 72px; font-weight: 700; }}
    .score-7 {{ color: #075f37; background: #d8f4e6; }}
    .score-6 {{ color: #087047; background: #e1f6ea; }}
    .score-5 {{ color: #08783e; background: #e8f7ef; }}
    .score-4 {{ color: #246b39; background: #f0f7e9; }}
    .score-3 {{ color: #8a5a00; background: #fff5dc; }}
    .score-2 {{ color: #a33b19; background: #fff0e8; }}
    .score-1 {{ color: #b42318; background: #ffebeb; }}
    .positive {{ color: #08783e; background: #e8f7ef; font-weight: 750; }}
    .negative {{ color: #b42318; background: #ffebeb; font-weight: 750; }}
    .neutral {{ color: #667085; background: #f5f6f8; font-weight: 750; }}
    .legend {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px 14px;
      margin-top: 12px;
      color: var(--muted);
      font-size: 12px;
    }}
    .dot {{
      display: inline-block;
      width: 9px;
      height: 9px;
      margin-right: 5px;
      border-radius: 50%;
    }}
    .hidden {{ display: none; }}
    footer {{ margin-top: 22px; color: var(--muted); font-size: 12px; text-align: center; }}
    @media (max-width: 1320px) {{
      .summary-cards {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }}
    }}
    @media (max-width: 960px) {{
      .cards, .summary-cards {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .panel-head, .view-heading {{ align-items: flex-start; flex-direction: column; }}
    }}
    @media (max-width: 560px) {{
      .page {{ padding: 16px 10px 32px; }}
      .hero {{ padding: 24px 20px; border-radius: 16px; }}
      .cards, .summary-cards {{ grid-template-columns: 1fr; }}
      .panel {{ padding: 16px 10px; }}
      .view-switcher {{ width: 100%; }}
      .view-button {{ min-width: 132px; }}
    }}
    @media print {{
      body {{ background: white; }}
      .page {{ max-width: none; padding: 0; }}
      .hero {{
        color: var(--ink);
        background: white;
        box-shadow: none;
        border: 1px solid var(--line);
      }}
      .view-switcher, .filters {{ display: none; }}
      .report-view.hidden {{ display: block; }}
      .report-view {{ break-before: page; }}
      .card, .panel {{ box-shadow: none; break-inside: avoid; }}
      .table-wrap {{ overflow: visible; }}
      table {{ min-width: 0; font-size: 9px; }}
      th, td {{ padding: 5px; white-space: normal; }}
    }}
  </style>
</head>
<body>
  <main class="page">
    <section class="hero">
      <p class="eyebrow">MULTI-AGENT REVIEW GENERATION · REPEATED EVALUATION</p>
      <h1>七分制重复评价</h1>
      <p>同一批生成候选由 DeepSeek 在相同匿名输入、Prompt、量表和合同下独立评价 {replication_count} 次。使用下方切换栏查看每次完整评分明细，或在汇总视图中横向比较全部重复评价。</p>
    </section>

    <nav class="view-switcher" aria-label="报告视图" role="tablist">
      <button class="view-button is-active" type="button" role="tab"
        aria-selected="true" aria-controls="view-summary"
        data-view-target="summary">汇总对照</button>
      {view_buttons}
    </nav>

    {summary_view}
    {detail_views}

    <footer>数据源：正式 results/evaluation · 报告由 experiment_aggregation 确定性生成</footer>
  </main>
  <script>
    const viewButtons = document.querySelectorAll("[data-view-target]");
    const reportViews = document.querySelectorAll(".report-view");
    const knownViews = new Set({known_views_json});
    function showView(viewName) {{
      reportViews.forEach((view) => {{
        view.classList.toggle("hidden", view.id !== `view-${{viewName}}`);
      }});
      viewButtons.forEach((button) => {{
        const active = button.dataset.viewTarget === viewName;
        button.classList.toggle("is-active", active);
        button.setAttribute("aria-selected", String(active));
      }});
    }}
    viewButtons.forEach((button) => {{
      button.addEventListener("click", () => {{
        const viewName = button.dataset.viewTarget;
        history.replaceState(null, "", `#${{viewName}}`);
        showView(viewName);
      }});
    }});
    function showViewFromHash() {{
      const requested = location.hash.replace(/^#/, "");
      showView(knownViews.has(requested) ? requested : "summary");
    }}
    window.addEventListener("hashchange", showViewFromHash);
    showViewFromHash();

    function setupDetailFilters(prefix) {{
      const methodFilter = document.getElementById(`${{prefix}}-method-filter`);
      const topicFilter = document.getElementById(`${{prefix}}-topic-filter`);
      if (!methodFilter || !topicFilter) return;
      function applyFilters() {{
        const method = methodFilter.value;
        const topic = topicFilter.value;
        for (const kind of ["absolute", "expert"]) {{
          const body = document.getElementById(`${{prefix}}-${{kind}}-body`);
          const count = document.getElementById(`${{prefix}}-${{kind}}-visible`);
          let visible = 0;
          body.querySelectorAll("tr[data-method]").forEach((row) => {{
            const show = (!method || row.dataset.method === method)
              && (!topic || row.dataset.topic === topic);
            row.classList.toggle("hidden", !show);
            if (show) visible += 1;
          }});
          count.textContent = String(visible);
        }}
      }}
      methodFilter.addEventListener("change", applyFilters);
      topicFilter.addEventListener("change", applyFilters);
    }}
{filter_setup}
  </script>
</body>
</html>
"""


def _replication_label(replication_id: str) -> str:
    try:
        number = int(replication_id.rsplit("_", 1)[1])
    except (IndexError, ValueError):
        return replication_id
    chinese_numbers = {
        1: "一",
        2: "二",
        3: "三",
        4: "四",
        5: "五",
        6: "六",
        7: "七",
        8: "八",
        9: "九",
        10: "十",
    }
    rendered = chinese_numbers.get(number, str(number))
    return f"第{rendered}次"


def _render_dynamic_repeated_summary_view(
    *,
    records_by_replication: Mapping[str, Sequence[dict[str, Any]]],
) -> str:
    replication_ids = sorted(records_by_replication)
    record_maps = {
        replication_id: {
            _repeated_record_key(row): row
            for row in records
        }
        for replication_id, records in records_by_replication.items()
    }
    candidate_keys = sorted(
        {
            key[:4]
            for record_map in record_maps.values()
            for key in record_map
        },
        key=lambda key: (
            METHOD_ORDER.get(
                METHOD_LABELS.get(key[1], key[1]),
                len(METHOD_ORDER),
            ),
            METHOD_LABELS.get(key[1], key[1]),
            key[2],
            key[3],
        ),
    )
    complete_candidate_count = sum(
        all(
            (*candidate_key, evaluation_type)
            in record_maps[replication_id]
            for replication_id in replication_ids
            for evaluation_type in ("llm_judges", "expert_simulations")
        )
        for candidate_key in candidate_keys
    )

    cards = [
        _metric_card("重复次数", str(len(replication_ids))),
        _metric_card("完整候选", str(complete_candidate_count)),
    ]
    for replication_id in replication_ids:
        records = records_by_replication[replication_id]
        label = _replication_label(replication_id)
        absolute_mean = _mean(
            _overall_scores(
                [
                    row
                    for row in records
                    if row["evaluation_type"] == "llm_judges"
                ]
            )
        )
        expert_mean = _mean(
            _overall_scores(
                [
                    row
                    for row in records
                    if row["evaluation_type"] == "expert_simulations"
                ]
            )
        )
        cards.append(_metric_card(f"绝对·{label}", _format_score(absolute_mean)))
        cards.append(_metric_card(f"专家·{label}", _format_score(expert_mean)))

    score_headers = "".join(
        (
            f"<th>绝对·{escape(_replication_label(replication_id))}</th>"
            f"<th>专家·{escape(_replication_label(replication_id))}</th>"
        )
        for replication_id in replication_ids
    )
    method_rows = _render_dynamic_replication_method_rows(
        records_by_replication=records_by_replication,
    )
    candidate_rows = _render_dynamic_replication_candidate_rows(
        candidate_keys=candidate_keys,
        replication_ids=replication_ids,
        record_maps=record_maps,
    )
    return f"""
    <section class="report-view" id="view-summary"
      role="tabpanel" aria-label="汇总对照">
      <div class="view-heading">
        <div>
          <h2>全部重复评价汇总</h2>
          <p>每个单元格均为对应独立评价的正式总体分；模拟专家的总体使用意愿仍是辅助项，不进入专家总体分。</p>
        </div>
      </div>

      <section class="cards summary-cards" aria-label="重复评价总体统计">
        {''.join(cards)}
      </section>

      <section class="panel">
        <div class="panel-head">
          <div>
            <h3>按方法汇总</h3>
            <p class="subtle">各方法在五个 topic 上分别计算每次绝对评价和模拟专家评价均值。</p>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr>
              <th class="identity">方法</th><th>候选数</th>{score_headers}
            </tr></thead>
            <tbody>{method_rows}</tbody>
          </table>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <div>
            <h3>逐候选汇总</h3>
            <p class="subtle">“—”表示对应重复评价尚未完成；完整候选要求所有已发现重复次数的两类评价均存在。</p>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr>
              <th class="identity">方法</th><th>Topic</th><th>Record</th>{score_headers}
            </tr></thead>
            <tbody>{candidate_rows}</tbody>
          </table>
        </div>
      </section>
    </section>
"""


def _render_dynamic_replication_method_rows(
    *,
    records_by_replication: Mapping[str, Sequence[dict[str, Any]]],
) -> str:
    replication_ids = sorted(records_by_replication)
    methods = sorted(
        {
            str(row["method_label"])
            for records in records_by_replication.values()
            for row in records
        },
        key=lambda method: (
            METHOD_ORDER.get(method, len(METHOD_ORDER)),
            method,
        ),
    )
    rows: list[str] = []
    for method in methods:
        method_records = [
            row
            for records in records_by_replication.values()
            for row in records
            if row["method_label"] == method
        ]
        candidate_count = len(
            {
                (
                    row["generation_type"],
                    row["generation_unit_id"],
                    row["topic_id"],
                    row["record_id"],
                )
                for row in method_records
            }
        )
        values: list[str] = []
        for replication_id in replication_ids:
            records = [
                row
                for row in records_by_replication[replication_id]
                if row["method_label"] == method
            ]
            for evaluation_type in ("llm_judges", "expert_simulations"):
                mean_value = _mean(
                    _overall_scores(
                        [
                            row
                            for row in records
                            if row["evaluation_type"] == evaluation_type
                        ]
                    )
                )
                values.append(f"<td>{_format_score(mean_value)}</td>")
        rows.append(
            "<tr>"
            f'<td class="identity method">{escape(method)}</td>'
            f"<td>{candidate_count}</td>"
            f"{''.join(values)}"
            "</tr>"
        )
    return "".join(rows)


def _render_dynamic_replication_candidate_rows(
    *,
    candidate_keys: Sequence[tuple[str, str, str, str]],
    replication_ids: Sequence[str],
    record_maps: Mapping[
        str,
        Mapping[tuple[str, str, str, str, str], dict[str, Any]],
    ],
) -> str:
    rows: list[str] = []
    for generation_type, generation_unit_id, topic_id, record_id in candidate_keys:
        base_key = (
            generation_type,
            generation_unit_id,
            topic_id,
            record_id,
        )
        values: list[str] = []
        for replication_id in replication_ids:
            record_map = record_maps[replication_id]
            for evaluation_type in ("llm_judges", "expert_simulations"):
                values.append(
                    "<td>"
                    f"{_format_score(_record_overall(record_map.get((*base_key, evaluation_type))))}"
                    "</td>"
                )
        method = METHOD_LABELS.get(generation_unit_id, generation_unit_id)
        rows.append(
            "<tr>"
            f'<td class="identity method">{escape(method)}</td>'
            f"<td>{escape(topic_id)}</td>"
            f"<td>{escape(record_id)}</td>"
            f"{''.join(values)}"
            "</tr>"
        )
    return "".join(rows)


def _render_seven_point_detail_view(
    *,
    records: Sequence[dict[str, Any]],
    view_id: str,
    label: str,
) -> str:
    absolute_records = [
        row for row in records if row["evaluation_type"] == "llm_judges"
    ]
    expert_records = [
        row for row in records if row["evaluation_type"] == "expert_simulations"
    ]
    candidate_keys = {
        (
            row["generation_type"],
            row["generation_unit_id"],
            row["topic_id"],
            row["record_id"],
        )
        for row in records
    }
    methods = sorted(
        {str(row["method_label"]) for row in records},
        key=lambda method: (
            METHOD_ORDER.get(method, len(METHOD_ORDER)),
            method,
        ),
    )
    topics = sorted({str(row["topic_id"]) for row in records})
    method_summary_rows = "".join(
        _render_method_summary_row(
            method,
            absolute_records=absolute_records,
            expert_records=expert_records,
        )
        for method in methods
    )
    method_options = "".join(
        f'<option value="{escape(method)}">{escape(method)}</option>'
        for method in methods
    )
    topic_options = "".join(
        f'<option value="{escape(topic)}">{escape(topic)}</option>'
        for topic in topics
    )
    absolute_rows = "".join(
        _render_score_row(
            row,
            dimensions=ABSOLUTE_DIMENSIONS,
            max_score=7,
        )
        for row in absolute_records
    )
    expert_rows = "".join(
        _render_score_row(
            row,
            dimensions=EXPERT_DIMENSIONS,
            include_use_willingness=True,
            max_score=7,
        )
        for row in expert_records
    )
    absolute_headers = "".join(
        f'<th scope="col">{escape(dimension_label)}</th>'
        for _key, dimension_label in ABSOLUTE_DIMENSIONS
    )
    expert_headers = "".join(
        f'<th scope="col">{escape(dimension_label)}</th>'
        for _key, dimension_label in EXPERT_DIMENSIONS
    )
    summary = _aggregate_records(records)
    hidden_class = " hidden"
    return f"""
    <section class="report-view{hidden_class}" id="view-{escape(view_id)}"
      role="tabpanel" aria-label="{escape(label)}">
      <div class="view-heading">
        <div>
          <h2>{escape(label)}</h2>
          <p>完整展示本次评价的方法汇总、绝对评价六个正式维度、模拟专家三个正式维度及总体使用意愿辅助项。</p>
        </div>
      </div>

      <section class="cards" aria-label="{escape(label)}总体统计">
        {_metric_card("生成候选", str(len(candidate_keys)))}
        {_metric_card("评价记录", str(len(records)))}
        {_metric_card("绝对评分均值", _format_score(_mean(_overall_scores(absolute_records))))}
        {_metric_card("专家总体分均值", _format_score(_mean(_overall_scores(expert_records))))}
      </section>

      <section class="panel">
        <div class="panel-head">
          <div>
            <h3>按方法汇总</h3>
            <p class="subtle">方法内对所有 topic 的总体分取算术均值；“使用意愿”是辅助项。</p>
          </div>
          <p class="subtle">全部 {summary["score_count"]} 条总体分联合均值：{_format_score(summary["mean_overall_score"])}</p>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr>
              <th class="identity">方法</th><th>候选数</th>
              <th>绝对评分均值</th><th>专家总体分均值</th>
              <th>总体使用意愿均值</th>
            </tr></thead>
            <tbody>{method_summary_rows}</tbody>
          </table>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <div>
            <h3>评分筛选</h3>
            <p class="subtle">筛选会同时作用于本次评价的两张明细表。</p>
          </div>
          <div class="filters">
            <label>方法
              <select id="{escape(view_id)}-method-filter">
                <option value="">全部方法</option>{method_options}
              </select>
            </label>
            <label>Topic
              <select id="{escape(view_id)}-topic-filter">
                <option value="">全部 Topic</option>{topic_options}
              </select>
            </label>
          </div>
        </div>
        <div class="legend">{_render_score_legend(7)}</div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <div>
            <h3>绝对评分明细</h3>
            <p class="subtle"><span id="{escape(view_id)}-absolute-visible">{len(absolute_records)}</span> / {len(absolute_records)} 条记录</p>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr>
              <th class="identity">方法</th><th>Topic</th><th>Record</th>
              <th>总体分</th>{absolute_headers}
            </tr></thead>
            <tbody id="{escape(view_id)}-absolute-body">{absolute_rows}</tbody>
          </table>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <div>
            <h3>专家模拟评分明细</h3>
            <p class="subtle"><span id="{escape(view_id)}-expert-visible">{len(expert_records)}</span> / {len(expert_records)} 条记录</p>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr>
              <th class="identity">方法</th><th>Topic</th><th>Record</th>
              <th>总体分</th>{expert_headers}<th>总体使用意愿</th>
            </tr></thead>
            <tbody id="{escape(view_id)}-expert-body">{expert_rows}</tbody>
          </table>
        </div>
      </section>
    </section>
"""


def _render_repeated_summary_view(
    *,
    first_records: Sequence[dict[str, Any]],
    second_records: Sequence[dict[str, Any]],
) -> str:
    comparison = _build_repeated_comparison(
        first_records=first_records,
        second_records=second_records,
    )
    first_absolute = [
        row
        for row in first_records
        if row["evaluation_type"] == "llm_judges"
    ]
    second_absolute = [
        row
        for row in second_records
        if row["evaluation_type"] == "llm_judges"
    ]
    first_expert = [
        row
        for row in first_records
        if row["evaluation_type"] == "expert_simulations"
    ]
    second_expert = [
        row
        for row in second_records
        if row["evaluation_type"] == "expert_simulations"
    ]
    first_absolute_mean = _mean(_overall_scores(first_absolute))
    second_absolute_mean = _mean(_overall_scores(second_absolute))
    first_expert_mean = _mean(_overall_scores(first_expert))
    second_expert_mean = _mean(_overall_scores(second_expert))
    method_rows = _render_repeated_method_summary_rows(
        first_records=first_records,
        second_records=second_records,
    )
    return f"""
    <section class="report-view" id="view-summary"
      role="tabpanel" aria-label="汇总对照">
      <div class="view-heading">
        <div>
          <h2>两次汇总对照</h2>
          <p>差值均按“第二次 − 第一次”计算；总体使用意愿仍是模拟专家辅助项，不进入专家总体分。</p>
        </div>
      </div>

      <section class="cards summary-cards" aria-label="重复评价总体统计">
        {_metric_card("完整候选对", str(comparison["complete_pair_count"]))}
        {_metric_card("绝对·第一次", _format_score(first_absolute_mean))}
        {_metric_card("绝对·第二次", _format_score(second_absolute_mean))}
        {_metric_card("绝对·平均差值", _format_delta(_difference(second_absolute_mean, first_absolute_mean)))}
        {_metric_card("专家·第一次", _format_score(first_expert_mean))}
        {_metric_card("专家·第二次", _format_score(second_expert_mean))}
        {_metric_card("专家·平均差值", _format_delta(_difference(second_expert_mean, first_expert_mean)))}
      </section>

      <section class="panel">
        <div class="panel-head">
          <div>
            <h3>按方法汇总对照</h3>
            <p class="subtle">各方法在五个 topic 上分别求均值，再计算第二次与第一次的差值。</p>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr>
              <th class="identity">方法</th><th>候选数</th>
              <th>绝对·第一次</th><th>绝对·第二次</th><th>绝对·差值</th>
              <th>专家·第一次</th><th>专家·第二次</th><th>专家·差值</th>
            </tr></thead>
            <tbody>{method_rows}</tbody>
          </table>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <div>
            <h3>逐候选成对结果</h3>
            <p class="subtle">“—”表示某次评价尚未完成；完整候选对要求两次绝对评价和两次模拟专家评价均存在。</p>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr>
              <th class="identity">方法</th><th>Topic</th><th>Record</th>
              <th>绝对·第一次</th><th>绝对·第二次</th><th>绝对·差值</th>
              <th>专家·第一次</th><th>专家·第二次</th><th>专家·差值</th>
            </tr></thead>
            <tbody>{comparison["rows"]}</tbody>
          </table>
        </div>
      </section>
    </section>
"""


def _render_repeated_method_summary_rows(
    *,
    first_records: Sequence[dict[str, Any]],
    second_records: Sequence[dict[str, Any]],
) -> str:
    methods = sorted(
        {
            str(row["method_label"])
            for row in (*first_records, *second_records)
        },
        key=lambda method: (
            METHOD_ORDER.get(method, len(METHOD_ORDER)),
            method,
        ),
    )
    rows: list[str] = []
    for method in methods:
        first_method = [
            row for row in first_records if row["method_label"] == method
        ]
        second_method = [
            row for row in second_records if row["method_label"] == method
        ]
        candidate_count = len(
            {
                (row["topic_id"], row["record_id"])
                for row in (*first_method, *second_method)
            }
        )
        first_absolute = _mean(
            _overall_scores(
                [
                    row
                    for row in first_method
                    if row["evaluation_type"] == "llm_judges"
                ]
            )
        )
        second_absolute = _mean(
            _overall_scores(
                [
                    row
                    for row in second_method
                    if row["evaluation_type"] == "llm_judges"
                ]
            )
        )
        first_expert = _mean(
            _overall_scores(
                [
                    row
                    for row in first_method
                    if row["evaluation_type"] == "expert_simulations"
                ]
            )
        )
        second_expert = _mean(
            _overall_scores(
                [
                    row
                    for row in second_method
                    if row["evaluation_type"] == "expert_simulations"
                ]
            )
        )
        absolute_delta = _difference(second_absolute, first_absolute)
        expert_delta = _difference(second_expert, first_expert)
        rows.append(
            "<tr>"
            f'<td class="identity method">{escape(method)}</td>'
            f"<td>{candidate_count}</td>"
            f"<td>{_format_score(first_absolute)}</td>"
            f"<td>{_format_score(second_absolute)}</td>"
            f'<td class="{_delta_class(absolute_delta)}">'
            f"{_format_delta(absolute_delta)}</td>"
            f"<td>{_format_score(first_expert)}</td>"
            f"<td>{_format_score(second_expert)}</td>"
            f'<td class="{_delta_class(expert_delta)}">'
            f"{_format_delta(expert_delta)}</td>"
            "</tr>"
        )
    return "".join(rows)


def _build_repeated_comparison(
    *,
    first_records: Sequence[dict[str, Any]],
    second_records: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    first_by_key = {
        _repeated_record_key(row): row
        for row in first_records
    }
    second_by_key = {
        _repeated_record_key(row): row
        for row in second_records
    }
    candidate_keys = sorted(
        {
            key[:4]
            for key in (*first_by_key.keys(), *second_by_key.keys())
        },
        key=lambda key: (
            METHOD_ORDER.get(
                METHOD_LABELS.get(key[1], key[1]),
                len(METHOD_ORDER),
            ),
            METHOD_LABELS.get(key[1], key[1]),
            key[2],
            key[3],
        ),
    )
    rows: list[str] = []
    complete_pair_count = 0
    absolute_deltas: list[float] = []
    expert_deltas: list[float] = []
    for generation_type, generation_unit_id, topic_id, record_id in candidate_keys:
        base_key = (
            generation_type,
            generation_unit_id,
            topic_id,
            record_id,
        )
        first_absolute = _record_overall(
            first_by_key.get((*base_key, "llm_judges"))
        )
        second_absolute = _record_overall(
            second_by_key.get((*base_key, "llm_judges"))
        )
        first_expert = _record_overall(
            first_by_key.get((*base_key, "expert_simulations"))
        )
        second_expert = _record_overall(
            second_by_key.get((*base_key, "expert_simulations"))
        )
        absolute_delta = _difference(second_absolute, first_absolute)
        expert_delta = _difference(second_expert, first_expert)
        if absolute_delta is not None:
            absolute_deltas.append(absolute_delta)
        if expert_delta is not None:
            expert_deltas.append(expert_delta)
        if all(
            value is not None
            for value in (
                first_absolute,
                second_absolute,
                first_expert,
                second_expert,
            )
        ):
            complete_pair_count += 1
        method = METHOD_LABELS.get(generation_unit_id, generation_unit_id)
        rows.append(
            "<tr>"
            f'<td class="identity method">{escape(method)}</td>'
            f"<td>{escape(topic_id)}</td>"
            f"<td>{escape(record_id)}</td>"
            f"<td>{_format_score(first_absolute)}</td>"
            f"<td>{_format_score(second_absolute)}</td>"
            f'<td class="{_delta_class(absolute_delta)}">'
            f"{_format_delta(absolute_delta)}</td>"
            f"<td>{_format_score(first_expert)}</td>"
            f"<td>{_format_score(second_expert)}</td>"
            f'<td class="{_delta_class(expert_delta)}">'
            f"{_format_delta(expert_delta)}</td>"
            "</tr>"
        )
    return {
        "rows": "".join(rows),
        "complete_pair_count": complete_pair_count,
        "absolute_mean_delta": _mean(absolute_deltas),
        "expert_mean_delta": _mean(expert_deltas),
    }


def render_repeated_comparison_html(
    *,
    first_records: Sequence[dict[str, Any]],
    second_records: Sequence[dict[str, Any]],
) -> str:
    first_by_key = {
        _repeated_record_key(row): row
        for row in first_records
    }
    second_by_key = {
        _repeated_record_key(row): row
        for row in second_records
    }
    candidate_keys = sorted(
        {
            key[:4]
            for key in (*first_by_key.keys(), *second_by_key.keys())
        },
        key=lambda key: (
            METHOD_ORDER.get(
                METHOD_LABELS.get(key[1], key[1]),
                len(METHOD_ORDER),
            ),
            METHOD_LABELS.get(key[1], key[1]),
            key[2],
            key[3],
        ),
    )
    rows: list[str] = []
    complete_pair_count = 0
    absolute_deltas: list[float] = []
    expert_deltas: list[float] = []
    for generation_type, generation_unit_id, topic_id, record_id in candidate_keys:
        base_key = (
            generation_type,
            generation_unit_id,
            topic_id,
            record_id,
        )
        first_absolute = _record_overall(
            first_by_key.get((*base_key, "llm_judges"))
        )
        second_absolute = _record_overall(
            second_by_key.get((*base_key, "llm_judges"))
        )
        first_expert = _record_overall(
            first_by_key.get((*base_key, "expert_simulations"))
        )
        second_expert = _record_overall(
            second_by_key.get((*base_key, "expert_simulations"))
        )
        absolute_delta = _difference(second_absolute, first_absolute)
        expert_delta = _difference(second_expert, first_expert)
        if absolute_delta is not None:
            absolute_deltas.append(absolute_delta)
        if expert_delta is not None:
            expert_deltas.append(expert_delta)
        if all(
            value is not None
            for value in (
                first_absolute,
                second_absolute,
                first_expert,
                second_expert,
            )
        ):
            complete_pair_count += 1
        method = METHOD_LABELS.get(generation_unit_id, generation_unit_id)
        rows.append(
            "<tr>"
            f'<td class="identity method">{escape(method)}</td>'
            f"<td>{escape(topic_id)}</td>"
            f"<td>{escape(record_id)}</td>"
            f"<td>{_format_score(first_absolute)}</td>"
            f"<td>{_format_score(second_absolute)}</td>"
            f'<td class="{_delta_class(absolute_delta)}">'
            f"{_format_delta(absolute_delta)}</td>"
            f"<td>{_format_score(first_expert)}</td>"
            f"<td>{_format_score(second_expert)}</td>"
            f'<td class="{_delta_class(expert_delta)}">'
            f"{_format_delta(expert_delta)}</td>"
            "</tr>"
        )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>七分制重复评价对照</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: #f4f7fb;
      color: #172033;
      font-family: "Segoe UI", "Microsoft YaHei", system-ui, sans-serif;
      line-height: 1.55;
    }}
    .page {{ max-width: 1500px; margin: 0 auto; padding: 32px 24px 56px; }}
    .hero {{
      padding: 30px;
      border-radius: 22px;
      color: white;
      background: linear-gradient(135deg, #183b91, #2457d6 55%, #3e79ef);
      box-shadow: 0 12px 32px rgba(36, 87, 214, .10);
    }}
    h1 {{ margin: 0; font-size: 40px; }}
    .hero p {{ margin: 12px 0 0; opacity: .9; }}
    .cards {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
      margin: 20px 0;
    }}
    .card, .panel {{
      background: white;
      border: 1px solid #d9e0ea;
      box-shadow: 0 12px 32px rgba(36, 87, 214, .07);
    }}
    .card {{ padding: 20px; border-radius: 16px; }}
    .label {{ color: #667085; font-size: 13px; }}
    .value {{ margin-top: 5px; font-size: 28px; font-weight: 760; }}
    .panel {{ padding: 22px; border-radius: 18px; }}
    h2 {{ margin: 0 0 4px; font-size: 21px; }}
    .subtle {{ margin: 0 0 14px; color: #667085; font-size: 13px; }}
    .table-wrap {{
      overflow: auto;
      border: 1px solid #d9e0ea;
      border-radius: 12px;
    }}
    table {{ width: 100%; min-width: 1050px; border-collapse: collapse; font-size: 13px; }}
    th, td {{
      padding: 10px 11px;
      border-right: 1px solid #d9e0ea;
      border-bottom: 1px solid #d9e0ea;
      text-align: center;
      white-space: nowrap;
    }}
    th {{ background: #eef3fb; color: #344054; font-size: 12px; }}
    th:last-child, td:last-child {{ border-right: 0; }}
    tbody tr:last-child td {{ border-bottom: 0; }}
    tbody tr:hover td {{ background: #f8faff; }}
    .identity {{ text-align: left; }}
    .method {{ color: #193f9f; font-weight: 750; }}
    .positive {{ color: #08783e; background: #e8f7ef; font-weight: 750; }}
    .negative {{ color: #b42318; background: #ffebeb; font-weight: 750; }}
    .neutral {{ color: #667085; background: #f5f6f8; font-weight: 750; }}
    @media (max-width: 720px) {{
      .cards {{ grid-template-columns: 1fr; }}
      .page {{ padding: 16px 10px 32px; }}
      h1 {{ font-size: 30px; }}
    }}
  </style>
</head>
<body>
  <main class="page">
    <section class="hero">
      <h1>七分制重复评价对照</h1>
      <p>同一候选在相同匿名输入、Prompt、量表、模型和合同下独立评价两次。差值 = 第二次 − 第一次；本报告不把重复测量当成新的生成候选。</p>
    </section>
    <section class="cards">
      {_metric_card("完整候选对", str(complete_pair_count))}
      {_metric_card("绝对评分平均差值", _format_delta(_mean(absolute_deltas)))}
      {_metric_card("专家总体分平均差值", _format_delta(_mean(expert_deltas)))}
    </section>
    <section class="panel">
      <h2>逐候选成对结果</h2>
      <p class="subtle">“—”表示该重复评价尚未完成；总体使用意愿仍不进入专家总体分。</p>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th class="identity">方法</th><th>Topic</th><th>Record</th>
              <th>绝对·第一次</th><th>绝对·第二次</th><th>绝对·差值</th>
              <th>专家·第一次</th><th>专家·第二次</th><th>专家·差值</th>
            </tr>
          </thead>
          <tbody>{''.join(rows)}</tbody>
        </table>
      </div>
    </section>
  </main>
</body>
</html>
"""


def _repeated_record_key(
    row: dict[str, Any],
) -> tuple[str, str, str, str, str]:
    return (
        str(row["generation_type"]),
        str(row["generation_unit_id"]),
        str(row["topic_id"]),
        str(row["record_id"]),
        str(row["evaluation_type"]),
    )


def _record_overall(row: dict[str, Any] | None) -> float | None:
    if row is None:
        return None
    value = row["score"].get("overall_score")
    return float(value) if isinstance(value, (int, float)) else None


def _difference(second: float | None, first: float | None) -> float | None:
    if second is None or first is None:
        return None
    return second - first


def _format_delta(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:+.4f}"


def _delta_class(value: float | None) -> str:
    if value is None or abs(value) < 0.00005:
        return "neutral"
    return "positive" if value > 0 else "negative"


def _render_score_legend(max_score: int) -> str:
    colors = {
        7: "#075f37",
        6: "#087047",
        5: "#08783e",
        4: "#246b39",
        3: "#8a5a00",
        2: "#a33b19",
        1: "#b42318",
    }
    return "".join(
        f'<span><i class="dot" style="background:{colors[score]}"></i>{score}分</span>'
        for score in range(max_score, 0, -1)
    )


def main(argv: Sequence[str] | None = None) -> int:
    argparse.ArgumentParser(description="聚合正式评估结果").parse_args(argv)
    root = Path(__file__).resolve().parents[4]
    output = write_aggregates(
        project_root=root,
        summary=aggregate(
            project_root=root,
            rubric_ids=FIVE_POINT_RUBRIC_IDS,
        ),
    )
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

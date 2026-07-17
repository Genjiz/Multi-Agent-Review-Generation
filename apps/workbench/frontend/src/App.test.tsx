import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import App from "./App";

const topics = [
  { topic_id: "topic_001", title: "自然语言处理", directory: "topic_001_自然语言处理" },
  { topic_id: "topic_002", title: "信息检索", directory: "topic_002_信息检索" }
];
const units = [
  {
    generation_type: "proposed",
    unit_id: "highlight_aware_multi_agent__deepseek_official__deepseek_reasoner",
    module: "methods.generation.proposed.highlight_aware_multi_agent__deepseek_official__deepseek_reasoner.run"
  },
  {
    generation_type: "baselines",
    unit_id: "single_agent_no_highlight__glm_relay__glm_5",
    module: "methods.generation.baselines.single_agent_no_highlight__glm_relay__glm_5.run"
  }
];

beforeEach(() => {
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const path = String(input);
    if (path === "/api/topics") return new Response(JSON.stringify(topics), { status: 200 });
    if (path === "/api/generation-units") return new Response(JSON.stringify(units), { status: 200 });
    if (path === "/api/generation-preview") {
      const payload = JSON.parse(String(init?.body));
      return new Response(JSON.stringify({ command: ["python", "-X", "utf8", "-m", units[0].module, "--topic-id", payload.topic_id, "--record-id", payload.record_id] }), { status: 200 });
    }
    return new Response("not found", { status: 404 });
  }));
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("renders the fixed-identity workbench title", async () => {
  render(<App />);
  expect(screen.getByRole("heading", { name: "综述实验台" })).toBeInTheDocument();
  await screen.findByText("自然语言处理");
});

test("loads formal topics", async () => {
  render(<App />);
  expect(await screen.findByRole("option", { name: /topic_002 · 信息检索/ })).toBeInTheDocument();
});

test("loads formal experiment units", async () => {
  render(<App />);
  expect(await screen.findByRole("option", { name: units[1].unit_id })).toBeInTheDocument();
});

test("defaults to review_001", async () => {
  render(<App />);
  await screen.findByText("自然语言处理");
  expect(screen.getByLabelText("记录 ID")).toHaveValue("review_001");
});

test("switches topic identity", async () => {
  render(<App />);
  const select = await screen.findByLabelText("主题");
  fireEvent.change(select, { target: { value: "topic_002" } });
  expect(screen.getByRole("heading", { name: "信息检索" })).toBeInTheDocument();
});

test("switches generation type with the unit", async () => {
  render(<App />);
  const select = await screen.findByLabelText("正式实验单元");
  fireEvent.change(select, { target: { value: units[1].unit_id } });
  expect(screen.getByText("baselines")).toBeInTheDocument();
});

test("previews the registered module command", async () => {
  render(<App />);
  await screen.findByText("自然语言处理");
  fireEvent.click(screen.getByRole("button", { name: /生成命令预览/ }));
  expect(await screen.findByText(/methods\.generation\.proposed/)).toBeInTheDocument();
});

test("posts only stable identity fields", async () => {
  render(<App />);
  await screen.findByText("自然语言处理");
  fireEvent.click(screen.getByRole("button", { name: /生成命令预览/ }));
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(3));
  const call = vi.mocked(fetch).mock.calls[2];
  const payload = JSON.parse(String(call[1]?.body));
  expect(Object.keys(payload).sort()).toEqual(["generation_type", "record_id", "topic_id", "unit_id"]);
});

test("updates stable record identity", async () => {
  render(<App />);
  const field = await screen.findByLabelText("记录 ID");
  fireEvent.change(field, { target: { value: "review_002" } });
  expect(screen.getAllByText("review_002").length).toBeGreaterThan(0);
});

test.each(["llm_profile", "run_id", "architecture", "representation"])(
  "does not expose legacy identity field %s",
  async (legacyField) => {
    render(<App />);
    await screen.findByText("自然语言处理");
    expect(screen.queryByLabelText(legacyField)).not.toBeInTheDocument();
  }
);

test("shows formal directory contracts", async () => {
  render(<App />);
  expect(screen.getByText("methods/")).toBeInTheDocument();
  expect(screen.getByText("results/")).toBeInTheDocument();
  expect(screen.getByText("tmp/resume/")).toBeInTheDocument();
});

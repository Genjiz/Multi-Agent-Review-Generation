import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { ConfigPage } from "./ConfigPage";

type TestTopic = {
  topic_id: string;
  source_file_name: string | null;
  source_table_file: string | null;
  papers_file: string | null;
  paper_count: number | null;
  skipped_blank_rows: number | null;
  created_at_utc: string | null;
  processed_at_utc: string | null;
  status: string;
  is_current: boolean;
};

beforeEach(() => {
  window.localStorage.clear();

  let currentTopicId = "topic_001";
  let topics: TestTopic[] = [
    {
      topic_id: "topic_001",
      source_file_name: null,
      source_table_file: null,
      papers_file: "data/topics/topic_001/papers.jsonl",
      paper_count: 50,
      skipped_blank_rows: null,
      created_at_utc: null,
      processed_at_utc: null,
      status: "legacy_topic",
      is_current: true
    }
  ];

  const buildTopicsPayload = () => ({
    current_topic_id: currentTopicId,
    topics: topics.map((topic) => ({
      ...topic,
      is_current: topic.topic_id === currentTopicId
    }))
  });

  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/api/config/effective") && !init?.method) {
        return {
          ok: true,
          json: async () => ({
            effective: {
              project: {
                run_id: "demo-run"
              },
              runtime: {
                llm: {
                  model: "gpt-5.4",
                  base_url: "https://api.openai.com/v1",
                  api_key_env: "OPENAI_API_KEY"
                }
              },
              input: {
                topic_id: currentTopicId,
                papers_file: `data/topics/${currentTopicId}/papers.jsonl`,
                use_highlights: true,
                highlight_field: "author_highlights"
              },
              experiment: {
                highlight_strategy: {
                  representation: "r1",
                  injection_mode: "planner_and_section_writer"
                }
              },
              validation: {
                thresholds: {
                  min_claim_level_citation_coverage: 0.9,
                  max_unsupported_claim_rate: 0.1
                }
              }
            }
          })
        } as Response;
      }

      if (url.endsWith("/api/config/diagnostics")) {
        return {
          ok: true,
          json: async () => ({
            diagnostics: {
              items: {
                "runtime.llm.provider": {
                  title: "runtime.llm.provider",
                  reason: "provider 当前仅作为诊断标签保留，不作为主运行开关。",
                  value: "openai_compatible"
                },
                "graph.enabled_agents": {
                  title: "graph.enabled_agents",
                  reason: "当前主流程仍是固定顺序执行，不通过这个字段裁剪执行图。",
                  value: ["planner", "comparator", "section_writer", "intro_conclusion_writer", "review_editor", "auditor"]
                },
                "experiment.highlight_strategy.strategy_id": {
                  title: "experiment.highlight_strategy.strategy_id",
                  reason: "由 representation 和 injection_mode 自动派生，不作为手填字段暴露。",
                  value: "hs_r1_psw_v1"
                }
              }
            }
          })
        } as Response;
      }

      if (url.endsWith("/api/topics") && !init?.method) {
        return {
          ok: true,
          json: async () => buildTopicsPayload()
        } as Response;
      }

      if (url.endsWith("/api/topics/upload") && init?.method === "POST") {
        const form = init.body as FormData;
        const file = form.get("file") as File;
        topics = [
          {
            topic_id: "topic_002",
            source_file_name: file.name,
            source_table_file: "data/topics/topic_002/source_table.xlsx",
            papers_file: "data/topics/topic_002/papers.jsonl",
            paper_count: 12,
            skipped_blank_rows: 0,
            created_at_utc: "2026-04-13T01:02:03Z",
            processed_at_utc: "2026-04-13T01:02:05Z",
            status: "papers_ready",
            is_current: false
          },
          ...topics
        ];
        return {
          ok: true,
          json: async () => ({
            current_topic_id: currentTopicId,
            topic: topics[0]
          })
        } as Response;
      }

      if (url.endsWith("/api/topics/topic_002/activate") && init?.method === "POST") {
        currentTopicId = "topic_002";
        return {
          ok: true,
          json: async () => ({
            current_topic_id: currentTopicId,
            topic: topics.find((topic) => topic.topic_id === currentTopicId)
          })
        } as Response;
      }

      if (url.endsWith("/api/config/effective") && init?.method === "PUT") {
        return {
          ok: true,
          json: async () => ({
            effective: {
              project: {
                run_id: "demo-run"
              }
            }
          })
        } as Response;
      }

      throw new Error(`Unhandled fetch: ${url}`);
    })
  );
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("config page shows read-only runtime summary and diagnostics", async () => {
  render(<ConfigPage />);

  expect(await screen.findByText("运行配置摘要")).toBeInTheDocument();
  expect(screen.getByText("当前配置摘要")).toBeInTheDocument();
  expect(screen.getByText("未启用配置")).toBeInTheDocument();
  expect(screen.getByText("runtime.llm.model")).toBeInTheDocument();
  expect(screen.queryByLabelText("runtime.llm.base_url")).not.toBeInTheDocument();
  expect(screen.queryByLabelText("runtime.llm.api_key_env")).not.toBeInTheDocument();
  expect(screen.queryByLabelText("experiment.architecture")).not.toBeInTheDocument();
  expect(screen.queryByLabelText("experiment.representation")).not.toBeInTheDocument();
  expect(screen.queryByLabelText("input.use_highlights")).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "保存配置" })).not.toBeInTheDocument();
  expect(screen.queryByLabelText("experiment.highlight_strategy.strategy_id")).not.toBeInTheDocument();
  expect(screen.getByText("experiment.highlight_strategy.strategy_id")).toBeInTheDocument();
  expect(screen.queryByLabelText("graph.enabled_agents")).not.toBeInTheDocument();
  expect(screen.queryByLabelText("runtime.llm.provider")).not.toBeInTheDocument();
});

test("config page shows topic library and can activate another topic", async () => {
  render(<ConfigPage />);

  expect((await screen.findAllByText("表格 Topic"))[0]).toBeInTheDocument();
  expect(screen.getAllByText("data/topics/topic_001/papers.jsonl")[0]).toBeInTheDocument();

  const upload = new File(["demo"], "论文详细数据_筛选后_50篇.xlsx", {
    type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
  });
  fireEvent.change(screen.getAllByLabelText("上传 Excel 表格")[0], {
    target: { files: [upload] }
  });
  fireEvent.click(screen.getAllByRole("button", { name: "上传并创建 Topic" })[0]);

  expect(await screen.findByText("topic_002")).toBeInTheDocument();
  expect(
    screen.getByText((content) => content.includes("论文详细数据_筛选后_50篇.xlsx"))
  ).toBeInTheDocument();

  fireEvent.click(screen.getAllByRole("button", { name: "将 topic_002 设为当前输入" })[0]);

  await waitFor(() => {
    expect(screen.getAllByText("当前输入").length).toBeGreaterThan(0);
    expect(screen.getAllByText("data/topics/topic_002/papers.jsonl").length).toBeGreaterThan(0);
  });
});

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import App from "./App";

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/api/tasks/catalog")) {
        return {
          ok: true,
          json: async () => ({
            groups: [
              {
                id: "preprocessing",
                title: "预处理",
                description: "准备 topic 论文语料、研究亮点逐篇表征缓存与正式表征包。",
                order: 1
              },
              {
                id: "generation",
                title: "综述生成",
                description: "运行多智能体主流程、单智能体基线或单 agent 回放。",
                order: 2
              },
              {
                id: "evaluation",
                title: "评测",
                description: "运行综述评分与模拟专家评价。",
                order: 3
              },
              {
                id: "maintenance",
                title: "维护与校验",
                description: "执行引用校验、schema 导出和 agent 合同文档导出。",
                order: 4
              }
            ],
            tasks: [
              {
                id: "xlsx_to_papers",
                title: "生成/更新标准论文语料",
                group: "preprocessing",
                description: "基于当前 topic 托管的 source_table.xlsx 生成或更新标准论文记录 papers.jsonl。",
                parameters: []
              },
              {
                id: "pipeline_run",
                title: "Pipeline Run",
                group: "generation",
                description: "Run the main pipeline.",
                parameters: [
                  {
                    name: "run_config",
                    label: "run_config",
                    required: true,
                    default: "configs/run.yaml",
                    description: ""
                  }
                ]
              },
              {
                id: "review_absolute_judge",
                title: "运行综述绝对评分",
                group: "evaluation",
                description: "调用选定模型 profile 对单篇综述做绝对评分。",
                parameters: []
              },
              {
                id: "validate_claim_citation",
                title: "校验 claim_citation",
                group: "maintenance",
                description: "校验 claim_citation 覆盖率。",
                parameters: []
              }
            ]
          })
        } as Response;
      }

      if (url.endsWith("/api/tasks/active")) {
        return {
          ok: true,
          json: async () => ({ task: null })
        } as Response;
      }

      if (url.endsWith("/api/config/effective")) {
        if (init?.method === "PUT") {
          return {
            ok: true,
            json: async () => ({
              effective: {
                project: { run_id: "demo-run" }
              }
            })
          } as Response;
        }

        return {
          ok: true,
          json: async () => ({
            effective: {
              project: { run_id: "demo-run" },
              runtime: {
                llm: {
                  profile: "deepseek",
                  model: "gpt-5.4",
                  base_url: "https://api.openai.com/v1",
                  api_key_env: "OPENAI_API_KEY"
                }
              },
              input: {
                topic_id: "topic_001",
                papers_file: "data/topics/topic_001/papers.jsonl",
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
              items: {}
            }
          })
        } as Response;
      }

      if (url.endsWith("/api/topics")) {
        return {
          ok: true,
          json: async () => ({
            current_topic_id: "topic_001",
            topics: [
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
            ]
          })
        } as Response;
      }

      if (url.includes("/api/tasks/status")) {
        return {
          ok: true,
          json: async () => ({
            topic_id: "topic_001",
            tasks: {}
          })
        } as Response;
      }

      if (url.endsWith("/api/tasks/preview") && init?.method === "POST") {
        return {
          ok: true,
          json: async () => ({
            command_preview:
              "conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml"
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

test("renders workbench shell with config as default panel", async () => {
  render(<App />);

  expect(await screen.findByRole("button", { name: /EFFECTIVE CONFIG/i })).toBeInTheDocument();
  expect(screen.getByText("运行配置摘要")).toBeInTheDocument();
  expect(screen.getByText("runtime.llm.profile")).toBeInTheDocument();
  expect(screen.queryByLabelText("runtime.llm.base_url")).not.toBeInTheDocument();
});

test("renders task groups as top-level panels instead of one task console", async () => {
  render(<App />);

  expect(await screen.findByRole("button", { name: /预处理/i })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /综述生成/i })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /评测/i })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /维护与校验/i })).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /任务操作台/i })).not.toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: /评测/i }));

  expect((await screen.findAllByText("运行综述绝对评分")).length).toBeGreaterThan(0);
  expect(screen.queryByText("生成/更新标准论文语料")).not.toBeInTheDocument();
});

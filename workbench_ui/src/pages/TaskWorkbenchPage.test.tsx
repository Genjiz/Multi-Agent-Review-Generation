import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { TaskWorkbenchPage } from "./TaskWorkbenchPage";

beforeEach(() => {
  window.localStorage.clear();

  let currentTopicId = "topic_001";

  class FakeEventSource {
    url: string;
    onmessage: ((event: MessageEvent<string>) => void) | null = null;
    onerror: (() => void) | null = null;

    constructor(url: string) {
      this.url = url;
    }

    close() {}
  }

  vi.stubGlobal("EventSource", FakeEventSource as unknown as typeof EventSource);

  const topics = [
    {
      topic_id: "topic_001",
      source_table_file: "data/topics/topic_001/source_table.xlsx",
      papers_file: "data/topics/topic_001/papers.jsonl",
      paper_count: 50,
      is_current: true
    },
    {
      topic_id: "topic_002",
      source_table_file: "data/topics/topic_002/source_table.xlsx",
      papers_file: "data/topics/topic_002/papers.jsonl",
      paper_count: 12,
      is_current: false
    }
  ];

  const statusByTopic = {
    topic_001: {
      topic_id: "topic_001",
      tasks: {
        xlsx_to_papers: {
          task_id: "xlsx_to_papers",
          status: "completed",
          summary: "papers.jsonl 已就绪。",
          updated_at_utc: "2026-04-14T10:00:00+00:00",
          input_path: "data/topics/topic_001/source_table.xlsx",
          output_path: "data/topics/topic_001/papers.jsonl"
        },
        highlight_build: {
          task_id: "highlight_build",
          status: "stale",
          summary: "papers.jsonl 更新后尚未重建研究亮点表征包。",
          updated_at_utc: "2026-04-14T09:00:00+00:00",
          input_path: "data/topics/topic_001/papers.jsonl",
          output_path: "data/topics/topic_001/highlight_representations/manifest.json"
        },
        highlight_response_generate: {
          task_id: "highlight_response_generate",
          status: "pending",
          summary: "仍有研究亮点逐篇表征缓存未生成完成。",
          updated_at_utc: "2026-04-14T09:30:00+00:00",
          variants: {
            r3: {
              representation: "r3",
              status: "completed",
              summary: "R3 逐篇表征缓存已生成完成。",
              updated_at_utc: "2026-04-14T09:30:00+00:00",
              input_path: "data/topics/topic_001/papers.jsonl",
              output_path: "data/topics/topic_001/highlight_representations/r3_responses",
              generated_count: 50,
              total_papers: 50
            },
            r5: {
              representation: "r5",
              status: "pending",
              summary: "R5 逐篇表征缓存尚未生成。",
              updated_at_utc: null,
              input_path: "data/topics/topic_001/papers.jsonl",
              output_path: "data/topics/topic_001/highlight_representations/r5_responses",
              generated_count: 0,
              total_papers: 50
            }
          }
        },
        pipeline_run: {
          task_id: "pipeline_run",
          status: "completed",
          summary: "当前 topic 已有主流程运行结果。",
          updated_at_utc: "2026-04-14T10:10:00+00:00",
          input_path: "data/topics/topic_001/papers.jsonl",
          output_path: "runs/topic_001_run/run_index.json",
          run_id: "topic_001_run",
          run_dir: "runs/topic_001_run"
        }
      }
    },
    topic_002: {
      topic_id: "topic_002",
      tasks: {
        xlsx_to_papers: {
          task_id: "xlsx_to_papers",
          status: "pending",
          summary: "已托管 source_table.xlsx，尚未生成 papers.jsonl。",
          updated_at_utc: "2026-04-14T11:00:00+00:00",
          input_path: "data/topics/topic_002/source_table.xlsx",
          output_path: "data/topics/topic_002/papers.jsonl"
        },
        highlight_build: {
          task_id: "highlight_build",
          status: "pending",
          summary: "缺少 papers.jsonl，暂时无法构建研究亮点表征包。",
          updated_at_utc: null,
          input_path: "data/topics/topic_002/papers.jsonl",
          output_path: "data/topics/topic_002/highlight_representations/manifest.json"
        },
        highlight_response_generate: {
          task_id: "highlight_response_generate",
          status: "pending",
          summary: "仍有研究亮点逐篇表征缓存未生成完成。",
          updated_at_utc: null,
          variants: {
            r3: {
              representation: "r3",
              status: "pending",
              summary: "R3 逐篇表征缓存尚未生成。",
              updated_at_utc: null,
              input_path: "data/topics/topic_002/papers.jsonl",
              output_path: "data/topics/topic_002/highlight_representations/r3_responses",
              generated_count: 0,
              total_papers: 12
            },
            r5: {
              representation: "r5",
              status: "pending",
              summary: "R5 逐篇表征缓存尚未生成。",
              updated_at_utc: null,
              input_path: "data/topics/topic_002/papers.jsonl",
              output_path: "data/topics/topic_002/highlight_representations/r5_responses",
              generated_count: 0,
              total_papers: 12
            }
          }
        },
        pipeline_run: {
          task_id: "pipeline_run",
          status: "pending",
          summary: "当前 topic 尚未产出主流程运行结果。",
          updated_at_utc: null,
          input_path: "data/topics/topic_002/papers.jsonl",
          output_path: null,
          run_id: null,
          run_dir: null
        }
      }
    }
  } as const;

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
                parameters: [
                  {
                    name: "sheet_name",
                    label: "sheet_name",
                    required: false,
                    default: "",
                    description: "",
                    options: []
                  }
                ]
              },
              {
                id: "highlight_response_generate",
                title: "生成 R3/R5 逐篇表征缓存",
                group: "preprocessing",
                description: "基于当前 topic 的 papers.jsonl 逐篇调用模型，生成 R3/R5 表征构建所需的逐篇模型输出缓存。",
                parameters: [
                  {
                    name: "llm_profile",
                    label: "llm_profile",
                    required: true,
                    default: "deepseek",
                    description: "",
                    options: ["deepseek", "glm", "kimi", "minimax", "qwen"]
                  },
                  {
                    name: "representation",
                    label: "representation",
                    required: true,
                    default: "r3",
                    description: "",
                    options: ["r3", "r5"]
                  }
                ]
              },
              {
                id: "highlight_build",
                title: "构建研究亮点表征包",
                group: "preprocessing",
                description: "基于 papers.jsonl 与已有 R3/R5 逐篇缓存构建正式表征文件和 manifest 构建记录。",
                parameters: []
              },
              {
                id: "pipeline_run",
                title: "运行主流程",
                group: "generation",
                description: "执行当前 review_pipeline 主流程，可选 mock 或 live 模式；topic、策略与模型均由任务参数决定。",
                parameters: [
                  {
                    name: "run_config",
                    label: "run_config",
                    required: true,
                    default: "configs/run.yaml",
                    description: "",
                    options: []
                  },
                  {
                    name: "llm_profile",
                    label: "llm_profile",
                    required: true,
                    default: "deepseek",
                    description: "",
                    options: ["deepseek", "glm", "kimi", "minimax", "qwen"]
                  },
                  {
                    name: "representation",
                    label: "representation",
                    required: true,
                    default: "r1",
                    description: "",
                    options: ["none", "r1", "r3", "r5"]
                  },
                  {
                    name: "injection_mode",
                    label: "injection_mode",
                    required: true,
                    default: "planner_and_section_writer",
                    description: "",
                    options: ["none", "planner_only", "section_writer_only", "planner_and_section_writer", "all_highlight_consumers"]
                  },
                  {
                    name: "run_id",
                    label: "run_id",
                    required: false,
                    default: "",
                    description: "",
                    options: []
                  },
                  {
                    name: "mock",
                    label: "mock",
                    required: false,
                    default: false,
                    description: "",
                    options: []
                  }
                ]
              },
              {
                id: "single_agent_baseline_run",
                title: "运行单智能体基线",
                group: "generation",
                description: "独立运行单智能体基线；topic、表征与模型均由任务参数决定。",
                parameters: [
                  {
                    name: "run_config",
                    label: "run_config",
                    required: true,
                    default: "configs/run.yaml",
                    description: "",
                    options: []
                  },
                  {
                    name: "llm_profile",
                    label: "llm_profile",
                    required: true,
                    default: "deepseek",
                    description: "",
                    options: ["deepseek", "glm", "kimi", "minimax", "qwen"]
                  },
                  {
                    name: "representation",
                    label: "representation",
                    required: true,
                    default: "r1",
                    description: "",
                    options: ["none", "r1", "r3", "r5"]
                  },
                  {
                    name: "run_id",
                    label: "run_id",
                    required: false,
                    default: "",
                    description: "",
                    options: []
                  },
                  {
                    name: "mock",
                    label: "mock",
                    required: false,
                    default: false,
                    description: "",
                    options: []
                  }
                ]
              },
              {
                id: "single_agent_replay",
                title: "Single agent replay",
                group: "generation",
                description: "Replay one standalone agent with an existing run directory.",
                parameters: [
                  {
                    name: "agent",
                    label: "agent",
                    required: true,
                    default: "planner",
                    description: "",
                    options: [
                      "planner",
                      "comparator",
                      "section_writer",
                      "auditor",
                      "intro_conclusion_writer",
                      "review_editor"
                    ]
                  },
                  {
                    name: "run_config",
                    label: "run_config",
                    required: true,
                    default: "configs/run.yaml",
                    description: "",
                    options: []
                  },
                  {
                    name: "llm_profile",
                    label: "llm_profile",
                    required: true,
                    default: "deepseek",
                    description: "",
                    options: ["deepseek", "glm", "kimi", "minimax", "qwen"]
                  },
                  {
                    name: "run_dir",
                    label: "run_dir",
                    required: false,
                    default: "",
                    description: "留空时不附加 run_dir；回放下游 agent 时应手动选择当前 topic 下的既有运行目录。",
                    options: []
                  },
                  {
                    name: "mock",
                    label: "mock",
                    required: false,
                    default: false,
                    description: "",
                    options: []
                  }
                ]
              },
              {
                id: "review_absolute_judge",
                title: "运行综述绝对评分",
                group: "evaluation",
                description: "调用选定模型 profile 对单篇综述做绝对评分，并输出重复评测聚合结果。",
                parameters: [
                  {
                    name: "run_config",
                    label: "run_config",
                    required: true,
                    default: "configs/run.yaml",
                    description: "",
                    options: []
                  },
                  {
                    name: "llm_profile",
                    label: "llm_profile",
                    required: true,
                    default: "deepseek",
                    description: "",
                    options: ["deepseek", "glm", "kimi", "minimax", "qwen"]
                  },
                  {
                    name: "review_file",
                    label: "review_file",
                    required: false,
                    default: "",
                    description: "留空时使用当前 topic 下默认 workbench 多智能体运行的 final/review_final.md。",
                    options: []
                  },
                  {
                    name: "repeat_count",
                    label: "repeat_count",
                    required: true,
                    default: "3",
                    description: "",
                    options: []
                  }
                ]
              },
              {
                id: "llm_expert_simulation",
                title: "运行模拟专家评价",
                group: "evaluation",
                description: "基于综述绝对评分结果选择代表性候选，并调用选定模型 profile 模拟专家评价。",
                parameters: [
                  {
                    name: "run_config",
                    label: "run_config",
                    required: true,
                    default: "configs/run.yaml",
                    description: "",
                    options: []
                  },
                  {
                    name: "llm_profile",
                    label: "llm_profile",
                    required: true,
                    default: "deepseek",
                    description: "",
                    options: ["deepseek", "glm", "kimi", "minimax", "qwen"]
                  },
                  {
                    name: "judge_scores",
                    label: "judge_scores",
                    required: false,
                    default: "",
                    description: "留空时使用 runs/topics/<topic_id>/summaries/judge_absolute_scores.csv。",
                    options: []
                  },
                  {
                    name: "mock",
                    label: "mock",
                    required: false,
                    default: false,
                    description: "",
                    options: []
                  }
                ]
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

      if (url.endsWith("/api/topics") && !init?.method) {
        return {
          ok: true,
          json: async () => ({
            current_topic_id: currentTopicId,
            topics: topics.map((topic) => ({
              ...topic,
              is_current: topic.topic_id === currentTopicId
            }))
          })
        } as Response;
      }

      if (url.includes("/api/tasks/status")) {
        const parsed = new URL(url, "http://localhost");
        const topicId = parsed.searchParams.get("topic_id") ?? currentTopicId;
        return {
          ok: true,
          json: async () => statusByTopic[topicId as keyof typeof statusByTopic]
        } as Response;
      }

      if (url.includes("/api/artifacts/tree")) {
        const parsed = new URL(url, "http://localhost");
        const path = parsed.searchParams.get("path") ?? "";
        if (path.endsWith("r3_responses")) {
          return {
            ok: true,
            json: async () => ({
              tree: {
                name: "r3_responses",
                path,
                is_dir: true,
                children: [
                  {
                    name: "paper_001.json",
                    path: "data/topics/topic_001/highlight_representations/r3_responses/paper_001.json",
                    is_dir: false,
                    children: []
                  }
                ]
              }
            })
          } as Response;
        }
      }

      if (url.includes("/api/artifacts/content")) {
        const parsed = new URL(url, "http://localhost");
        const path = parsed.searchParams.get("path") ?? "";
        if (path.endsWith("papers.jsonl")) {
          return {
            ok: true,
            json: async () => ({
              kind: "text",
              path,
              content: '{"paper_id":"paper_001","title":"示例论文"}'
            })
          } as Response;
        }
        if (path.endsWith("paper_001.json")) {
          return {
            ok: true,
            json: async () => ({
              kind: "json",
              path,
              content: {
                highlight_units: [
                  {
                    highlight_id: "author_highlights[1]",
                    text: "示例研究亮点",
                    facet: "technical_key"
                  }
                ]
              }
            })
          } as Response;
        }
      }

      if (url.endsWith("/api/tasks/preview") && init?.method === "POST") {
        const payload = JSON.parse(String(init.body ?? "{}")) as {
          task_id?: string;
          params?: Record<string, string | boolean>;
        };
        return {
          ok: true,
          json: async () => ({
            command_preview: JSON.stringify(payload)
          })
        } as Response;
      }

      if (url.endsWith("/api/tasks/start") && init?.method === "POST") {
        const payload = JSON.parse(String(init.body ?? "{}")) as {
          task_id?: string;
          params?: Record<string, string | boolean>;
        };
        return {
          ok: true,
          json: async () => ({
            id: "task_replay_001",
            task_id: payload.task_id ?? "single_agent_replay",
            title: "Single agent replay",
            status: "running",
            params: payload.params ?? {}
          })
        } as Response;
      }

      if (url.endsWith("/api/topics/topic_002/activate") && init?.method === "POST") {
        currentTopicId = "topic_002";
        return {
          ok: true,
          json: async () => ({
            current_topic_id: "topic_002",
            topic: topics[1]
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

test("renders topic selector, status badges, and constrained response parameters", async () => {
  render(<TaskWorkbenchPage groupId="preprocessing" />);

  expect(await screen.findByDisplayValue("topic_001")).toBeInTheDocument();
  expect(screen.getByText("预处理")).toBeInTheDocument();
  expect(screen.queryByText("综述生成")).not.toBeInTheDocument();
  expect(screen.queryByText("评测")).not.toBeInTheDocument();
  expect(screen.queryByText("维护与校验")).not.toBeInTheDocument();
  expect((await screen.findAllByText("已完成")).length).toBeGreaterThan(0);
  expect(screen.getByText("已过期")).toBeInTheDocument();
  expect(screen.getAllByText("未处理").length).toBeGreaterThan(0);
  expect(await screen.findByText("产物预览")).toBeInTheDocument();
  expect(screen.getByText(/"paper_id":"paper_001"/)).toBeInTheDocument();
  const responseCacheButton = screen.getByRole("button", { name: /生成 R3\/R5 逐篇表征缓存/ });
  const representationBundleButton = screen.getByRole("button", { name: /构建研究亮点表征包/ });
  expect(responseCacheButton.compareDocumentPosition(representationBundleButton) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(screen.getByRole("heading", { name: "活动状态与日志" }).closest("section")).toHaveClass("task-log-panel");

  fireEvent.click(responseCacheButton);

  const representationField = await screen.findByLabelText("representation");
  expect(representationField.tagName).toBe("SELECT");
  expect(screen.getByLabelText("llm_profile")).toBeInTheDocument();
  expect(screen.queryByLabelText("run_config")).not.toBeInTheDocument();
  expect(screen.queryByLabelText("papers_file")).not.toBeInTheDocument();
  expect(screen.queryByLabelText("output_dir")).not.toBeInTheDocument();
  expect(screen.getByText("仍有研究亮点逐篇表征缓存未生成完成。")).toBeInTheDocument();
  expect(screen.getByText("R3 逐篇表征缓存已生成完成。")).toBeInTheDocument();
  expect(await screen.findByText(/示例研究亮点/)).toBeInTheDocument();
});

test("preprocessing layout constrains the center work area instead of moving the log panel", () => {
  const css = readFileSync(resolve(__dirname, "../styles/globals.css"), "utf-8");

  expect(css).toMatch(/\.task-workbench-center\s*\{[^}]*max-width:\s*760px/s);
  expect(css).not.toMatch(/\.task-log-panel\s*\{\s*grid-column:\s*1\s*\/\s*-1/s);
});

test("pipeline run preview includes task-level profile and highlight strategy", async () => {
  render(<TaskWorkbenchPage groupId="generation" />);

  await screen.findByDisplayValue("topic_001");
  fireEvent.click(screen.getByRole("button", { name: /运行主流程/ }));

  const profileField = await screen.findByLabelText("llm_profile");
  const representationField = screen.getByLabelText("representation");
  const injectionField = screen.getByLabelText("injection_mode");
  expect(profileField.tagName).toBe("SELECT");
  fireEvent.change(profileField, { target: { value: "glm" } });
  fireEvent.change(representationField, { target: { value: "r5" } });
  fireEvent.change(injectionField, { target: { value: "all_highlight_consumers" } });

  await waitFor(() => {
    expect(screen.getByText(/"llm_profile":"glm"/)).toBeInTheDocument();
    expect(screen.getByText(/"representation":"r5"/)).toBeInTheDocument();
    expect(screen.getByText(/"injection_mode":"all_highlight_consumers"/)).toBeInTheDocument();
    expect(screen.getByText(/"topic_id":"topic_001"/)).toBeInTheDocument();
  });
});

test("switching topic activates it and refreshes task summary", async () => {
  render(<TaskWorkbenchPage groupId="preprocessing" />);

  const [topicSelect] = await screen.findAllByLabelText("topic_id");
  fireEvent.change(topicSelect, { target: { value: "topic_002" } });

  await waitFor(() => {
    expect(screen.getByDisplayValue("topic_002")).toBeInTheDocument();
  });
  expect(screen.getByText("已托管 source_table.xlsx，尚未生成 papers.jsonl。")).toBeInTheDocument();
  expect(screen.getAllByText("data/topics/topic_002/source_table.xlsx").length).toBeGreaterThan(0);
});

test("single agent baseline stays distinct from replay and uses task-level representation", async () => {
  render(<TaskWorkbenchPage groupId="generation" />);

  await screen.findByDisplayValue("topic_001");
  expect(screen.getByRole("button", { name: /运行单智能体基线/ })).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: /运行单智能体基线/ }));

  await waitFor(() => {
    expect(screen.getAllByText("独立运行单智能体基线；topic、表征与模型均由任务参数决定。").length).toBeGreaterThan(0);
  });
  expect(screen.getByLabelText("llm_profile")).toBeInTheDocument();
  const representationField = screen.getByLabelText("representation");
  fireEvent.change(representationField, { target: { value: "r3" } });

  await waitFor(() => {
    expect(screen.getByText(/"representation":"r3"/)).toBeInTheDocument();
    expect(screen.getByText(/"llm_profile":"deepseek"/)).toBeInTheDocument();
  });
});

test("single agent replay uses an agent select and shows launch feedback", async () => {
  render(<TaskWorkbenchPage groupId="generation" />);

  await screen.findByDisplayValue("topic_001");
  fireEvent.click(screen.getByRole("button", { name: /single agent replay/i }));

  const agentField = await screen.findByLabelText("agent");
  expect(agentField.tagName).toBe("SELECT");
  expect(screen.getByRole("option", { name: "review_editor" })).toBeInTheDocument();

  const startButton = screen
    .getAllByRole("button")
    .find((button) => button.className.includes("task-primary-button"));

  expect(startButton).toBeDefined();
  fireEvent.click(startButton!);

  await waitFor(() => {
    expect(screen.getByRole("button", { name: "任务运行中" })).toBeDisabled();
    expect(screen.getByText("当前活动任务：Single agent replay（运行中，task_id=task_replay_001）")).toBeInTheDocument();
    expect(screen.getByText("已启动：Single agent replay（task_id=task_replay_001）")).toBeInTheDocument();
  });
});

test("absolute judge task exposes review-file form and preview payload", async () => {
  render(<TaskWorkbenchPage groupId="evaluation" />);

  await screen.findByDisplayValue("topic_001");
  fireEvent.click(screen.getByRole("button", { name: /运行综述绝对评分/ }));

  const reviewFileField = await screen.findByLabelText("review_file");
  fireEvent.change(reviewFileField, {
    target: { value: "runs/single_agent/dev_topic001__sa-a__20260418_streamfix/review_final.md" }
  });

  const repeatCountField = screen.getByLabelText("repeat_count");
  fireEvent.change(repeatCountField, { target: { value: "3" } });

  await waitFor(() => {
    expect(
      screen.getAllByText("调用选定模型 profile 对单篇综述做绝对评分，并输出重复评测聚合结果。").length
    ).toBeGreaterThanOrEqual(1);
    expect(
      screen.getByText(/"review_file":"runs\/single_agent\/dev_topic001__sa-a__20260418_streamfix\/review_final.md"/)
    ).toBeInTheDocument();
    expect(screen.getByText(/"repeat_count":"3"/)).toBeInTheDocument();
    expect(screen.getByText(/"topic_id":"topic_001"/)).toBeInTheDocument();
    expect(screen.getByText(/"llm_profile":"deepseek"/)).toBeInTheDocument();
  });
});

test("expert simulation task exposes model profile and judge scores", async () => {
  render(<TaskWorkbenchPage groupId="evaluation" />);

  await screen.findByDisplayValue("topic_001");
  fireEvent.click(screen.getByRole("button", { name: /运行模拟专家评价/ }));

  const profileField = await screen.findByLabelText("llm_profile");
  const judgeScoresField = screen.getByLabelText("judge_scores");
  fireEvent.change(profileField, { target: { value: "qwen" } });
  fireEvent.change(judgeScoresField, {
    target: { value: "runs/topics/topic_001/summaries/judge_absolute_scores.csv" }
  });

  await waitFor(() => {
    expect(screen.getByText(/"task_id":"llm_expert_simulation"/)).toBeInTheDocument();
    expect(screen.getByText(/"llm_profile":"qwen"/)).toBeInTheDocument();
    expect(screen.getByText(/"judge_scores":"runs\/topics\/topic_001\/summaries\/judge_absolute_scores.csv"/)).toBeInTheDocument();
    expect(screen.getByText(/"topic_id":"topic_001"/)).toBeInTheDocument();
  });
});

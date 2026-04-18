import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { TaskWorkbenchPage } from "./TaskWorkbenchPage";

beforeEach(() => {
  window.localStorage.clear();
  window.localStorage.setItem(
    "workbench.experimentSelection",
    JSON.stringify({
      architecture: "multi_agent",
      representation: "r3",
      injectionMode: "all_highlight_consumers"
    })
  );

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
          summary: "papers.jsonl 更新后尚未重建研究亮点工件。",
          updated_at_utc: "2026-04-14T09:00:00+00:00",
          input_path: "data/topics/topic_001/papers.jsonl",
          output_path: "data/topics/topic_001/highlight_representations/manifest.json"
        },
        highlight_response_generate: {
          task_id: "highlight_response_generate",
          status: "pending",
          summary: "仍有研究亮点响应未生成完成。",
          updated_at_utc: "2026-04-14T09:30:00+00:00",
          variants: {
            r3: {
              representation: "r3",
              status: "completed",
              summary: "R3 响应已生成完成。",
              updated_at_utc: "2026-04-14T09:30:00+00:00",
              input_path: "data/topics/topic_001/papers.jsonl",
              output_path: "data/topics/topic_001/highlight_representations/r3_responses",
              generated_count: 50,
              total_papers: 50
            },
            r5: {
              representation: "r5",
              status: "pending",
              summary: "R5 响应尚未生成。",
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
          summary: "缺少 papers.jsonl，暂时无法构建研究亮点工件。",
          updated_at_utc: null,
          input_path: "data/topics/topic_002/papers.jsonl",
          output_path: "data/topics/topic_002/highlight_representations/manifest.json"
        },
        highlight_response_generate: {
          task_id: "highlight_response_generate",
          status: "pending",
          summary: "仍有研究亮点响应未生成完成。",
          updated_at_utc: null,
          variants: {
            r3: {
              representation: "r3",
              status: "pending",
              summary: "R3 响应尚未生成。",
              updated_at_utc: null,
              input_path: "data/topics/topic_002/papers.jsonl",
              output_path: "data/topics/topic_002/highlight_representations/r3_responses",
              generated_count: 0,
              total_papers: 12
            },
            r5: {
              representation: "r5",
              status: "pending",
              summary: "R5 响应尚未生成。",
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
            tasks: [
              {
                id: "xlsx_to_papers",
                title: "重建 papers.jsonl",
                group: "strong_entry",
                description: "基于当前 topic 托管的 source_table.xlsx 重建 papers.jsonl。",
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
                id: "highlight_build",
                title: "构建研究亮点工件",
                group: "strong_entry",
                description: "基于当前 topic 的 papers.jsonl 构建 highlight representations 工件。",
                parameters: []
              },
              {
                id: "highlight_response_generate",
                title: "生成 R3/R5 研究亮点响应",
                group: "strong_entry",
                description: "基于当前 topic 的 papers.jsonl 生成离线 R3/R5 响应缓存。",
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
                id: "pipeline_run",
                title: "运行主流程",
                group: "strong_entry",
                description: "执行当前 review_pipeline 主流程，可选 mock 或 live 模式。",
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
                group: "strong_entry",
                description: "独立运行单智能体基线；研究亮点表征来自当前实验组合。",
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
                group: "advanced_tool",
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
                    name: "run_dir",
                    label: "run_dir",
                    required: false,
                    default: "runs/dev_topic001",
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
                id: "review_absolute_judge",
                title: "运行综述绝对评分",
                group: "advanced_tool",
                description: "高级工具：调用 DeepSeek 对单篇综述做绝对评分，并输出重复评测聚合结果。",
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
                    name: "review_file",
                    label: "review_file",
                    required: true,
                    default: "runs/dev_topic001/final/review_final.md",
                    description: "",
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
  render(<TaskWorkbenchPage />);

  expect(await screen.findByDisplayValue("topic_001")).toBeInTheDocument();
  expect((await screen.findAllByText("已完成")).length).toBeGreaterThan(0);
  expect(screen.getByText("已过期")).toBeInTheDocument();
  expect(screen.getAllByText("未处理").length).toBeGreaterThan(0);

  fireEvent.click(screen.getByRole("button", { name: /生成 R3\/R5 研究亮点响应/ }));

  const representationField = await screen.findByLabelText("representation");
  expect(representationField.tagName).toBe("SELECT");
  expect(screen.queryByLabelText("papers_file")).not.toBeInTheDocument();
  expect(screen.queryByLabelText("output_dir")).not.toBeInTheDocument();
  expect(screen.getByText("仍有研究亮点响应未生成完成。")).toBeInTheDocument();
  expect(screen.getByText("R3 响应已生成完成。")).toBeInTheDocument();
});

test("pipeline run preview includes experiment composition from local storage", async () => {
  render(<TaskWorkbenchPage />);

  await screen.findByDisplayValue("topic_001");
  fireEvent.click(screen.getByRole("button", { name: /运行主流程/ }));

  await waitFor(() => {
    expect(screen.getByText("当前实验组合")).toBeInTheDocument();
  });
  expect(screen.getByText("multi_agent")).toBeInTheDocument();
  expect(screen.getByText("r3")).toBeInTheDocument();
  expect(screen.getByText("all_highlight_consumers")).toBeInTheDocument();

  await waitFor(() => {
    expect(screen.getByText(/"architecture":"multi_agent"/)).toBeInTheDocument();
    expect(screen.getByText(/"representation":"r3"/)).toBeInTheDocument();
    expect(screen.getByText(/"injection_mode":"all_highlight_consumers"/)).toBeInTheDocument();
  });
});

test("switching topic activates it and refreshes task summary", async () => {
  render(<TaskWorkbenchPage />);

  const [topicSelect] = await screen.findAllByLabelText("topic_id");
  fireEvent.change(topicSelect, { target: { value: "topic_002" } });

  await waitFor(() => {
    expect(screen.getByDisplayValue("topic_002")).toBeInTheDocument();
  });
  expect(screen.getByText("已托管 source_table.xlsx，尚未生成 papers.jsonl。")).toBeInTheDocument();
  expect(screen.getAllByText("data/topics/topic_002/source_table.xlsx").length).toBeGreaterThan(0);
});

test("single agent baseline stays distinct from replay and uses single-agent experiment view", async () => {
  render(<TaskWorkbenchPage />);

  await screen.findByDisplayValue("topic_001");
  expect(screen.getByRole("button", { name: /运行单智能体基线/ })).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: /运行单智能体基线/ }));

  await waitFor(() => {
    expect(screen.getAllByText("独立运行单智能体基线；研究亮点表征来自当前实验组合。").length).toBeGreaterThan(0);
  });
  expect(screen.getByText("当前实验组合")).toBeInTheDocument();
  expect(screen.getByText("n/a_for_single_agent")).toBeInTheDocument();

  await waitFor(() => {
    expect(screen.getByText(/"architecture":"single_agent"/)).toBeInTheDocument();
    expect(screen.getByText(/"representation":"r3"/)).toBeInTheDocument();
  });
});

test("single agent replay uses an agent select and shows launch feedback", async () => {
  render(<TaskWorkbenchPage />);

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
  render(<TaskWorkbenchPage />);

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
      screen.getAllByText("高级工具：调用 DeepSeek 对单篇综述做绝对评分，并输出重复评测聚合结果。").length
    ).toBeGreaterThanOrEqual(1);
    expect(
      screen.getByText(/"review_file":"runs\/single_agent\/dev_topic001__sa-a__20260418_streamfix\/review_final.md"/)
    ).toBeInTheDocument();
    expect(screen.getByText(/"repeat_count":"3"/)).toBeInTheDocument();
    expect(screen.getByText(/"topic_id":"topic_001"/)).toBeInTheDocument();
  });
});

import { render, screen } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";

import { TaskWorkbenchPage } from "./TaskWorkbenchPage";


beforeEach(() => {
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
                id: "pipeline_run",
                title: "主流程运行",
                group: "strong_entry",
                description: "执行当前 review_pipeline 主流程。",
                parameters: [
                  {
                    name: "run_config",
                    label: "run_config",
                    required: true,
                    default: "configs/run.yaml",
                    description: ""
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

      if (url.endsWith("/api/tasks/preview") && init?.method === "POST") {
        return {
          ok: true,
          json: async () => ({
            task_id: "pipeline_run",
            command: ["conda", "run"],
            command_preview: "conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml"
          })
        } as Response;
      }

      throw new Error(`Unhandled fetch: ${url}`);
    })
  );
});

test("shows command preview and start button for selected task", async () => {
  render(<TaskWorkbenchPage />);

  expect(await screen.findByText("执行命令")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "启动任务" })).toBeEnabled();
});

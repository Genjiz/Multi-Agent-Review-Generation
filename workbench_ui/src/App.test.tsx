import { render, screen } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";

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
            tasks: [
              {
                id: "pipeline_run",
                title: "Pipeline Run",
                group: "strong_entry",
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
            command_preview:
              "conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml"
          })
        } as Response;
      }

      throw new Error(`Unhandled fetch: ${url}`);
    })
  );
});

test("renders workbench shell navigation", async () => {
  render(<App />);

  expect(await screen.findByRole("button", { name: /TASK DECK/i })).toBeInTheDocument();
});

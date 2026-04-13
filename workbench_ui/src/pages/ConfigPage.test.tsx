import { render, screen } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";

import { ConfigPage } from "./ConfigPage";

beforeEach(() => {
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
                  provider: "openai",
                  model: "gpt-5.4"
                }
              },
              graph: {
                enabled_agents: ["planner", "auditor"]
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
                "graph.revision_loops": {
                  enabled: false
                },
                "runtime.orchestrator.backend": "local"
              }
            }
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

test("config page separates editable config from diagnostics", async () => {
  render(<ConfigPage />);

  expect(await screen.findByText("生效配置")).toBeInTheDocument();
  expect(screen.getByText("未启用配置")).toBeInTheDocument();
});

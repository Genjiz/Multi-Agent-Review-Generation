import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";

import { ExperimentsPage } from "./ExperimentsPage";

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/api/runs")) {
        return {
          ok: true,
          json: async () => ({
            runs: [
              {
                run_id: "run-alpha",
                topic_id: "topic-001",
                generated_at_utc: "2026-04-13T00:00:00Z",
                summary: {
                  highlight_strategy: {
                    mode: "r3"
                  },
                  enabled_agents: ["planner", "comparator"],
                  llm: {
                    provider: "openai",
                    model: "gpt-5.4"
                  },
                  audit_ok: true
                },
                artifacts: {
                  final_review: "runs/run-alpha/final/review_final.md"
                }
              },
              {
                run_id: "run-beta",
                topic_id: "topic-001",
                generated_at_utc: "2026-04-13T01:00:00Z",
                summary: {
                  highlight_strategy: {
                    mode: "r5"
                  },
                  enabled_agents: ["planner", "auditor"],
                  llm: {
                    provider: "openai",
                    model: "gpt-5.4-mini"
                  },
                  audit_ok: false
                },
                artifacts: {
                  final_review: "runs/run-beta/final/review_final.md"
                }
              }
            ]
          })
        } as Response;
      }

      throw new Error(`Unhandled fetch: ${url}`);
    })
  );
});

test("experiments page compares selected runs", async () => {
  render(<ExperimentsPage />);

  fireEvent.click(await screen.findByRole("checkbox", { name: /run-alpha/i }));
  fireEvent.click(screen.getByRole("checkbox", { name: /run-beta/i }));

  expect(await screen.findByText("配置差异")).toBeInTheDocument();
});

import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";

import { RunDetailPage } from "./RunDetailPage";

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
                run_dir: "runs/run-alpha",
                artifacts: {
                  final_review: "runs/run-alpha/final/review_final.md",
                  auditor_report: "runs/run-alpha/06_auditor/auditor_report_v1.json"
                }
              }
            ]
          })
        } as Response;
      }

      if (url.endsWith("/api/runs/run-alpha")) {
        return {
          ok: true,
          json: async () => ({
            run_id: "run-alpha",
            topic_id: "topic-001",
            run_dir: "runs/run-alpha",
            artifacts: {
              final_review: "runs/run-alpha/final/review_final.md",
              auditor_report: "runs/run-alpha/06_auditor/auditor_report_v1.json"
            },
            task_history: {
              path: "runs/run-alpha/task_history.json"
            }
          })
        } as Response;
      }

      if (url.includes("/api/artifacts/tree")) {
        return {
          ok: true,
          json: async () => ({
            tree: {
              name: "run-alpha",
              path: "runs/run-alpha",
              is_dir: true,
              children: [
                {
                  name: "final",
                  path: "runs/run-alpha/final",
                  is_dir: true,
                  children: [
                    {
                      name: "review_final.md",
                      path: "runs/run-alpha/final/review_final.md",
                      is_dir: false,
                      children: []
                    }
                  ]
                }
              ]
            }
          })
        } as Response;
      }

      if (url.includes("/api/artifacts/content")) {
        return {
          ok: true,
          json: async () => ({
            kind: "markdown",
            path: "runs/run-alpha/final/review_final.md",
            content: "# Review\n\nGenerated body."
          })
        } as Response;
      }

      throw new Error(`Unhandled fetch: ${url}`);
    })
  );
});

test("run detail renders markdown artifact content", async () => {
  render(<RunDetailPage />);

  fireEvent.click(await screen.findByRole("button", { name: /review_final.md/i }));

  expect(await screen.findByRole("heading", { name: /review/i })).toBeInTheDocument();
});

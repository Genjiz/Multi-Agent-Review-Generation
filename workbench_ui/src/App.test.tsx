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

test("renders workbench shell with config as default panel", async () => {
  render(<App />);

  expect(await screen.findByRole("button", { name: /EFFECTIVE CONFIG/i })).toBeInTheDocument();
  expect(screen.getByLabelText("runtime.llm.base_url")).toBeInTheDocument();
});

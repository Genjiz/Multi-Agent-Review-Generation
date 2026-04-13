import { useEffect, useState } from "react";

import { RunCompareTable } from "../components/runs/RunCompareTable";
import { apiGet } from "../lib/api";

type RunRecord = {
  run_id: string;
  topic_id?: string;
  generated_at_utc?: string;
  summary?: {
    highlight_strategy?: Record<string, unknown>;
    enabled_agents?: string[];
    llm?: {
      provider?: string | null;
      model?: string | null;
    };
    audit_ok?: boolean | null;
  };
  artifacts?: {
    final_review?: string;
  };
};

type RunsResponse = {
  runs: RunRecord[];
};

export function ExperimentsPage() {
  const [runs, setRuns] = useState<RunRecord[]>([]);
  const [selectedRunIds, setSelectedRunIds] = useState<string[]>([]);

  useEffect(() => {
    async function loadRuns() {
      const response = await apiGet<RunsResponse>("/api/runs");
      setRuns(response.runs);
    }

    void loadRuns();
  }, []);

  function toggleRun(runId: string) {
    setSelectedRunIds((current) =>
      current.includes(runId) ? current.filter((item) => item !== runId) : [...current, runId]
    );
  }

  return (
    <div className="task-workbench-center" style={{ marginTop: "1.25rem" }}>
      <section className="task-panel">
        <div className="task-panel__header">
          <span className="task-panel__eyebrow">EXPERIMENTS</span>
          <h3>实验对比台</h3>
          <p>围绕 run_id 对比有效配置、关键摘要和最终产物入口。</p>
        </div>
      </section>

      <RunCompareTable onToggleRun={toggleRun} runs={runs} selectedRunIds={selectedRunIds} />
    </div>
  );
}

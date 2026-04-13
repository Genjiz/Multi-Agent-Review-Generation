type RunSummary = {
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

type RunCompareTableProps = {
  runs: RunSummary[];
  selectedRunIds: string[];
  onToggleRun: (runId: string) => void;
};

function formatStrategy(run: RunSummary): string {
  const strategy = run.summary?.highlight_strategy;
  if (!strategy) {
    return "未提供";
  }
  return Object.entries(strategy)
    .map(([key, value]) => `${key}: ${String(value)}`)
    .join(" / ");
}

function formatAgents(run: RunSummary): string {
  const agents = run.summary?.enabled_agents ?? [];
  return agents.length > 0 ? agents.join(", ") : "未提供";
}

function formatModel(run: RunSummary): string {
  const llm = run.summary?.llm;
  if (!llm?.provider && !llm?.model) {
    return "未提供";
  }
  return [llm.provider, llm.model].filter(Boolean).join(" / ");
}

function formatAudit(run: RunSummary): string {
  if (run.summary?.audit_ok === true) {
    return "通过";
  }
  if (run.summary?.audit_ok === false) {
    return "未通过";
  }
  return "未知";
}

export function RunCompareTable({ runs, selectedRunIds, onToggleRun }: RunCompareTableProps) {
  const selectedRuns = runs.filter((run) => selectedRunIds.includes(run.run_id));

  return (
    <section className="task-panel">
      <div className="task-panel__header">
        <span className="task-panel__eyebrow">RUN COMPARISON</span>
        <h3>配置差异</h3>
        <p>选择两个或以上 run，对比高亮策略、模型摘要、agent 组成和审核结果。</p>
      </div>

      <div className="task-form-grid">
        {runs.map((run) => (
          <label className="task-catalog-item" key={run.run_id}>
            <span style={{ display: "flex", gap: "0.75rem", alignItems: "center" }}>
              <input
                aria-label={run.run_id}
                checked={selectedRunIds.includes(run.run_id)}
                onChange={() => onToggleRun(run.run_id)}
                type="checkbox"
              />
              <strong>{run.run_id}</strong>
            </span>
            <p>
              topic: {run.topic_id ?? "unknown"} | generated: {run.generated_at_utc ?? "unknown"}
            </p>
          </label>
        ))}
      </div>

      {selectedRuns.length < 2 ? (
        <p className="task-empty" style={{ marginTop: "1rem" }}>
          至少选择两个 run 才会显示对比矩阵。
        </p>
      ) : (
        <div style={{ overflowX: "auto", marginTop: "1rem" }}>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr>
                <th style={{ textAlign: "left", padding: "0.75rem 0.5rem" }}>对比项</th>
                {selectedRuns.map((run) => (
                  <th key={run.run_id} style={{ textAlign: "left", padding: "0.75rem 0.5rem" }}>
                    {run.run_id}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              <tr>
                <td style={{ padding: "0.75rem 0.5rem" }}>高亮策略</td>
                {selectedRuns.map((run) => (
                  <td key={`${run.run_id}-strategy`} style={{ padding: "0.75rem 0.5rem" }}>
                    {formatStrategy(run)}
                  </td>
                ))}
              </tr>
              <tr>
                <td style={{ padding: "0.75rem 0.5rem" }}>模型摘要</td>
                {selectedRuns.map((run) => (
                  <td key={`${run.run_id}-model`} style={{ padding: "0.75rem 0.5rem" }}>
                    {formatModel(run)}
                  </td>
                ))}
              </tr>
              <tr>
                <td style={{ padding: "0.75rem 0.5rem" }}>启用 Agents</td>
                {selectedRuns.map((run) => (
                  <td key={`${run.run_id}-agents`} style={{ padding: "0.75rem 0.5rem" }}>
                    {formatAgents(run)}
                  </td>
                ))}
              </tr>
              <tr>
                <td style={{ padding: "0.75rem 0.5rem" }}>审核状态</td>
                {selectedRuns.map((run) => (
                  <td key={`${run.run_id}-audit`} style={{ padding: "0.75rem 0.5rem" }}>
                    {formatAudit(run)}
                  </td>
                ))}
              </tr>
              <tr>
                <td style={{ padding: "0.75rem 0.5rem" }}>最终产物</td>
                {selectedRuns.map((run) => (
                  <td key={`${run.run_id}-artifact`} style={{ padding: "0.75rem 0.5rem" }}>
                    {run.artifacts?.final_review ?? "未提供"}
                  </td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

type DiagnosticsPanelProps = {
  diagnostics: {
    items?: Record<string, unknown>;
  } | null;
};

export function DiagnosticsPanel({ diagnostics }: DiagnosticsPanelProps) {
  const items = Object.entries(diagnostics?.items ?? {});

  return (
    <section className="task-panel">
      <div className="task-panel__header">
        <span className="task-panel__eyebrow">DIAGNOSTICS</span>
        <h3>未启用配置</h3>
        <p>这些字段当前只作为诊断信息展示，不会进入配置编辑表单。</p>
      </div>

      <div className="task-form-grid">
        {items.map(([key, value]) => (
          <details key={key} open>
            <summary style={{ cursor: "pointer", marginBottom: "0.5rem" }}>{key}</summary>
            <pre className="task-command-preview">{JSON.stringify(value, null, 2)}</pre>
          </details>
        ))}
      </div>
    </section>
  );
}

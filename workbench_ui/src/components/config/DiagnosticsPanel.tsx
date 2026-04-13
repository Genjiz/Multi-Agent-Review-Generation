type DiagnosticItem = {
  title?: string;
  reason?: string;
  value?: unknown;
};

type DiagnosticsPanelProps = {
  diagnostics: {
    items?: Record<string, DiagnosticItem | unknown>;
  } | null;
};

function normalizeItem(key: string, value: DiagnosticItem | unknown): DiagnosticItem {
  if (value !== null && typeof value === "object" && !Array.isArray(value) && "value" in (value as object)) {
    return value as DiagnosticItem;
  }
  return {
    title: key,
    value
  };
}

export function DiagnosticsPanel({ diagnostics }: DiagnosticsPanelProps) {
  const items = Object.entries(diagnostics?.items ?? {});

  return (
    <section className="task-panel">
      <div className="task-panel__header">
        <span className="task-panel__eyebrow">DIAGNOSTICS</span>
        <h3>未启用配置</h3>
        <p>这些字段当前只作为只读诊断信息展示，不会进入默认配置编辑表单。</p>
      </div>

      <div className="config-diagnostics-list">
        {items.map(([key, value]) => {
          const item = normalizeItem(key, value);
          return (
            <details className="config-diagnostics-item" key={key} open>
              <summary>{item.title ?? key}</summary>
              {item.reason ? <p>{item.reason}</p> : null}
              <pre className="task-command-preview">{JSON.stringify(item.value, null, 2)}</pre>
            </details>
          );
        })}
      </div>
    </section>
  );
}

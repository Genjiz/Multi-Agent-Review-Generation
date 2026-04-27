type EffectiveConfig = {
  project?: {
    run_id?: string;
  };
  runtime?: {
    llm?: {
      model?: string;
      profile?: string;
    };
  };
  input?: {
    topic_id?: string;
    papers_file?: string;
  };
  validation?: {
    thresholds?: {
      min_claim_level_citation_coverage?: number;
      max_unsupported_claim_rate?: number;
    };
  };
};

type EffectiveConfigFormProps = {
  effective: EffectiveConfig | null;
};

function displayValue(value: unknown, fallback = "未设置"): string {
  if (value === null || value === undefined || value === "") {
    return fallback;
  }
  return String(value);
}

function ConfigRow({ label, value }: { label: string; value: unknown }) {
  return (
    <p>
      <span>{label}</span>
      <code>{displayValue(value)}</code>
    </p>
  );
}

export function EffectiveConfigForm({ effective }: EffectiveConfigFormProps) {
  const llm = effective?.runtime?.llm ?? {};
  const thresholds = effective?.validation?.thresholds ?? {};

  return (
    <section className="task-panel">
      <div className="task-panel__header">
        <span className="task-panel__eyebrow">CONFIG SNAPSHOT</span>
        <h3>运行配置摘要</h3>
        <p>四个任务入口会在单个任务内选择 topic、模型 profile、表征方式和注入方式。</p>
      </div>

      <section className="config-section">
        <h4 className="config-section__title">当前配置摘要</h4>
        <div className="task-summary-card">
          <div className="task-summary-list">
            <ConfigRow label="project.run_id" value={effective?.project?.run_id} />
            <ConfigRow label="runtime.llm.profile" value={llm.profile} />
            <ConfigRow label="runtime.llm.model" value={llm.model} />
            <ConfigRow label="input.topic_id" value={effective?.input?.topic_id} />
            <ConfigRow label="input.papers_file" value={effective?.input?.papers_file} />
            <ConfigRow
              label="validation.thresholds.min_claim_level_citation_coverage"
              value={thresholds.min_claim_level_citation_coverage}
            />
            <ConfigRow
              label="validation.thresholds.max_unsupported_claim_rate"
              value={thresholds.max_unsupported_claim_rate}
            />
          </div>
        </div>
      </section>
    </section>
  );
}

import { useEffect, useState } from "react";

type EffectiveConfig = {
  project?: {
    run_id?: string;
  };
  runtime?: {
    llm?: {
      provider?: string;
      model?: string;
    };
  };
  input?: Record<string, unknown>;
  experiment?: {
    highlight_strategy?: Record<string, unknown>;
  };
  graph?: {
    enabled_agents?: string[];
  };
  validation?: {
    thresholds?: Record<string, unknown>;
  };
  outputs?: Record<string, unknown>;
};

type EffectiveConfigFormProps = {
  effective: EffectiveConfig | null;
  isSaving: boolean;
  onSave: (nextEffective: EffectiveConfig) => Promise<void>;
};

type FormState = {
  runId: string;
  provider: string;
  model: string;
  enabledAgents: string;
  inputJson: string;
  highlightStrategyJson: string;
  thresholdsJson: string;
  outputsJson: string;
};

function formatJson(value: unknown): string {
  return JSON.stringify(value ?? {}, null, 2);
}

function buildFormState(effective: EffectiveConfig | null): FormState {
  return {
    runId: effective?.project?.run_id ?? "",
    provider: effective?.runtime?.llm?.provider ?? "",
    model: effective?.runtime?.llm?.model ?? "",
    enabledAgents: (effective?.graph?.enabled_agents ?? []).join(", "),
    inputJson: formatJson(effective?.input),
    highlightStrategyJson: formatJson(effective?.experiment?.highlight_strategy),
    thresholdsJson: formatJson(effective?.validation?.thresholds),
    outputsJson: formatJson(effective?.outputs)
  };
}

function parseObjectField(label: string, value: string): Record<string, unknown> {
  const text = value.trim();
  if (!text) {
    return {};
  }
  const parsed = JSON.parse(text);
  if (parsed === null || Array.isArray(parsed) || typeof parsed !== "object") {
    throw new Error(`${label} 必须是 JSON 对象`);
  }
  return parsed as Record<string, unknown>;
}

export function EffectiveConfigForm({ effective, isSaving, onSave }: EffectiveConfigFormProps) {
  const [formState, setFormState] = useState<FormState>(() => buildFormState(effective));
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setFormState(buildFormState(effective));
  }, [effective]);

  function updateField<K extends keyof FormState>(key: K, value: FormState[K]) {
    setFormState((current) => ({
      ...current,
      [key]: value
    }));
  }

  async function handleSave() {
    try {
      setError(null);
      await onSave({
        project: {
          run_id: formState.runId
        },
        runtime: {
          llm: {
            provider: formState.provider,
            model: formState.model
          }
        },
        input: parseObjectField("input", formState.inputJson),
        experiment: {
          highlight_strategy: parseObjectField("highlight_strategy", formState.highlightStrategyJson)
        },
        graph: {
          enabled_agents: formState.enabledAgents
            .split(",")
            .map((item) => item.trim())
            .filter(Boolean)
        },
        validation: {
          thresholds: parseObjectField("thresholds", formState.thresholdsJson)
        },
        outputs: parseObjectField("outputs", formState.outputsJson)
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "保存失败");
    }
  }

  return (
    <section className="task-panel">
      <div className="task-panel__header">
        <span className="task-panel__eyebrow">EFFECTIVE CONFIG</span>
        <h3>生效配置</h3>
        <p>只编辑当前代码真实消费的字段，保存会回写到 `configs/run.yaml`。</p>
      </div>

      <div className="task-form-grid">
        <label className="task-form-field">
          <span>project.run_id</span>
          <input onChange={(event) => updateField("runId", event.target.value)} value={formState.runId} />
        </label>
        <label className="task-form-field">
          <span>runtime.llm.provider</span>
          <input onChange={(event) => updateField("provider", event.target.value)} value={formState.provider} />
        </label>
        <label className="task-form-field">
          <span>runtime.llm.model</span>
          <input onChange={(event) => updateField("model", event.target.value)} value={formState.model} />
        </label>
        <label className="task-form-field">
          <span>graph.enabled_agents</span>
          <input
            onChange={(event) => updateField("enabledAgents", event.target.value)}
            value={formState.enabledAgents}
          />
        </label>
        <label className="task-form-field">
          <span>input</span>
          <textarea
            onChange={(event) => updateField("inputJson", event.target.value)}
            rows={6}
            style={{ border: "1px solid var(--workbench-border)", background: "rgba(12, 18, 15, 0.9)", color: "var(--workbench-text)", padding: "0.75rem 0.85rem)", fontFamily: "\"IBM Plex Mono\", \"Cascadia Code\", monospace" }}
            value={formState.inputJson}
          />
        </label>
        <label className="task-form-field">
          <span>experiment.highlight_strategy</span>
          <textarea
            onChange={(event) => updateField("highlightStrategyJson", event.target.value)}
            rows={6}
            style={{ border: "1px solid var(--workbench-border)", background: "rgba(12, 18, 15, 0.9)", color: "var(--workbench-text)", padding: "0.75rem 0.85rem)", fontFamily: "\"IBM Plex Mono\", \"Cascadia Code\", monospace" }}
            value={formState.highlightStrategyJson}
          />
        </label>
        <label className="task-form-field">
          <span>validation.thresholds</span>
          <textarea
            onChange={(event) => updateField("thresholdsJson", event.target.value)}
            rows={6}
            style={{ border: "1px solid var(--workbench-border)", background: "rgba(12, 18, 15, 0.9)", color: "var(--workbench-text)", padding: "0.75rem 0.85rem)", fontFamily: "\"IBM Plex Mono\", \"Cascadia Code\", monospace" }}
            value={formState.thresholdsJson}
          />
        </label>
        <label className="task-form-field">
          <span>outputs</span>
          <textarea
            onChange={(event) => updateField("outputsJson", event.target.value)}
            rows={6}
            style={{ border: "1px solid var(--workbench-border)", background: "rgba(12, 18, 15, 0.9)", color: "var(--workbench-text)", padding: "0.75rem 0.85rem)", fontFamily: "\"IBM Plex Mono\", \"Cascadia Code\", monospace" }}
            value={formState.outputsJson}
          />
        </label>
      </div>

      {error ? (
        <p className="task-empty" style={{ color: "#ff9c8f", marginTop: "1rem" }}>
          {error}
        </p>
      ) : null}

      <button className="task-primary-button" disabled={isSaving} onClick={() => void handleSave()} type="button">
        {isSaving ? "保存中..." : "保存生效配置"}
      </button>
    </section>
  );
}

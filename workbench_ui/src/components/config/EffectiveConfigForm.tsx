import { useEffect, useState } from "react";

import {
  architectureOptions,
  injectionModeOptions,
  representationOptions,
  type ExperimentSelection
} from "../../lib/experimentSelection";

type EffectiveConfig = {
  project?: {
    run_id?: string;
  };
  runtime?: {
    llm?: {
      model?: string;
      base_url?: string;
      api_key_env?: string;
    };
  };
  input?: {
    topic_id?: string;
    papers_file?: string;
    use_highlights?: boolean;
    highlight_field?: string;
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
  experimentSelection: ExperimentSelection;
  isSaving: boolean;
  onExperimentSelectionChange: (nextSelection: ExperimentSelection) => void;
  onSave: (nextEffective: EffectiveConfig) => Promise<void>;
};

type FormState = {
  runId: string;
  model: string;
  baseUrl: string;
  apiKeyEnv: string;
  topicId: string;
  papersFile: string;
  useHighlights: boolean;
  highlightField: string;
  minClaimLevelCitationCoverage: string;
  maxUnsupportedClaimRate: string;
};

function buildFormState(effective: EffectiveConfig | null): FormState {
  return {
    runId: effective?.project?.run_id ?? "",
    model: effective?.runtime?.llm?.model ?? "",
    baseUrl: effective?.runtime?.llm?.base_url ?? "",
    apiKeyEnv: effective?.runtime?.llm?.api_key_env ?? "",
    topicId: effective?.input?.topic_id ?? "",
    papersFile: effective?.input?.papers_file ?? "",
    useHighlights: effective?.input?.use_highlights ?? true,
    highlightField: effective?.input?.highlight_field ?? "author_highlights",
    minClaimLevelCitationCoverage: String(
      effective?.validation?.thresholds?.min_claim_level_citation_coverage ?? 0.9
    ),
    maxUnsupportedClaimRate: String(effective?.validation?.thresholds?.max_unsupported_claim_rate ?? 0.1)
  };
}

function parseNumberField(label: string, value: string): number {
  const parsed = Number(value);
  if (!Number.isFinite(parsed)) {
    throw new Error(`${label} 必须是数字`);
  }
  return parsed;
}

export function EffectiveConfigForm({
  effective,
  experimentSelection,
  isSaving,
  onExperimentSelectionChange,
  onSave
}: EffectiveConfigFormProps) {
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
            model: formState.model,
            base_url: formState.baseUrl,
            api_key_env: formState.apiKeyEnv
          }
        },
        input: {
          topic_id: formState.topicId,
          papers_file: formState.papersFile,
          use_highlights: formState.useHighlights,
          highlight_field: formState.highlightField
        },
        validation: {
          thresholds: {
            min_claim_level_citation_coverage: parseNumberField(
              "validation.thresholds.min_claim_level_citation_coverage",
              formState.minClaimLevelCitationCoverage
            ),
            max_unsupported_claim_rate: parseNumberField(
              "validation.thresholds.max_unsupported_claim_rate",
              formState.maxUnsupportedClaimRate
            )
          }
        }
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
        <p>只编辑当前代码真实消费、且当前主流程真正生效的字段，保存后会回写到 `configs/run.yaml`。</p>
      </div>

      <section className="config-section">
        <h4 className="config-section__title">当前配置摘要</h4>
        <div className="task-summary-card">
          <div className="task-summary-list">
            <p>
              project.run_id：<code>{formState.runId || "未设置"}</code>
            </p>
            <p>
              runtime.llm.model：<code>{formState.model || "未设置"}</code>
            </p>
            <p>
              runtime.llm.base_url：<code>{formState.baseUrl || "未设置"}</code>
            </p>
            <p>
              runtime.llm.api_key_env：<code>{formState.apiKeyEnv || "未设置"}</code>
            </p>
            <p>
              input.topic_id：<code>{formState.topicId || "未设置"}</code>
            </p>
            <p>
              input.papers_file：<code>{formState.papersFile || "未设置"}</code>
            </p>
            <p>
              input.use_highlights：<code>{String(formState.useHighlights)}</code>
            </p>
            <p>
              input.highlight_field：<code>{formState.highlightField || "未设置"}</code>
            </p>
            <p>
              validation.thresholds.min_claim_level_citation_coverage：
              <code>{formState.minClaimLevelCitationCoverage}</code>
            </p>
            <p>
              validation.thresholds.max_unsupported_claim_rate：
              <code>{formState.maxUnsupportedClaimRate}</code>
            </p>
          </div>
        </div>
      </section>

      <section className="config-section">
        <h4 className="config-section__title">当前实验组合</h4>
        <div className="task-summary-card">
          <div className="task-summary-list">
            <p>
              experiment.architecture：<code>{experimentSelection.architecture}</code>
            </p>
            <p>
              experiment.representation：<code>{experimentSelection.representation}</code>
            </p>
            <p>
              experiment.injection_mode：
              <code>{experimentSelection.injectionMode ?? "n/a_for_single_agent"}</code>
            </p>
          </div>
        </div>
      </section>

      <div className="config-section-grid">
        <section className="config-section">
          <h4 className="config-section__title">项目</h4>
          <div className="task-form-grid">
            <label className="task-form-field">
              <span>project.run_id</span>
              <input onChange={(event) => updateField("runId", event.target.value)} value={formState.runId} />
            </label>
          </div>
        </section>

        <section className="config-section">
          <h4 className="config-section__title">模型</h4>
          <div className="task-form-grid">
            <label className="task-form-field">
              <span>runtime.llm.model</span>
              <input onChange={(event) => updateField("model", event.target.value)} value={formState.model} />
            </label>
            <label className="task-form-field">
              <span>runtime.llm.base_url</span>
              <input onChange={(event) => updateField("baseUrl", event.target.value)} value={formState.baseUrl} />
            </label>
            <label className="task-form-field">
              <span>runtime.llm.api_key_env</span>
              <input onChange={(event) => updateField("apiKeyEnv", event.target.value)} value={formState.apiKeyEnv} />
            </label>
          </div>
        </section>

        <section className="config-section">
          <h4 className="config-section__title">输入</h4>
          <div className="task-form-grid">
            <label className="task-form-field">
              <span>input.topic_id</span>
              <input onChange={(event) => updateField("topicId", event.target.value)} value={formState.topicId} />
            </label>
            <label className="task-form-field">
              <span>input.papers_file</span>
              <input onChange={(event) => updateField("papersFile", event.target.value)} value={formState.papersFile} />
            </label>
            <label className="config-checkbox-field">
              <span>input.use_highlights</span>
              <input
                checked={formState.useHighlights}
                onChange={(event) => updateField("useHighlights", event.target.checked)}
                type="checkbox"
              />
            </label>
            <label className="task-form-field">
              <span>input.highlight_field</span>
              <input
                onChange={(event) => updateField("highlightField", event.target.value)}
                value={formState.highlightField}
              />
            </label>
          </div>
        </section>

        <section className="config-section">
          <h4 className="config-section__title">实验组合</h4>
          <p className="config-helper-text">
            这里控制任务操作台生成的实验命令，不会回写到 `configs/run.yaml`。下方诊断区展示的是配置快照里的历史
            `highlight_strategy` 信息，不代表当前界面里选择的实验组合真值。
          </p>
          <div className="task-form-grid">
            <label className="task-form-field">
              <span>experiment.architecture</span>
              <select
                onChange={(event) =>
                  onExperimentSelectionChange({
                    architecture: event.target.value as ExperimentSelection["architecture"],
                    representation: experimentSelection.representation,
                    injectionMode: event.target.value === "single_agent" ? null : experimentSelection.injectionMode
                  })
                }
                value={experimentSelection.architecture}
              >
                {architectureOptions.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="task-form-field">
              <span>experiment.representation</span>
              <select
                onChange={(event) =>
                  onExperimentSelectionChange({
                    ...experimentSelection,
                    representation: event.target.value as ExperimentSelection["representation"]
                  })
                }
                value={experimentSelection.representation}
              >
                {representationOptions.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>
            {experimentSelection.architecture === "multi_agent" ? (
              <label className="task-form-field">
                <span>experiment.injection_mode</span>
                <select
                  onChange={(event) =>
                    onExperimentSelectionChange({
                      ...experimentSelection,
                      injectionMode: event.target.value as NonNullable<ExperimentSelection["injectionMode"]>
                    })
                  }
                  value={experimentSelection.injectionMode ?? "planner_and_section_writer"}
                >
                  {injectionModeOptions.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
            ) : null}
          </div>
        </section>

        <section className="config-section">
          <h4 className="config-section__title">校验阈值</h4>
          <div className="task-form-grid">
            <label className="task-form-field">
              <span>validation.thresholds.min_claim_level_citation_coverage</span>
              <input
                onChange={(event) => updateField("minClaimLevelCitationCoverage", event.target.value)}
                value={formState.minClaimLevelCitationCoverage}
              />
            </label>
            <label className="task-form-field">
              <span>validation.thresholds.max_unsupported_claim_rate</span>
              <input
                onChange={(event) => updateField("maxUnsupportedClaimRate", event.target.value)}
                value={formState.maxUnsupportedClaimRate}
              />
            </label>
          </div>
        </section>
      </div>

      {error ? <p className="config-error-text">{error}</p> : null}

      <button className="task-primary-button" disabled={isSaving} onClick={() => void handleSave()} type="button">
        {isSaving ? "保存中..." : "保存配置"}
      </button>
    </section>
  );
}

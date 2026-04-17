import type { ExperimentSelection } from "../../lib/experimentSelection";

type TaskParameterValue = string | boolean;

type TaskParameter = {
  name: string;
  label: string;
  required: boolean;
  default: string | boolean | null;
  description: string;
  options?: string[];
};

type TaskDetails = {
  id: string;
  title: string;
  description: string;
  parameters: TaskParameter[];
};

type TaskFormPanelProps = {
  task: TaskDetails | null;
  values: Record<string, TaskParameterValue>;
  experimentSelection?: ExperimentSelection | null;
  onChange: (name: string, value: TaskParameterValue) => void;
};

function isBooleanParameter(parameter: TaskParameter, value: TaskParameterValue | undefined): boolean {
  if (typeof parameter.default === "boolean") {
    return true;
  }
  return typeof value === "boolean";
}

export function TaskFormPanel({ task, values, experimentSelection = null, onChange }: TaskFormPanelProps) {
  if (!task) {
    return (
      <section className="task-panel">
        <div className="task-panel__header">
          <span className="task-panel__eyebrow">PARAMETERS</span>
          <h3>参数配置</h3>
        </div>
        <p className="task-empty">暂无可编辑任务。</p>
      </section>
    );
  }

  return (
    <section className="task-panel">
      <div className="task-panel__header">
        <span className="task-panel__eyebrow">PARAMETERS</span>
        <h3>{task.title}</h3>
        <p>{task.description}</p>
      </div>
      {experimentSelection ? (
        <div className="task-summary-card">
          <div className="task-summary-card__header">
            <strong>当前实验组合</strong>
          </div>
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
      ) : null}
      <div className="task-form-grid">
        {task.parameters.map((parameter) => {
          const currentValue = values[parameter.name];
          const booleanParameter = isBooleanParameter(parameter, currentValue);
          const hasOptions = Array.isArray(parameter.options) && parameter.options.length > 0;

          if (booleanParameter) {
            return (
              <label className="config-checkbox-field" key={parameter.name}>
                <span>{parameter.label}</span>
                <input
                  checked={currentValue === true}
                  name={parameter.name}
                  onChange={(event) => onChange(parameter.name, event.target.checked)}
                  type="checkbox"
                />
              </label>
            );
          }

          if (hasOptions) {
            return (
              <label className="task-form-field" key={parameter.name}>
                <span>{parameter.label}</span>
                <select
                  name={parameter.name}
                  onChange={(event) => onChange(parameter.name, event.target.value)}
                  required={parameter.required}
                  value={typeof currentValue === "string" ? currentValue : ""}
                >
                  {parameter.options?.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
                {parameter.description ? <small className="task-field-hint">{parameter.description}</small> : null}
              </label>
            );
          }

          return (
            <label className="task-form-field" key={parameter.name}>
              <span>{parameter.label}</span>
              <input
                name={parameter.name}
                onChange={(event) => onChange(parameter.name, event.target.value)}
                required={parameter.required}
                value={typeof currentValue === "string" ? currentValue : ""}
              />
              {parameter.description ? <small className="task-field-hint">{parameter.description}</small> : null}
            </label>
          );
        })}
      </div>
    </section>
  );
}

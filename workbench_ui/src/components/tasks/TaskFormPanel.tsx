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
  onChange: (name: string, value: TaskParameterValue) => void;
};

function isBooleanParameter(parameter: TaskParameter, value: TaskParameterValue | undefined): boolean {
  if (typeof parameter.default === "boolean") {
    return true;
  }
  return typeof value === "boolean";
}

export function TaskFormPanel({ task, values, onChange }: TaskFormPanelProps) {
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
                  aria-label={parameter.label}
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
                  aria-label={parameter.label}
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
                aria-label={parameter.label}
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

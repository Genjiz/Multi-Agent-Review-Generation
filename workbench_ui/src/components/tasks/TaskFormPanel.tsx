type TaskParameter = {
  name: string;
  label: string;
  required: boolean;
  default: string | boolean | null;
  description: string;
};

type TaskDetails = {
  id: string;
  title: string;
  description: string;
  parameters: TaskParameter[];
};

type TaskFormPanelProps = {
  task: TaskDetails | null;
  values: Record<string, string>;
  onChange: (name: string, value: string) => void;
};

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
        {task.parameters.map((parameter) => (
          <label className="task-form-field" key={parameter.name}>
            <span>{parameter.label}</span>
            <input
              name={parameter.name}
              onChange={(event) => onChange(parameter.name, event.target.value)}
              required={parameter.required}
              value={values[parameter.name] ?? ""}
            />
          </label>
        ))}
      </div>
    </section>
  );
}

type TaskSummary = {
  id: string;
  title: string;
  group: string;
  description: string;
};

type TaskCatalogNavProps = {
  tasks: TaskSummary[];
  activeTaskId: string | null;
  onSelect: (taskId: string) => void;
};

export function TaskCatalogNav({ tasks, activeTaskId, onSelect }: TaskCatalogNavProps) {
  const grouped = {
    strong_entry: tasks.filter((task) => task.group === "strong_entry"),
    advanced_tool: tasks.filter((task) => task.group === "advanced_tool")
  };

  return (
    <section className="task-panel">
      <div className="task-panel__header">
        <span className="task-panel__eyebrow">TASK GROUPS</span>
        <h3>任务目录</h3>
      </div>

      {Object.entries(grouped).map(([group, items]) => (
        <div className="task-catalog-group" key={group}>
          <span className="task-catalog-group__title">
            {group === "strong_entry" ? "主入口任务" : "高级工具"}
          </span>
          <div className="task-catalog-list">
            {items.map((task) => (
              <button
                key={task.id}
                className={task.id === activeTaskId ? "task-catalog-item is-active" : "task-catalog-item"}
                onClick={() => onSelect(task.id)}
                type="button"
              >
                <strong>{task.title}</strong>
                <p>{task.description}</p>
              </button>
            ))}
          </div>
        </div>
      ))}
    </section>
  );
}

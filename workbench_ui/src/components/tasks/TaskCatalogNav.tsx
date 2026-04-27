type TaskSummary = {
  id: string;
  title: string;
  group: string;
  description: string;
};

type TaskGroup = {
  id: string;
  title: string;
  description: string;
  order: number;
};

type TaskStatusSummary = {
  status: string;
};

type TaskCatalogNavProps = {
  groups: TaskGroup[];
  tasks: TaskSummary[];
  activeTaskId: string | null;
  onSelect: (taskId: string) => void;
  statuses: Record<string, TaskStatusSummary>;
};

function statusLabel(status: string): string {
  switch (status) {
    case "completed":
      return "已完成";
    case "stale":
      return "已过期";
    case "running":
      return "运行中";
    case "failed":
      return "失败";
    default:
      return "未处理";
  }
}

export function TaskCatalogNav({ groups, tasks, activeTaskId, onSelect, statuses }: TaskCatalogNavProps) {
  const grouped = groups
    .slice()
    .sort((left, right) => left.order - right.order)
    .map((group) => ({
      ...group,
      items: tasks.filter((task) => task.group === group.id)
    }));

  return (
    <section className="task-panel">
      <div className="task-panel__header">
        <span className="task-panel__eyebrow">TASK GROUPS</span>
        <h3>任务目录</h3>
      </div>

      {grouped.map((group) => (
        <div className="task-catalog-group" key={group.id}>
          <span className="task-catalog-group__title">{group.title}</span>
          <p className="task-catalog-group__description">{group.description}</p>
          <div className="task-catalog-list">
            {group.items.map((task) => {
              const taskStatus = statuses[task.id];
              return (
                <button
                  key={task.id}
                  className={task.id === activeTaskId ? "task-catalog-item is-active" : "task-catalog-item"}
                  onClick={() => onSelect(task.id)}
                  type="button"
                >
                  <div className="task-catalog-item__header">
                    <strong>{task.title}</strong>
                    {taskStatus ? (
                      <span className={`task-status-pill is-${taskStatus.status}`}>{statusLabel(taskStatus.status)}</span>
                    ) : null}
                  </div>
                  <p>{task.description}</p>
                </button>
              );
            })}
          </div>
        </div>
      ))}
    </section>
  );
}

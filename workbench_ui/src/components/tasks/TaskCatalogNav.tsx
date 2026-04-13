type TaskSummary = {
  id: string;
  title: string;
  group: string;
  description: string;
};

type TaskStatusSummary = {
  status: string;
};

type TaskCatalogNavProps = {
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

export function TaskCatalogNav({ tasks, activeTaskId, onSelect, statuses }: TaskCatalogNavProps) {
  const grouped = [
    {
      id: "strong_entry",
      title: "主入口任务",
      description: "按预处理到主流程的顺序组织当前可直接发起的任务。",
      items: tasks.filter((task) => task.group === "strong_entry")
    },
    {
      id: "advanced_tool",
      title: "高级工具",
      description: "用于回放、校验和导出，不自动并入主流程闭环。",
      items: tasks.filter((task) => task.group === "advanced_tool")
    }
  ];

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

type TaskLogPanelProps = {
  activeTaskTitle: string | null;
  logLines: string[];
};

export function TaskLogPanel({ activeTaskTitle, logLines }: TaskLogPanelProps) {
  return (
    <section className="task-panel task-log-panel">
      <div className="task-panel__header">
        <span className="task-panel__eyebrow">LIVE LOG</span>
        <h3>活动状态与日志</h3>
        <p>{activeTaskTitle ?? "当前没有活动任务"}</p>
      </div>
      <div className="task-log-stream">
        {logLines.length === 0 ? <p className="task-empty">等待任务输出...</p> : null}
        {logLines.map((line, index) => (
          <div className="task-log-line" key={`${line}-${index}`}>
            {line}
          </div>
        ))}
      </div>
    </section>
  );
}

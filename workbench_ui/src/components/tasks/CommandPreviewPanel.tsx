type CommandPreviewPanelProps = {
  commandPreview: string;
  onStart: () => void;
  isStarting: boolean;
  isDisabled: boolean;
};

export function CommandPreviewPanel({
  commandPreview,
  onStart,
  isStarting,
  isDisabled
}: CommandPreviewPanelProps) {
  return (
    <section className="task-panel">
      <div className="task-panel__header">
        <span className="task-panel__eyebrow">COMMAND PREVIEW</span>
        <h3>执行命令</h3>
      </div>
      <pre className="task-command-preview">{commandPreview || "等待命令预览..."}</pre>
      <button
        className="task-primary-button"
        disabled={isDisabled || isStarting}
        onClick={onStart}
        type="button"
      >
        {isStarting ? "启动中..." : "启动任务"}
      </button>
    </section>
  );
}

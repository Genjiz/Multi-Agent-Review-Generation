type CommandPreviewPanelProps = {
  commandPreview: string;
  onStart: () => void;
  isStarting: boolean;
  isDisabled: boolean;
  isRunning?: boolean;
  activeTaskSummary?: string | null;
  errorMessage?: string | null;
};

export function CommandPreviewPanel({
  commandPreview,
  onStart,
  isStarting,
  isDisabled,
  isRunning = false,
  activeTaskSummary = null,
  errorMessage = null
}: CommandPreviewPanelProps) {
  const buttonLabel = isStarting ? "启动中..." : isRunning ? "任务运行中" : "启动任务";

  return (
    <section className="task-panel">
      <div className="task-panel__header">
        <span className="task-panel__eyebrow">COMMAND PREVIEW</span>
        <h3>执行命令</h3>
      </div>
      <pre className="task-command-preview">{commandPreview || "等待命令预览..."}</pre>
      {activeTaskSummary ? <p>{activeTaskSummary}</p> : null}
      {errorMessage ? <p>{errorMessage}</p> : null}
      <button
        className="task-primary-button"
        disabled={isDisabled || isStarting}
        onClick={onStart}
        type="button"
      >
        {buttonLabel}
      </button>
    </section>
  );
}

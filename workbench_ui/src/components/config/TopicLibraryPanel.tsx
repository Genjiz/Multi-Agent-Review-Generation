import { useState } from "react";

type TopicSummary = {
  topic_id: string;
  source_file_name?: string | null;
  source_table_file?: string | null;
  papers_file?: string | null;
  paper_count?: number | null;
  skipped_blank_rows?: number | null;
  created_at_utc?: string | null;
  processed_at_utc?: string | null;
  status?: string;
  is_current: boolean;
};

type TopicLibraryPanelProps = {
  topics: TopicSummary[];
  isUploading: boolean;
  activatingTopicId: string | null;
  onUpload: (file: File) => Promise<void>;
  onActivate: (topicId: string) => Promise<void>;
};

function formatStatus(topic: TopicSummary): string {
  if (topic.is_current) {
    return "当前输入";
  }
  if (topic.status === "papers_ready") {
    return "papers 已生成";
  }
  if (topic.status === "source_uploaded") {
    return "仅托管原始表格";
  }
  return "历史 Topic";
}

export function TopicLibraryPanel({
  topics,
  isUploading,
  activatingTopicId,
  onUpload,
  onActivate
}: TopicLibraryPanelProps) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [inputVersion, setInputVersion] = useState(0);

  async function handleUpload() {
    if (!selectedFile) {
      setError("请先选择一个 .xlsx 表格文件。");
      return;
    }

    try {
      setError(null);
      await onUpload(selectedFile);
      setSelectedFile(null);
      setInputVersion((current) => current + 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "上传失败");
    }
  }

  async function handleActivate(topicId: string) {
    try {
      setError(null);
      await onActivate(topicId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "切换当前输入失败");
    }
  }

  return (
    <section className="task-panel">
      <div className="task-panel__header">
        <span className="task-panel__eyebrow">TOPIC INPUTS</span>
        <h3>表格 Topic</h3>
        <p>每次上传一个 Excel 表格都会创建一个新的 topic，并在对应目录内托管 `source_table.xlsx` 与 `papers.jsonl`。</p>
      </div>

      <div className="topic-library-toolbar">
        <label className="task-form-field">
          <span>上传 Excel 表格</span>
          <input
            accept=".xlsx"
            aria-label="上传 Excel 表格"
            key={inputVersion}
            onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
            type="file"
          />
          <small className="task-field-hint">上传不会自动覆盖当前输入，生成新 topic 后可手动设为当前输入。</small>
        </label>
        <button className="task-primary-button" disabled={isUploading} onClick={() => void handleUpload()} type="button">
          {isUploading ? "上传中..." : "上传并创建 Topic"}
        </button>
      </div>

      {error ? <p className="config-error-text">{error}</p> : null}

      <div className="topic-library-list">
        {topics.length === 0 ? (
          <p className="task-empty">当前还没有任何 topic 输入。</p>
        ) : (
          topics.map((topic) => (
            <article className="topic-card" key={topic.topic_id}>
              <div className="topic-card__header">
                <strong>{topic.topic_id}</strong>
                <span className={topic.is_current ? "topic-pill is-current" : "topic-pill"}>{formatStatus(topic)}</span>
              </div>
              <div className="topic-card__meta">
                <p>原始表格：{topic.source_file_name ?? "历史 topic（未记录原始文件名）"}</p>
                <p>
                  托管表格：
                  <code>{topic.source_table_file ?? "未托管"}</code>
                </p>
                <p>
                  papers.jsonl：
                  <code>{topic.papers_file ?? "未生成"}</code>
                </p>
                <p>论文条目数：{topic.paper_count ?? "-"}</p>
              </div>
              {!topic.is_current && topic.papers_file ? (
                <button
                  aria-label={`将 ${topic.topic_id} 设为当前输入`}
                  className="task-secondary-button"
                  disabled={activatingTopicId === topic.topic_id}
                  onClick={() => void handleActivate(topic.topic_id)}
                  type="button"
                >
                  {activatingTopicId === topic.topic_id ? "切换中..." : "设为当前输入"}
                </button>
              ) : null}
            </article>
          ))
        )}
      </div>
    </section>
  );
}

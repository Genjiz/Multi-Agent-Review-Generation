import { useEffect, useMemo, useState } from "react";

import { ArtifactTree } from "../components/runs/ArtifactTree";
import { JsonViewer } from "../components/runs/JsonViewer";
import { MarkdownViewer } from "../components/runs/MarkdownViewer";
import { apiGet } from "../lib/api";

type RunListItem = {
  run_id: string;
  topic_id?: string;
  run_dir: string;
  artifacts?: Record<string, string>;
};

type ArtifactTreeNode = {
  name: string;
  path: string;
  is_dir: boolean;
  children: ArtifactTreeNode[];
};

type RunDetail = RunListItem & {
  task_history?: {
    path?: string;
    tasks?: Array<Record<string, unknown>>;
  };
};

type ArtifactPayload =
  | {
      kind: "markdown";
      path: string;
      content: string;
    }
  | {
      kind: "json";
      path: string;
      content: unknown;
    }
  | {
      kind: "text";
      path: string;
      content: string;
    };

type RunsResponse = {
  runs: RunListItem[];
};

type ArtifactTreeResponse = {
  tree: ArtifactTreeNode;
};

function buildQuery(path: string): string {
  return encodeURIComponent(path);
}

export function RunDetailPage() {
  const [runs, setRuns] = useState<RunListItem[]>([]);
  const [activeRunId, setActiveRunId] = useState<string | null>(null);
  const [detail, setDetail] = useState<RunDetail | null>(null);
  const [artifactTree, setArtifactTree] = useState<ArtifactTreeNode | null>(null);
  const [selectedArtifactPath, setSelectedArtifactPath] = useState<string | null>(null);
  const [artifactPayload, setArtifactPayload] = useState<ArtifactPayload | null>(null);
  const [activeTab, setActiveTab] = useState<"artifact" | "logs" | "history">("artifact");

  useEffect(() => {
    async function loadRuns() {
      const response = await apiGet<RunsResponse>("/api/runs");
      setRuns(response.runs);
      setActiveRunId(response.runs[0]?.run_id ?? null);
    }

    void loadRuns();
  }, []);

  useEffect(() => {
    if (!activeRunId) {
      return;
    }

    async function loadDetail() {
      const runDetail = await apiGet<RunDetail>(`/api/runs/${activeRunId}`);
      setDetail(runDetail);

      const treeResponse = await apiGet<ArtifactTreeResponse>(
        `/api/artifacts/tree?path=${buildQuery(runDetail.run_dir)}`
      );
      setArtifactTree(treeResponse.tree);

      const preferredPath =
        runDetail.artifacts?.final_review ?? Object.values(runDetail.artifacts ?? {})[0] ?? null;
      setSelectedArtifactPath(preferredPath);
    }

    void loadDetail();
  }, [activeRunId]);

  useEffect(() => {
    if (!selectedArtifactPath) {
      return;
    }
    const artifactPath = selectedArtifactPath;

    async function loadArtifact() {
      const payload = await apiGet<ArtifactPayload>(
        `/api/artifacts/content?path=${buildQuery(artifactPath)}`
      );
      setArtifactPayload(payload);
    }

    void loadArtifact();
  }, [selectedArtifactPath]);

  const activeRun = useMemo(
    () => runs.find((run) => run.run_id === activeRunId) ?? null,
    [activeRunId, runs]
  );

  function renderArtifactPane() {
    if (!artifactPayload) {
      return <p className="task-empty">等待产物内容加载...</p>;
    }
    if (artifactPayload.kind === "markdown") {
      return <MarkdownViewer content={artifactPayload.content} />;
    }
    if (artifactPayload.kind === "json") {
      return <JsonViewer value={artifactPayload.content} />;
    }
    return <pre className="task-command-preview">{artifactPayload.content}</pre>;
  }

  return (
    <div className="task-workbench-center" style={{ marginTop: "1.25rem" }}>
      <section className="task-panel">
        <div className="task-panel__header">
          <span className="task-panel__eyebrow">RUN DETAIL</span>
          <h3>运行结果</h3>
          <p>浏览单个 run 的产物目录、Markdown/JSON 内容，以及日志和命令历史入口。</p>
        </div>
        <div className="task-form-grid">
          <label className="task-form-field">
            <span>run_id</span>
            <select
              onChange={(event) => setActiveRunId(event.target.value)}
              value={activeRunId ?? ""}
            >
              {runs.map((run) => (
                <option key={run.run_id} value={run.run_id}>
                  {run.run_id}
                </option>
              ))}
            </select>
          </label>
        </div>
      </section>

      <div className="task-workbench-layout" style={{ gridTemplateColumns: "minmax(240px, 320px) 1fr" }}>
        <ArtifactTree node={artifactTree} onSelect={setSelectedArtifactPath} selectedPath={selectedArtifactPath} />
        <section className="task-panel">
          <div className="task-panel__header">
            <span className="task-panel__eyebrow">VIEWER</span>
            <h3>{activeRun?.run_id ?? "选择 run"}</h3>
            <p>{selectedArtifactPath ?? "未选择产物"}</p>
          </div>
          <div style={{ display: "flex", gap: "0.75rem", marginBottom: "1rem" }}>
            <button
              className={activeTab === "artifact" ? "task-catalog-item is-active" : "task-catalog-item"}
              onClick={() => setActiveTab("artifact")}
              type="button"
            >
              <strong>产物</strong>
            </button>
            <button
              className={activeTab === "logs" ? "task-catalog-item is-active" : "task-catalog-item"}
              onClick={() => setActiveTab("logs")}
              type="button"
            >
              <strong>日志</strong>
            </button>
            <button
              className={activeTab === "history" ? "task-catalog-item is-active" : "task-catalog-item"}
              onClick={() => setActiveTab("history")}
              type="button"
            >
              <strong>命令历史</strong>
            </button>
          </div>

          {activeTab === "artifact" ? renderArtifactPane() : null}
          {activeTab === "logs" ? (
            <pre className="task-command-preview">
              {detail?.artifacts?.auditor_report ?? "当前 run 暂未记录日志文件入口。"}
            </pre>
          ) : null}
          {activeTab === "history" ? (
            <pre className="task-command-preview">
              {detail?.task_history?.path ?? "当前 run 暂未记录命令历史文件入口。"}
            </pre>
          ) : null}
        </section>
      </div>
    </div>
  );
}

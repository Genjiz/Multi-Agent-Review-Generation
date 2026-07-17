import { useEffect, useMemo, useState } from "react";

import { apiGet, apiPost } from "./lib/api";

type Topic = {
  topic_id: string;
  title: string;
  directory: string;
};

type GenerationUnit = {
  generation_type: string;
  unit_id: string;
  module: string;
};

type PreviewResponse = {
  command: string[];
};

export default function App() {
  const [topics, setTopics] = useState<Topic[]>([]);
  const [units, setUnits] = useState<GenerationUnit[]>([]);
  const [topicId, setTopicId] = useState("");
  const [unitId, setUnitId] = useState("");
  const [recordId, setRecordId] = useState("review_001");
  const [command, setCommand] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadCatalog() {
      try {
        const [topicRows, unitRows] = await Promise.all([
          apiGet<Topic[]>("/api/topics"),
          apiGet<GenerationUnit[]>("/api/generation-units")
        ]);
        setTopics(topicRows);
        setUnits(unitRows);
        setTopicId(topicRows[0]?.topic_id ?? "");
        setUnitId(unitRows[0]?.unit_id ?? "");
      } catch (catalogError) {
        setError(catalogError instanceof Error ? catalogError.message : "目录加载失败");
      } finally {
        setLoading(false);
      }
    }
    void loadCatalog();
  }, []);

  const selectedUnit = useMemo(
    () => units.find((unit) => unit.unit_id === unitId) ?? null,
    [unitId, units]
  );
  const selectedTopic = useMemo(
    () => topics.find((topic) => topic.topic_id === topicId) ?? null,
    [topicId, topics]
  );

  async function preview() {
    if (!selectedUnit || !selectedTopic || !recordId.trim()) {
      setError("请选择实验单元、主题并填写记录 ID。");
      return;
    }
    setError("");
    try {
      const response = await apiPost<PreviewResponse>("/api/generation-preview", {
        generation_type: selectedUnit.generation_type,
        unit_id: selectedUnit.unit_id,
        topic_id: selectedTopic.topic_id,
        record_id: recordId.trim()
      });
      setCommand(response.command);
    } catch (previewError) {
      setError(previewError instanceof Error ? previewError.message : "命令预览失败");
    }
  }

  return (
    <main className="lab-shell">
      <div className="grid-noise" aria-hidden="true" />
      <header className="masthead">
        <div>
          <p className="kicker">AUTOREVIEW / EXPERIMENT CONTROL</p>
          <h1>综述实验台</h1>
        </div>
        <div className="system-mark">
          <span className="pulse" />
          <span>LOCAL · FIXED IDENTITY</span>
        </div>
      </header>

      <section className="intro-grid">
        <p className="lede">选择一个已经固化的方法、后端与模型组合。这里不制造实验身份，只读取仓库中的正式单元。</p>
        <dl className="contract-strip">
          <div><dt>代码</dt><dd>methods/</dd></div>
          <div><dt>结果</dt><dd>results/</dd></div>
          <div><dt>恢复</dt><dd>tmp/resume/</dd></div>
        </dl>
      </section>

      {loading ? <p className="notice">正在读取正式目录…</p> : null}
      {error ? <p className="notice is-error" role="alert">{error}</p> : null}

      <section className="control-grid" aria-label="生成实验控制">
        <div className="control-panel">
          <div className="section-index">01 / IDENTITY</div>
          <label>
            <span>正式实验单元</span>
            <select aria-label="正式实验单元" value={unitId} onChange={(event) => setUnitId(event.target.value)}>
              {units.map((unit) => (
                <option key={`${unit.generation_type}/${unit.unit_id}`} value={unit.unit_id}>
                  {unit.unit_id}
                </option>
              ))}
            </select>
          </label>

          <label>
            <span>主题</span>
            <select aria-label="主题" value={topicId} onChange={(event) => setTopicId(event.target.value)}>
              {topics.map((topic) => (
                <option key={topic.topic_id} value={topic.topic_id}>
                  {topic.topic_id} · {topic.title}
                </option>
              ))}
            </select>
          </label>

          <label>
            <span>记录 ID</span>
            <input aria-label="记录 ID" value={recordId} onChange={(event) => setRecordId(event.target.value)} />
          </label>

          <button className="preview-button" type="button" onClick={() => void preview()} disabled={loading}>
            生成命令预览 <span>↗</span>
          </button>
        </div>

        <aside className="identity-card">
          <div className="section-index">02 / RESOLUTION</div>
          <span className="type-badge">{selectedUnit?.generation_type ?? "UNRESOLVED"}</span>
          <h2>{selectedTopic?.title ?? "等待目录"}</h2>
          <p>{selectedUnit?.unit_id ?? "仓库中没有可用生成单元"}</p>
          <dl>
            <div><dt>Topic</dt><dd>{selectedTopic?.topic_id ?? "—"}</dd></div>
            <div><dt>Directory</dt><dd>{selectedTopic?.directory ?? "—"}</dd></div>
            <div><dt>Record</dt><dd>{recordId || "—"}</dd></div>
          </dl>
        </aside>
      </section>

      <section className="command-deck">
        <div className="section-index">03 / COMMAND</div>
        <pre>{command.length ? command.join(" ") : "选择身份后生成可审计命令。"}</pre>
        <p>有效正式结果会在模型初始化前跳过；损坏结果需要显式重试。</p>
      </section>
    </main>
  );
}

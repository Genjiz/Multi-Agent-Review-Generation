import { useState } from "react";

import { ExperimentsPage } from "./pages/ExperimentsPage";
import { RunDetailPage } from "./pages/RunDetailPage";
import { TaskWorkbenchPage } from "./pages/TaskWorkbenchPage";

const panels = [
  {
    id: "tasks",
    title: "任务操作台",
    eyebrow: "TASK DECK",
    summary: "直接发起当前 CLI 任务，查看命令预览、活动状态和实时日志。"
  },
  {
    id: "experiments",
    title: "实验对比台",
    eyebrow: "RUN COMPARISON",
    summary: "围绕 run_id 对比关键配置、指标差异和产物入口。"
  },
  {
    id: "results",
    title: "运行结果",
    eyebrow: "ARTIFACT BROWSER",
    summary: "浏览 JSON、Markdown、日志和命令历史，追踪每次运行的结构化产物。"
  },
  {
    id: "config",
    title: "配置",
    eyebrow: "EFFECTIVE CONFIG",
    summary: "只编辑当前真实生效的字段，把诊断项单独收口到只读区域。"
  }
] as const;

export default function App() {
  const [activePanel, setActivePanel] = useState<(typeof panels)[number]["id"]>("tasks");
  const currentPanel = panels.find((panel) => panel.id === activePanel) ?? panels[0];

  return (
    <div className="workbench-shell">
      <aside className="workbench-sidebar">
        <div className="workbench-brand">
          <span className="workbench-brand__eyebrow">LOCAL VISUAL WORKBENCH</span>
          <h1>研究工作台</h1>
          <p>面向单机、多产物、可审计链路的本地工程控制台。</p>
        </div>

        <nav className="workbench-nav" aria-label="Workbench Navigation">
          {panels.map((panel, index) => (
            <button
              key={panel.id}
              className={panel.id === activePanel ? "workbench-nav__item is-active" : "workbench-nav__item"}
              onClick={() => setActivePanel(panel.id)}
              type="button"
            >
              <span className="workbench-nav__index">{String(index + 1).padStart(2, "0")}</span>
              <span>
                <strong>{panel.title}</strong>
                <small>{panel.eyebrow}</small>
              </span>
            </button>
          ))}
        </nav>
      </aside>

      <main className="workbench-main">
        <section className="workbench-hero">
          <span className="workbench-hero__eyebrow">{currentPanel.eyebrow}</span>
          <h2>工作台概览</h2>
          <p>{currentPanel.summary}</p>
        </section>

        {activePanel === "tasks" ? <TaskWorkbenchPage /> : null}
        {activePanel === "experiments" ? <ExperimentsPage /> : null}
        {activePanel === "results" ? <RunDetailPage /> : null}
        {activePanel === "config" ? (
          <section className="workbench-grid">
            <article className="workbench-card">
              <span className="workbench-card__label">布局方向</span>
              <p>三栏控制台：任务目录、参数与命令预览、活动状态与日志。</p>
            </article>
            <article className="workbench-card">
              <span className="workbench-card__label">当前阶段</span>
              <p>当前仍是占位视图，后续任务会替换成真实 API 驱动页面。</p>
            </article>
            <article className="workbench-card workbench-card--accent">
              <span className="workbench-card__label">设计基调</span>
              <p>本地研究工作台 / 工程控制台，强调命令可见、状态可追踪、产物可回看。</p>
            </article>
          </section>
        ) : null}
      </main>
    </div>
  );
}

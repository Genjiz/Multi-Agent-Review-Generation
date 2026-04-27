import { useState } from "react";

import { ConfigPage } from "./pages/ConfigPage";
import { ExperimentsPage } from "./pages/ExperimentsPage";
import { RunDetailPage } from "./pages/RunDetailPage";
import { TaskWorkbenchPage } from "./pages/TaskWorkbenchPage";

type TaskGroupPanelId = "preprocessing" | "generation" | "evaluation" | "maintenance";

type WorkbenchPanel = {
  id: string;
  title: string;
  eyebrow: string;
  summary: string;
  taskGroupId?: TaskGroupPanelId;
};

const panels = [
  {
    id: "config",
    title: "配置",
    eyebrow: "EFFECTIVE CONFIG",
    summary: "先确认当前真实生效的模型、输入、研究亮点策略与校验阈值，再进入任务执行与结果比对。"
  },
  {
    id: "preprocessing",
    title: "预处理",
    eyebrow: "PREPROCESSING",
    summary: "重建 papers.jsonl、构建研究亮点工件，并生成 R3/R5 研究亮点响应缓存。",
    taskGroupId: "preprocessing"
  },
  {
    id: "generation",
    title: "综述生成",
    eyebrow: "REVIEW GENERATION",
    summary: "运行多智能体主流程、单智能体基线和单 agent 回放，任务内选择模型与研究亮点策略。",
    taskGroupId: "generation"
  },
  {
    id: "evaluation",
    title: "评测",
    eyebrow: "EVALUATION",
    summary: "运行综述绝对评分和模拟专家评价，评测任务按 topic 与模型 profile 生成输出。",
    taskGroupId: "evaluation"
  },
  {
    id: "maintenance",
    title: "维护与校验",
    eyebrow: "MAINTENANCE",
    summary: "校验 claim_citation、引用一致性，并导出运行时 schema 与 agent 合同文档。",
    taskGroupId: "maintenance"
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
  }
] as const satisfies readonly WorkbenchPanel[];

export default function App() {
  const [activePanel, setActivePanel] = useState<(typeof panels)[number]["id"]>("config");
  const currentPanel = panels.find((panel) => panel.id === activePanel) ?? panels[0];
  const taskGroupId = "taskGroupId" in currentPanel ? currentPanel.taskGroupId : undefined;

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

        {activePanel === "config" ? <ConfigPage /> : null}
        {taskGroupId ? (
          <TaskWorkbenchPage key={currentPanel.id} groupId={taskGroupId} />
        ) : null}
        {activePanel === "experiments" ? <ExperimentsPage /> : null}
        {activePanel === "results" ? <RunDetailPage /> : null}
      </main>
    </div>
  );
}

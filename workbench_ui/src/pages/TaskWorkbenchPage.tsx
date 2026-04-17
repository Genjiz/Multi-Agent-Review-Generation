import { useEffect, useMemo, useState } from "react";

import { CommandPreviewPanel } from "../components/tasks/CommandPreviewPanel";
import { TaskCatalogNav } from "../components/tasks/TaskCatalogNav";
import { TaskFormPanel } from "../components/tasks/TaskFormPanel";
import { TaskLogPanel } from "../components/tasks/TaskLogPanel";
import { apiGet, apiPost } from "../lib/api";
import {
  DEFAULT_EXPERIMENT_SELECTION,
  loadExperimentSelection,
  type ExperimentSelection
} from "../lib/experimentSelection";

type TaskParameterValue = string | boolean;

type TaskParameter = {
  name: string;
  label: string;
  required: boolean;
  default: string | boolean | null;
  description: string;
  options?: string[];
};

type TaskSummary = {
  id: string;
  title: string;
  group: string;
  description: string;
  parameters: TaskParameter[];
};

type TaskCatalogResponse = {
  tasks: TaskSummary[];
};

type ActiveTask = {
  id: string;
  title: string;
  status: string;
  params?: Record<string, TaskParameterValue>;
};

type ActiveTaskResponse = {
  task: ActiveTask | null;
};

type PreviewResponse = {
  command_preview: string;
};

type StartTaskResponse = ActiveTask;

type TopicSummary = {
  topic_id: string;
  source_table_file?: string | null;
  papers_file?: string | null;
  paper_count?: number | null;
  is_current: boolean;
};

type TopicsResponse = {
  current_topic_id?: string | null;
  topics: TopicSummary[];
};

type TaskStatusVariant = {
  representation: string;
  status: string;
  summary: string;
  updated_at_utc?: string | null;
  input_path?: string | null;
  output_path?: string | null;
  generated_count?: number;
  total_papers?: number;
};

type TaskStatusSummary = {
  task_id: string;
  status: string;
  summary: string;
  updated_at_utc?: string | null;
  input_path?: string | null;
  output_path?: string | null;
  run_id?: string | null;
  run_dir?: string | null;
  variants?: Record<string, TaskStatusVariant>;
};

type TaskStatusResponse = {
  topic_id: string;
  tasks: Record<string, TaskStatusSummary>;
};

function normalizeParameterDefault(parameter: TaskParameter): TaskParameterValue {
  if (typeof parameter.default === "boolean") {
    return parameter.default;
  }
  return String(parameter.default ?? "");
}

function buildInitialValues(task: TaskSummary | null): Record<string, TaskParameterValue> {
  if (!task) {
    return {};
  }
  return Object.fromEntries(task.parameters.map((parameter) => [parameter.name, normalizeParameterDefault(parameter)]));
}

function resolveExperimentSelectionForTask(
  task: TaskSummary | null,
  selection: ExperimentSelection
): ExperimentSelection | null {
  if (!task) {
    return null;
  }

  if (task.id === "single_agent_baseline_run") {
    return {
      architecture: "single_agent",
      representation: selection.representation,
      injectionMode: null
    };
  }

  if (task.id === "pipeline_run") {
    return {
      architecture: "multi_agent",
      representation: selection.representation,
      injectionMode:
        selection.representation === "none" ? "none" : selection.injectionMode ?? DEFAULT_EXPERIMENT_SELECTION.injectionMode
    };
  }

  return selection;
}

function buildTaskParams(
  task: TaskSummary | null,
  values: Record<string, TaskParameterValue>,
  topicId: string | null,
  experimentSelection: ExperimentSelection | null
): Record<string, TaskParameterValue | string> {
  const params: Record<string, TaskParameterValue | string> = topicId
    ? {
        ...values,
        topic_id: topicId
      }
    : { ...values };

  if (!task || !experimentSelection) {
    return params;
  }

  if (task.id === "pipeline_run") {
    return {
      ...params,
      architecture: experimentSelection.architecture,
      representation: experimentSelection.representation,
      injection_mode: experimentSelection.injectionMode ?? DEFAULT_EXPERIMENT_SELECTION.injectionMode
    };
  }

  if (task.id === "single_agent_baseline_run") {
    return {
      ...params,
      architecture: experimentSelection.architecture,
      representation: experimentSelection.representation
    };
  }

  return params;
}

function taskStatusLabel(status: string): string {
  switch (status) {
    case "completed":
    case "succeeded":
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

export function TaskWorkbenchPage() {
  const [tasks, setTasks] = useState<TaskSummary[]>([]);
  const [topics, setTopics] = useState<TopicSummary[]>([]);
  const [selectedTopicId, setSelectedTopicId] = useState<string | null>(null);
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [formValues, setFormValues] = useState<Record<string, TaskParameterValue>>({});
  const [commandPreview, setCommandPreview] = useState("");
  const [experimentSelection] = useState<ExperimentSelection>(() => loadExperimentSelection());
  const [isStarting, setIsStarting] = useState(false);
  const [isActivatingTopic, setIsActivatingTopic] = useState(false);
  const [activeTask, setActiveTask] = useState<StartTaskResponse | null>(null);
  const [startErrorMessage, setStartErrorMessage] = useState<string | null>(null);
  const [logLines, setLogLines] = useState<string[]>([]);
  const [taskStatuses, setTaskStatuses] = useState<Record<string, TaskStatusSummary>>({});

  const selectedTask = useMemo(
    () => tasks.find((task) => task.id === selectedTaskId) ?? null,
    [selectedTaskId, tasks]
  );

  const selectedTopic = useMemo(
    () => topics.find((topic) => topic.topic_id === selectedTopicId) ?? null,
    [selectedTopicId, topics]
  );

  const selectedTaskStatus = useMemo(
    () => (selectedTask ? taskStatuses[selectedTask.id] ?? null : null),
    [selectedTask, taskStatuses]
  );

  const taskExperimentSelection = useMemo(
    () => resolveExperimentSelectionForTask(selectedTask, experimentSelection),
    [experimentSelection, selectedTask]
  );

  const selectedRepresentation =
    selectedTask?.id === "highlight_response_generate" && typeof formValues.representation === "string"
      ? formValues.representation
      : null;

  const selectedVariantStatus =
    selectedRepresentation && selectedTaskStatus?.variants
      ? selectedTaskStatus.variants[selectedRepresentation] ?? null
      : null;

  const activeTaskSummary = useMemo(() => {
    if (!activeTask) {
      return null;
    }
    return `当前活动任务：${activeTask.title}（${taskStatusLabel(activeTask.status)}，task_id=${activeTask.id}）`;
  }, [activeTask]);

  async function loadTaskStatuses(topicId: string) {
    const response = await apiGet<TaskStatusResponse>(`/api/tasks/status?topic_id=${encodeURIComponent(topicId)}`);
    setTaskStatuses(response.tasks);
  }

  useEffect(() => {
    async function loadInitialState() {
      const [catalog, active, topicsResponse] = await Promise.all([
        apiGet<TaskCatalogResponse>("/api/tasks/catalog"),
        apiGet<ActiveTaskResponse>("/api/tasks/active"),
        apiGet<TopicsResponse>("/api/topics")
      ]);

      setTasks(catalog.tasks);
      const initialTask = catalog.tasks[0] ?? null;
      setSelectedTaskId(initialTask?.id ?? null);
      setFormValues(buildInitialValues(initialTask));
      if (active.task) {
        setActiveTask(active.task);
      }

      setTopics(topicsResponse.topics);
      setSelectedTopicId(topicsResponse.current_topic_id ?? topicsResponse.topics[0]?.topic_id ?? null);
    }

    void loadInitialState();
  }, []);

  useEffect(() => {
    if (!selectedTopicId) {
      return;
    }
    void loadTaskStatuses(selectedTopicId);
  }, [selectedTopicId]);

  useEffect(() => {
    if (!selectedTask) {
      return;
    }

    setFormValues((current) => {
      if (Object.keys(current).length > 0) {
        return current;
      }
      return buildInitialValues(selectedTask);
    });
  }, [selectedTask]);

  useEffect(() => {
    if (!selectedTask || !selectedTopicId) {
      return;
    }

    async function loadPreview() {
      const response = await apiPost<PreviewResponse>("/api/tasks/preview", {
        task_id: selectedTask.id,
        params: buildTaskParams(selectedTask, formValues, selectedTopicId, taskExperimentSelection)
      });
      setCommandPreview(response.command_preview);
    }

    void loadPreview();
  }, [formValues, selectedTask, selectedTopicId, taskExperimentSelection]);

  useEffect(() => {
    if (!activeTask || activeTask.status !== "running" || !selectedTopicId) {
      return;
    }

    const source = new EventSource(`/api/tasks/stream/${activeTask.id}`);
    source.onmessage = (event) => {
      const payload = JSON.parse(event.data) as { type: string; text?: string; status?: string; message?: string };
      if (payload.text) {
        setLogLines((current) => [...current, payload.text]);
        return;
      }
      if (payload.message) {
        setLogLines((current) => [...current, payload.message]);
        return;
      }
      if (payload.status) {
        setLogLines((current) => [...current, `状态：${taskStatusLabel(payload.status)}`]);
        setActiveTask((current) => (current ? { ...current, status: payload.status ?? current.status } : current));
        if (payload.status !== "running") {
          void loadTaskStatuses(selectedTopicId);
        }
      }
    };
    source.onerror = () => {
      source.close();
    };
    return () => {
      source.close();
    };
  }, [activeTask, selectedTopicId]);

  function handleSelectTask(taskId: string) {
    const nextTask = tasks.find((task) => task.id === taskId) ?? null;
    setSelectedTaskId(taskId);
    setFormValues(buildInitialValues(nextTask));
    setStartErrorMessage(null);
    setLogLines([]);
  }

  function handleFieldChange(name: string, value: TaskParameterValue) {
    setFormValues((current) => ({
      ...current,
      [name]: value
    }));
  }

  async function handleChangeTopic(nextTopicId: string) {
    if (!nextTopicId || nextTopicId === selectedTopicId) {
      return;
    }
    setIsActivatingTopic(true);
    try {
      await apiPost(`/api/topics/${nextTopicId}/activate`, {});
      setTopics((current) =>
        current.map((topic) => ({
          ...topic,
          is_current: topic.topic_id === nextTopicId
        }))
      );
      setSelectedTopicId(nextTopicId);
      setStartErrorMessage(null);
      setLogLines([]);
    } finally {
      setIsActivatingTopic(false);
    }
  }

  async function handleStartTask() {
    if (!selectedTask || !selectedTopicId) {
      return;
    }
    setIsStarting(true);
    setStartErrorMessage(null);
    try {
      const response = await apiPost<StartTaskResponse>("/api/tasks/start", {
        task_id: selectedTask.id,
        params: buildTaskParams(selectedTask, formValues, selectedTopicId, taskExperimentSelection)
      });
      setActiveTask(response);
      setLogLines([`已启动：${response.title}（task_id=${response.id}）`]);
      await loadTaskStatuses(selectedTopicId);
    } catch (error) {
      const message = error instanceof Error ? error.message : "启动任务失败";
      setStartErrorMessage(`启动失败：${message}`);
      setLogLines([`启动失败：${message}`]);
    } finally {
      setIsStarting(false);
    }
  }

  return (
    <div className="task-workbench-layout">
      <TaskCatalogNav
        activeTaskId={selectedTaskId}
        onSelect={handleSelectTask}
        statuses={taskStatuses}
        tasks={tasks}
      />
      <div className="task-workbench-center">
        <section className="task-panel">
          <div className="task-panel__header">
            <span className="task-panel__eyebrow">CURRENT TOPIC</span>
            <h3>当前 Topic 与任务状态</h3>
            <p>任务参数按 topic 自动派生路径。切换 topic 会同步更新当前输入。</p>
          </div>

          <div className="task-form-grid">
            <label className="task-form-field">
              <span>topic_id</span>
              <select
                disabled={isActivatingTopic}
                name="topic_id"
                onChange={(event) => void handleChangeTopic(event.target.value)}
                value={selectedTopicId ?? ""}
              >
                {topics.map((topic) => (
                  <option key={topic.topic_id} value={topic.topic_id}>
                    {topic.topic_id}
                  </option>
                ))}
              </select>
            </label>
          </div>

          {selectedTopic ? (
            <div className="task-summary-card">
              <div className="task-summary-card__header">
                <strong>{selectedTask?.title ?? "未选择任务"}</strong>
                {selectedTaskStatus ? (
                  <span className={`task-status-pill is-${selectedTaskStatus.status}`}>
                    {taskStatusLabel(selectedTaskStatus.status)}
                  </span>
                ) : null}
              </div>
              {selectedTaskStatus ? <p>{selectedTaskStatus.summary}</p> : <p className="task-empty">等待状态加载...</p>}
              <div className="task-summary-list">
                <p>
                  source_table.xlsx：<code>{selectedTopic.source_table_file ?? "未托管"}</code>
                </p>
                <p>
                  papers.jsonl：<code>{selectedTopic.papers_file ?? "未生成"}</code>
                </p>
                <p>
                  论文数量：<code>{selectedTopic.paper_count ?? "未知"}</code>
                </p>
                {selectedTaskStatus?.updated_at_utc ? (
                  <p>
                    最近处理：<code>{selectedTaskStatus.updated_at_utc}</code>
                  </p>
                ) : null}
                {selectedTaskStatus?.input_path ? (
                  <p>
                    当前输入：<code>{selectedTaskStatus.input_path}</code>
                  </p>
                ) : null}
                {selectedTaskStatus?.output_path ? (
                  <p>
                    当前输出：<code>{selectedTaskStatus.output_path}</code>
                  </p>
                ) : null}
                {selectedTaskStatus?.run_id ? (
                  <p>
                    最近 run_id：<code>{selectedTaskStatus.run_id}</code>
                  </p>
                ) : null}
                {selectedVariantStatus ? (
                  <>
                    <p>
                      当前表征：<code>{selectedVariantStatus.representation}</code>
                    </p>
                    <p>{selectedVariantStatus.summary}</p>
                    <p>
                      生成进度：
                      <code>
                        {selectedVariantStatus.generated_count ?? 0}/{selectedVariantStatus.total_papers ?? 0}
                      </code>
                    </p>
                  </>
                ) : null}
              </div>
            </div>
          ) : (
            <p className="task-empty">当前没有可用 topic。</p>
          )}
        </section>

        <TaskFormPanel
          experimentSelection={taskExperimentSelection}
          onChange={handleFieldChange}
          task={selectedTask}
          values={formValues}
        />
        <CommandPreviewPanel
          commandPreview={commandPreview}
          isDisabled={!selectedTask || !selectedTopicId || activeTask?.status === "running" || isActivatingTopic}
          isStarting={isStarting}
          isRunning={activeTask?.status === "running"}
          activeTaskSummary={activeTaskSummary}
          errorMessage={startErrorMessage}
          onStart={handleStartTask}
        />
      </div>
      <TaskLogPanel
        activeTaskTitle={activeTask ? `${activeTask.title} · ${taskStatusLabel(activeTask.status)}` : null}
        logLines={logLines}
      />
    </div>
  );
}

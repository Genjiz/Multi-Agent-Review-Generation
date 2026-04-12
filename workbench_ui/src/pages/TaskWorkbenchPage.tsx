import { useEffect, useMemo, useState } from "react";

import { CommandPreviewPanel } from "../components/tasks/CommandPreviewPanel";
import { TaskCatalogNav } from "../components/tasks/TaskCatalogNav";
import { TaskFormPanel } from "../components/tasks/TaskFormPanel";
import { TaskLogPanel } from "../components/tasks/TaskLogPanel";
import { apiGet, apiPost } from "../lib/api";

type TaskParameter = {
  name: string;
  label: string;
  required: boolean;
  default: string | boolean | null;
  description: string;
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

type ActiveTaskResponse = {
  task: {
    id: string;
    title: string;
    status: string;
  } | null;
};

type PreviewResponse = {
  command_preview: string;
};

type StartTaskResponse = {
  id: string;
  title: string;
  status: string;
};

function buildInitialValues(task: TaskSummary | null): Record<string, string> {
  if (!task) {
    return {};
  }
  return Object.fromEntries(
    task.parameters.map((parameter) => [parameter.name, String(parameter.default ?? "")])
  );
}

export function TaskWorkbenchPage() {
  const [tasks, setTasks] = useState<TaskSummary[]>([]);
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [formValues, setFormValues] = useState<Record<string, string>>({});
  const [commandPreview, setCommandPreview] = useState("");
  const [isStarting, setIsStarting] = useState(false);
  const [activeTask, setActiveTask] = useState<StartTaskResponse | null>(null);
  const [logLines, setLogLines] = useState<string[]>([]);

  const selectedTask = useMemo(
    () => tasks.find((task) => task.id === selectedTaskId) ?? null,
    [selectedTaskId, tasks]
  );

  useEffect(() => {
    async function loadInitialState() {
      const [catalog, active] = await Promise.all([
        apiGet<TaskCatalogResponse>("/api/tasks/catalog"),
        apiGet<ActiveTaskResponse>("/api/tasks/active")
      ]);
      setTasks(catalog.tasks);
      const initialTask = catalog.tasks[0] ?? null;
      setSelectedTaskId(initialTask?.id ?? null);
      setFormValues(buildInitialValues(initialTask));
      if (active.task) {
        setActiveTask(active.task);
      }
    }

    void loadInitialState();
  }, []);

  useEffect(() => {
    if (!selectedTask) {
      return;
    }

    setFormValues((current) => {
      const nextDefaults = buildInitialValues(selectedTask);
      if (Object.keys(current).length === 0) {
        return nextDefaults;
      }
      return current;
    });
  }, [selectedTask]);

  useEffect(() => {
    if (!selectedTask) {
      return;
    }

    async function loadPreview() {
      const response = await apiPost<PreviewResponse>("/api/tasks/preview", {
        task_id: selectedTask.id,
        params: formValues
      });
      setCommandPreview(response.command_preview);
    }

    void loadPreview();
  }, [formValues, selectedTask]);

  useEffect(() => {
    if (!activeTask || activeTask.status !== "running") {
      return;
    }

    const source = new EventSource(`/api/tasks/stream/${activeTask.id}`);
    source.onmessage = (event) => {
      const payload = JSON.parse(event.data) as { type: string; text?: string; status?: string; message?: string };
      if (payload.text) {
        setLogLines((current) => [...current, payload.text]);
      } else if (payload.message) {
        setLogLines((current) => [...current, payload.message]);
      } else if (payload.status) {
        setLogLines((current) => [...current, `状态: ${payload.status}`]);
      }
    };
    source.onerror = () => {
      source.close();
    };
    return () => {
      source.close();
    };
  }, [activeTask]);

  function handleSelectTask(taskId: string) {
    const nextTask = tasks.find((task) => task.id === taskId) ?? null;
    setSelectedTaskId(taskId);
    setFormValues(buildInitialValues(nextTask));
    setLogLines([]);
  }

  function handleFieldChange(name: string, value: string) {
    setFormValues((current) => ({
      ...current,
      [name]: value
    }));
  }

  async function handleStartTask() {
    if (!selectedTask) {
      return;
    }
    setIsStarting(true);
    try {
      const response = await apiPost<StartTaskResponse>("/api/tasks/start", {
        task_id: selectedTask.id,
        params: formValues
      });
      setActiveTask(response);
      setLogLines([`已启动: ${response.title}`]);
    } finally {
      setIsStarting(false);
    }
  }

  return (
    <div className="task-workbench-layout">
      <TaskCatalogNav activeTaskId={selectedTaskId} onSelect={handleSelectTask} tasks={tasks} />
      <div className="task-workbench-center">
        <TaskFormPanel onChange={handleFieldChange} task={selectedTask} values={formValues} />
        <CommandPreviewPanel
          commandPreview={commandPreview}
          isDisabled={!selectedTask || activeTask?.status === "running"}
          isStarting={isStarting}
          onStart={handleStartTask}
        />
      </div>
      <TaskLogPanel activeTaskTitle={activeTask?.title ?? null} logLines={logLines} />
    </div>
  );
}

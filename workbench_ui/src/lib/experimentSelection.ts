export type ExperimentArchitecture = "single_agent" | "multi_agent";
export type ExperimentRepresentation = "none" | "r1" | "r3" | "r5";
export type ExperimentInjectionMode =
  | "none"
  | "planner_only"
  | "section_writer_only"
  | "planner_and_section_writer"
  | "all_highlight_consumers";

export type ExperimentSelection = {
  architecture: ExperimentArchitecture;
  representation: ExperimentRepresentation;
  injectionMode: ExperimentInjectionMode | null;
};

export const EXPERIMENT_SELECTION_STORAGE_KEY = "workbench.experimentSelection";

export const DEFAULT_EXPERIMENT_SELECTION: ExperimentSelection = {
  architecture: "multi_agent",
  representation: "r1",
  injectionMode: "planner_and_section_writer"
};

export const architectureOptions = [
  { value: "single_agent", label: "single_agent" },
  { value: "multi_agent", label: "multi_agent" }
] as const;

export const representationOptions = [
  { value: "none", label: "none" },
  { value: "r1", label: "r1" },
  { value: "r3", label: "r3" },
  { value: "r5", label: "r5" }
] as const;

export const injectionModeOptions = [
  { value: "none", label: "none" },
  { value: "planner_only", label: "planner_only" },
  { value: "section_writer_only", label: "section_writer_only" },
  { value: "planner_and_section_writer", label: "planner_and_section_writer" },
  { value: "all_highlight_consumers", label: "all_highlight_consumers" }
] as const;

function isArchitecture(value: unknown): value is ExperimentArchitecture {
  return value === "single_agent" || value === "multi_agent";
}

function isRepresentation(value: unknown): value is ExperimentRepresentation {
  return value === "none" || value === "r1" || value === "r3" || value === "r5";
}

function isInjectionMode(value: unknown): value is ExperimentInjectionMode {
  return (
    value === "none" ||
    value === "planner_only" ||
    value === "section_writer_only" ||
    value === "planner_and_section_writer" ||
    value === "all_highlight_consumers"
  );
}

export function normalizeExperimentSelection(value: unknown): ExperimentSelection {
  if (!value || typeof value !== "object") {
    return DEFAULT_EXPERIMENT_SELECTION;
  }

  const record = value as Record<string, unknown>;
  const architecture = isArchitecture(record.architecture)
    ? record.architecture
    : DEFAULT_EXPERIMENT_SELECTION.architecture;
  const representation = isRepresentation(record.representation)
    ? record.representation
    : DEFAULT_EXPERIMENT_SELECTION.representation;
  const normalizedInjectionMode = isInjectionMode(record.injectionMode) ? record.injectionMode : null;

  if (architecture === "single_agent") {
    return {
      architecture,
      representation,
      injectionMode: null
    };
  }

  return {
    architecture,
    representation,
    injectionMode: normalizedInjectionMode ?? DEFAULT_EXPERIMENT_SELECTION.injectionMode
  };
}

export function loadExperimentSelection(): ExperimentSelection {
  if (typeof window === "undefined") {
    return DEFAULT_EXPERIMENT_SELECTION;
  }

  const raw = window.localStorage.getItem(EXPERIMENT_SELECTION_STORAGE_KEY);
  if (!raw) {
    return DEFAULT_EXPERIMENT_SELECTION;
  }

  try {
    return normalizeExperimentSelection(JSON.parse(raw));
  } catch {
    return DEFAULT_EXPERIMENT_SELECTION;
  }
}

export function saveExperimentSelection(selection: ExperimentSelection): ExperimentSelection {
  const normalized = normalizeExperimentSelection(selection);
  if (typeof window !== "undefined") {
    window.localStorage.setItem(EXPERIMENT_SELECTION_STORAGE_KEY, JSON.stringify(normalized));
  }
  return normalized;
}

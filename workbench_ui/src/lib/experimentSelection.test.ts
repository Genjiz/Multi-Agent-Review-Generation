import { beforeEach, expect, test } from "vitest";

import {
  DEFAULT_EXPERIMENT_SELECTION,
  loadExperimentSelection,
  normalizeExperimentSelection,
  saveExperimentSelection
} from "./experimentSelection";

beforeEach(() => {
  window.localStorage.clear();
});

test("normalize selection defaults to multi-agent r1 + planner_and_section_writer", () => {
  expect(normalizeExperimentSelection(null)).toEqual(DEFAULT_EXPERIMENT_SELECTION);
});

test("single-agent selection clears injection mode", () => {
  expect(
    normalizeExperimentSelection({
      architecture: "single_agent",
      representation: "r3",
      injectionMode: "all_highlight_consumers"
    })
  ).toEqual({
    architecture: "single_agent",
    representation: "r3",
    injectionMode: null
  });
});

test("load and save round-trip experiment selection in localStorage", () => {
  saveExperimentSelection({
    architecture: "multi_agent",
    representation: "none",
    injectionMode: "none"
  });

  expect(loadExperimentSelection()).toEqual({
    architecture: "multi_agent",
    representation: "none",
    injectionMode: "none"
  });
});

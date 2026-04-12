import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";

import App from "./App";

test("renders workbench shell navigation", () => {
  render(<App />);
  expect(screen.getByText("任务操作台")).toBeInTheDocument();
});

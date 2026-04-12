from __future__ import annotations

import unittest
import sys
from pathlib import Path

from review_pipeline.workbench_api.task_runner import InMemoryTaskRunner, TaskSpec


def fake_task_spec(task_id: str) -> TaskSpec:
    return TaskSpec(
        id=task_id,
        title=f"Task {task_id}",
        group="tests",
        description="test task",
        command=[sys.executable, "-c", "import time; time.sleep(1)"],
        cwd=Path.cwd(),
    )


class TestWorkbenchTaskRunner(unittest.TestCase):
    def test_runner_rejects_second_active_task(self) -> None:
        runner = InMemoryTaskRunner()
        runner.start(fake_task_spec("one"))

        with self.assertRaises(RuntimeError):
            runner.start(fake_task_spec("two"))


if __name__ == "__main__":
    unittest.main()

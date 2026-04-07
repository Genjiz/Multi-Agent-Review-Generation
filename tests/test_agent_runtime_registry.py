from __future__ import annotations

import unittest


class TestAgentRuntimeRegistry(unittest.TestCase):
    def test_registry_contains_all_six_agents(self) -> None:
        from review_pipeline.agents.registry import get_agent_registry

        registry = get_agent_registry()
        self.assertEqual(
            set(registry.keys()),
            {"planner", "comparator", "section_writer", "intro_conclusion_writer", "review_editor", "auditor"},
        )


if __name__ == "__main__":
    unittest.main()

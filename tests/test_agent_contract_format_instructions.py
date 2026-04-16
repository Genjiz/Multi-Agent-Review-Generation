from unittest import TestCase

from review_pipeline.agent_contracts.common import HighlightStrategy


class TestContractHelpers(TestCase):
    def test_render_model_instructions_includes_field_descriptions(self):
        from review_pipeline.agent_contracts.format_instructions import render_model_instructions

        text = render_model_instructions(HighlightStrategy)

        self.assertIn("strategy_id", text)
        self.assertIn("本次高亮策略的唯一标识", text)

    def test_export_model_schema_returns_object_schema(self):
        from review_pipeline.agent_contracts.schema_export import export_model_schema

        schema = export_model_schema(HighlightStrategy)

        self.assertEqual(schema["type"], "object")
        self.assertIn("properties", schema)

    def test_render_model_instructions_includes_nested_field_descriptions(self):
        from review_pipeline.agent_contracts.format_instructions import render_model_instructions
        from review_pipeline.agent_contracts.planner import PlannerOutput

        text = render_model_instructions(PlannerOutput)

        self.assertIn("coverage_plan[].paper_ids", text)
        self.assertIn("constraints.required_body_sections", text)
        self.assertNotIn("constraints.required_sections", text)
        self.assertNotIn("claim_slots[].description", text)

    def test_planner_llm_output_instructions_do_not_request_version(self):
        from review_pipeline.agent_contracts.format_instructions import render_model_instructions
        from review_pipeline.agent_contracts.planner import PlannerLLMOutput

        text = render_model_instructions(PlannerLLMOutput)

        self.assertNotIn("version", text)
        self.assertIn("generated_at_utc", text)

    def test_comparator_output_instructions_reflect_section_scoped_structure(self):
        from review_pipeline.agent_contracts.comparator import ComparatorOutput
        from review_pipeline.agent_contracts.format_instructions import render_model_instructions

        text = render_model_instructions(ComparatorOutput)

        self.assertIn("section_matrices[].section_id", text)
        self.assertIn("section_matrices[].items[].supporting_paper_ids", text)
        self.assertNotIn("items[].section_id", text)
        self.assertNotIn("claim_bank_seed", text)

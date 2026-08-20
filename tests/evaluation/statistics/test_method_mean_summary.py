"""跨 replication 的方法均值聚合与渲染测试。"""

from __future__ import annotations

import unittest
from typing import Any

from methods.evaluation.statistics.experiment_aggregation.run import (
    ABSOLUTE_DIMENSIONS,
    EXPERT_DIMENSIONS,
    aggregate_method_means,
    aggregate_method_topic_means,
    render_method_mean_summary_html,
)


METHOD_TO_UNIT = {
    "MA-H-Raw": "highlight_aware_multi_agent__deepseek_official__deepseek_reasoner",
    "MA-H-Controlled": "controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner",
    "MA-A": "multi_agent_no_highlight__deepseek_official__deepseek_reasoner",
}


def _make_record(
    *,
    method_label: str,
    topic_id: str,
    record_id: str = "review_001",
    replication_id: str = "replication_001",
    evaluation_type: str = "llm_judges",
    overall_score: float = 4.5,
    dim_scores: dict[str, float] | None = None,
    use_willingness: float | None = None,
) -> dict[str, Any]:
    """构造与 collect_score_records 输出形状一致的记录。"""

    if evaluation_type == "llm_judges":
        rubric_id = "llm_review_quality_7_point_v1"
        eval_unit_id = "absolute_judge_7_point__deepseek_official__deepseek_reasoner"
        gen_type = "proposed"
    else:
        rubric_id = "expert_research_use_value_7_point_v1"
        eval_unit_id = "expert_simulation_7_point__deepseek_official__deepseek_reasoner"
        gen_type = "proposed"
    generation_unit_id = METHOD_TO_UNIT[method_label]
    dimensions: dict[str, dict[str, Any]] = {}
    if dim_scores:
        for key, value in dim_scores.items():
            dimensions[key] = {"score": value}
    score: dict[str, Any] = {
        "rubric_id": rubric_id,
        "dimensions": dimensions,
        "overall_score": overall_score,
    }
    if use_willingness is not None:
        score["overall_use_willingness"] = {"score": use_willingness}
    return {
        "evaluation_type": evaluation_type,
        "evaluation_unit_id": eval_unit_id,
        "generation_type": gen_type,
        "generation_unit_id": generation_unit_id,
        "method_label": method_label,
        "topic_id": topic_id,
        "record_id": record_id,
        "replication_id": replication_id,
        "candidate_key": f"{gen_type}/{generation_unit_id}/{topic_id}/{record_id}",
        "rubric_id": rubric_id,
        "score": score,
    }


class AggregateMethodMeansTests(unittest.TestCase):
    """跨 topic + 跨 replication 的方法均值聚合。"""

    def test_single_replication_single_topic_mean_equals_input(self):
        records = [
            _make_record(
                method_label="MA-H-Raw",
                topic_id="topic_001",
                overall_score=4.5,
                dim_scores={
                    "content_coverage_and_representativeness": 5,
                    "evidence_fidelity_and_claim_calibration": 4,
                },
                evaluation_type="llm_judges",
            ),
            _make_record(
                method_label="MA-H-Raw",
                topic_id="topic_001",
                evaluation_type="expert_simulations",
                overall_score=4.0,
                dim_scores={
                    "literature_understanding_support": 5,
                    "credible_research_inspiration": 3,
                },
                use_willingness=4,
            ),
        ]
        result = aggregate_method_means(records)
        self.assertEqual(set(result), {"MA-H-Raw"})
        method = result["MA-H-Raw"]
        self.assertEqual(method["candidate_count"], 1)
        self.assertAlmostEqual(method["absolute_overall"], 4.5)
        self.assertAlmostEqual(method["expert_overall"], 4.0)
        self.assertAlmostEqual(method["overall_use_willingness"], 4.0)
        self.assertAlmostEqual(
            method["absolute_dimensions"]["content_coverage_and_representativeness"],
            5.0,
        )
        self.assertAlmostEqual(
            method["expert_dimensions"]["literature_understanding_support"], 5.0
        )

    def test_multiple_replications_averaged(self):
        records = [
            _make_record(
                method_label="MA-H-Raw",
                topic_id="topic_001",
                replication_id=rid,
                evaluation_type="llm_judges",
                overall_score=score,
            )
            for rid, score in (
                ("replication_001", 4.0),
                ("replication_002", 5.0),
                ("replication_003", 6.0),
            )
        ]
        result = aggregate_method_means(records)
        # 三次评价 4/5/6 均值为 5.0
        self.assertAlmostEqual(result["MA-H-Raw"]["absolute_overall"], 5.0)
        # 三个唯一 (topic, record) 候选都不变，candidate_count 应为 1
        self.assertEqual(result["MA-H-Raw"]["candidate_count"], 1)

    def test_multiple_topics_averaged_together(self):
        records = [
            _make_record(
                method_label="MA-H-Raw",
                topic_id=topic,
                evaluation_type="llm_judges",
                overall_score=score,
            )
            for topic, score in (
                ("topic_001", 4.0),
                ("topic_002", 5.0),
            )
        ]
        result = aggregate_method_means(records)
        self.assertAlmostEqual(result["MA-H-Raw"]["absolute_overall"], 4.5)
        self.assertEqual(result["MA-H-Raw"]["candidate_count"], 2)

    def test_methods_isolated(self):
        records = [
            _make_record(
                method_label="MA-H-Raw",
                topic_id="topic_001",
                evaluation_type="llm_judges",
                overall_score=4.0,
            ),
            _make_record(
                method_label="MA-A",
                topic_id="topic_001",
                evaluation_type="llm_judges",
                overall_score=6.0,
            ),
        ]
        result = aggregate_method_means(records)
        self.assertEqual(set(result), {"MA-H-Raw", "MA-A"})
        self.assertAlmostEqual(result["MA-H-Raw"]["absolute_overall"], 4.0)
        self.assertAlmostEqual(result["MA-A"]["absolute_overall"], 6.0)

    def test_method_order_follows_method_order_constant(self):
        records = [
            _make_record(
                method_label="MA-A",
                topic_id="topic_001",
                evaluation_type="llm_judges",
                overall_score=4.0,
            ),
            _make_record(
                method_label="MA-H-Raw",
                topic_id="topic_001",
                evaluation_type="llm_judges",
                overall_score=4.0,
            ),
            _make_record(
                method_label="MA-H-Controlled",
                topic_id="topic_001",
                evaluation_type="llm_judges",
                overall_score=4.0,
            ),
        ]
        result = aggregate_method_means(records)
        self.assertEqual(list(result), ["MA-H-Raw", "MA-H-Controlled", "MA-A"])

    def test_missing_dimension_returns_none(self):
        records = [
            _make_record(
                method_label="MA-H-Raw",
                topic_id="topic_001",
                evaluation_type="llm_judges",
                overall_score=4.0,
                dim_scores={},  # 全部维度缺失
            ),
        ]
        result = aggregate_method_means(records)
        for key, _label in ABSOLUTE_DIMENSIONS:
            self.assertIsNone(result["MA-H-Raw"]["absolute_dimensions"][key])
        # overall 仍应正常计算
        self.assertAlmostEqual(result["MA-H-Raw"]["absolute_overall"], 4.0)

    def test_expert_records_without_willingness_returns_none(self):
        records = [
            _make_record(
                method_label="MA-H-Raw",
                topic_id="topic_001",
                evaluation_type="expert_simulations",
                overall_score=4.0,
                use_willingness=None,
            ),
        ]
        result = aggregate_method_means(records)
        self.assertIsNone(result["MA-H-Raw"]["overall_use_willingness"])


class AggregateMethodTopicMeansTests(unittest.TestCase):
    """分 topic + 跨 replication 的方法均值聚合。"""

    def test_topic_isolation(self):
        records = [
            _make_record(
                method_label="MA-H-Raw",
                topic_id=topic,
                replication_id=rid,
                evaluation_type="llm_judges",
                overall_score=score,
            )
            for topic, rid, score in (
                ("topic_001", "replication_001", 4.0),
                ("topic_001", "replication_002", 6.0),
                ("topic_002", "replication_001", 5.0),
            )
        ]
        result = aggregate_method_topic_means(records)
        self.assertEqual(set(result), {"MA-H-Raw"})
        self.assertEqual(set(result["MA-H-Raw"]), {"topic_001", "topic_002"})
        # topic_001 跨 replication 均值 5.0
        self.assertAlmostEqual(
            result["MA-H-Raw"]["topic_001"]["absolute_overall"], 5.0
        )
        # topic_002 只有一次评价，均值 5.0
        self.assertAlmostEqual(
            result["MA-H-Raw"]["topic_002"]["absolute_overall"], 5.0
        )

    def test_candidate_count_per_topic(self):
        records = [
            _make_record(
                method_label="MA-H-Raw",
                topic_id="topic_001",
                record_id="review_001",
                evaluation_type="llm_judges",
                overall_score=4.0,
            ),
            _make_record(
                method_label="MA-H-Raw",
                topic_id="topic_001",
                record_id="review_002",
                evaluation_type="llm_judges",
                overall_score=5.0,
            ),
            _make_record(
                method_label="MA-H-Raw",
                topic_id="topic_002",
                record_id="review_001",
                evaluation_type="llm_judges",
                overall_score=6.0,
            ),
        ]
        result = aggregate_method_topic_means(records)
        self.assertEqual(result["MA-H-Raw"]["topic_001"]["candidate_count"], 2)
        self.assertEqual(result["MA-H-Raw"]["topic_002"]["candidate_count"], 1)


class RenderMethodMeanSummaryHtmlTests(unittest.TestCase):
    """HTML 渲染结构校验。"""

    def test_html_contains_two_tables_and_expected_headers(self):
        records = [
            _make_record(
                method_label="MA-H-Raw",
                topic_id="topic_001",
                evaluation_type="llm_judges",
                overall_score=4.5,
                dim_scores={
                    "content_coverage_and_representativeness": 5,
                    "evidence_fidelity_and_claim_calibration": 4,
                    "cross_paper_synthesis_and_explanatory_depth": 5,
                    "topic_focus_and_boundary_control": 4,
                    "critical_analysis_and_gap_validity": 5,
                    "structural_organization_and_academic_expression": 4,
                },
            ),
            _make_record(
                method_label="MA-H-Raw",
                topic_id="topic_001",
                evaluation_type="expert_simulations",
                overall_score=4.0,
                dim_scores={
                    "literature_understanding_support": 5,
                    "credible_research_inspiration": 4,
                    "research_use_reliability": 3,
                },
                use_willingness=4,
            ),
        ]
        by_method = aggregate_method_means(records)
        by_method_topic = aggregate_method_topic_means(records)
        html = render_method_mean_summary_html(
            by_method=by_method,
            by_method_topic=by_method_topic,
        )
        # 标题与表头
        self.assertIn("跨 replication 方法均值", html)
        self.assertIn("不分 topic", html)
        self.assertIn("分 topic", html)
        # 方法标签
        self.assertIn("MA-H-Raw", html)
        # topic 标签
        self.assertIn("topic_001", html)
        # 维度中文标签
        for _key, label in ABSOLUTE_DIMENSIONS:
            self.assertIn(label, html)
        for _key, label in EXPERT_DIMENSIONS:
            self.assertIn(label, html)
        self.assertIn("总体使用意愿", html)
        # 两个面板（不限精确数量，但至少有两个 table）
        self.assertGreaterEqual(html.count("<table"), 2)

    def test_html_handles_empty_input(self):
        html = render_method_mean_summary_html(by_method={}, by_method_topic={})
        self.assertIn("跨 replication 方法均值", html)
        # 空数据下不应当崩溃，且仍能渲染基本骨架
        self.assertIn("<table", html)


if __name__ == "__main__":
    unittest.main()

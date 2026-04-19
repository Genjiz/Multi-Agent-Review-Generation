"""实验矩阵与聚合模块导出。"""

from .aggregation import aggregate_experiment_results, compute_pairwise_tests
from .expert_simulation_matrix import run_expert_simulation_matrix, select_representative_candidates
from .generation_matrix import build_generation_jobs, run_generation_matrix
from .judge_matrix import build_judge_jobs, run_judge_matrix

__all__ = [
    "aggregate_experiment_results",
    "build_generation_jobs",
    "build_judge_jobs",
    "compute_pairwise_tests",
    "run_expert_simulation_matrix",
    "run_generation_matrix",
    "run_judge_matrix",
    "select_representative_candidates",
]

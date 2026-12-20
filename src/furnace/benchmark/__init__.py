"""FurnaceBench-India-200 Evaluation Harness (strictly isolated forward-return reader)."""

from src.furnace.benchmark.episodes import (
    BenchEpisode,
    generate_benchmark_episodes,
    get_forward_realized_returns,
    save_episodes_jsonl,
)
from src.furnace.benchmark.scorer import (
    BenchmarkScore,
    PredictionPayload,
    score_prediction,
)

__all__ = [
    "BenchEpisode",
    "BenchmarkScore",
    "PredictionPayload",
    "generate_benchmark_episodes",
    "get_forward_realized_returns",
    "save_episodes_jsonl",
    "score_prediction",
]

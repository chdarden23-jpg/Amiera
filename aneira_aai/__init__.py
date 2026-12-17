"""ANEIRA Adaptive Achievement Intelligence (additive integration)."""
from .core import (build_snapshot, metric_progress, forecast_outcome, validate_dependencies,
                   score_priority, generate_recommendations, MetricKind)

__all__ = ["build_snapshot", "metric_progress", "forecast_outcome",
           "validate_dependencies", "score_priority", "generate_recommendations", "MetricKind"]

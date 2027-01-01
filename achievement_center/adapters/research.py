"""Achievement Center live research provider hook; no production fixture fallback."""
from typing import Any, Callable, Dict, Optional

_live_research_fn: Optional[Callable[[str, str, str], Dict[str, Any]]] = None


class ResearchProviderNotConfiguredError(RuntimeError):
    """Raised when live research is requested outside development with no provider registered."""


def register_research_provider(fn: Callable[[str, str, str], Dict[str, Any]]) -> None:
    global _live_research_fn
    _live_research_fn = fn


def execute_research(query_text: str, objective: str, domain: str) -> Dict[str, Any]:
    if _live_research_fn is not None:
        result = _live_research_fn(query_text, objective, domain)
        result.setdefault("is_fixture", False)
        return result

    raise ResearchProviderNotConfiguredError("Live research provider is not configured.")

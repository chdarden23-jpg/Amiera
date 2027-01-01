"""
Injectable Intelligence Provider Interface.
Replaces fixed 7-question catalogs and canned 4-milestone templates.
In production, ANEIRA injects its live LLM/reasoning provider via `register_intelligence_provider()`.
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional, Protocol

class IntelligenceProvider(Protocol):
    def decide_next_question(self, qa_history: List[Dict[str, Any]], extracted_facts: Dict[str, Any]) -> Dict[str, Any]:
        """Return {ready_to_generate: bool, category_key: str|None, question_text: str|None, is_required: bool, reason: str}."""
        ...

    def generate_strategy(
        self,
        qa_history: List[Dict[str, Any]],
        extracted_facts: Dict[str, Any],
        quant_baseline: Dict[str, Any],
        research_records: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Return structured, individualized strategy payload with non-generic milestones, actions, and routines."""
        ...

    def reassess_strategy(
        self,
        current_plan: Dict[str, Any],
        progress_snapshot: Dict[str, Any],
        revision_request: str,
        research_records: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Return revised strategy payload preserving unaffected completed work."""
        ...

_active_provider: Optional[IntelligenceProvider] = None

def register_intelligence_provider(provider: IntelligenceProvider) -> None:
    global _active_provider
    _active_provider = provider

def get_intelligence_provider() -> Optional[IntelligenceProvider]:
    return _active_provider

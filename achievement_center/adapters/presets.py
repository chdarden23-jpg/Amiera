"""
Injectable Routine Presets Provider.
Connects ANEIRA's 20 existing approved optional routine presets without inventing replacements.
"""
from typing import Any, Callable, Dict, List, Optional

_presets_loader: Optional[Callable[[], List[Dict[str, Any]]]] = None

def register_presets_provider(fn: Callable[[], List[Dict[str, Any]]]) -> None:
    global _presets_loader
    _presets_loader = fn

def list_approved_presets() -> Dict[str, Any]:
    if _presets_loader is not None:
        presets = _presets_loader()
        return {"connected": True, "count": len(presets), "presets": presets}
    return {
        "connected": False,
        "count": 0,
        "presets": [],
        "contract": "Connect ANEIRA's 20 approved optional routine presets via register_presets_provider(). No replacement presets have been fabricated.",
    }

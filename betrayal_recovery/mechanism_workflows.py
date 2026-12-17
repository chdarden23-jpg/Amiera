"""Distinct present-context and temporal-context exercises.

Retains the original context-discrimination function for its validated
classification and safety routing. New inputs are neutral observations, not
instructions to recollect or recreate traumatic experiences.
"""
from . import recovery_engine as original

DIMENSIONS=("location","time","communication","physical_access","activity")
RELATIONS=("changed","unchanged","unknown")
FOCUS=("room","date","neutral_activity")

def context_anchor(features,focus=None):
    result=original.context_discrimination(features)
    if focus is not None and focus not in FOCUS:raise ValueError("Unknown orientation focus")
    return {**result,"workflow":"present_context_anchor",
            "orientation_focus":focus,
            "next_step":"current safety takes priority" if result["route"]=="current_safety_priority" else "notice one present observation, then reassess"}

def temporal_context(features,comparisons=None):
    result=original.context_discrimination(features)
    comparisons={} if comparisons is None else comparisons
    if not isinstance(comparisons,dict) or any(k not in DIMENSIONS or v not in RELATIONS for k,v in comparisons.items()):
        raise ValueError("Invalid context comparison")
    grouped={v:[k for k in DIMENSIONS if comparisons.get(k,"unknown")==v] for v in RELATIONS}
    return {**result,"workflow":"temporal_context_update",
            "reported_differences":grouped["changed"],"reported_continuities":grouped["unchanged"],
            "unresolved_context":grouped["unknown"],
            "next_step":"current safety takes priority" if result["route"]=="current_safety_priority" else "use observed differences and continuities; do not turn missing information into a fact"}

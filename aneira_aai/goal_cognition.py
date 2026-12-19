"""Goal-scoped adaptation of Genesis CHRIX P1 and executive recruitment.
Sources: Genesis_IC docs/chrix-universal-execution-audit.md and
your_application/chrix_p1_receiver.py. Not the entire CHRIX runtime.
"""
import hashlib
import json

def intake_receipt(goal,answers,revision):
    packet={"original_goal":goal,"member_answers":dict(answers),"member_revision":revision}
    canonical=json.dumps(packet,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    return {"p1":goal,"p1_sha256":hashlib.sha256(goal.encode()).hexdigest(),
            "context_sha256":hashlib.sha256(canonical.encode()).hexdigest(),
            "member_context":packet,"provenance":"member-supplied; not independently verified",
            "capabilities":["goal interpretation","clarification","public research",
                            "typed native analysis","strategy synthesis","independent review"],
            "execution_rule":"Recruit applicable capabilities; no invented inputs or execution receipts."}

COGNITIVE_DIRECTIVE = """
UNIVERSAL COGNITIVE INTAKE — INTERNAL:
Interpret original P1 as the objective regardless of vocabulary, domain, scale, grammar or wording.
Extract every explicit target, deadline, scope, requirement, constraint and outcome. Reconcile
clarifications without silently rewriting P1. Do not match fixed goal categories or demand technical inputs.
Decompose into required outcomes, unknowns, prerequisite facts, dependencies, calculations, external
research and actual deliverables. Recruit applicable available operations; never claim a tool ran unless
its output is present. Identify unknowns the backend can research or calculate; do not delegate them
to the member. Ask only for indispensable personal facts. Research topics must be objective-specific
safe public subject matter. Use extracts, native outputs and counterevidence to update strategy.
Preserve the stated target and distinguish feasibility from preference. No generic ceilings, optimistic
floors or unrelated emotional goals. Check coverage against all P1 requirements before final delivery.
Daily actions must be specific, executable and dependency-aware.
"""

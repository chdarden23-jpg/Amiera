"""Persistent, account-scoped AI accounting. Monitoring only until Owner approval.

Provider events and successful member operations are intentionally separate.
No raw prompt, response, private input, or API credential is persisted here.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
import logging
import os
import time
import uuid

OPERATIONS="dashboard_achievement_ai_operations"
PROVIDER="dashboard_achievement_ai_provider"
_ACTIVE=ContextVar("achievement_ai_usage",default=None)
log=logging.getLogger(__name__)

def policy():
    def limit(name, default):
        try:
            value=int(os.getenv(name,str(default)))
            return value if value>=0 else default
        except (ValueError,TypeError):
            return default
    return {"new_goals":limit("ANEIRA_ACHIEVEMENT_PROPOSED_GOALS",5),
            "strategic_revisions":limit("ANEIRA_ACHIEVEMENT_PROPOSED_REVISIONS",10),
            "enforcement":False,"period_basis":"UTC calendar month (monitoring only)"}

def month_key():
    return datetime.now(timezone.utc).strftime("%Y-%m")

def record_success(tx,kind,key):
    if kind not in ("new_goals","strategic_revisions"):
        raise ValueError("Unknown operation category.")
    item=uuid.uuid5(uuid.NAMESPACE_URL,"aneira-ai:"+kind+":"+str(key)).hex
    if tx.get(OPERATIONS,item):
        return False
    tx.put(OPERATIONS,item,{"scope":"mainstream","category":kind,"month":month_key(),
                           "recorded_at":time.time()})
    return True

def summary(storage,uid):
    counts={"new_goals":0,"strategic_revisions":0}
    month=month_key()
    for row in storage.list_records(uid,OPERATIONS):
        d=row.get("data",{})
        if d.get("scope")=="mainstream" and d.get("month")==month and d.get("category") in counts:
            counts[d["category"]]+=1
    return {"policy":policy(),"period":month,"successful_operations":counts}

@contextmanager
def usage_scope(storage,uid,operation):
    token=_ACTIVE.set((storage,uid,operation,uuid.uuid4().hex))
    try:
        yield
    finally:
        _ACTIVE.reset(token)

def provider_call(transport,payload,*,stage,**kwargs):
    start=time.monotonic()
    response=None
    status="failed"
    try:
        response=transport(payload,**kwargs)
        status="returned"
        return response
    finally:
        active=_ACTIVE.get()
        if active is not None:
            store,uid,operation,operation_id=active
            raw=(response or {}).get("usageMetadata",{}) if isinstance(response,dict) else {}
            if not isinstance(raw,dict):raw={}
            tokens={k:v for k,v in raw.items() if k in ("promptTokenCount","candidatesTokenCount",
                    "totalTokenCount","thoughtsTokenCount","cachedContentTokenCount","toolUsePromptTokenCount")
                    and type(v) is int and v>=0}
            event={"scope":"mainstream","month":month_key(),"operation":operation,
                   "operation_id":operation_id,"stage":stage,"status":status,
                   "elapsed_ms":round((time.monotonic()-start)*1000),"tokens":tokens,
                   "token_metadata_available":bool(tokens),"recorded_at":time.time()}
            try:
                store.save(uid,PROVIDER,uuid.uuid4().hex,event)
            except Exception:
                # Monitoring failure never destroys an otherwise valid plan.
                log.exception("achievement provider accounting persistence failed")

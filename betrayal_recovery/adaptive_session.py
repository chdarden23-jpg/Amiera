"""ANEIRA adaptive session and native signal-rendering extension.

The original recovery and synthesis modules remain unchanged. Decisions are
transparent user-directed options, not clinical predictions. Generated blocks
use the original parameter sets and measured group RMS; seed variation is
explicit and affects stochastic components only.
"""
from dataclasses import replace
from io import BytesIO
from math import isfinite
from statistics import median
from collections import OrderedDict
from threading import Lock
from time import monotonic
from . import recovery_engine as e

_RENDER_LOCK = Lock()
_RECENT = OrderedDict()

class RenderBusy(Exception):
    pass

def observed_responses(history):
    out={}
    for key in e.CATALOG:
        rows=[r for r in history if r.get("engine")==key]
        changes=[]
        for r in rows:
            a,b=r.get("after"),r.get("before")
            if r.get("adverse") is not True and all(type(v) in (int,float) and isfinite(v) and 0<=v<=10 for v in (a,b)):
                changes.append(a-b)
        out[key]={"sessions":len(rows),"paired_observations":len(changes),
                  "median_immediate_change":median(changes) if changes else None,
                  "adverse":sum(r.get("adverse") is True for r in rows)}
    return out

def next_decision(profile, history, completed, willing):
    if type(willing) is not bool or not isinstance(completed,list) or any(k not in e.CATALOG for k in completed):
        raise ValueError("Invalid session state")
    summaries=observed_responses(history)
    if not willing:
        return {"status":"user_controlled_pause","sequence":[],"observations":summaries}
    # Invoke the authoritative selection algorithm at every decision point,
    # never a fixed sequence. The next decision uses newly reported state.
    exclusion=[{"engine":k,"adverse":True} for k in set(completed)]
    result=e.recommend(profile,[*history,*exclusion])
    result["observations"]=summaries
    result["completed"]=list(dict.fromkeys(completed))
    return result

def daily_domains(rows):
    """Nonoverlapping 7-day summaries; off-tool observations kept distinct."""
    from datetime import date
    keys=("distress","interference","function","sleep_hours","checking_count","trigger_count")
    by={date.fromisoformat(r["date"]):r for r in rows}
    def summarize(group):
        if not group:return {"days":0,"metrics":{}}
        first,last=min(group),max(group)
        span=(last-first).days+1
        out={}
        for k in keys:
            vals={d:r.get(k) for d,r in group.items() if type(r.get(k)) in (int,float) and isfinite(r[k])}
            base=[v for d,v in vals.items() if (d-first).days<7]
            recent=[v for d,v in vals.items() if (last-d).days<7]
            out[k]={"observations":len(vals),"coverage":len(vals)/span,
                    "baseline":median(base) if base else None,
                    "recent":median(recent) if recent else None,
                    "change":median(recent)-median(base) if span>=14 and len(base)>=4 and len(recent)>=4 else None}
        return {"days":span,"metrics":out}
    return {"all":summarize(by),"off_intervention":summarize({d:r for d,r in by.items() if r.get("off_intervention") is True})}

def render_block(name,segment,manifest):
    """Manufacture one 20-second stereo PCM block using the original DSP."""
    import numpy as np
    from scipy.io import wavfile
    from .signal_engine import CONDITIONS, FS, PEAK, raw, normalize
    if type(segment) is not int or not 1<=segment<=8:
        raise ValueError("Invalid segment")
    c=next((c for c in CONDITIONS if c.name==name and c.family!="foa"),None)
    m=next((m for m in manifest if m["name"]==name and m["channels"]==2),None)
    if c is None or m is None:raise ValueError("Unknown stereo condition")
    target=float(m["target_group_rms"])
    x=normalize(raw(replace(c,seed=c.seed+segment),duration=20.,fs=FS),target)
    pcm=np.round(x*32767).astype(np.int16)
    peak=float(np.max(np.abs(pcm.astype(np.float32)))/32767)
    if not np.isfinite(x).all() or peak>PEAK+1/32767:raise RuntimeError("Signal fidelity check failed")
    out=BytesIO();wavfile.write(out,FS,pcm)
    return out.getvalue(),{"seed":c.seed+segment,"peak":peak,"seconds":20,"sample_rate":FS}

def guarded_render(uid,name,segment,manifest):
    # One synthesis allocation per worker, with bounded member pacing.
    # This protects the existing small Render service; no signal parameters
    # are changed and the exact prerecorded reference remains available.
    if not _RENDER_LOCK.acquire(blocking=False):raise RenderBusy()
    try:
        now=monotonic()
        if now-_RECENT.get(uid,-1e9)<2:raise RenderBusy()
        _RECENT[uid]=now;_RECENT.move_to_end(uid)
        while len(_RECENT)>1024:_RECENT.popitem(last=False)
        return render_block(name,segment,manifest)
    finally:
        _RENDER_LOCK.release()

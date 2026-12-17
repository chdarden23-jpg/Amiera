"""Research-only intervention selection, structured exercises and longitudinal analysis.
No diagnosis or inferred biomarkers. All inputs are self-report or explicitly tagged data.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import numpy as np
import math
from collections import Counter

DIMENSIONS=('reactivity','injustice','humiliation','intrusion','checking','cognition','identity','trust')
CATALOG={
 'anchor': {'name':'Context Anchor','target':'reactivity','audio':'convergence_regular','stages':['orient','neutral_pattern','reassess'],'mechanism':'present-context discrimination without deliberate trauma exposure'},
 'equity': {'name':'Equity Reconstruction','target':'injustice','audio':'convergence_flat','stages':['classify','allocation','action'],'mechanism':'separate violated expectation, actual cost and independently controllable action'},
 'dignity': {'name':'Dignity Reindex','target':'humiliation','audio':'ritual_modal','stages':['classify','reindex','action'],'mechanism':'separate observed treatment from self-evaluation and reconstruct transferable evidence of competence'},
 'context': {'name':'Temporal Context Update','target':'intrusion','audio':'convergence_mono','stages':['orient','discriminate','reassess'],'mechanism':'present-versus-past feature discrimination without deliberate traumatic recall'},
 'loop': {'name':'Information Loop Breaker','target':'checking','audio':'convergence_jitter','stages':['classify','delay','alternative'],'mechanism':'measure information utility and introduce alternative actions and checking delay'},
 'cognition': {'name':'Cognitive Reentry','target':'cognition','audio':'spectral_field','stages':['baseline','practice','transfer'],'mechanism':'adaptive neutral working-memory and switching practice with separate transfer outcome'},
 'identity': {'name':'Identity Evidence Graph','target':'identity','audio':'ritual_harmonic','stages':['inventory','link','action'],'mechanism':'connect existing skills and values with concrete present-day actions'},
 'trust': {'name':'Trust Calibration','target':'trust','audio':'convergence_flat','stages':['predict','observe','revise'],'mechanism':'graded low-risk predictions of reliability without forced trust or contact'},
}
TARGET_TO_ID={v['target']:k for k,v in CATALOG.items()}

@dataclass(frozen=True)
class Profile:
    ratings: dict
    audio: bool=False
    motion: bool=False
    current_danger: bool=False
    medical_red_flag: bool=False
    overwhelm: bool=False
    consent: bool=False
    def __post_init__(self):
        if set(self.ratings)!=set(DIMENSIONS) or any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or not 0<=x<=10 for x in self.ratings.values()):raise ValueError('eight finite ratings from 0 to 10 required')
        for k in ('audio','motion','current_danger','medical_red_flag','overwhelm','consent'):
            if not isinstance(getattr(self,k),bool): raise ValueError('boolean flag required')


def recommend(p:Profile,history=()):
    if not p.consent:return {'status':'consent_required','sequence':[]}
    if p.medical_red_flag:return {'status':'urgent_medical_assessment','sequence':[]}
    if p.current_danger:return {'status':'current_safety_priority','sequence':[]}
    if p.overwhelm:return {'status':'user_controlled_pause','sequence':[]}
    # mechanism routing, not inferred diagnosis; ordinal priority only, no efficacy score.
    ordered=sorted(DIMENSIONS,key=lambda k:(-p.ratings[k],DIMENSIONS.index(k)))
    sequence=[]
    for d in ordered:
        if p.ratings[d]<=0:continue
        k=TARGET_TO_ID[d]
        if d=='reactivity' and p.ratings[d]>=7:sequence.insert(0,k)
        else:sequence.append(k)
    recent_adverse={x.get('engine') for x in history if x.get('adverse') is True}
    sequence=[k for k in sequence if k not in recent_adverse][:2]
    return {'status':'ready' if sequence else 'no_selected_target','sequence':[{'id':k,**CATALOG[k],'audio':CATALOG[k]['audio'] if p.audio else None,'motion':p.motion and p.ratings['reactivity']<7,'reason':f"self-rated {CATALOG[k]['target']} = {p.ratings[CATALOG[k]['target']]}"} for k in sequence]}


def equity_map(violations, costs, controllable):
    allowed={'truth','reciprocity','bodily_autonomy','recognition','financial_fairness','safety','respect','other'}
    if not violations or any(v not in allowed for v in violations):raise ValueError('choose a named violation')
    if not isinstance(costs,dict) or any(not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=10 for v in costs.values()):raise ValueError('cost ratings')
    if not isinstance(controllable,list) or any(not isinstance(a,str) or not a.strip() or len(a)>200 for a in controllable):raise ValueError('actions')
    ranked=sorted(costs,key=lambda k:(-costs[k],k))
    return {'violated_expectations':list(dict.fromkeys(violations)),'cost_order':ranked,'independent_actions':list(dict.fromkeys(controllable)),'external_accountability_required':False,'meaning':'Observed treatment does not assign your worth. Choose an action under your control; factual injustice need not be disputed.'}


def context_discrimination(features):
    allowed={'present_fact','past_fact','unknown','current_danger'}
    if not features or any(f not in allowed for f in features):raise ValueError('feature labels')
    return {'counts':dict(Counter(features)),'route':'current_safety_priority' if 'current_danger' in features else 'present_context','unknown_remains_unknown':True}


def checking_decision(actionable:bool,new_info:bool,necessary_contact:bool,urge:int):
    if any(not isinstance(x,bool) for x in (actionable,new_info,necessary_contact)) or not isinstance(urge,int) or not 0<=urge<=10:raise ValueError('invalid checking inputs')
    return {'route':'plan_necessary_task' if necessary_contact else ('bounded_information_task' if actionable and new_info else 'optional_delay'), 'delay_seconds':0 if necessary_contact or (actionable and new_info) else min(120,20+10*urge),'alternatives':['open chosen task','contact trusted support','leave the screen'],'recheck_urge':True}


def neutral_trial(seed:int,level:int,task='sequence'):
    if not 1<=level<=6:raise ValueError('level')
    rng=np.random.default_rng(seed)
    if task=='sequence':
        values=rng.integers(1,10,size=level+2).tolist();return {'stimulus':values,'expected':values[::-1],'instruction':'Recall the numbers in reverse order after hiding them.'}
    if task=='switch':
        n=level+4; vals=rng.integers(1,100,n).tolist();rules=['parity' if i%2==0 else 'magnitude' for i in range(n)];answers=[('odd' if v%2 else 'even') if r=='parity' else ('high' if v>=50 else 'low') for v,r in zip(vals,rules)];return {'stimulus':list(zip(vals,rules)),'expected':answers,'instruction':'Alternate parity and magnitude decisions.'}
    if task=='language':
        categories=['tools','animals','foods','places','colors','plants'];return {'stimulus':categories[seed%len(categories)],'instruction':'Name distinct examples for 30 seconds. Score unique words manually after checking category relevance.','expected':None}
    raise ValueError('task')


def next_level(level,accuracies,fatigue):
    if not 1<=level<=6 or not 0<=fatigue<=10 or any(not 0<=a<=1 for a in accuracies):raise ValueError('progress inputs')
    if fatigue>=7:return max(1,level-1)
    if len(accuracies)<3:return level
    a=np.mean(accuracies[-3:]);return min(6,level+1) if a>=.85 and fatigue<=3 else max(1,level-1) if a<.6 else level


def identity_graph(nodes,edges):
    # nodes: stable user-defined labels; links: supported skill -> practical action.
    if len(nodes)!=len(set(nodes)) or len(nodes)>40 or any(not isinstance(n,str) or not n.strip() or len(n)>120 for n in nodes):raise ValueError('node labels')
    if any(len(e)!=2 or e[0] not in nodes or e[1] not in nodes for e in edges):raise ValueError('unknown node')
    neighbors={n:[] for n in nodes}
    for a,b in edges:
        if b not in neighbors[a]:neighbors[a].append(b)
    return {'graph':neighbors,'linked_nodes':sum(bool(v) for v in neighbors.values()),'unlinked_nodes':[n for n in nodes if not neighbors[n]]}


def trust_update(prior_success,prior_failure,observations):
    # Beta-binomial descriptive forecast for a SPECIFIC low-risk repeated behavior, not a person score.
    if not all(isinstance(x,(int,float)) and math.isfinite(x) and x>0 for x in (prior_success,prior_failure)) or any(type(x) is not int or x not in (0,1) for x in observations):raise ValueError('trust parameters')
    a=prior_success+sum(observations);b=prior_failure+len(observations)-sum(observations)
    from scipy.stats import beta
    return {'mean':a/(a+b),'interval_95':beta.ppf([.025,.975],a,b).tolist(),'observations':len(observations),'scope':'specific low-risk behavior only; no generalization to safety or character'}


def rmssd(rr_ms,valid):
    rr=np.asarray(rr_ms,float);valid=np.asarray(valid,bool)
    if rr.ndim!=1 or rr.shape!=valid.shape or len(rr)<2:raise ValueError('RR shape')
    valid=valid&np.isfinite(rr)&(rr>=300)&(rr<=2000)
    pairs=valid[1:]&valid[:-1];d=np.diff(rr)[pairs]
    return {'rmssd_ms':float(np.sqrt(np.mean(d*d))) if len(d)>=20 else None,'valid_adjacent_pairs':int(len(d)),'coverage':float(pairs.mean()),'note':'quality-gated descriptive metric; not a clinical HRV protocol'}


def recovery_latency(times, values, threshold, dwell=60):
    t=np.asarray(times,float);v=np.asarray(values,float)
    if t.ndim!=1 or t.shape!=v.shape or len(t)<2 or not np.isfinite(t).all() or t[0]!=0 or np.any(np.diff(t)<=0) or not math.isfinite(threshold) or dwell<=0:raise ValueError('ordered times starting at zero required')
    start=None
    for i,(ti,vi) in enumerate(zip(t,v)):
        if not np.isfinite(vi) or vi>threshold or (i and ti-t[i-1]>30):start=None
        if np.isfinite(vi) and vi<=threshold:
            if start is None:start=ti
            if ti-start>=dwell:return {'seconds':float(ti),'event':True,'threshold_start_seconds':float(start)}
    # Last observed follow-up, not an imputed recovery.
    return {'seconds':float(t[-1]),'event':False,'threshold_start_seconds':None}


def kaplan_meier(records):
    if not records:return []
    if any(not math.isfinite(r['seconds']) or r['seconds']<0 or type(r['event']) is not bool for r in records):raise ValueError('invalid event records')
    s=1.;at_risk=len(records);out=[]
    for t in sorted({r['seconds'] for r in records}):
        d=sum(r['seconds']==t and r['event'] for r in records);c=sum(r['seconds']==t and not r['event'] for r in records)
        if d:s*=1-d/at_risk
        out.append({'seconds':t,'at_risk':at_risk,'recovered':d,'censored':c,'not_yet_recovered':s});at_risk-=d+c
    return out


def longitudinal(rows):
    # Each row is a dated observation; missing values are not zero or success.
    if not rows:return {'daily':[],'baseline':None,'recent':None,'change':None,'coverage':0,'status':'no_data'}
    by={}
    for row in rows:
        day=datetime.fromisoformat(row['date']).date().isoformat();v=row.get('distress')
        if v is not None and (not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=10):raise ValueError('distress')
        by.setdefault(day,[])
        if v is not None:by[day].append(v)
    daily=[{'date':d,'distress':float(np.mean(v)) if v else None} for d,v in sorted(by.items())]
    first=datetime.fromisoformat(daily[0]['date']);last=datetime.fromisoformat(daily[-1]['date'])
    base=[r['distress'] for r in daily if (datetime.fromisoformat(r['date'])-first).days<7 and r['distress'] is not None]
    recent=[r['distress'] for r in daily if (last-datetime.fromisoformat(r['date'])).days<7 and r['distress'] is not None]
    coverage=sum(r['distress'] is not None for r in daily)/((last-first).days+1)
    eligible=(last-first).days>=13 and len(base)>=4 and len(recent)>=4
    return {'daily':daily,'baseline':float(np.median(base)) if base else None,'recent':float(np.median(recent)) if recent else None,'change':float(np.median(recent)-np.median(base)) if eligible else None,'coverage':coverage,'status':'descriptive_nonoverlapping_windows' if eligible else 'insufficient_separate_windows','interpretation':'not causal; report function and follow-up after discontinuation separately'}


def dignity_reindex(observed_treatment, supported_skills, independent_action):
    allowed={'recognition_withheld','public_private_disparity','degradation','exploitation','other'}
    if observed_treatment not in allowed or not isinstance(supported_skills,list) or not 1<=len(supported_skills)<=8 or any(not isinstance(s,str) or not s.strip() or len(s)>120 for s in supported_skills) or not isinstance(independent_action,str) or not 1<=len(independent_action.strip())<=200:raise ValueError('dignity inputs')
    return {'observed_treatment':observed_treatment,'independent_competence_evidence':list(dict.fromkeys(supported_skills)), 'transfer_action':independent_action,'inference_rule':'Differential treatment is an observation about the relationship; it does not measure personal worth or establish the other person’s motives.'}


def feedback_controller(current_gain, heart_rate, baseline, quality, discomfort, motion_enabled):
    # Nonclinical comfort governor. Never automatically increases stimulus intensity.
    if not all(math.isfinite(x) for x in (current_gain,heart_rate,baseline,quality,discomfort)) or not 0<=current_gain<=.5 or not 30<=heart_rate<=220 or not 30<=baseline<=220 or not 0<=quality<=1 or not 0<=discomfort<=10 or type(motion_enabled) is not bool:raise ValueError('feedback input')
    if discomfort>=7:return {'gain':0.,'motion':False,'action':'stop_for_discomfort'}
    if quality<.8:return {'gain':min(current_gain,.12),'motion':False,'action':'signal_quality_insufficient'}
    if heart_rate-baseline>=20 or discomfort>=4:return {'gain':current_gain*.5,'motion':False,'action':'offer_lower_stimulation'}
    return {'gain':current_gain,'motion':motion_enabled,'action':'hold_user_setting'}

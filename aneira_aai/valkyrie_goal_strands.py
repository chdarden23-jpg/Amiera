"""Selected native Valkyrie strands, ported from the owner-supplied workbook.

Source archive SHA256 2d3789d81144a0d54cb5c3f254fe487c3d88d15eb9da9f36be9cf434fa478307.
S01/S02: evidence_markets.py; S07/S09/S10: demand_finance.py;
S17: geo_causal.py. These are callable analytical strands, not the whole runtime.
"""
from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
from math import isfinite, log, sqrt
from pathlib import Path
from statistics import NormalDist
import re
import unicodedata
from functools import lru_cache

def _terms(text):
    return re.findall(r"[^\W_]+(?:['’][^\W_]+)*", unicodedata.normalize("NFKC",text).casefold())

def _number(v):
    v=float(v)
    if not isfinite(v):
        raise ValueError("Numbers must be finite")
    return v

def _utc(s):
    x=datetime.fromisoformat(s.replace("Z","+00:00"))
    if x.utcoffset() is None:
        raise ValueError("Timestamp needs a timezone")
    return x.timestamp()

def s01(data):
    """Acquire explicitly supplied UTF-8 documents and retain rank components."""
    records=[]
    ids=set()
    root=Path(data["root"]).resolve(strict=True) if "root" in data else None
    for i,d in enumerate(data["sources"]):
        ident=str(d.get("id",i))
        if ident in ids:
            raise ValueError("Duplicate source id: "+ident)
        ids.add(ident)
        if ("text" in d)==("path" in d):
            raise ValueError("Provide exactly one text or path")
        origin=d.get("origin")
        if "path" in d:
            if root is None:
                raise ValueError("An explicit evidence root is required for files")
            p=(root/d["path"]).resolve(strict=True)
            if not p.is_relative_to(root) or not p.is_file():
                raise ValueError("Files must be ordinary files within the explicit evidence root")
            raw=p.read_bytes()
            origin=origin or p.relative_to(root).as_posix()
        else:
            raw=d["text"].encode("utf-8")
        records.append({"id":ident,"origin":origin,"independence_group":d.get("independence_group"),
                        "timestamp":d.get("timestamp"),"text":raw.decode("utf-8"),
                        "sha256":sha256(raw).hexdigest(),"bytes":len(raw)})
    counts=[Counter(_terms(r["text"])) for r in records]
    avg=sum(sum(c.values()) for c in counts)/len(counts) if counts else 0
    q=set(_terms(data.get("query","")))
    df=Counter(w for c in counts for w in c)
    duplicates=defaultdict(list)
    for r,c in zip(records,counts):
        duplicates[r["sha256"]].append(r["id"])
        r["score"]=sum(log(1+(len(counts)-df[w]+.5)/(df[w]+.5))*
                   2.2*c[w]/(c[w]+1.2*(.25+.75*sum(c.values())/avg))
                   for w in q if c[w]) if avg else 0
    return {"records":sorted(records,key=lambda r:(-r["score"],r["id"])),
            "duplicate_groups":[v for v in duplicates.values() if len(v)>1]}

def s02(data):
    """Verify SHA-256, date and independence; retain failed rows and uncertainty."""
    as_of=_utc(data["as_of"]) if "as_of" in data else None
    max_days=_number(data["max_age_days"]) if "max_age_days" in data else None
    if max_days is not None and (as_of is None or max_days<0):
        raise ValueError("Nonnegative max_age_days requires as_of")
    verified=[]
    group_records=defaultdict(set)
    digest_groups=defaultdict(set)
    for i,r in enumerate(data["records"]):
        ident=str(r.get("id",i))
        digest=sha256(r["text"].encode()).hexdigest() if "text" in r else None
        ref=r.get("sha256")
        integrity=(digest==ref) if digest and ref else None
        issues=[]
        if integrity is not True:
            issues.append("digest_mismatch" if integrity is False else "digest_unverified")
        dt=r.get("timestamp")
        age=None
        if dt:
            try:
                t=_utc(dt)
                age=(as_of-t)/86400 if as_of is not None else None
                if age is not None and age<0: issues.append("future_timestamp")
                if age is not None and max_days is not None and age>max_days: issues.append("stale")
            except (ValueError,TypeError,AttributeError):
                issues.append("invalid_timestamp")
        elif max_days is not None:
            issues.append("timestamp_unavailable")
        group=r.get("independence_group")
        if group and not issues:
            group_records[str(group)].add(ident)
            digest_groups[digest].add(str(group))
        verified.append({"id":ident,"integrity":integrity,"age_days":age,"issues":issues})
    parent={g:g for g in group_records}
    def find(x):
        while x!=parent[x]:
            parent[x]=parent[parent[x]]
            x=parent[x]
        return x
    for gs in digest_groups.values():
        first=min(gs)
        for g in gs: parent[find(g)]=find(first)
    return {"checks":verified,"verified_count":sum(not x["issues"] for x in verified),
            "deduplicated_declared_group_count":len({find(g) for g in parent}),
            "declared_independence_groups":{g:sorted(v) for g,v in group_records.items()}}

def number(v, lo=None, hi=None):
    x=float(v)
    if not isfinite(x) or (lo is not None and x<lo) or (hi is not None and x>hi):
        raise ValueError('out of domain numeric input')
    return x

def s07(d):
    z=NormalDist().inv_cdf((1+number(d.get('confidence',.95),0,1))/2)
    def rate(k,n):
        if not n: return {'rate':None,'interval':None}
        p=k/n; den=1+z*z/n
        c=(p+z*z/(2*n))/den; w=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/den
        return {'rate':p,'interval':[max(0.,c-w),min(1.,c+w)]}
    def stats(v):
        n,i,b=v
        return dict(exposed=n,intent=i,buyers=b,intent_rate=rate(i,n),
                    purchase_rate=rate(b,n),intent_to_purchase=rate(b,i))
    groups={}
    for row in d['cohorts']:
        n,i,b=(number(row[k],0) for k in ('exposed','intent','buyers'))
        if b>i or i>n or any(not x.is_integer() for x in (n,i,b)): raise ValueError('invalid funnel')
        k=str(row.get('segment','all'))
        groups[k]=[a+int(x) for a,x in zip(groups.get(k,[0,0,0]),(n,i,b))]
    if not groups: raise ValueError('no cohorts')
    segments={k:stats(v) for k,v in groups.items()}
    reach={}
    for k,x in d.get('future_reach',{}).items():
        x=number(x,0); r=segments[k]['purchase_rate']
        reach[k]=None if r['rate'] is None else dict(expected_buyers=x*r['rate'],rate_interval_scaled=[x*p for p in r['interval']])
    return dict(segments=segments,pooled=stats(list(map(sum,zip(*groups.values())))),reach_scenarios=reach)

def s09(d):
    firms=d['firms']; rows={str(f['id']):f for f in firms}
    sizes={k:number(v['size'],0) for k,v in rows.items()}; total=sum(sizes.values())
    if total<=0 or len(rows)!=len(firms): raise ValueError('nonpositive market or duplicate IDs')
    shares={k:v/total for k,v in sizes.items()}; hhi=10000*sum(x*x for x in shares.values())
    features={k:set(f.get('features',[])) for k,f in rows.items()}
    pairs=[]
    for i,a in enumerate(shares):
        for b in list(shares)[i+1:]:
            union=features[a]|features[b]
            pairs.append(dict(pair=[a,b],jaccard_overlap=len(features[a]&features[b])/len(union) if union else None,hhi_increase_if_merged=20000*shares[a]*shares[b]))
    pressure=[]
    for m in d.get('diversions',[]):
        a,b=m['from'],m['to']
        if a==b or a not in rows or b not in rows: raise ValueError('invalid diversion')
        r=number(m['ratio'],0,1)
        price=number(rows[b]['unit_price'],0); cost=number(rows[b]['marginal_cost'],0)
        pressure.append({'from':a,'to':b,'net_upward_pricing_pressure':r*(price-cost)-number(m.get('unit_cost_savings',0),0)})
    return dict(shares=shares,hhi=hhi,effective_firm_count=10000/hhi,pairwise=pairs,pricing_pressure=pressure)

def s10(d):
    samples=[(number(x['value'],0),number(x['weight'],0)) if isinstance(x,dict) else (number(x,0),1.) for x in d['reservation_values']]
    mass=sum(w for _,w in samples)
    if mass<=0: raise ValueError('positive sample weight required')
    count=number(d.get('population',mass),0); c=number(d.get('variable_cost',0),0); fixed=number(d.get('fixed_cost',0),0)
    curve=[]
    for p in sorted(set(number(x,0) for x in d.get('prices',[v for v,_ in samples]+[0]))):
        q=count*sum(w for v,w in samples if v>=p)/mass
        curve.append(dict(price=p,quantity=q,revenue=p*q,profit=(p-c)*q-fixed,consumer_surplus=count*sum(w*max(0,v-p) for v,w in samples)/mass))
    if not curve: raise ValueError('no candidate prices')
    elasticities=[]
    for a,b in zip(curve,curve[1:]):
        dp=b['price']-a['price']; qs=a['quantity']+b['quantity']; ps=a['price']+b['price']
        e=(b['quantity']-a['quantity'])/qs*ps/dp if qs else None
        elasticities.append(dict(prices=[a['price'],b['price']],midpoint_elasticity=e))
    return dict(frontier=curve,max_profit=max(curve,key=lambda x:x['profit']),max_revenue=max(curve,key=lambda x:x['revenue']),elasticities=elasticities)

def s17(d):
    from scipy import stats
    a,b=map(float,d['prior'])
    if not (isfinite(a) and isfinite(b) and min(a,b)>0): raise ValueError('positive finite prior required')
    trace=[]
    for x in d['batches']:
        k,n=x['successes'],x['trials']
        if type(k) is not int or type(n) is not int or not 0<=k<=n: raise ValueError('invalid binomial counts')
        a+=k; b+=n-k
        trace.append(dict(alpha=a,beta=b,mean=a/(a+b)))
    mass=float(d.get('credible_mass',.95)); cutoff=float(d.get('threshold',.5)); h=d.get('future_trials',1)
    if not 0<mass<1 or not 0<=cutoff<=1 or type(h) is not int or h<0: raise ValueError('invalid posterior query')
    q=stats.beta(a,b)
    return dict(alpha=a,beta=b,posterior_mean=a/(a+b),updates=trace,credible_interval=list(map(float,q.interval(mass))),probability_above_threshold=float(q.sf(cutoff)),expected_future_successes=h*a/(a+b),predictive_zero_successes=float(stats.betabinom.pmf(0,h,a,b)))

# Additional native strands from demand_finance.py and synthesis.py.
# Numpy is imported lazily by the wrapper to avoid loading it on every app start.
def s08(d):
    leaves={str(k):number(v,0,1) for k,v in d['events'].items()}
    def parse(n):
        if isinstance(n,str):
            if n not in leaves: raise ValueError('undefined event '+n)
            return n
        op=n['op']
        if op not in ('and','or') or not n['children']: raise ValueError('invalid gate')
        return (op,*(parse(c) for c in n['children']))
    def sub(n,x,b):
        if isinstance(n,bool): return n
        if isinstance(n,str): return b if n==x else n
        op,*c=n; dom=op=='or'; vals=[sub(v,x,b) for v in c]
        if any(v is dom for v in vals): return dom
        rem=[v for v in vals if not isinstance(v,bool)]
        return (not dom) if not rem else rem[0] if len(rem)==1 else (op,*rem)
    def names(n):
        if isinstance(n,str): return {n}
        if isinstance(n,bool): return set()
        return set().union(*(names(c) for c in n[1:]))
    @lru_cache(None)
    def probability(n):
        if isinstance(n,bool): return float(n)
        x=min(names(n)); p=leaves[x]
        return (1-p)*probability(sub(n,x,False))+p*probability(sub(n,x,True))
    def cuts(n):
        if isinstance(n,str): return {frozenset([n])}
        op,*children=n; result=set() if op=='or' else {frozenset()}
        for child in children:
            c=cuts(child)
            result=result|c if op=='or' else {a|b for a in result for b in c}
            result={a for a in result if not any(b<a for b in result)}
        return result
    root=parse(d['tree']); p=probability(root); effects=[]
    for x in sorted(names(root)):
        off,on=(probability(sub(root,x,b)) for b in (False,True))
        effects.append(dict(event=x,birnbaum=on-off,probability_if_prevented=off,absolute_risk_reduction=p-off))
    return dict(root_probability=p,event_importance=sorted(effects,key=lambda e:(-e['absolute_risk_reduction'],e['event'])),minimal_cut_sets=sorted(map(sorted,cuts(root)),key=lambda x:(len(x),x)))

def s12(d):
    import numpy as np
    cash=[number(v) for v in d['cash_flows']]; rate=number(d['discount_rate'])
    if not cash: raise ValueError('no cash flows')
    def valuation(f,r,t):
        if r<=-1: raise ValueError('discount rate must exceed -1')
        if t is None: tv=0.
        else:
            g=number(t['growth']); base=number(t['last_period_free_cash_flow'])
            if not -1<g<r or len(f)<2: raise ValueError('invalid terminal growth/period')
            tv=base*(1+g)/(r-g)
        pv=[v/(1+r)**i for i,v in enumerate(f)]; tpv=tv/(1+r)**(len(f)-1)
        if not all(map(isfinite,[*pv,tpv,sum(pv)+tpv])): raise ValueError('overflow in valuation')
        running=0; payback=None
        for i,v in enumerate(pv):
            running+=v
            if running>=0 and payback is None: payback=i
        return dict(npv=sum(pv)+tpv,present_values=pv,terminal_value=tv,terminal_present_value=tpv,discounted_payback_end_period=payback)
    result=valuation(cash,rate,d.get('terminal')); roots=[]
    p=np.trim_zeros(np.asarray(cash),'b')
    if len(p)>1 and np.any(p>0) and np.any(p<0):
        for x in np.polynomial.polynomial.polyroots(p):
            if x.real>0 and abs(x.imag)<np.sqrt(np.finfo(float).eps)*max(1,abs(x.real)):
                irr=float(1/x.real-1)
                if isfinite(irr) and irr>-1: roots.append(irr)
    result['cashflow_only_irr_candidates']=sorted(roots); result['scenarios']={}
    for s in d.get('scenarios',[]):
        m=number(s.get('operating_cashflow_multiplier',1)); k=s['id']
        if k in result['scenarios']: raise ValueError('duplicate scenario ID')
        result['scenarios'][k]=valuation([cash[0],*(m*v for v in cash[1:])],number(s.get('discount_rate',rate)),s.get('terminal',d.get('terminal')))
    return result

def vec(v):
    import numpy as np
    x=np.asarray(v,dtype=float)
    if x.ndim != 1 or not len(x) or not np.isfinite(x).all():
        raise ValueError("expected a nonempty finite vector")
    return x

def prob(v):
    w=vec(v)
    if (w<0).any() or w.sum()<=0:
        raise ValueError("weights need positive total mass")
    return w/w.sum()

def count(v):
    if isinstance(v,bool) or int(v)!=v or int(v)<1:
        raise ValueError("expected positive integer")
    return int(v)

def s22(data):
    """Forecast selection with expanding-window one-step validation."""
    import numpy as np
    y=vec(data["series"])
    horizon=count(data["horizon"])
    start=count(data.get("initial_window",2))
    if start<2 or start>=len(y): raise ValueError("need two training observations and held-out data")
    p=data.get("season_period")
    if p is not None:
        p=count(p)
        if p>start: raise ValueError("season_period exceeds initial window")
    alpha=float(data.get("alpha",.4))
    if not 0<alpha<=1: raise ValueError("alpha must be in (0,1]")
    def pred(model,arr,h):
        if model=="naive": return np.repeat(arr[-1],h)
        if model=="drift": return arr[-1]+np.arange(1,h+1)*(arr[-1]-arr[0])/(len(arr)-1)
        if model=="seasonal_naive": return np.resize(arr[-p:],h)
        l=arr[0]
        for a in arr[1:]: l=alpha*a+(1-alpha)*l
        return np.repeat(l,h)
    residual={m:np.array([y[i]-pred(m,y[:i],1)[0] for i in range(start,len(y))]) for m in (["naive","drift","ses"]+(["seasonal_naive"] if p else []))}
    mae={m:float(np.mean(np.abs(r))) for m,r in residual.items()}
    best=min(mae,key=mae.get)
    forecast=pred(best,y,horizon)
    q=np.quantile(residual[best],[.05,.95])
    scenarios={}
    for name,spec in data.get("scenarios",{}).items():
        multiplier=float(spec.get("multiplier",1))
        shift=float(spec.get("shift",0))
        if multiplier<0 or not np.isfinite([multiplier,shift]).all(): raise ValueError("invalid scenario")
        scenarios[name]=(forecast*multiplier+shift).tolist()
    return {"selected_model":best,"rolling_origin_mae":mae,"forecast":forecast.tolist(),"one_step_empirical_residual_quantiles":q.tolist(),"validation_origins":len(y)-start,"scenarios":scenarios}

def s23(data):
    """State-contingent opportunity utilities, downside, regret and EVPI."""
    import numpy as np
    states=data["states"]
    if not states: raise ValueError("states are required")
    w=prob(list(states.values()))
    names=list(states)
    options=data["opportunities"]
    if not options: raise ValueError("opportunities are required")
    utility=[]
    scores=[]
    for o in options:
        if set(o["outcomes"])!=set(states): raise ValueError("all states need explicit outcomes")
        cost=float(o.get("cost",0))
        if not np.isfinite(cost): raise ValueError("invalid cost")
        x=vec([o["outcomes"][n] for n in names])-cost
        utility.append(x)
        scores.append({"id":o["id"],"expected_net":float(w@x),"probability_loss":float(w@(x<0)),"worst_net":float(x[w>0].min())})
    u=np.asarray(utility); oracle=u.max(axis=0)
    for i,r in enumerate(scores):
        r["expected_regret"]=float(w@(oracle-u[i]))
    scores.sort(key=lambda r:-r["expected_net"])
    return {"ranked":scores,"evpi":max(0.,float(w@oracle)-scores[0]["expected_net"]),"best_by_state":{n:[r["id"] for i,r in enumerate(options) if u[i,j]==oracle[j]] for j,n in enumerate(names)}}

def s24(data):
    """Anchored multiattribute utility, Pareto dominance and weight robustness."""
    import numpy as np
    criteria=data["criteria"]; names=list(criteria); alternatives=data["alternatives"]
    if not names or not alternatives: raise ValueError("criteria and alternatives required")
    bounds=[]
    for n in names:
        c=criteria[n]; a,b=float(c["lower"]),float(c["upper"])
        if not np.isfinite([a,b]).all() or a>=b or c["direction"] not in ("benefit","cost"): raise ValueError("invalid anchor or direction")
        bounds.append((a,b,c["direction"]))
    w=prob([criteria[n]["weight"] for n in names])
    u=[]; raw=[]
    for alt in alternatives:
        if set(alt["values"])!=set(criteria): raise ValueError("incomplete alternative")
        vv=[]; rr=[]
        for n,(a,b,k) in zip(names,bounds):
            rec=alt["values"][n]; v=float(rec["value"]); c=float(rec["confidence"])
            if not a<=v<=b or not 0<=c<=1: raise ValueError("value/confidence outside supplied domain")
            t=(v-a)/(b-a)
            t=t if k=="benefit" else 1-t
            rr.append(t)
            vv.append(c*t+(1-c)*.5)
        u.append(vv);raw.append(rr)
    arr=np.array(u); raw=np.array(raw); scores=arr@w
    all_w=[w]+[prob([o[n] for n in names]) for o in data.get("weight_scenarios",[])]
    vals=np.column_stack([arr@q for q in all_w])
    wins=[np.flatnonzero(np.isclose(vals[:,j],vals[:,j].max(),rtol=0,atol=1e-12)).tolist() for j in range(vals.shape[1])]
    results=[]
    for i,alt in enumerate(alternatives):
        dominant=[v["id"] for j,v in enumerate(alternatives) if np.all(raw[j]>=raw[i]) and np.any(raw[j]>raw[i])]
        results.append({"id":alt["id"],"score":float(scores[i]),"criterion_contributions":dict(zip(names,(arr[i]*w).tolist())),"dominated_by":dominant,"weight_scenario_wins":sum(i in z for z in wins),"worst_scenario_regret":float(np.max(vals.max(axis=0)-vals[i]))})
    results.sort(key=lambda r:-r["score"])
    return {"ranked":results,"scenario_winners":[[alternatives[i]["id"] for i in v] for v in wins],"pareto_front":[r["id"] for r in results if not r["dominated_by"]]}

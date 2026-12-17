"""Reproducible SYNTHETIC simulation; not calibrated to clinical data."""
import numpy as np, itertools, json
from pathlib import Path
from scipy.optimize import differential_evolution
from signal_engine import CONDITIONS, raw, normalize, metrics


def factorial(design,y):
    d=np.asarray(design,float);y=np.asarray(y,float)
    if d.ndim!=2 or d.shape[1] not in (2,3) or y.shape!=(len(d),) or not np.isfinite(y).all() or not np.isin(d,[-1,1]).all():raise ValueError('factorial design')
    k=d.shape[1];combos=[v for n in range(1,k+1) for v in itertools.combinations(range(k),n)]
    X=np.column_stack([np.ones(len(d))]+[np.prod(d[:,v],axis=1) for v in combos]);p=X.shape[1]
    if len(y)<=p or np.linalg.matrix_rank(X)!=p:raise ValueError('insufficient replication or rank')
    beta=np.linalg.lstsq(X,y,rcond=None)[0];err=y-X@beta;var=float(err@err/(len(y)-p));se=np.sqrt(np.diag(var*np.linalg.inv(X.T@X)))
    return {'intercept':float(beta[0]),'effects':{''.join('ABC'[i] for i in v):{'contrast':float(2*beta[j+1]),'se':float(2*se[j+1])} for j,v in enumerate(combos)},'residual_variance':var,'n':len(y)}


def simulate_state(params,sequence,seed=1,days=42):
    # Synthetic threat, injustice, interference. All coefficients are illustrative.
    rng=np.random.default_rng(seed);x=np.array([.65,.70,.55]);hist=[]
    for i in range(days):
        cue=rng.random()<.24;u=np.asarray(sequence[i%len(sequence)],float) if i<28 else np.zeros(3)
        M=np.array([[.82,.06,.03],[.04,.89,.03],[.07,.06,.80]])
        x=np.clip(M@x+cue*np.array([.28,.2,.18])+np.array([.03,.035,.025])-np.asarray(params)*u +rng.normal(0,.025,3),0,1)
        hist.append(x.copy())
    return np.array(hist)


def objective(p):
    # Optimization of synthetic cost only; penalize exposure burden and interaction.
    states=np.stack([simulate_state([.09,.08,.07],[p],s) for s in range(8)])
    return float(states[:,14:28].mean()+.08*np.sum(np.asarray(p)**2)+.05*max(0,p[0]+p[1]-1)**2)


def run(out):
    out=Path(out);out.mkdir(exist_ok=True);rng=np.random.default_rng(73)
    d=np.repeat(np.array(list(itertools.product([-1,1],repeat=3))),32,axis=0)
    y=2+.25*d[:,0]+.18*d[:,1]+.12*d[:,2]-.1*d[:,0]*d[:,1]+rng.normal(0,.4,len(d))
    fact=factorial(d,y)
    opt=differential_evolution(objective,[(0,1)]*3,seed=11,maxiter=25,popsize=6,polish=True)
    grid=[]
    for p in itertools.product([0,.25,.5,.75,1],repeat=3):grid.append({'allocation':p,'synthetic_objective':objective(p)})
    grid.sort(key=lambda x:x['synthetic_objective']);sim={name:np.stack([simulate_state([.09,.08,.07],[p],s) for s in range(128)]).mean(axis=0).tolist() for name,p in [('no_input',[0,0,0]),('single',[1,0,0]),('combined',opt.x)]}
    sensitivity=[]
    for a in [.5,1,1.5]:
        v=np.stack([simulate_state(np.array([.09,.08,.07])*a,[opt.x],s) for s in range(128)]);sensitivity.append({'coefficient_multiplier':a,'during_mean':float(v[:,14:28].mean()),'followup_mean':float(v[:,28:].mean())})
    report={'classification':'synthetic engineering model only, not patient data or efficacy estimate','factorial':fact,'optimizer':{'allocation':opt.x.tolist(),'objective':float(opt.fun),'success':bool(opt.success),'evaluations':int(opt.nfev),'message':str(opt.message)},'grid_best':grid[:5],'grid_worst':grid[-5:],'sensitivity':sensitivity,'trajectories':sim}
    (out/'simulation.json').write_text(json.dumps(report,indent=2));(out/'grid.json').write_text(json.dumps(grid,indent=2));return report

if __name__=='__main__':print(json.dumps(run(Path(__file__).parent/'evidence'),indent=2)[:2000])

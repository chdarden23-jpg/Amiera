"""Inspectable, deterministic research stimuli. Digital amplitude is NOT acoustic SPL.
No hidden speech, ultrasonic content, trauma cues, or clinically established dose.
"""
from __future__ import annotations
import numpy as np
from scipy import signal
from scipy.io import wavfile
from dataclasses import dataclass, asdict
from pathlib import Path
import json

FS = 48000
PEAK = .32
RMS = .065
@dataclass(frozen=True)
class Condition:
    name: str
    family: str
    carrier: float = 220.
    rate: float = .18
    depth: float = .22
    seed: int = 81
    mode: str = 'regular'

CONDITIONS = [
    Condition('convergence_regular','hybrid'), Condition('convergence_jitter','hybrid',mode='jitter'),
    Condition('convergence_flat','hybrid',depth=0), Condition('convergence_mono','hybrid',mode='mono'),
    Condition('tuning_432','harmonic',carrier=216), Condition('tuning_440','harmonic',carrier=220),
    Condition('tone_528','tone',carrier=528,depth=0), Condition('tone_520','tone',carrier=520,depth=0),
    Condition('binaural_6','beat',carrier=223,rate=6,depth=0), Condition('binaural_zero','beat',carrier=223,rate=0,depth=0),
    Condition('monaural_6','monaural',carrier=223,rate=6,depth=0),
    Condition('ritual_modal','modal'), Condition('ritual_harmonic','modal',mode='harmonic'),
    Condition('granular_field','grain'), Condition('spectral_field','spectral'),
    Condition('fm_wavetable','fm'), Condition('plucked_field','pluck'), Condition('spatial_foa','foa')]


def ramp(n, fs, seconds=1.0):
    m=min(n//2, max(2,int(seconds*fs))); e=np.ones(n)
    v=.5-.5*np.cos(np.linspace(0,np.pi,m));e[:m]=v;e[-m:]=v[::-1];return e

def band_noise(n, fs, rng, low=90, high=2300):
    return signal.sosfilt(signal.butter(3,[low,high],btype='bandpass',fs=fs,output='sos'),rng.normal(size=n))

def phase_from_freq(f, fs): return 2*np.pi*np.cumsum(f)/fs

def oscillator(t, f, phase=0): return np.sin(2*np.pi*f*t+phase)

def harmonic(t, f, weights=(1,.28,.12,.06)):
    return sum(w*oscillator(t,f*(i+1),.31*i) for i,w in enumerate(weights))

def modal_events(t, f, ratios, fs, rng):
    x=np.zeros_like(t)
    for onset in np.arange(.8,t[-1],3.7):
        i=int(onset*fs); tt=t[:len(t)-i]
        z=sum((.6**j)*oscillator(tt,f*r,.37*j)*np.exp(-tt*(.6+j*.47)) for j,r in enumerate(ratios))
        z*=np.minimum(tt/.13,1);x[i:]+=z
    return x

def grains(t,fs,rng,f):
    x=np.zeros_like(t); n=int(.32*fs); tt=np.arange(n)/fs; win=np.hanning(n)
    for i in range(0,len(t)-n,int(.125*fs)):
        pitch=f*rng.choice([1,1.5,2,2.5]); z=oscillator(tt,pitch,rng.uniform(0,2*np.pi))*win
        x[i:i+n]+=z*rng.uniform(.12,.35)
    return x

def spectral_cloud(t,fs,rng):
    f=np.fft.rfftfreq(len(t),1/fs); a=np.zeros_like(f); sel=(f>=90)&(f<=2200)
    a[sel]=(f[sel]/100)**(-.85); z=a*np.exp(1j*rng.uniform(0,2*np.pi,len(f)))
    z[0]=0;z[-1]=z[-1].real
    x=np.fft.irfft(z,len(t)); return x/(np.std(x)+1e-12)

def plucked(t,fs,rng,f):
    # Karplus-Strong-style discrete feedback with two-tap average and decaying excitation.
    delay=int(round(fs/f)); excitation=rng.uniform(-1,1,delay); x=np.zeros_like(t)
    x[:delay]=excitation
    # IIR delay recurrence computed in scipy; excitation is an explicit finite source.
    a=np.zeros(delay+2);a[0]=1;a[delay]=-.48;a[delay+1]=-.48
    # block-wise feedback avoids costly direct high-order filtering for long signals.
    for start in range(delay,len(x),delay):
        end=min(len(x),start+delay); prev=x[start-delay:end-delay]; prev2=np.r_[0.,x][start-delay:end-delay]
        x[start:end]=.48*(prev+prev2)
    return x

def spatial_stereo(x,t,fs,depth=.65):
    # Analytic ITD/ILD approximation, NOT measured or personalized HRTF.
    az=depth*np.sin(2*np.pi*.071*t); idx=np.arange(len(t)); delay=.00055*fs*np.abs(az)
    L=np.interp(idx-delay*(az>0),idx,x,left=0); R=np.interp(idx-delay*(az<0),idx,x,left=0)
    return np.column_stack([L*np.sqrt((1-az*.55)/2),R*np.sqrt((1+az*.55)/2)])

def early_reflections(x,fs):
    y=x.copy()
    for d,g in ((.023,.10),(.047,.075),(.083,.04)):
        n=int(d*fs)
        if n<len(x):y[n:]+=g*x[:-n]
    return y

def raw(c:Condition, duration=20., fs=FS):
    if not 2<=duration<=120 or fs<16000 or fs>96000: raise ValueError('duration/sample rate')
    if not np.isfinite([c.carrier,c.rate,c.depth]).all() or not 80<=c.carrier<=800 or not 0<=c.rate<=12 or not 0<=c.depth<=.4: raise ValueError('parameter bounds')
    t=np.arange(int(duration*fs))/fs; rng=np.random.default_rng(c.seed); f=c.carrier
    if c.family=='beat':
        x=np.column_stack([oscillator(t,f-c.rate/2),oscillator(t,f+c.rate/2)])
    elif c.family=='monaural':
        m=.5*(oscillator(t,f-c.rate/2)+oscillator(t,f+c.rate/2));x=np.column_stack([m,m])
    elif c.family=='tone':
        m=oscillator(t,f);x=np.column_stack([m,m])
    elif c.family=='harmonic':
        m=harmonic(t,f)+.2*harmonic(t,1.5*f)+.12*harmonic(t,2*f); x=np.column_stack([m,m])
    elif c.family=='modal':
        m=modal_events(t,f,[1,2,3,4] if c.mode=='harmonic' else [1,2.43,3.71,5.12],fs,rng);x=spatial_stereo(m,t,fs)
    elif c.family=='grain': x=spatial_stereo(grains(t,fs,rng,f),t,fs)
    elif c.family=='spectral': x=spatial_stereo(spectral_cloud(t,fs,rng),t,fs)
    elif c.family=='pluck':
        m=np.zeros_like(t)
        for onset in np.arange(0,duration,2.8):
            i=int(onset*fs); n=min(len(t)-i,int(2.7*fs));m[i:i+n]+=plucked(t[:n],fs,rng,f)*ramp(n,fs,.12)
        x=spatial_stereo(m,t,fs)
    elif c.family=='fm':
        # FM/PM plus band-limited additive wavetable lookup; ring modulation at low depth.
        phase=2*np.pi*f*t+.48*np.sin(2*np.pi*1.5*f*t)
        table=harmonic(np.arange(2048)/2048,1); idx=(phase/(2*np.pi)*2048)%2048
        m=np.interp(idx,np.arange(2049),np.r_[table,table[0]])
        m*=1+.13*oscillator(t,.31);x=spatial_stereo(m,t,fs)
    elif c.family in ('hybrid','foa'):
        drift=phase_from_freq(f*(1+.002*np.sin(2*np.pi*.049*t)),fs)
        m=np.sin(drift+.22*np.sin(2*np.pi*1.5*f*t))+.26*np.sin(2*drift)+.12*np.sin(3*drift)+.07*np.sin(drift/2)
        m+=.22*modal_events(t,f,[1,2.43,3.71],fs,rng)+.14*grains(t,fs,rng,f)+.12*band_noise(len(t),fs,rng)
        if c.mode=='jitter':
            knots=np.arange(0,duration+2,1.5); speed=np.interp(t,knots,rng.uniform(.45,1.55,len(knots))); ph=phase_from_freq(c.rate*speed,fs)
        else: ph=2*np.pi*c.rate*t
        m*=1+c.depth*np.sin(ph);m=early_reflections(m,fs)
        if c.family=='foa':
            az=.8*np.sin(2*np.pi*.071*t);el=.22*np.sin(2*np.pi*.033*t)
            # ACN/SN3D first order W,Y,Z,X; point source approximation.
            x=np.column_stack([m,m*np.sin(az)*np.cos(el),m*np.sin(el),m*np.cos(az)*np.cos(el)])
        else:x=np.column_stack([m,m])/np.sqrt(2) if c.mode=='mono' else spatial_stereo(m,t,fs)
    else: raise ValueError('family')
    x=signal.sosfilt(signal.butter(2,35,btype='highpass',fs=fs,output='sos'),x,axis=0)
    x=signal.sosfilt(signal.butter(5,5000,btype='lowpass',fs=fs,output='sos'),x,axis=0)
    return x*ramp(len(t),fs)[:,None]

def normalize(x, rms=RMS):
    r=np.sqrt(np.mean(x*x));p=np.max(np.abs(x));
    if r<=0 or not np.isfinite(x).all():raise ValueError('empty/nonfinite signal')
    return x*min(rms/r,PEAK/p)

def metrics(x,fs):
    rms=float(np.sqrt(np.mean(x*x)));peak=float(np.max(np.abs(x))); freqs,p=signal.welch(x,fs=fs,nperseg=min(len(x),fs*2),axis=0)
    pp=p.mean(axis=1); return {'seconds':len(x)/fs,'channels':x.shape[1],'peak':peak,'rms':rms,'rms_dbfs':20*np.log10(rms),'crest_db':20*np.log10(peak/rms),'centroid_hz':float(np.sum(freqs*pp)/np.sum(pp)),'dominant_hz_by_channel':[float(freqs[i]) for i in np.argmax(p,axis=0)],'clipped_samples':int((abs(x)>=1).sum()),'dc_by_channel':x.mean(axis=0).tolist()}

def manufacture(out:Path,duration=20,fs=FS):
    out.mkdir(parents=True,exist_ok=True); result=[]
    # Pair families share a target RMS, lowered collectively if any member exceeds peak ceiling.
    groups=[CONDITIONS[:4],CONDITIONS[4:6],CONDITIONS[6:8],CONDITIONS[8:11],CONDITIONS[11:13]]+[[c] for c in CONDITIONS[13:]]
    for group in groups:
        xs=[raw(c,duration,fs) for c in group]; target=min([RMS]+[PEAK*np.sqrt(np.mean(x*x))/np.max(abs(x)) for x in xs])
        for c,x in zip(group,xs):
            x=normalize(x,target); pcm=np.round(x*32767).astype(np.int16);wavfile.write(out/(c.name+'.wav'),fs,pcm)
            result.append({**asdict(c),**metrics(pcm.astype(float)/32767,fs),'filename':c.name+'.wav','target_group_rms':float(target),'format':'PCM16; FOA ACN/SN3D W,Y,Z,X' if c.family=='foa' else 'PCM16 stereo'})
    (out/'manifest.json').write_text(json.dumps(result,indent=2));return result

if __name__=='__main__':
    print(json.dumps(manufacture(Path(__file__).parent/'audio'),indent=2))

"""Simulation only: abstract haptic envelope and EEG phase-trigger event generation.
No real actuator, electrical stimulation or sleeping-user delivery.
"""
import numpy as np,json
from pathlib import Path

def tactile_envelope(seconds=20,fs=200):
    t=np.arange(int(seconds*fs))/fs
    # Dimensionless envelope only; actuator transfer function and dose unknown.
    a=.18*(.5+.5*np.sin(2*np.pi*.18*t))*(np.minimum(t,1)*np.minimum(np.maximum(seconds-t,0),1))
    return t,a

def sleep_phase_sim(seed=8,seconds=60,fs=100):
    rng=np.random.default_rng(seed);t=np.arange(int(seconds*fs))/fs
    phase=2*np.pi*(.8*t+.016*np.sin(2*np.pi*.05*t));x=np.sin(phase)+rng.normal(0,.1,len(t));valid=np.ones(len(t),bool);valid[2000:2600]=False
    # Offline ground-truth phase crossing; not a real-time EEG phase detector.
    crossing=np.flatnonzero((np.sin(phase[:-1])<0)&(np.sin(phase[1:])>=0))+1
    events=[]
    for i in crossing:
        if valid[i] and (not events or t[i]-events[-1]>=2):events.append(float(t[i]))
    return {'seconds':seconds,'fs':fs,'event_times':events,'artifact_interval':[20,26],'status':'synthetic known-phase only; no audio delivered; no EEG validation'}

if __name__=='__main__':
    p=Path(__file__).parent/'evidence';t,a=tactile_envelope();np.savetxt(p/'haptic_envelope.csv',np.column_stack([t,a]),delimiter=',',header='seconds,dimensionless_command',comments='');(p/'sleep_phase_sim.json').write_text(json.dumps(sleep_phase_sim(),indent=2))

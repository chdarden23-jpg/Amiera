"""Build five prerecorded cue files; not used at application runtime."""
import importlib.util
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from piper_tts import PiperVoice, SynthesisConfig

root=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("acoustic_generation",root/"3_backend_router.py")
mod=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=mod
spec.loader.exec_module(mod)
voice=PiperVoice.load(sys.argv[1])
out=root/"audio"
out.mkdir(exist_ok=True)
report=[]
with tempfile.TemporaryDirectory() as temp:
    for i,(_,text,wpm,pause,inflection,snr) in enumerate(mod.CUES,1):
        wav=Path(temp)/f"{i}.wav"
        with wave.open(str(wav),"wb") as f:
            voice.synthesize_wav(text,f,syn_config=SynthesisConfig(length_scale=1.0,volume=0.9,sentence_silence=0.25))
        with wave.open(str(wav),"rb") as f:
            original=f.getnframes()/f.getframerate()
        desired=len(text.split())*60/wpm
        speed=original/desired
        assert 0.5<=speed<=2.0,(i,original,desired)
        target=out/f"{i}.mp3"
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(wav),
             "-af",f"atempo={speed:.8f},alimiter=limit=0.85","-ar","22050","-ac","1","-codec:a","libmp3lame","-b:a","48k",str(target)],check=True)
        duration=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(target)],text=True))
        assert abs(duration-desired)<0.2,(i,duration,desired)
        report.append({"clip":target.name,"text":text,"target_wpm":wpm,"duration_sec":round(duration,3),"target_spoken_sec":round(desired,3),"pause_after_ms":pause,"target_inflection":inflection,"target_snr_db":snr})
(out/"manifest.json").write_text(json.dumps({"voice":"Piper en_GB-cori-high","voice_model_card":"https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_GB/cori/high/MODEL_CARD","recordings":report},indent=2)+"\n")
print(json.dumps(report))

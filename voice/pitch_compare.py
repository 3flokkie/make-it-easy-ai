"""Rough pitch (F0) + speech-share comparison via autocorrelation. Usage: pitch_compare.py <dir>"""
import sys, wave, glob, numpy as np
from pathlib import Path
def read(p):
    w=wave.open(p); sr=w.getframerate(); ch=w.getnchannels()
    x=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768
    if ch>1: x=x.reshape(-1,ch).mean(1)
    return x,sr
def f0(x,sr):
    fr=int(0.03*sr); hop=int(0.01*sr); f=[]; rms=[]
    lo,hi=int(sr/400),int(sr/70)
    for i in range(0,len(x)-fr,hop):
        s=x[i:i+fr]; e=float(np.sqrt(np.mean(s**2))); rms.append(e)
        if e<0.02: f.append(np.nan); continue
        s=s-s.mean(); ac=np.correlate(s,s,'full')[fr-1:]
        k=lo+int(np.argmax(ac[lo:hi]))
        f.append(sr/k if ac[0]>0 and ac[k]/ac[0]>0.5 else np.nan)
    f=np.array(f); v=f[~np.isnan(f)]
    return (float(np.median(v)) if len(v) else np.nan), float(np.mean(np.array(rms)>0.02))
d=Path(sys.argv[1]); rows=[]
for p in sorted(glob.glob(str(d/"voice_*.wav"))):
    x,sr=read(p); m,sp=f0(x,sr); rows.append((m,Path(p).stem.replace("voice_",""),sp,len(x)/sr))
rows.sort(key=lambda r:(np.nan_to_num(r[0],nan=999)))
for m,n,sp,dur in rows: print(f"{n:14s} F0={m:6.1f}Hz  speech={sp:.2f}  dur={dur:4.1f}s")

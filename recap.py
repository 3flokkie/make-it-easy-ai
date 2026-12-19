"""Splice a «memory» recap of an earlier part into a finished master (no re-render).
Usage: recap.py <spec.json>
spec: {"base": mp4, "cut": s (a shot boundary in base), "prev": mp4 of the earlier part, "clips": [[start, end], ...] (s in prev),
       "diary": mp4 (silent page clip), "paper": sfx, "paper_at": s, "out": mp4}
Order: base[0:cut] · memories (desaturated, grain, vignette, echo) · diary page · base[cut:]. Audio is loudness-checked by the caller."""
import json, subprocess, sys
s = json.load(open(sys.argv[1], encoding="utf-8")); c = s["cut"]; n = len(s["clips"])
V = "fps=30,scale=1920:1080,setsar=1,format=yuv420p"; A = "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"
f = [f"[0:v]trim=0:{c},setpts=PTS-STARTPTS,{V}[v0]", f"[0:a]atrim=0:{c},asetpts=PTS-STARTPTS,{A},afade=t=out:st={c-0.12}:d=0.12[a0]"]
for i, (a, b) in enumerate(s["clips"]):
    d = b - a
    f.append(f"[1:v]trim={a}:{b},setpts=PTS-STARTPTS,{V},eq=saturation=0.22:contrast=1.08:brightness=0.02,noise=alls=14:allf=t,vignette=PI/3.6,fade=t=in:st=0:d=0.1:color=white,format=yuv420p[m{i}]")
    f.append(f"[1:a]atrim={a}:{b},asetpts=PTS-STARTPTS,{A},highpass=f=180,lowpass=f=4200,aecho=0.85:0.75:140|260:0.28|0.16,atrim=0:{d},afade=t=in:d=0.03,afade=t=out:st={d-0.08}:d=0.08[n{i}]")
dd = float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", s["diary"]]))
f += [f"[2:v]{V},setpts=PTS-STARTPTS[vd]", f"[3:a]{A},atrim=0:{dd},adelay={int(s['paper_at']*1000)}:all=1,apad,atrim=0:{dd},asetpts=PTS-STARTPTS[ad]",
      f"[0:v]trim={c},setpts=PTS-STARTPTS,{V}[v1]", f"[0:a]atrim={c},asetpts=PTS-STARTPTS,{A},afade=t=in:d=0.08[a1]"]
seq = "[v0][a0]" + "".join(f"[m{i}][n{i}]" for i in range(n)) + "[vd][ad][v1][a1]"
f.append(f"{seq}concat=n={n+3}:v=1:a=1[v][a]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", s["base"], "-i", s["prev"], "-i", s["diary"], "-i", s["paper"], "-filter_complex", ";".join(f),
                "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "17", "-preset", "fast", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", s["out"]], check=True)

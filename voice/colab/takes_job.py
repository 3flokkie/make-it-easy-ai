# beats.json (list of texts) × SEEDS takes with Qwen Thorsten, whisper large-v3 hears every take → out.zip: BB_S.wav + heard.json (text, words)
import time, json, os, shutil, gc, torch, numpy as np, soundfile as sf
os.makedirs("/content/out", exist_ok=True); B = json.load(open("/content/beats.json")); SEEDS = range(7, 13); T = time.time()
from qwen_tts import Qwen3TTSModel
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cuda:0", dtype=torch.bfloat16)
p = m.create_voice_clone_prompt(ref_audio="/content/ref_neutral.wav", ref_text=open("/content/ref_neutral.txt").read().strip()); print("load", round(time.time() - T), flush=True)
for s in SEEDS:
    torch.manual_seed(s); w, sr = m.generate_voice_clone(text=B, language=["German"] * len(B), voice_clone_prompt=p)
    for i, x in enumerate(w): sf.write(f"/content/out/{i:02d}_{s}.wav", x, sr)
    print("seed", s, round(time.time() - T), flush=True)
shutil.make_archive("/content/out", "zip", "/content/out"); print("takes zipped", flush=True)   # saved before anything else can fail
del m, p; gc.collect(); torch.cuda.empty_cache()
import ctypes, glob, site, librosa
for n in ("cublas/lib/libcublasLt.so.12", "cublas/lib/libcublas.so.12", "cudnn/lib/libcudnn*.so.9"):
    for d in site.getsitepackages():
        for f in sorted(glob.glob(f"{d}/nvidia/{n}")):
            try: ctypes.CDLL(f, mode=ctypes.RTLD_GLOBAL)
            except OSError as e: print("lib", str(e)[:120])
from faster_whisper import WhisperModel
try: M = WhisperModel("large-v3", device="cuda", compute_type="float16"); list(M.transcribe(np.zeros(16000, np.float32), language="de")[0])
except Exception as e: print("whisper on cpu:", str(e)[:200], flush=True); M = WhisperModel("medium", device="cpu", compute_type="int8")
H = {}
for f in sorted(x for x in os.listdir("/content/out") if x.endswith(".wav")):
    ss = list(M.transcribe(librosa.load("/content/out/" + f, sr=16000)[0], language="de", condition_on_previous_text=False, word_timestamps=True)[0]); H[f] = {"h": " ".join(q.text.strip() for q in ss), "w": [[w.word.strip(), round(w.start, 3), round(w.end, 3)] for q in ss for w in q.words]}
json.dump(H, open("/content/out/heard.json", "w"), ensure_ascii=False, indent=1); shutil.make_archive("/content/out", "zip", "/content/out"); print("all", round(time.time() - T), "s", flush=True)

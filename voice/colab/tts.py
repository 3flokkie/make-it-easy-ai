import time, json, zipfile, torch, soundfile as sf
t=time.time()
from qwen_tts import Qwen3TTSModel
m=Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base",device_map="cuda:0",dtype=torch.bfloat16)
print("load",round(time.time()-t),flush=True)
B=json.load(open("/content/beats.json")); rt=open("/content/ref_neutral.txt").read().strip()
p=m.create_voice_clone_prompt(ref_audio="/content/ref_neutral.wav",ref_text=rt)
z=zipfile.ZipFile("/content/out.zip","w")
def save(n,w,sr): sf.write("/content/"+n,w,sr); z.write("/content/"+n,n)
torch.manual_seed(7); t=time.time(); d=0
for i in range(4):
    w,sr=m.generate_voice_clone(text=B[i],language="German",voice_clone_prompt=p); d+=len(w[0])/sr; save(f"one_{i:02d}.wav",w[0],sr)
print("single: audio",round(d,1),"s in",round(time.time()-t,1),"s",flush=True)
torch.manual_seed(7); t=time.time(); d=0
for a in range(0,len(B),8):
    c=B[a:a+8]; w,sr=m.generate_voice_clone(text=c,language=["German"]*len(c),voice_clone_prompt=p)
    for j,x in enumerate(w): d+=len(x)/sr; save(f"batch_{a+j:02d}.wav",x,sr)
    print("batch",a,round(time.time()-t,1),flush=True)
print("batch: audio",round(d,1),"s in",round(time.time()-t,1),"s; vram",round(torch.cuda.max_memory_allocated()/1e9,1),flush=True)
z.close()

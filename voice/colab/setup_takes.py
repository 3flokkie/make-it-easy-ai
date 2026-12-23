import subprocess
r = subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; pip install -q -U qwen-tts faster-whisper nvidia-cublas-cu12 nvidia-cudnn-cu12 2>&1 | tail -3", shell=True, capture_output=True, text=True, timeout=500, stdin=subprocess.DEVNULL); print(r.stdout)

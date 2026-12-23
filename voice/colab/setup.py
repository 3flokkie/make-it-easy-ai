import subprocess
print(subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; pip install -q -U qwen-tts 2>&1 | tail -4", shell=True, capture_output=True, text=True).stdout)

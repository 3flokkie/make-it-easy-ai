# Runs on the Colab VM through go.sh: makes out.zip if the job failed or ran out of time.
import os, shutil
if not (os.path.exists("/content/out.zip") and os.path.exists("/content/job.rc")):
    os.makedirs("/content/out", exist_ok=True); shutil.make_archive("/content/out", "zip", "/content/out")
print("PACKED")

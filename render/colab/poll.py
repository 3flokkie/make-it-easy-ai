# Runs on the Colab VM through go.sh: state of the detached job.
import os
print("RC=" + open("/content/job.rc").read().strip() if os.path.exists("/content/job.rc") else "RUNNING")
print(open("/content/job.log").read()[-1500:] if os.path.exists("/content/job.log") else "")

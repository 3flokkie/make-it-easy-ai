# Runs on the Colab VM through go.sh: starts setup + job.py detached, so a dropped connection cannot kill it.
import subprocess
subprocess.Popen("cd /content && (python3 -u _setup.py && python3 -u job.py) > job.log 2>&1; echo $? > job.rc", shell=True, start_new_session=True)
print("JOB STARTED")

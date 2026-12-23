#!/bin/bash
# Render in Google Colab, nothing heavy on the Mac. go.sh <job dir>: uploads every file of the dir, runs job.py there, brings back out.zip. The VM is always stopped on exit.  SETUP=<abs path> swaps the setup step (voice/colab/setup_takes.py).
C=$HOME/.local/bin/colab; HERE="$(cd "$(dirname "$0")" && pwd)"; cd "$1" || exit 1; N=render$$; mkdir -p out
trap '$C stop -s $N; $C sessions; $C usage' EXIT
s(){ echo "[$(date +%T)] $*"; }
$C usage | head -1; ok=; for g in ${GPU:-L4 T4}; do s "new $g"; $C new -s $N --gpu $g && { ok=1; break; }; done; [ -n "$ok" ] || exit 1
for f in *; do [ -f "$f" ] && { $C upload -s $N "$f" "/content/$f" || exit 1; }; done
s setup; $C exec -s $N -f "${SETUP:-$HERE/setup.py}" --timeout 900 || exit 1
s job; $C exec -s $N -f job.py --timeout ${LIMIT:-1800}; R=$?   # a failed job still brings back what it has zipped so far
s download; $C download -s $N /content/out.zip out/out.zip && (cd out && unzip -oq out.zip); s done; exit $R

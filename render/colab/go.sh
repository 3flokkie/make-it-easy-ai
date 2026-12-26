#!/bin/bash
# Render in Google Colab, nothing heavy on the Mac. go.sh <job dir>: uploads every file of the dir, runs job.py there, brings back out.zip. The VM is always stopped on exit.  SETUP=<abs path> swaps the setup step (voice/colab/setup_takes.py).
# setup + job.py run detached on the VM and is polled with short, hard-limited calls (24.12: a dead client kept an idle L4 alive for 75 min). LIMIT = seconds for setup + job.
C=$HOME/.local/bin/colab; HERE="$(cd "$(dirname "$0")" && pwd)"; cd "$1" || exit 1; N=render$$; mkdir -p out
lim(){ perl -e 'alarm shift; exec @ARGV' "$@"; }
trap 'lim 120 $C stop -s $N; lim 60 $C sessions; lim 60 $C usage' EXIT
s(){ echo "[$(date +%T)] $*"; }
lim 60 $C usage | head -1; ok=; for g in ${GPU:-L4 T4}; do s "new $g"; lim 400 $C new -s $N --gpu $g && { ok=1; break; }; done; [ -n "$ok" ] || exit 1
for f in *; do [ -f "$f" ] && { for q in 1 2 3; do lim 900 $C upload -s $N "$f" "/content/$f" && break; s "upload $f: try $q failed"; [ $q = 3 ] && exit 1; sleep 5; done; }; done
lim 300 $C upload -s $N "${SETUP:-$HERE/setup.py}" /content/_setup.py || exit 1
s "setup + job"; lim 90 $C exec -s $N -f "$HERE/start.py" --timeout 60 | grep "JOB STARTED" || { s "job did not start"; exit 1; }
END=$(($(date +%s) + ${LIMIT:-1800})); R=124
while [ "$(date +%s)" -lt "$END" ]; do
  sleep 20; P=$(lim 90 $C exec -s $N -f "$HERE/poll.py" --timeout 60 2>/dev/null)
  case "$P" in *RC=*) R=$(echo "$P" | sed -n 's/.*RC=\([0-9]*\).*/\1/p' | head -1); break;; esac
done
echo "$P"; s "job exit $R (124 = time limit)"
lim 180 $C exec -s $N -f "$HERE/pack.py" --timeout 150   # partial results come back too
s download; lim 900 $C download -s $N /content/out.zip out/out.zip && (cd out && unzip -oq out.zip); s done; exit "$R"

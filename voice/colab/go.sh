#!/bin/bash
C=$HOME/.local/bin/colab; cd "$(dirname "$0")"
trap '$C stop -s voice; $C sessions; $C usage' EXIT
s(){ echo "[$(date +%T)] $*"; }
$C usage; s new; $C new -s voice --gpu ${GPU:-T4} || exit 1
for f in beats.json ref_neutral.wav ref_neutral.txt; do $C upload -s voice $f /content/$f || exit 1; done
s setup; $C exec -s voice -f setup.py --timeout 600 || exit 1
s tts; $C exec -s voice -f tts.py --timeout 900
s download; $C download -s voice /content/out.zip out/out.zip; s done

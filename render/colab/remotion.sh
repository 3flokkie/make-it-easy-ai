#!/bin/bash
# remotion.sh <entry.ts> <comp> <out.mp4 name> <job dir> <props.json|""> [public sub folder ...]
# Sends only the sources the entry really imports (esbuild metafile) + the public folders named; the VM installs Remotion, bundles and renders. 26.12: a ready bundle (4 MB) kept timing out on a 30 kB/s line, the sources are ~200 kB.
set -e; HERE="$(cd "$(dirname "$0")" && pwd)"; R="$(cd "$HERE/../../.." && pwd)"; E=$1; C=$2; O=$3; D=$4; P=$5; shift 5
rm -rf "$D"; mkdir -p "$D"; T=$(mktemp -d); cd "$R/video-engine"; npx esbuild "$E" --bundle --packages=external --metafile="$T/meta.json" --outfile="$T/x.js" --log-level=error
node -e "const fs=require('fs'),p=require('path');for(const f of Object.keys(JSON.parse(fs.readFileSync(process.argv[1])).inputs)){const o=p.join(process.argv[2],f);fs.mkdirSync(p.dirname(o),{recursive:true});fs.copyFileSync(f,o)}" "$T/meta.json" "$T/src"
for s in "$@"; do mkdir -p "$T/src/public/$(dirname "$s")"; cp -R "public/$s" "$T/src/public/$(dirname "$s")/"; done
tar cJf "$D/src.txz" -C "$T/src" .; rm -rf "$T"
node -e "const v=p=>require(p+'/package.json').version, fs=require('fs'); fs.writeFileSync(process.argv[1], JSON.stringify({entry:process.argv[2], comp:process.argv[3], out:process.argv[4], remotion:v('remotion'), react:v('react'), props: process.argv[5] ? JSON.parse(fs.readFileSync(process.argv[5])) : {}, frames: process.env.FRAMES || ''}))" "$D/job.json" "$E" "$C" "$O" "$P"
cp "$HERE/remotion_job.py" "$D/job.py"; ls -la "$D"; SETUP="$HERE/setup_remotion.py" bash "$HERE/go.sh" "$D"

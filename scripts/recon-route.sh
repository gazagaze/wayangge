#!/usr/bin/env bash
set -u
D=${1:-${WY_T:-/tmp/delen}}; cd "$D" || exit 1
[ -s all.txt ] || { echo "all.txt kosong"; exit 1; }
echo "[1/6] takeover"
git clone -q --depth 1 https://github.com/haccer/subjack /tmp/sj 2>/dev/null
~/go/bin/subjack -w all.txt -t 50 -timeout 30 -ssl -c /tmp/sj/fingerprints.json -v -o takeover.txt
echo "[2/6] params"
cat all.txt | waybackurls 2>/dev/null | grep -E '\?' | qsreplace 'FUZZ' | sort -u > params.txt; wc -l < params.txt
echo "[3/6] dalfox"
dalfox file params.txt --silence --worker 8 --delay 150 --deep-domxss -o dalfox.txt
echo "[4/6] crawl"
cat live.txt | hakrawler -d 2 -u -insecure > crawl.txt 2>/dev/null; wc -l < crawl.txt
echo "[5/6] ports"
sudo naabu -list live.txt -top-ports 1000 -rate 800 -silent -o ports.txt
echo "[6/6] nuclei chunk"
rm -f chunk_* n_chunk_*; split -l 6 live.txt chunk_
for f in chunk_*; do timeout -k 3 120 nuclei -l "$f" -silent -tags misconfig,exposure,cors,redirect -rl 50 -timeout 8 -o "n_$f.txt"; done
grep -h . n_chunk_*.txt 2>/dev/null | sort -u > nuclei.txt; wc -l < nuclei.txt

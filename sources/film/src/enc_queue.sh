#!/bin/bash
# finished pictures -> film files: src/enc_queue.sh [name=m1].  First the three formats without loss (out/mid, 1.5 GB, and the first picture of the loop as poster), then each one as VP9 and as H.264 (out/film_final), three at a time
cd /tmp/vedra/film; n=${1:-m1}; mkdir -p out
for f in p o l; do post/venv/bin/python -I src/encode.py pics=out/${n}_f fmt=$f codec=ffv1 poster=1 out=out/mid || exit 1; done
( echo "o vp9"; echo "p vp9"; echo "l vp9"; echo "o h264"; echo "p h264"; echo "l h264" ) | xargs -P 3 -L1 sh -c 'bash src/enc2.sh $0 $1 film_final'
echo "ENCODED $(date -u +%H:%M:%S)"

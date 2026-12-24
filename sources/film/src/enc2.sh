#!/bin/bash
# the final files from the lossless in-between files, two passes to a fixed weight: src/enc2.sh <p|o|l> <vp9|h264> <target folder in out/> [kbit/s] [speed]
F=/tmp/vedra/film; cd $F; f=$1; c=$2; O=out/$3; mkdir -p $O; K="-force_key_frames 0,4,8,12,16,20"; X="-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv"; I="-y -v error -i out/mid/mid_$f.mkv -an -pix_fmt yuv420p"; L=$O/log_${f}_$c
if [ $c = vp9 ]; then R=${4:-2250}; V="-c:v libvpx-vp9 -b:v ${R}k -maxrate $((R*17/10))k -crf 24 -row-mt 1 -threads 2 -tile-columns 2 -g 240 -auto-alt-ref 1 -lag-in-frames 25 -arnr-maxframes 7 -arnr-strength 4 $K"
  nice -n 9 ffmpeg $I $V -speed 4 -pass 1 -passlogfile $L -f null /dev/null && nice -n 9 ffmpeg $I $V -speed ${5:-2} -pass 2 -passlogfile $L $X $O/intro_$f.webm
else R=${4:-2350}; V="-c:v libx264 -preset ${5:-slow} -b:v ${R}k -maxrate $((R*17/10))k -bufsize $((R*3))k -profile:v high -level 4.2 -g 120 -sc_threshold 0 $K -threads 2 -x264-params aq-mode=3:aq-strength=0.8:deblock=-1,-1"
  nice -n 9 ffmpeg $I $V -pass 1 -passlogfile $L -f null /dev/null && nice -n 9 ffmpeg $I $V -pass 2 -passlogfile $L $X -movflags +faststart $O/intro_$f.mp4; fi
echo "$f $c exit $? $(ls -la $O/intro_$f.* | awk '{print $5,$9}' | tr '\n' ' ') $(date -u +%H:%M:%S)"

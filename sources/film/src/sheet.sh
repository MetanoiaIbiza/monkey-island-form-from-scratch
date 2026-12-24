#!/bin/bash
# sheet.sh out.jpg height pictures... : puts pictures side by side
o=$1; h=$2; shift 2; n=$#; a=(); f=""; for i in $(seq 0 $((n-1))); do a+=(-i "${@:$((i+1)):1}"); f+="[$i]scale=-2:$h,setsar=1[v$i];"; done; for i in $(seq 0 $((n-1))); do f+="[v$i]"; done; [ $n -gt 1 ] && f+="hstack=$n" || f+="copy"; ffmpeg -v error -y "${a[@]}" -filter_complex "$f" -q:v 2 "$o"

#!/bin/bash
# The intro film for the app, upright (p) and wide (l): android/film/make.sh <folder with intro_p.* and intro_l.*> [kbit per second]
# Takes the best films there are: loss-free ones from sources/film, or else the .mp4 files in game/media. Makes VP9 in two passes, 600 pictures (20 s), with a key picture at 0, 4, 8 and 12 seconds,
# and cuts there without computing anew, so that the page can start after the first piece (game/intro.js). Needs ffmpeg with libvpx-vp9.
set -e; FROM=$(realpath "$1"); RATE=${2:-2050}; cd "$(dirname "$0")"; W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
one() {
  local f=$1 in; in=$(ls "$FROM"/intro_"$f".mkv "$FROM"/intro_"$f".mp4 2> /dev/null | head -1); [ -n "$in" ] || { echo "intro_$f is missing"; return 1; }
  local I=(-y -v error -i "$in" -an -vf trim=end_frame=600,setpts=PTS-STARTPTS -pix_fmt yuv420p) V=(-c:v libvpx-vp9 -profile:v 0 -row-mt 1 -threads 2 -tile-columns 1 -g 480 -keyint_min 0 -auto-alt-ref 1 -lag-in-frames 25 -arnr-maxframes 7 -arnr-strength 4 -force_key_frames 0,4,8,12)
  ffmpeg "${I[@]}" "${V[@]}" -b:v "${RATE}k" -speed 4 -pass 1 -passlogfile "$W/$f" -f null /dev/null
  ffmpeg "${I[@]}" "${V[@]}" -b:v "${RATE}k" -maxrate "$((RATE * 2))k" -crf 20 -speed 1 -pass 2 -passlogfile "$W/$f" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv "$W/$f.webm"
  cut_up "$f" "$W/$f.webm"
}
cut_up() {      # shape, whole film
  local i n; for i in 0 1 2 3; do n=120; [ $i = 3 ] && n=240
    ffmpeg -y -v error -ss "$((4 * i)).002" -i "$2" -c copy -an -frames:v $n -avoid_negative_ts make_zero -cluster_time_limit 600 "intro_${1}_$i.webm"
    ffprobe -v error -select_streams v:0 -show_entries packet=pts_time,flags -of csv=p=0 "intro_${1}_$i.webm" | awk -F, -v n=$n -v f="intro_${1}_$i" 'NR==1 { if ($1 > .003 || $2 !~ /K/) bad = 1 } END { if (NR != n || bad) { print f ": badly cut, " NR " pictures"; exit 1 } }'
  done
}
if [ "$FROM" = "$(pwd)" ]; then echo "this folder is where the pieces go, not where the film comes from"; exit 1; fi
for f in p l; do one $f & jobs[${#jobs[@]}]=$!; done; for j in "${jobs[@]}"; do wait "$j"; done; du -ch intro_?_?.webm | tail -1

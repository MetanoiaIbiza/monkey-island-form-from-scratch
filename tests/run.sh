#!/bin/bash
# Runs the tests of the game. Lanes can run at the same time, each one starts its own small web server.
#   tests/run.sh <lane> [<lane> ...]      story-en  story-es  parts  screens  display  ground  spring  ruins  orchard  life  company  phone  film  film-sizes      (no lane: all of them, one after the other)
#   tests/run.sh job <job> [<job> ...]    single jobs, for example: tests/run.sh job p:en:1 t:names n:n_cats:es f:t_ways:skip
# Kinds of jobs:  p:<en|es>:<1..5>  a chapter of the story      q:<part>:<en|es>  a side quest      t:<part>  a part of the game      n:<file>:<arguments>  another script in game/      f:<file>:<arguments>  a script in page/
#   APK=/path/to/es-vedra.apk tests/run.sh <lane>      the game inside the finished Android app (first android/test/run.sh, not for the film lanes)
# Results: tests/out/<lane>.log, the full text of every job in tests/out/jobs/. The last line says how many jobs passed.
cd "$(dirname "$0")"; mkdir -p out/jobs; LIMIT=${LIMIT:-150}; export LIMIT
jobs() { case $1 in
  story-en) echo p:en:1 p:en:2 p:en:3 p:en:4 p:en:5 q:herbs:en q:paint:en q:fire:en q:race:en q:log:en q:live:en n:n_trip:play,en n:n_trip:touch,en n:n_trip:idle,en n:n_voices:en n:n_saves:en,story n:n_saves:en,end;;
  story-es) echo p:es:1 p:es:2 p:es:3 p:es:4 p:es:5 q:herbs:es q:paint:es q:fire:es q:race:es q:log:es q:live:es n:n_trip:skip,es n:n_trip:pause,es n:n_trip:again,es n:n_voices:es n:n_saves:es,walls n:n_light:en,rows n:n_light:es,old;;
  spring) for k in quest,en quest,es before,es walk,en; do echo n:n_spring:$k; done;;
  parts) echo t:sheet t:names t:paw t:goatA t:goatB t:chest t:saves t:savesLive t:lang t:reset t:storage t:cover:0 t:cover:1 t:cover:2 t:cover:3 t:cover:4 t:keys t:thumbs t:calm t:parts t:missing n:n_pictures:lost n:n_pictures:app t:gait n:n_scenes:cave,en n:n_scenes:end,es n:n_scenes:calm,en n:n_moves:en n:n_perf n:n_cats:en n:n_cats:es n:n_friend:en,walk n:n_friend:en,random n:n_friend:en,paws n:n_friend:es,paws n:n_friend:en,places n:n_friend:es,places n:n_friend:en,talks n:n_friend:en,words n:n_friend:es,words n:n_bagheera n:cove_keys n:n_course:en n:n_course:es n:n_plates:en n:n_plates:es n:n_timing n:n_rest;;
  screens) echo n:n_screens:360,640,en n:n_screens:360,640,es n:n_screens:390,844,en n:n_screens:390,844,es n:n_screens:430,932,es n:n_screens:844,390,en n:n_screens:844,390,es n:n_screens:1280,720,en;;
  display) for l in en es; do for k in phones small sideways tablets computer; do echo n:n_display:$k,$l; done; echo n:n_break:$l,a n:n_break:$l,b n:n_break:$l,cd; done; echo n:n_quiet;;
  ground) echo n:n_depth:en n:n_depth:es n:n_nature n:n_nature:plants n:n_tops n:n_park:jump,low n:n_park:roof n:n_park:tower,cliff n:n_park:sea n:n_park:dog,talk n:n_park:places n:n_park:touch n:n_tap:yard n:n_tap:0,4 n:n_tap:1,4 n:n_tap:2,4 n:n_tap:3,4 n:n_walls:decks,en,0,60 n:n_walls:decks,en,60 n:n_walls:taps,en,0,16 n:n_walls:camera,en,0,30 n:cove_walk n:n_edge:walk,0,2 n:n_edge:walk,1,2 n:n_edge:saves,0,2 n:n_edge:saves,1,2 n:n_cliffs:stick,0,2 n:n_cliffs:stick,1,2 n:n_cliffs:tap,0,3 n:n_cliffs:tap,1,3 n:n_cliffs:tap,2,3 n:n_pockets n:n_traps;;
  ruins) for l in en es; do for k in quest order walk; do echo n:n_ruins:$l,$k; done; done;;
  orchard) for l in en es; do echo n:n_orchard:$l,quest n:n_orchard:$l,late,walk,words; done;;
  life) for k in en,places es,flee,taps en,night,sound en,calm en,places,phone; do echo n:n_life:$k; done;;
  company) echo n:n_company:en,lines n:n_company:es,lines,lost n:n_company:en,wheel n:n_company:en,animals,drink,wall;;
  phone) echo n:n_app n:n_safe:crash n:n_safe:control n:n_safe:memory;;
  film) echo f:t_ways:skip,tap f:t_ways:keys,seen f:t_ways:first,slow f:t_ways:norange f:t_ways:nomse f:t_ways:refused,broken f:t_ways:storage,calm,quick,fail f:t_ways:lost,turn f:t_sound:tap f:t_sound:early f:t_sound:off f:t_sound:allowed f:t_sound:game f:t_pieces:webm f:t_pieces:mp4 f:t_seam:stream f:t_replay:en f:t_replay:es f:t_ways:never,late,away f:t_old:en f:t_old:es f:t_old:words;;
  film-sizes) for l in en es; do for i in 0 1 2 3 4 5 6 7 8; do echo f:t_sizes:$i,$i,$l; done; done;;
  *) return 1;; esac; }
lane() { local name=$1; shift; local L=out/$name.log ok=0 all=0; : > "$L"
  local port=$((8110 + RANDOM % 800)); while (exec 3<> /dev/tcp/127.0.0.1/$port) 2> /dev/null; do port=$((8110 + RANDOM % 800)); done      # never the server of somebody else: it would test another state of the game
  if [ -n "$APK" ]; then java -cp ../android/out/test io.github.metanoiaibiza.esvedra.Serve "$APK" $port > /dev/null 2>&1 & else node ../tools/serve.js ../game $port > /dev/null & fi; local srv=$!; trap "kill $srv 2>/dev/null" EXIT; export GAME=http://localhost:$port
  for t in "$@"; do IFS=: read -r k a b c <<< "$t"; local f x
    case $k in p) f=game/g_play.js; x="$a $b";; q) f=game/g_quests.js; x="$a $b";; t) f=game/g_tests.js; x="$a $b";; n) f=game/$a.js; x="${b//,/ }";; f) f=page/$a.js; [ "$a" = t_ways ] && x="$b" || x="${b//,/ }";; *) echo "unknown job $t"; all=$((all + 1)); continue;; esac
    local o="out/jobs/${t//[:,]/_}.txt"; ./slot timeout -k 5 $((LIMIT + 5)) node $f $x > "$o" 2>&1; local e=$?; all=$((all + 1))
    if [ $e = 0 ] && grep -q PASSED "$o" && ! grep -q FAILED "$o"; then ok=$((ok + 1)); else echo "FAILED $t (exit $e)" >> "$L"; fi; { echo "--- $t"; grep -E "FAIL|PASSED|BROWSER|NOT RUN|Error" "$o" | cut -c1-900; } >> "$L"
  done; kill $srv 2>/dev/null; echo "$name: $ok of $all jobs passed" | tee -a "$L"; [ $ok = $all ]; }
if [ "$1" = job ]; then shift; lane single "$@"; exit $?; fi
[ $# = 0 ] && set -- story-en story-es parts screens display ground spring ruins orchard life company phone film film-sizes; r=0
for l in "$@"; do list=$(jobs "$l") || { echo "unknown lane: $l"; r=1; continue; }; lane "$l" $list || r=1; done; exit $r

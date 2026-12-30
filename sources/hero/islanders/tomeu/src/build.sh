#!/bin/bash
# build.sh [from] : everything from the base body to the finished files in out/, in the right order. about 40 minutes; "from" = name of the step to start with
cd "$(dirname "$0")/.." || exit 1; mkdir -p wip tex out; R=src/run.sh; on=${1:+0}; on=${on:-1}
step(){ [ "$1" = "$from" ] && on=1; shift; [ $on = 1 ] || return 0; echo "== $*"; "$@" || { echo "stopped at: $*"; exit 1; }; }
from=$1
step body      $R b  body.py
step loops     $R n  loops.py
step rings     $R n  rings.py
step rest      $R n  restface.py
step shapes    $R n  shapes.py
step skinmesh  $R n  skinmesh.py
step skin      $R fs skin.py
step tone      $R n  skintone.py
step hairtex   $R f  tex_hair.py
step eyes      $R n  eyes_part.py
step mouth     $R n  mouth_part.py
step w_trousers $R ns w_trousers.py
step w_shirt   $R ns w_shirt.py
step w_vest    $R ns w_vest.py
step w_cap     $R ns w_cap.py
step vest      $R n  garments.py vest
step garments0 $R n  garments.py shirt trousers cap          # first round: the sash is wound round shirt and trousers and pushes the vest out, then the shirt is laid under that vest
step props     $R n  props.py
step garments  $R n  garments.py shirt trousers cap
step props2    $R n  props.py
step hairs     $R n  hairs.py
step acts      $R n  acts.py
step hide      $R ns hide.py
step skinpart  $R n  skin_part.py
step atlas     $R n  atlas.py
step skinao    $R n  skin_ao.py clothes hair
step cloth     $R ns tex_cloth.py
step skin2     $R fs skin.py
step tone2     $R n  skintone.py
step hairs2    $R n  hairs.py
step skinpart2 $R n  skin_part.py
step unseen    $R n  unseen.py least=18
step phone     $R n  hairs.py lo=1
step phone2    $R n  mouth_part.py lo=1
step phone3    $R n  skin_part.py head=1900 arm=370 out=_m
step phone4    $R n  lowpoly.py clothes=3340 cap=800 round=200 eyes=280
step phone5    $R n  unseen.py lo=1 least=22
step assemble  $R n  assemble.py both
echo "ready: out/"

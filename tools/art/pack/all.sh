#!/bin/zsh
# Puts everything the studios have made into the game: tools/art/pack/all.sh [world] [ui]
#
# The studios (tools/art/giant, land, props and ui/kit) leave their pictures in full size in .work/art/full and .work/ui/kit/parts. The game gets them a little smaller and many
# to a sheet, so that a whole hall full of things is drawn in a few steps. The scales are what a 4K screen can show and no more. The terrain (tools/art/fabric) goes straight to the game.
# PYTHON=/path/to/python needs numpy, scipy and Pillow.
set -eu; R=${0:A:h:h:h:h}; cd $R; PY=(${PYTHON:-python3} -I); F=${HILLS_ART:-.work/art/full}; K=${HILLS_PARTS:-.work/ui/kit/parts}; A=${HILLS_TO:-game/Assets/Resources/Art}
S=tools/art/pack/sheet.py; [ $# -eq 0 ] && set -- world ui

world() {
  mkdir -p $A/pack $A/giant $A/land
  for n in giant_awake giant_numb; do $PY tools/art/pack/fit.py $F/giant/$n.png $A/giant/$n.png 4096 1024; done
  cp $F/giant/mountains_asleep.png $A/giant/; cp $F/land/hills_*.png $A/land/
  $PY $S $A/pack/props $F/props --size --not "getup,button*,tag,signpost,hem_*,spring" --edge "zip_*,xstitch,loose" \
    --scale ".9,teapot=.8,lamp=.8,toaster=.8,pancakes=.8,cloche=.8,toast_stack=.8,tin*=.8,book=.8,bowl=.8,scissors=.8,needle=.8,pins_*=1,zip_*=1,xstitch=1,loose=1,spring_*=1,cup=1,pull=1,pillow_*=.9"
  $PY $S $A/pack/sky $F/land --size --only "cloud_*,clock_*,sheep_jump" --scale ".6,clock_moon=.75,clock_bells=.75,clock_hour=.75,clock_minute=.75"
  $PY $S $A/pack/scene $F/giant $F/props --size --only "hand_slam,hand_grip_*" --scale 1
  $PY $S $A/pack/end $F/giant $F/props --size --only "face_awake,face_blank,face_smile,giant_standing,hand_open,getup" --scale .78
}

ui() {      # --shade: the soft shadow a piece throws on whatever is behind it is a picture of its own
  mkdir -p $A/ui
  $PY $S $A/ui/kit $K --not "num_*,lab_*,zip_0,zip_10,zip_35,zip_40,zip_74,zip_100,zip_part*,slide_*,sash,oi_top*,oi_dot*,oi_ring*,oi_eye,let_*,letb_*,re,re_loud,dream,zed_*,oi_air,oi_left,reflex_b,reflex_quick,logo_*,head_*,event_*,thumb_*,row_*,panel,oi_cheek,stool_*,tag,tag_wide,tag_big,tab_gold,start_tape*,race_tape,sign_focus,try_*,getup,drawn_gold,number_*,seat_fort_flat,seat_tin_slack,pad_*,key,key_*,mouse_click,tab_on,tab_off,pointer" --scale ".8,seat_*=.72,hoop=1,name_*=.75" --shade '*'
  $PY $S $A/ui/menu $K --only "logo_snoring,logo_line,panel,row_on,row_off,row_band,event_ribbon,thumb_left,thumb_right,thumb_jump,thumb_pause,thumb_start,thumb_plain,tab_on,tab_off,pad_body,pad_asleep,pad_awake" --scale '.6,logo_snoring=.56,logo_line=.66,panel=.42,event_ribbon=.42,pad_body=.58' --shade '*'
  $PY $S $A/ui/keys $K --only "key,key_down,key_wide,key_wide_down,key_arrow,pad_*,mouse_click,label,ribbon" --not "pad_body,pad_asleep,pad_awake" --scale .68 --shade "pad_*,key*,mouse_click,label,ribbon"
  $PY $S $A/ui/num $K --only 'num_gold_*,num_cream_*,num_back_*' --scale .80 --shade 'num_back_*'
  $PY $S $A/ui/letters $K --only "let_*,letb_*" --scale .65 --shade "letb_*"
  $PY $S $A/ui/hero $K --only "oi_top*,oi_dot*,oi_ring*,oi_eye,oi_cheek,re,re_loud,dream,zed_*"
}

for what in "$@"; do $what; done

#!/bin/bash
# Özet için: bölüm seslerini üret, sonra kesitleri çiz.
cd "$(dirname "$0")"
K=..
log(){ echo "$(date +%H:%M:%S) $*"; }
for n in 4 5 6 7 8 9 10 11 12 13; do
  [ -f $K/kayra$n/render/audio.wav ] || { (cd $K/kayra$n && python3 ses_bolum.py >/dev/null 2>&1); log "ses B$n $?"; }
done
[ -f $K/kayra2/render/audio.wav ] || { (cd $K/kayra2 && python3 audio_ep2.py >/dev/null 2>&1); log "ses B2 $?"; }
[ -f $K/kayra3/render/audio.wav ] || { (cd $K/kayra3 && python3 audio_ep3.py >/dev/null 2>&1); log "ses B3 $?"; }
while read id tur d t0 t1; do
  [ -z "$id" ] && continue
  [ -f parca/$id.mp4 ] && continue
  if [ "$tur" = vid ]; then
    ffmpeg -v error -y -ss $t0 -to $t1 -i $K/kayra/render5/video.mp4 -c:v libx264 -crf 14 -preset fast -an parca/$id.mp4 < /dev/null
  else
    python3 cek.py $tur $K/$d $t0 $t1 parca/$id.tmp.mp4 < /dev/null >/dev/null 2>parca/$id.err && mv parca/$id.tmp.mp4 parca/$id.mp4
  fi
  log "kesit $id $?"
done < kesitler.txt
log BITTI

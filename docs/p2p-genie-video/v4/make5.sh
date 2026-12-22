#!/bin/bash
# usage: make.sh <vo_dir> <tag>   -> p2p-genie-golive-v4-<tag>.mp4
set -e; VO=$1; TAG=$2; H=p2p-v5-$TAG.html; FR=fr_$TAG
python3 build5.py $VO $H
DUR=$(python3 -c "import json;print(json.load(open('$H.timing.json'))['dur'])")
N=$(python3 -c "print(int($DUR*30))")
rm -rf $FR; mkdir -p $FR; Q=$(( (N+3)/4 ))
for w in 0 1 2 3; do a=$((w*Q)); b=$(( (w+1)*Q<N ? (w+1)*Q : N )); node render.js frames $FR $a $b $H & done; wait
# music bed at the video length
sed "s/DUR=84.0/DUR=$DUR/" music.py > music_$TAG.py && python3 music_$TAG.py && mv music_raw.wav music_$TAG.wav
# voice: place each line at its start, master, then duck the bed under it
python3 - <<P
import json,subprocess
t=json.load(open('$H.timing.json'))['starts']; n=len(t)
ins=sum([['-i',f'$VO/l{i+1:02d}.wav'] for i in range(n)],[])
fc=';'.join(f'[{i}:a]aresample=44100,adelay={int(s*1000)}|{int(s*1000)}[v{i}]' for i,s in enumerate(t))
fc+=';'+''.join(f'[v{i}]' for i in range(n))+f'amix=inputs={n}:normalize=0,apad=whole_dur=$DUR,highpass=f=70,equalizer=f=250:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=2,deesser=i=0.35,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=150:makeup=2,atrim=0:$DUR[vo]'
subprocess.run(['ffmpeg','-loglevel','error','-y',*ins,'-filter_complex',fc,'-map','[vo]','-ac','2','voice_$TAG.wav'],check=True)
P
ffmpeg -loglevel error -y -i voice_$TAG.wav -i music_$TAG.wav -filter_complex \
 "[1:a]volume=0.11[m];[0:a]asplit[v1][v2];[m][v2]sidechaincompress=threshold=0.03:ratio=5:attack=40:release=500[md];[v1][md]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=9[out]" \
 -map "[out]" -ar 48000 audio_$TAG.wav
ffmpeg -loglevel error -y -framerate 30 -i $FR/f_%05d.jpg -i audio_$TAG.wav -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart p2p-genie-golive-v5-$TAG.mp4
echo done $TAG $DUR

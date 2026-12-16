import numpy as np, soundfile as sf
sr=44100; DUR=84.0; n=int(sr*DUR); t=np.arange(n)/sr
def f(m): return 440*2**((m-69)/12)
# progression (MIDI), 4s per chord: Fmaj7 C/E Am7 G
prog=[[53,57,60,64],[52,55,60,64],[57,60,64,67],[55,59,62,67]]
pad=np.zeros(n); arp=np.zeros(n); bass=np.zeros(n)
cl=4.0
for k in range(int(DUR/cl)+1):
    ch=prog[k%4]; s0=k*cl
    i0=int(s0*sr); i1=min(n,int((s0+cl+1.5)*sr))
    if i0>=n: break
    tt=t[i0:i1]-s0
    env=np.clip(tt/1.2,0,1)*np.clip((cl+1.5-tt)/1.5,0,1)
    for m in ch:
        fr=f(m)
        pad[i0:i1]+=env*(np.sin(2*np.pi*fr*tt)+0.3*np.sin(2*np.pi*fr*1.003*tt)+0.12*np.sin(2*np.pi*2*fr*tt))
    bass[i0:i1]+=env*np.sin(2*np.pi*f(ch[0]-12)*tt)
    for j in range(8):   # soft 8th-note arpeggio
        a0=s0+j*0.5; ia=int(a0*sr); ib=min(n,ia+int(0.9*sr))
        if ia>=n: break
        ta=t[ia:ib]-a0; m=ch[[0,1,2,3,2,1,2,3][j]]+12
        arp[ia:ib]+=np.exp(-ta*5)*np.sin(2*np.pi*f(m)*ta)*(1-np.exp(-ta*200))
mix=0.18*pad/4+0.10*arp+0.16*bass
fade=np.clip(t/2.5,0,1)*np.clip((DUR-t)/3.0,0,1)
mix*=fade; mix/=np.max(np.abs(mix))*1.1
st=np.stack([mix,np.roll(mix,int(0.012*sr))],1)
sf.write('music_raw.wav',st,sr)

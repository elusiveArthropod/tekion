# Kokoro TTS with pause control: generate a whole line (keeps natural prosody), then
# shorten every internal pause Kokoro inserts (it leaves 0.3-0.65 s at commas, which sounds broken).
import sys, json, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
tts, out, script, voice = sys.argv[1:5]
speed = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
K = Kokoro(tts+'/kokoro-v1.0.onnx', tts+'/voices-v1.0.bin')
v = sum(float(w)*K.get_voice_style(n) for n, w in (p.split(':') for p in voice.split('+')))
COMMA, STOP, EDGE = 0.13, 0.30, 0.03
def segments(a, sr, thr_db=-38, min_gap=0.12):
    hop = int(0.01*sr); e = np.array([np.sqrt(np.mean(a[i:i+hop]**2)) for i in range(0, len(a)-hop, hop)])
    db = 20*np.log10(e+1e-9); ref = np.percentile(db, 95); sil = db < ref + thr_db
    segs, s = [], None
    for i, q in enumerate(sil):
        if not q and s is None: s = i
        if q and s is not None: segs.append([s, i]); s = None
    if s is not None: segs.append([s, len(sil)])
    merged = [segs[0]]
    for a0, a1 in segs[1:]:
        if (a0 - merged[-1][1])*0.01 < min_gap: merged[-1][1] = a1
        else: merged.append([a0, a1])
    return [(x*hop, y*hop) for x, y in merged]
meta = []
for i, t in enumerate([l.strip() for l in open(script) if l.strip()], 1):
    import re
    sents = re.split(r'(?<=[.!?])\s+(?=[A-Z])', t)
    a, segs, sr = [], [], 24000
    for j, st in enumerate(sents):
        b, sr = K.create(st, voice=v, speed=speed, lang='en-us')
        off = sum(len(x) for x in a)
        ss = [(x+off, y+off) for x, y in segments(b, sr)]
        if j: ss[0] = (ss[0][0], ss[0][1]); ss = [('S',)] + ss
        segs += ss; a.append(b)
    a = np.concatenate(a)
    # pauses after a sentence end get STOP, others COMMA; find sentence ends by counting punctuation
    parts, times, cur = [np.zeros(int(EDGE*sr))], [], EDGE
    gaps_after = []
    clean = []
    for x in segs:
        if x == ('S',): gaps_after[-1] = 'S'
        else: clean.append(x); gaps_after.append(None)
    segs = clean
    for k, (s0, s1) in enumerate(segs):
        s0 = max(0, s0-int(0.02*sr)); s1 = min(len(a), s1+int(0.04*sr))
        seg = a[s0:s1].copy(); f = int(0.008*sr); seg[:f] *= np.linspace(0,1,f); seg[-f:] *= np.linspace(1,0,f)
        parts.append(seg); times.append([round(cur,3), round(cur+len(seg)/sr,3)]); cur += len(seg)/sr
        if k < len(segs)-1:
            orig = (segs[k+1][0]-segs[k][1])/sr
            g = STOP if gaps_after[k] == 'S' else min(orig, COMMA)
            parts.append(np.zeros(int(g*sr))); cur += g
    parts.append(np.zeros(int(EDGE*sr)))
    y = np.concatenate(parts).astype(np.float32)
    sf.write(f'{out}/l{i:02d}.wav', y, sr)
    meta.append({'text': t, 'dur': round(len(y)/sr,3), 'segs': times, 'raw': round(len(a)/sr,2)})
    print(f'l{i:02d} raw {len(a)/sr:.2f}s -> {len(y)/sr:.2f}s  segs {len(segs)}')
json.dump(meta, open(f'{out}/meta.json','w'), indent=1)

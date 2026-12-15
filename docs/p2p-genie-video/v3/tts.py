import sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
d, out, script = sys.argv[1], sys.argv[2], sys.argv[3]
K = Kokoro(d+'/kokoro-v1.0.onnx', d+'/voices-v1.0.bin')
v = 0.7*K.get_voice_style('af_heart') + 0.3*K.get_voice_style('af_bella')
for i, t in enumerate([l.strip() for l in open(script) if l.strip()], 1):
    a, sr = K.create(t, voice=v, speed=0.94, lang='en-us')
    sf.write(f'{out}/l{i:02d}.wav', a, sr)
    print(f'l{i:02d} {len(a)/sr:.2f}s')

import sys, soundfile as sf
from kokoro_onnx import Kokoro
K = Kokoro(sys.argv[1] + '/kokoro-v1.0.onnx', sys.argv[1] + '/voices-v1.0.bin')
voice, speed, out = sys.argv[2], float(sys.argv[3]), sys.argv[4]
lines = [l.strip() for l in open(sys.argv[5]) if l.strip()]
for i, t in enumerate(lines, 1):
    a, sr = K.create(t, voice=voice, speed=speed, lang='en-us')
    sf.write(f'{out}/l{i}.wav', a, sr)
    print(f'l{i} {len(a)/sr:.2f}s {t}')

# P2P Genie go-live video

- `p2p-genie-golive-voiceover.mp4`: 60s, 1080p, voiceover + captions (final)
- `p2p-genie-golive.mp4`: earlier 56s captions-only cut
- `p2p.html`: animation source (CSS animations, seeked per frame)
- `render.js`: `node render.js all <dir>` renders 1800 frames at 30fps
- `voiceover.wav`: narration track (Piper TTS, voice en_US-ryan-high, offline)

Encode: `ffmpeg -framerate 30 -i <dir>/f_%05d.png -i voiceover.wav -c:v libx264 -pix_fmt yuv420p -crf 20 -c:a aac -shortest out.mp4`
Slack screens use demo data (Acme Cloud Svcs, invoice 2400187), not client records.

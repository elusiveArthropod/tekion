# P2P Genie go-live video

- `p2p-genie-golive-voiceover.mp4`: 60s, 1080p, voiceover + captions (final)
- `p2p-genie-golive.mp4`: earlier 56s captions-only cut
- `p2p.html`: animation source (CSS animations, seeked per frame)
- `render.js`: `node render.js all <dir>` renders 1800 frames at 30fps
- `voiceover.wav`: narration track (Piper TTS, voice en_US-ryan-high, offline)

Encode: `ffmpeg -framerate 30 -i <dir>/f_%05d.png -i voiceover.wav -c:v libx264 -pix_fmt yuv420p -crf 20 -c:a aac -shortest out.mp4`
Slack screens use demo data (Acme Cloud Svcs, invoice 2400187), not client records.

## v2 (`p2p-genie-golive-v2.mp4`, 63.5s)
- Voice: Kokoro-82M ONNX (`af_heart`), offline. `gen.py <model_dir> af_heart 1.0 <out_dir> voiceover-v2-script.txt`
- Slack scene uses the real PROD answer (Nov 20, invoice 562946698). The agent's progress line
  "Now let me fetch the approval log details for this bill." was cropped out of `slack_a.png`.
- Ticket numbers: 23/day (last 3 months, from Finance); ~500/month and ~1,500/3 months assume working days.
- Build: `python3 build3.py` -> `p2p3.html`; `node render3.js all <dir>`; mux with `voiceover-v2.wav`.

## v2 light (`p2p-genie-golive-v2-light.mp4`)
Same timeline and voice as v2; `light.css` appended to `p2p3.html` -> `p2p3l.html`, rendered with `render3l.js`. Slack windows stay dark (real screenshot is dark mode).

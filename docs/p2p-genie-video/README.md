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

## v3 (`p2p-genie-golive-v3.mp4`, 84s, 1080p30) – enterprise remake
- One design system: Inter / Inter Display only, slate + one indigo accent, Lucide line icons (stroke 1.75), same card/radius/shadow everywhere, lower-third captions.
- Slack screens rebuilt in HTML (not screenshots) so every bot name is **P2P Genie** with its PROD icon. Content is real PROD-format answers: Twilio last-3-invoices, Moana Roundhouse last payment, the Yes/No → Continue / Raise To Finance Team flow, and the escalation in #p2p-ap-team-feedback with the transcript thread.
- Voice: Kokoro-82M, 70% af_heart + 30% af_bella blend, speed 0.94, one sentence per clip, mastered (HPF 75 Hz, -2 dB @250, +2.5 dB @3.5 kHz, de-esser, 3:1 compression), soft synthesized music bed ducked under the voice (~12 dB below), loudnorm -16 LUFS.
- Rebuild: `python3 v3/tts.py <kokoro_dir> v3/vo v3/script.txt` → `bash v3/mixvo.sh` → music + mix (see v3/music.py) → `python3 v3/build.py` → `node v3/render.js all <dir> 0 2520` → ffmpeg mux.
- Real names and emails appear (Jay Rathod, AP team). Blur them before sharing outside Tekion.

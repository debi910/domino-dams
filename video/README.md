# Demo video

`domino-demo.mp4` (1:52, 1920x1080) is built from these sources; the rendered MP4 is not committed.

- Voice: Kokoro-82M v1.0 (Apache-2.0), voice `am_michael`, run locally; script in `narration.json`, audio in `voice/`.
- 3D scenes (three.js 0.170, MIT): `scenes/valley.html` (Twelve Mile Creek cascade, stylized: terrain, trees and houses are not to scale), `scenes/nation.html` (every NID dam, every river link and the 608 flags from `app/data`), `scenes/agent.html` (question and answer from `examples/agent_session.md`), `scenes/close.html` (held-out AUC from the README table).
- `scenes/frames.js` renders a scene frame by frame with Playwright; `scenes/rec_app.js` screen-records the real app (`?lite`) over CDP.
- `build.py` + `plan.json` cut, concatenate and mix; `timeline.json` is the resulting edit; `domino-demo.en.srt` the captions.

Scenes need `three.module.js` (npm `three@0.170.0`, `build/`) and `nation.json` (made from `app/data/states/*.json`) beside them; serve the folder over HTTP.

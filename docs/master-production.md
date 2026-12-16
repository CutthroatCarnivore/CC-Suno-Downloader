# Master production toolkit

The portable tools orchestrate the existing creative and charting workflows without replacing their engines. Install the 14 master workflow skills alongside the existing creative and charting skills. Every operation takes explicit JSON input; use the owner-approved private data root, never commit real inputs, outputs, credentials or media.

```sh
python3 production_tools.py route examples/studio/route.json --out route-report.json
python3 production_tools.py lyrics examples/studio/lyric-review.json --out lyric-report.json
python3 media_prep.py lrc-to-srt official.lrc lyrics.srt --duration 180
python3 media_prep.py clip recording.mp4 vertical.mp4 --start 10 --end 25
```

production_tools.py exposes route, lyrics, takes, art-review, highlights, release, audit, feedback and verify. Inputs are respectively task/workers/heavy; lyrics/cliches; takes; plan/checks; events/duration/limit; manifest/root; records; receipts; root/files. See function signatures and synthetic tests for contracts. No provider credentials, live publishing, image detection or automatic music generation. The take ranking requires explicit evidence and ratings for each criterion, not invented voice or hook measurements. Art review requires a human or vision-model receipt. The media command requires FFmpeg/FFprobe and writes new files, retains full frame, and converts official line-level cues without fabricating words. Clip rendering needs explicit real timestamps. Genre presets are editable starting points, not automatically applied settings.

Use creative_plan.py and creative_bundle.py for private reference selection and local bundles. Actual provider attachments need an authorized supported provider interface. Use chart_queue.py and existing native adapters for staged charts. Full native-cache qualification, cloud execution, automatic playtest learning and multi-platform game builds are separate runtime tests, not established by this toolkit.

Run all tests before publishing. Check the exact commit and CI result; publish only portable source, docs, tests and synthetic examples. Never publish personal photos or private job receipts.

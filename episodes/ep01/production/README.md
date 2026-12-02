# Episode 1 local production renderer

`render_ep01_complete.js` builds a 78-second, portrait MP4 from `episodes/ep01/episode.json`. It renders original vector character rigs and animated scenes in Edge or Chrome, uses the existing study illustration as the study background, captions timed dialogue, and assembles a generated music bed and speech.

## Local requirements

- Node.js and the repository's installed `playwright` package.
- Microsoft Edge or Google Chrome.
- FFmpeg and ffprobe on `PATH`.
- Windows `Microsoft Zira Desktop` speech voice through System.Speech.

From the repository root, run:

```powershell
node .\episodes\ep01\production\render_ep01_complete.js
```

An optional first argument selects the output MP4 path. The default output is `output/THE_LAST_LEDGER_Episode_1.mp4`.

## Production notes

- The current voices use one offline Windows voice with role-specific pitch and rate settings. The mix is voiced and audible, but it is not a natural multi-actor recording.
- The study background uses the repository's existing source illustration. The hospital and living-room backgrounds and all character rigs are drawn in the renderer; they are stylized 2D production art.
- Dialogue mouth movement follows the script's speaker and timing. Character motion is limited to body gestures, entrances, and story props; it is not phoneme-level lip sync.
- The layered Richard puppet reconstructions and saved Krita document remain untouched and unapproved.
- The renderer checks MP4 dimensions, frame rate, duration, and the presence of stereo audio before reporting success.

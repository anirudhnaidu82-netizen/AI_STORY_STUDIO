# The Only Competent Man

A separate fantasy comedy series inside AI Story Studio. This first vertical short, **The Warning Bell**, follows Arjun as he lands in a kingdom whose residents are about to ring a clearly labelled “DO NOT RING” bell beside a sleeping dragon.

## Production path

The project uses HyperFrames 0.10.10, licensed under Apache 2.0, for seekable HTML/SVG/GSAP animation, browser capture and MP4 rendering. The existing AI Story Studio API and THE LAST LEDGER episode remain separate and unchanged.

- Output composition: 1080 × 1920, 30 fps, 35 seconds.
- Dialogue: local Windows System.Speech / Microsoft Zira Desktop, with pitch and pace variants for the characters. Captions track every line.
- Music: “Amazing Plan” by Kevin MacLeod, CC BY 4.0; put the supplied `PUBLISHING_CREDITS.txt` text in the YouTube/Instagram description.
- Effects: “Ghost wind” and “Ding” from Slap Alert, CC0.
- Assets: original vector artwork made for this series. No source illustration or character from THE LAST LEDGER is reused.
- Compute: local Chrome and FFmpeg; CPU rendering. No GPU, account sign-in, subscription or cloud render required.

## Render locally on Windows

Requirements: Node.js 24+, Chrome, FFmpeg/ffprobe on `PATH`, Windows System.Speech with the “Microsoft Zira Desktop” voice. Install the project dependencies only if you want to use its npm scripts; HyperFrames itself can run through `npx`.

```powershell
cd episodes\The-Only-Competent-Man
npm.cmd run prepare:audio
npx hyperframes@0.10.10 check --json
npx hyperframes@0.10.10 snapshot --review
npx hyperframes@0.10.10 render --fps 30 --quality delivery --output renders\The_Only_Competent_Man_Ep01_The_Warning_Bell.mp4
```

`index.html` holds the master soundtrack and audio lanes. `compositions/episode1.html` contains the illustrated world, character poses, captions and seekable animation. The music and CC0 effects are retained in `assets/audio/`; Windows dialogue WAVs can be rebuilt with `prepare:audio`.

For a new story, review `STORYLINES.md` and update `SPEC.md` before changing the composition. The published track credit is in `PUBLISHING_CREDITS.txt`.

## Current production limit

This is a short proof-of-production, not a full episode. The character artwork and acting are original vector animation. Dialogue is a single local Windows synthetic voice with pitch/rate changes rather than recorded multi-actor performance; the mouth motion is timed to each line, not phoneme-level lip sync. A more natural multi-voice performance and longer episode remain follow-up production work.

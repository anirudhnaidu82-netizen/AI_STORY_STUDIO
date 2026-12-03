# Episode 1 production review

## Creative calls

Built **The Warning Bell** as the first short because it introduces Arjun, the kingdom's comic logic and the dragon in one self-contained setup. The Royal Queue and The Heroic Spoon remain unused story options.

The short uses original vector characters, a bright storybook village, a single continuous setting, timed dialogue captions, simple arm and mouth acting, a portal arrival, a warning bell impact, camera pushes and a title card. It is a 35-second opening short, not a full-length episode.

## What was checked

- HyperFrames 0.10.10 check: no runtime, layout, contrast, audio or craft errors/warnings; one non-blocking lint advisory remains because the short has eight timed elements in one scene.
- Reviewed beat, seam and 360-pixel phone sheets after final edits. Captions remain inside the vertical frame and the last line moves below the title-card subtitle.
- Verified the exported MP4 with ffprobe: 1080 × 1920, 30 fps, 35 seconds, H.264 video and stereo AAC audio at 48 kHz.
- HyperFrames audio analysis found signal throughout the mix and no warnings. The sound was measured, not auditioned by a person.

## Weakest shot and next improvement

The group shot when the dragon wakes is crowded: the dragon head, bell sign, villagers and dialogue card compete for attention. A closer reaction shot and a cut to the sign would clarify the gag. The character performance is simple vector motion and the dialogue uses one local Windows voice with pitch/rate changes; more time should go toward distinct natural voices, richer facial acting and phoneme-aware lip sync.

## Kept warning

The lint advisory `timeline_track_too_dense` is retained for this short. Its eight timed elements form one readable scene and the measured timeline passes all blocking checks. Splitting them into separate sub-compositions would make this first compact short harder to revise without improving the delivered picture.

# Phase 6 Episode 1 asset inventory

Inventory checked against `workspace/`, `output/`, the local SQLite story records, project documentation, and the definitive Episode 1 script supplied on 2026-11-30. The live structured inventory is in `episodes/ep01/episode.json` and `GET /api/production/ep01` reads actual image headers at request time.

## Characters

| Character | Age | Image / sprite assets | Readiness |
|---|---:|---|---|
| Richard Hayes | 58 | None found | Missing reference, transparent cutout and animation sheet |
| Ethan Hayes | 25 | None found | Missing reference, transparent cutout and animation sheet |
| Daniel Hayes | 31 | None found | Missing reference, transparent cutout and animation sheet |
| Victoria Hayes | 54 | None found | Missing reference, transparent cutout and animation sheet |
| Claire Bennett | 24 | None found | Missing series reference, transparent cutout and animation sheet; does not appear in Episode 1 |

## Locations, props and audio

Episode 1 uses the private study, hospital room and living room. No matching background files were found for those locations. A fourth recurring series location remains unnamed and marked TBD. No prop or audio files were found; `workspace/assets/audio/` is empty. The brass key, leather ledger, warehouse-fire photograph, folded document and torn ledger page are recorded as required props with missing-asset status.

`workspace/assets/images/village_sunset.png` is the only existing image: PNG, 1672 × 941, RGB color type (opaque, no alpha). It is catalogued as an unassigned reference. It is not a character sheet or sprite sheet, and its connection to THE LAST LEDGER is unconfirmed.

## Existing rendered videos

| File | Size | Format | Episode 1 attribution |
|---|---:|---|---|
| `workspace/renders/chapter_2_5f4a1060403d47e5b75501580f6452da.mp4` | 1,240,103 bytes | MP4 | Unconfirmed; retained |
| `workspace/renders/first_test.mp4` | 27,734 bytes | MP4 | Unconfirmed; retained |
| `workspace/renders/village_cinematic.mp4` | 6,480,390 bytes | MP4 | Unconfirmed; retained |

No Episode 1 artwork was found in the repository. The definitive four-scene script is now structured in `episodes/ep01/episode.json` from the user's supplied text. Video stream dimensions and durations were unavailable because `ffprobe` is not installed. None of the existing files is represented as a completed THE LAST LEDGER episode.

## Readiness classification

No character assets were found, so none can be classified as A, B or C (and the character asset set is not a mixture). The unrelated village background is a static image reference only; it is not treated as a character sheet. The prior MP4s are preserved and listed separately.

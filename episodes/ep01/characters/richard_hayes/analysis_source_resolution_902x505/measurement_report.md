# Richard Hayes reference-sheet analysis — PARTIAL

Status: PARTIAL — suitable for view identification, coarse silhouette bounds, and scene planning; not sufficient for a production-accurate articulated rig or pixel-precise anatomical measurements.

## Sources and integrity

- Character sheet: `../reference/richard_hayes_reference_sheet.png`, extracted from physical PDF page 15 (1-based), as documented in `episodes/ep01/reports/source_asset_extraction.md`.
- Sheet dimensions: 902 × 505 px. The extraction record says it was cropped from a 180 dpi page render. This is a crop, not the original full page, and the artwork itself has antialiasing and thin dark linework.
- Study image: `episodes/ep01/backgrounds/richards_private_study_night_page18.png`, physical PDF page 18, 1530 × 1980 px. The preserved full-page image includes the study artwork and the next scene heading below it; the study is the rectangular illustration in the upper portion.
- Integrity hashes before analysis: sheet SHA-256 `95BAEA7D16974BD609D135B153B868BDC3E8DF064145CD18F01BFB14299DF829`; study SHA-256 `AD0816919BBD1187ED218801025BA7416C50E6F4ABF5EC776FE38848B054100B`; extraction record SHA-256 `04B2C17D41728EED8866C335BBABE23686C6A5F6F3FD0439878043E52E023AEF`.

## Measured and directly observed

- Raster dimensions: 902 × 505 px (image dimensions from the source asset metadata/verified preview).
- The sheet visibly has three full-body poses at left: front view, side/profile view facing right, and three-quarter view. At right are six head-and-shoulder expressions in two rows of three.
- Expression labels are not legible/present in this crop. Visual descriptions by position: top-left neutral/concerned; top-middle mild smile; top-right sad/worried; bottom-left angry/frowning; bottom-middle crying/distressed; bottom-right startled/open-mouth.
- A binary foreground proxy was computed in the front-view ROI x=0–179, y=0–504. Pixels whose Euclidean RGB distance from the background sample at (5,5), RGB (245,239,223), exceeds 55 are white; other pixels are black. At threshold 55, 41,086 pixels were selected and the tight bounds were x=22–169, y=30–484 inclusive (148 × 455 px), including hair, hands, shoes, outline and antialiasing. Nearby thresholds 55 and 75 returned the same bounds; threshold 35 expanded to x=0–179, y=27–504, demonstrating that lower thresholds admit background variation. The saved binary proxy is `front_full_body_foreground_mask_threshold55.png`. This is reproducible segmentation of the raster, not original alpha or a semantic ground-truth mask.
- Approximate view regions, visually read in pixels: front full-body x≈21–169, y≈29–484; profile x≈209–300, y≈31–480; three-quarter x≈329–464, y≈29–484. Expression heads occupy roughly x≈484–875; top row y≈33–231 and lower row y≈274–476. These are layout bounds for navigation only, not tight masks.

## Calculated values

- Front-view box aspect ratio from the coarse inclusive bounds: 148 / 455 ≈ 0.325 (width/height).
- Approximate pixel-space center of that box: (95.5, 257).
- No physical height, real-world scale, limb lengths, joint positions, or ratios to an original uncropped sheet are calculated: the source supplies no scale reference, and the raster crop has limited detail.

## Estimated values and limitations

- Garments are a muted charcoal-gray cardigan over a pale blue collared shirt, dark slate trousers, and brown shoes; hair is gray; visible skin is light peach. These are visual color-family estimates, not sampled RGB values. No color chips are claimed because a reliable interior-pixel sampler was unavailable during this analysis.
- Facial, finger, garment-fold, and joint landmarks are too small and stylized in this 902×505 crop to support dependable sub-pixel or anatomical measurements. The full-body figure height is only about 456 pixels, with narrow features and dark outlines; a mask threshold can merge interior linework with the silhouette or include antialiasing/background edges. A threshold-derived binary mask would be only an operational segmentation, not ground-truth alpha.
- The source asset is already a crop from a rendered PDF page. For higher confidence, obtain the original Gemini PDF (or a lossless, high-resolution export of physical page 15, preferably 300–600 dpi, uncropped) and the original editable character artwork/layered source if available. That would permit stable segmentation, precise color sampling, and a reviewable landmark pass.

## Provisional Scene 1 reconstruction blueprint (planning only)

1. **Writing pose:** begin from the front or three-quarter body reference. Keep the head upright, shoulders relaxed, elbows flexed toward the desk, hands low and near the writing surface. Preserve the cardigan/shirt silhouette. Hand and pencil placement must be authored from the scene composition; the sheet does not provide a writing pose.
2. **Chest clutch:** use a separate torso/arm pose design informed by the front and three-quarter silhouettes. Bring both forearms inward and overlap hands at the sternum; let shoulders rise and upper torso contract. The sheet has no chest-clutch reference, so exact elbow, wrist and hand coordinates are not inferable.
3. **Collapse:** plan a staged loss of balance with torso pitch and knee flexion, then a controlled descent toward the floor/desk-side area. The reference sheet contains only upright poses, so ground contact, occlusion, clothing deformation, and final body placement require new design choices.
4. **Scene integration:** use the page-18 study illustration as the background plate. Its image contains substantial white page margin, so crop to the illustration bounds for a scene plate after checking the composition in the intended frame. Keep this as a separate future asset operation; no crop or edit is made here.

No tracing, rigging, animation, or application-code changes were performed.

## Independent repository verification (2026-12-02)

- Reopened the reference sheet, preserved page-18 background, and threshold-55 foreground proxy from their repository paths; all three decoded and displayed successfully.
- Rechecked SHA-256 for the reference sheet (`95BAEA7D16974BD609D135B153B868BDC3E8DF064145CD18F01BFB14299DF829`), background (`AD0816919BBD1187ED218801025BA7416C50E6F4ABF5EC776FE38848B054100B`), and extraction record (`04B2C17D41728EED8866C335BBABE23686C6A5F6F3FD0439878043E52E023AEF`); all match the recorded values.
- Visual inspection confirms the reference sheet contains the three full-body views and six expression portraits described above. The mask is a coarse binary silhouette proxy and retains interior holes/linework; it is not suitable as a production cutout or joint guide.
- Visual inspection confirms the preserved page-18 raster contains the study illustration with substantial white page margins and the following section heading below it. It remains a full-page source render; no crop or alteration was made.
- Analysis remains **PARTIAL**. No additional joint coordinates, anatomical measurements, or scene-ready character layers can be defensibly derived from this small raster alone. The existing coarse observations are retained as such; no unsupported values were added.
- Asset blueprint readiness: **not ready**. The existing provisional scene notes are conceptual only and do not constitute a construction/tracing specification. Do not begin tracing or rigging until a detailed layer plan is prepared from a sufficiently supported analysis and composition requirements.


## Pixel color samples (measured)

Coordinates are on the 902 × 505 raster, origin top-left. Each RGB triplet is one sampled pixel from a visually inspected interior region; these exact readings include local shading and are not palette averages.

| Region | Pixel (x, y) | RGB |
|---|---:|---:|
| Hair | (93, 42) | (132, 123, 118) |
| Skin | (94, 75) | (220, 170, 143) |
| Cardigan | (72, 180) | (113, 105, 102) |
| Shirt | (82, 130) | (194, 207, 213) |
| Trousers | (75, 340) | (79, 84, 87) |
| Shoe | (60, 468) | (115, 84, 63) |

These are measured raster pixel values; the broad color-family wording above is estimated from the image.

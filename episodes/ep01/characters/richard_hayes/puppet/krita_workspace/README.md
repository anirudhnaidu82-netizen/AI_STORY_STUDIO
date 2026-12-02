# Richard Hayes Krita Tracing Workspace

## Files

- `richard_hayes_scene1_tracing.ora` — OpenRaster document with one locked, cropped front-view reference guide and empty transparent RGBA tracing layers.
- `krita_tracing_quick_guide.md` — short brush, Bezier, mask, transparency, and PNG export instructions.

The ORA contains no traced or reconstructed body parts. It is a blank, aligned tracing workspace. No hidden anatomy has been fabricated.

## Source and proportions

- Source image: `../../reference/richard_hayes_reference_sheet_hires.png` (1564 × 874 px).
- Source SHA-256 at workspace creation: `3FB742005B3D6B67F9BDD22FE7B1C6EFA243D5B123D85BD6C4CBA7D06DF13408`.
- Front-view guide crop: source rectangle `x=20, y=20, width=290, height=840` pixels. This is a guide-image crop only, not a component cutout.
- The guide crop is embedded at native pixel size, with no scaling or stretching, on an **800 × 1800 px** transparent portrait canvas at canvas offset `x=255, y=450`. Its visible front-figure bounds in the source are `x=37..293, y=51..841`; all guide geometry retains the source proportions.
- The guide’s cream background is retained intentionally so the reference remains readable. It is a locked reference layer, not a final background or artwork layer.
- Document resolution metadata is 72 × 72 DPI. This is a screen/tracing canvas; it does not resample the source.

## Layer order

OpenRaster stores the first layer listed in the stack as the topmost layer. The order below is top to bottom. The guide is at the bottom, named clearly, and tagged `edit-locked="true"` so Krita can load it locked (the OpenRaster layer edit-locking extension, supported by Krita).

1. `Front Hair — empty tracing layer`
2. `Mouth States — empty tracing layer`
3. `Left Eyelids — anatomical left`
4. `Right Eyelids — anatomical right`
5. `Left Eye — anatomical left`
6. `Right Eye — anatomical right`
7. `Left Eyebrow — anatomical left`
8. `Right Eyebrow — anatomical right`
9. `Left Hand — anatomical left (image-right)`
10. `Right Hand — anatomical right (image-left)`
11. `Left Forearm — anatomical left (image-right)`
12. `Right Forearm — anatomical right (image-left)`
13. `Left Upper Arm — anatomical left (image-right)`
14. `Right Upper Arm — anatomical right (image-left)`
15. `Ears — empty tracing layer`
16. `Head and Face — empty tracing layer`
17. `Back Hair — empty tracing layer`
18. `Neck — empty tracing layer`
19. `Shirt Collar — empty tracing layer`
20. `Torso and Cardigan — empty tracing layer`
21. `Trousers — empty tracing layer`
22. `Left Shoe — anatomical left`
23. `Right Shoe — anatomical right`
24. `Reference Guide — Richard front view (LOCKED)`

All empty layers are full-canvas 800 × 1800 RGBA PNGs with alpha zero everywhere. The order is an initial practical tracing stack; adjust layer order during construction where the approved pose and occlusion require it. Anatomical left is on the figure's left; in the frontal source it appears on image-right.

## Open in Krita

1. Start Krita 5.3.5 (or another Krita version with OpenRaster support).
2. Use **File → Open…** and select `richard_hayes_scene1_tracing.ora`.
3. Show the Layers docker via **Settings → Dockers → Layers** if it is not visible.
4. The reference guide appears at the bottom and should be edit-locked. Select one of the layers labeled `empty tracing layer` to draw; do not unlock or paint on the reference.
5. Save working edits as a Krita `.kra` file using **File → Save As…**. Keep the `.ora` as the clean starting template.

## Important limitations

- This is a reference-guided tracing canvas, not a puppet, rig, or animation file.
- Current joint locations remain unmeasured in `joints.json`; do not treat blueprint estimates as verified pivots.
- Hair/head/neck, cardigan/sleeves, joints, cuffs, hands, and footwear overlap in the flattened source. The empty layers do not resolve those boundaries. Trace visible contours and separately document any newly reconstructed hidden coverage.
- The source guide is the front view only. Consult the profile and three-quarter views from the original sheet for visual reference; do not paste them into the puppet as parts.
- No standalone image-editing software or packages were installed to create this workspace.

## Validation

The archive should contain `mimetype`, `stack.xml`, `mergedimage.png`, `Thumbnails/thumbnail.png`, and one PNG under `data/` for every layer. `mimetype` is the first archive entry and is uncompressed. The reference source remains unchanged.

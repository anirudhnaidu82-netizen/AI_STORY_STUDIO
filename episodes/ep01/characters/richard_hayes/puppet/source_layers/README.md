# Richard Hayes Puppet Source Layers

## Status

This directory is the working location for future traced/reconstructed puppet-layer PNGs and generated reference cutouts. **No independent puppet-part artwork has been generated.** Automated color-matte extraction can safely isolate complete views and expression busts, but cannot split the flattened artwork into hair, face, neck, clothing, arms, hands, or other articulated parts without inventing internal boundaries. Those reference-only cutouts are not puppet parts or production-ready artwork.

For the Krita automation bridge, this directory is also the working-PNG import inbox. The bridge imports only direct-child PNGs whose filename stem matches an asset ID in `../asset_manifest.json`. Generated whole-view cutouts are marked `asset_role=reference_only`; they import into a hidden reference group and cannot be exported as production assets, even if approved. Importing any production-component artwork does not approve it; reviewed production exports are written separately to `../exports/`.

## Automatically extracted references

The standard-library extraction utility generated these nine transparent PNGs from the original high-resolution sheet:

- `reference_front_full_body.png`
- `reference_side_profile_full_body.png`
- `reference_three_quarter_full_body.png`
- `reference_expression_neutral.png`
- `reference_expression_smile.png`
- `reference_expression_worried.png`
- `reference_expression_angry.png`
- `reference_expression_crying.png`
- `reference_expression_startled.png`

They preserve source RGB and native pixel scale, with a feathered alpha matte removing the page-colored background. See `../specifications/automated_reference_extraction_report.md` for source coordinates, confidence, dimensions, and SHA-256 values.

## Source

- Primary image: `../../reference/richard_hayes_reference_sheet_hires.png` — 1564 × 874 px, flattened raster containing the front, profile and three-quarter full-body figures plus six expressions.
- Use the **front-facing full-body view**, measured outer artwork bbox `x=37..293, y=51..841` (inclusive), as the tracing guide.
- Source SHA-256 verified before and after this preparation: `3FB742005B3D6B67F9BDD22FE7B1C6EFA243D5B123D85BD6C4CBA7D06DF13408`.
- The existing threshold-55 foreground mask is only a binary proxy and is not suitable as production alpha or as an individual component.

## Coordinate and canvas convention

- Source coordinates have origin `(0,0)` at the top-left of the full 1564 × 874 sheet.
- Anatomical right is on image-left in the front-facing reference; anatomical left is on image-right.
- Each recommended component ROI below is a **visual tracing guide**, not a segmented mask. Component bounds and overlap margins are approximate and must be adjusted while tracing.
- Recommended registered layer canvas for the front-view puppet: **290 × 840 px**, corresponding to source rectangle `x=20..309, y=20..859` (inclusive). Preserve the shared origin for all components to keep them aligned. If a component needs extra joint/rotation coverage, expand the shared canvas for every layer rather than changing only one layer's registration.
- On the existing 800 × 1800 Krita tracing canvas, the bridge places this registered canvas at `(255, 450)`. Full-document layers are placed at `(0, 0)`. Other dimensions are rejected instead of scaled or guessed.
- At minimum retain PNG RGBA. Trace visible contours faithfully, preserve original colors/linework, and extend hidden coverage only where it can be reconstructed without claiming it is present in the source.

## Puppet-part tracing and reconstruction inventory

The component output names below are still planned and do not yet exist as independent puppet artwork. Automated extraction of whole references avoids manual tracing for reference placement, but component boundaries and overlapping/hidden areas still need separately reviewed construction/reconstruction. Do not copy rectangular ROIs and call them production parts.

| Planned component PNG | Approximate source ROI `(x0..x1, y0..y1)` | Recommended canvas | Separation / reconstruction requirement |
|---|---|---|---|
| `head.png` | `x=109..197, y=73..196` | 290 × 840, registered | Face/head contour is visible, but hairline and neck/collar contacts require traced boundaries. Add no unseen rear skull/side volume without an approved reconstruction. |
| `hair_back.png` | `x=112..196, y=51..118` | 290 × 840, registered | Back/front hair boundary is not supplied as a layer edge. Requires manual design of the split and hidden hair fill beneath head/ears. |
| `hair_front.png` | `x=112..196, y=51..118` | 290 × 840, registered | Same flattened hair mass as back hair; manually trace front locks/forelock. Hair split and hidden overlap are editorial construction, not measured source data. |
| `neck.png` | `x=126..186, y=177..225` | 290 × 840, registered | Neck is partly obscured by head and collar. Visible portion can guide tracing; hidden neck coverage under head/collar must be reconstructed and reviewed. |
| `torso_cardigan.png` | `x=82..251, y=176..454` | 290 × 840, registered | Cardigan torso joins both sleeves at the shoulders. Cut line must be manually designed; reconstruct hidden torso beneath arm roots and behind collar. |
| `shirt_collar.png` | `x=124..188, y=181..269` | 290 × 840, registered | Visible collar can guide tracing. Neck overlap and any hidden back collar must be reconstructed; preserve collar line art. |
| `right_upper_arm.png` | `x=37..105, y=195..346` | 290 × 840, registered | Anatomical right / image-left sleeve. No articulated elbow boundary; choose a construction split and add hidden shoulder/elbow coverage without inventing visible details. |
| `left_upper_arm.png` | `x=242..292, y=195..346` | 290 × 840, registered | Anatomical left / image-right sleeve. No articulated elbow boundary; choose and validate split and overlap manually. |
| `right_forearm.png` | `x=37..91, y=326..452` | 290 × 840, registered | Anatomical right / image-left lower sleeve. The sleeve has no clear joint seam; split from upper arm is a construction decision. Extend beneath upper sleeve and cuff/hand as needed. |
| `left_forearm.png` | `x=242..293, y=326..452` | 290 × 840, registered | Anatomical left / image-right lower sleeve. Requires the same manual segment boundary and hidden elbow/wrist overlap. |
| `right_hand.png` | `x=43..88, y=440..523` | 290 × 840, registered | Anatomical right / image-left relaxed hand is visible, but no pen grip or chest-contact hand is shown. Trace relaxed base only after editor selection; reconstruct action poses separately. |
| `left_hand.png` | `x=247..291, y=440..523` | 290 × 840, registered | Anatomical left / image-right relaxed hand is visible, but no desk-rest or bracing pose is shown. Reconstruct those poses separately. |
| `trousers.png` | `x=83..252, y=440..771` | 290 × 840, registered | Trousers connect across the crotch; no clean independent leg pieces are supplied. Preserve as one garment unless approved rig design requires a reconstructed split. Waist and sleeve overlap must be tested. |
| `right_shoe.png` | `x=66..150, y=785..840` | 290 × 840, registered | Anatomical right / image-left shoe touches the trouser hem. Manual contour trace and hidden ankle/hem overlap required. |
| `left_shoe.png` | `x=178..266, y=784..840` | 290 × 840, registered | Anatomical left / image-right shoe touches the trouser hem. Manual contour trace and hidden ankle/hem overlap required. |

ROIs were estimated visually from the front view and include construction margins; they are not claims of exact pixel-accurate semantic segmentation. Most useful boundaries cross touching outlines or run through a continuous garment. Do not use the ROI rectangles themselves as output images.

## Layer overlap and transparency rules

1. Trace genuine component contours from the source; keep outlines and fill colors together unless the final art workflow has a reviewed reason to separate them.
2. Keep hidden overlap below the visible contour at shoulders, elbows, wrists, head/neck, hair/head, neck/collar, cardigan/collar, waist, trouser hems and shoes.
3. Do not erase the source background and call the result a body-part layer. Do not copy background pixels into another part to cover a gap.
4. Missing writing, pen-grip, desk-rest, brace, chest-contact and collapse anatomy must be explicitly reconstructed as new artwork and approved; it is not recoverable from the upright reference.
5. Before any future PNG is accepted, verify RGBA encoding, non-empty alpha, expected full registered canvas size, source alignment, contour integrity over a checkerboard, and overlap in the intended scene poses.

## Preview

There are currently **no transparent layer PNGs to preview**. Use the original high-resolution reference sheet as the visual source: `../../reference/richard_hayes_reference_sheet_hires.png`. The front-view ROI and tracing/reconstruction plan above are guides only, not cutouts.

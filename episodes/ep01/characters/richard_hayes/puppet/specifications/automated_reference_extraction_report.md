# Richard Hayes — Automated Reference Cutout Report

- Generated: 2026-12-02T17:07:56+00:00
- Source: `episodes/ep01/characters/richard_hayes/reference/richard_hayes_reference_sheet_hires.png` (1564 × 874 px)
- Source SHA-256: `3fb742005b3d6b67f9bdd22fe7b1c6efa243d5b123d85bd6c4cba7d06df13408`
- Estimated page background RGB: `(245, 239, 223)`
- Algorithm: measured view-specific crop, Euclidean RGB distance from the page background, smooth alpha matte, original RGB retained.
- No resizing, retouching, redraw, AI generation, or hidden anatomy reconstruction was performed.

## Extracted reference-only PNGs

| Asset ID | Cutout source bbox (half-open px) | Visible bbox (half-open px) | Canvas offset (px) | Output | Confidence | Transparent pixels | Output SHA-256 |
|---|---:|---:|---:|---:|---|---:|---|
| `reference_front_full_body` | `(33, 43, 303, 847)` | `(37, 47, 299, 843)` | `(268, 473)` | 270 × 804 px | medium (0.740) | 85698 | `fb322930c781c129327a26a14bb4e8649dd691033ccaf54804e747774b9cea31` |
| `reference_side_profile_full_body` | `(353, 43, 522, 844)` | `(357, 47, 518, 840)` | `(316, 473)` | 169 × 801 px | medium (0.742) | 50111 | `e30d7080fd97afc450c162857f5d78d110446ac949445f9b0eb52d43ef3f74a6` |
| `reference_three_quarter_full_body` | `(567, 44, 812, 849)` | `(571, 48, 808, 845)` | `(277, 473)` | 245 × 805 px | medium (0.702) | 73425 | `14811e9e61c6cf84b871325da1f8ce06af79e4ec088144cf554296448f13f474` |
| `reference_expression_neutral` | `(834, 53, 1051, 404)` | `(838, 57, 1047, 400)` | `(290, 180)` | 217 × 351 px | high (0.827) | 24500 | `bbd7e6d7968ba2161e66afb8c31e04aa85866e0b3a4260123a20a02c1c68bfcc` |
| `reference_expression_smile` | `(1069, 53, 1294, 405)` | `(1073, 57, 1290, 401)` | `(290, 180)` | 225 × 352 px | medium (0.651) | 27470 | `fb6c0a5b410b05c52751e3b94a500946f154c467df53e1f882d510f45b899c72` |
| `reference_expression_worried` | `(1306, 53, 1523, 405)` | `(1310, 57, 1519, 401)` | `(290, 180)` | 217 × 352 px | high (0.827) | 24434 | `c31c0a2624eea7c9730af128cd73dcd64c33d4770a74f21b2b011217e8818796` |
| `reference_expression_angry` | `(832, 471, 1054, 823)` | `(836, 475, 1050, 819)` | `(290, 180)` | 222 × 352 px | medium (0.646) | 25682 | `51d3ad0047b077105d2f68851faf9e42cff39ba4bc376787200055730db8c9f1` |
| `reference_expression_crying` | `(1069, 471, 1295, 823)` | `(1073, 475, 1291, 819)` | `(290, 180)` | 226 × 352 px | medium (0.645) | 26949 | `3f8fd394d0e26b4cd48c615ccf20e53758b563e32dce5415e81c54e2beff1362` |
| `reference_expression_startled` | `(1303, 471, 1523, 823)` | `(1307, 475, 1519, 819)` | `(290, 180)` | 220 × 352 px | medium (0.730) | 24868 | `6c9145391c1897b287672d2cfeaaad5a30acf70f91c52805886c2ed49e4abf3d` |

## Interpretation and boundaries

These are whole-view reference cutouts, not puppet-part PNGs. The three body images remain complete front, profile, and three-quarter views; the six expression images retain their original head, neck/collar, and shoulder/bust context. Transparent pixels replace the cream page outside the cutout. Original foreground RGB values are retained.
The cutouts are not mirrored: the frontal figure retains anatomical right on image-left and anatomical left on image-right. Canvas offsets preserve native source pixels; they do not rescale the cutout.

The confidence score measures only the stability of the visible-foreground bounding box and area across RGB-distance thresholds 14, 22, and 30. It is not a semantic-segmentation accuracy, character-design approval, or production-readiness score. The chosen bbox uses threshold 18, with four pixels of crop padding. Alpha transitions use distance 7–30.
The matte keeps source RGB intact and does not decontaminate antialiased edge colors; a subtle cream fringe may remain when composited on a very different background. Inspect edges on a checkerboard before any downstream use.

## Not extracted

- Independent hair-back/front, head/face, ears, neck, eyes, eyelids, eyebrows, mouth shapes, collar, torso, arms, forearms, hands, trousers, or shoes. Their boundaries run through connected linework or touching/continuous color regions in the flattened source.
- The pen-grip, chest-contact hand, desk-rest/brace hand, writing pose, collapse pose, and hidden shoulder/elbow/wrist overlaps. None are present in the reference sheet; deriving them would fabricate anatomy or pose.
- Props (ledger, pen, key, desk, lamp) are not extracted from this character sheet.

The generated PNGs are recorded in the manifest as `asset_role=reference_only`, `production_readiness=reference_only`, `status=working`, approval pending, and `validation_status=passed` only for PNG integrity/alpha checks. This technical validation is not art approval or production readiness. The Krita plugin may organize them as reference layers, but the production exporter rejects reference-only assets even if approved. Individual production components still require reviewed construction/reconstruction.

## Reproducibility

Run `python -m ai_story_studio.reference_extraction --project-root <repository-root>` with Python 3.10+ and the standard library only. The generator verifies source and output PNG integrity and does not modify the source image.

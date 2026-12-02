# Richard Hayes — Scene 1 Puppet Construction Blueprint

**Status:** source analysis and construction blueprint only. No tracing, separated artwork, reconstruction, rigging, or animation was performed. The puppet is not production-ready.

## 1. Sources and measurement method

- Character source: `episodes/ep01/characters/richard_hayes/reference/richard_hayes_reference_sheet_hires.png`, 1564 × 874 px.
- Lower-resolution source retained unchanged: `episodes/ep01/characters/richard_hayes/reference/richard_hayes_reference_sheet.png`, 902 × 505 px.
- Study source: `episodes/ep01/backgrounds/richards_private_study_night_page18.png`, 1530 × 1980 px.
- Related records: `episodes/ep01/characters/richard_hayes/analysis_source_resolution_902x505/measurement_report.md`, `episodes/ep01/characters/richard_hayes/analysis_source_resolution_902x505/joints.json`, `episodes/ep01/reports/source_asset_extraction.md`, `episodes/ep01/episode.json`, and the earlier `richard_scene1_layer_specification.md`.
- The existing measurement report and `joints.json` remain **PARTIAL**. The latter has `joints.status: not_measured` and `landmarks: []`. Neither was changed.
- The high-resolution source is a flattened 312-DPI crop of the PDF page, not layered character art. The threshold-55 mask in the analysis directory is a binary proxy, not a transparent cutout or a semantic character mask.

### Foreground-box method

Image bounds below are measured raster-pixel bounds, inclusive, on the 1564 × 874 hi-res sheet. For each view, a loose region was selected from the visible sheet layout, then pixels were included when Euclidean RGB distance from the sampled page background `(245, 239, 223)` at image pixel `(0,0)` exceeded 35. The outer bounds were stable under nearby thresholds 20 and 50 where checked. This locates visible non-background artwork; it does not identify anatomy, alpha, or joint centers. The expression-cell regions were kept separate to avoid including an adjacent portrait.

Normalized sheet coordinates are image fractions using `u = x / 1564`, `v = y / 874`; table intervals use half-open edges so the measured inclusive maximum has `+1` in the edge calculation. Confidence describes the view identification and/or visible outer box, not anatomical interpretation.

## 2. Reference view inventory

| Reference | Image-space bbox (inclusive px) | Normalized image box `[u0,u1) × [v0,v1)` | Confidence and use |
|---|---|---|---|
| Front-facing full body | `x=37..293, y=51..841` | `[0.024,0.188) × [0.058,0.963)` | High for view identity; medium-high for visible outer extent. Best symmetric starting reference for torso and bilateral arm placement. |
| Side-profile full body, facing right | `x=360..516, y=52..838` | `[0.230,0.331) × [0.059,0.960)` | High for profile identity; medium-high for outer extent. Useful for depth/profile and costume silhouette only. |
| Three-quarter full body | `x=571..802, y=51..844` | `[0.365,0.513) × [0.058,0.967)` | High for view identity; medium-high for outer extent. Useful for volume and a possible scene-facing pose; final camera direction is not selected. |
| Expression 1 — neutral/concerned | `x=838..1046, y=59..399` | `[0.536,0.669) × [0.068,0.458)` | High for cell and head-and-shoulders extent; medium for emotion label, which is visual interpretation. |
| Expression 2 — mild smile | `x=1074..1283, y=59..399` | `[0.687,0.821) × [0.068,0.458)` | High for cell and head-and-shoulders extent; medium for emotion label. |
| Expression 3 — sad/worried | `x=1310..1518, y=59..400` | `[0.838,0.971) × [0.068,0.459)` | High for cell and head-and-shoulders extent; medium for emotion label. |
| Expression 4 — angry/frowning | `x=837..1046, y=475..817` | `[0.535,0.669) × [0.543,0.936)` | High for cell and head-and-shoulders extent; medium for emotion label. |
| Expression 5 — crying/distressed | `x=1073..1283, y=475..817` | `[0.686,0.821) × [0.543,0.936)` | High for cell and head-and-shoulders extent; medium for emotion label. |
| Expression 6 — startled/open mouth | `x=1308..1518, y=475..817` | `[0.836,0.971) × [0.543,0.936)` | High for cell and head-and-shoulders extent; medium-high as the closest visible alarm reference. |

These are bounding boxes of thresholded artwork, not tight semantic masks. The sheet contains all three full-body views and all six facial examples. It contains no writing, pen-grip, chest-clutch, hand-on-desk, or collapse pose.

## 3. Provisional joint landmarks — estimate only

The front-facing full-body view is the coordinate basis because it presents both sides at once. Its inclusive bbox is `x=37..293, y=51..841`; normalized view-local values use:

`u = (image_x - 37) / 256`, `v = (image_y - 51) / 791`

Coordinates below are rounded, visual construction starting points only. Every row is **ESTIMATED**, not measured anatomy. Approximate uncertainty is at least ±0.04 normalized units at shoulders/neck and ±0.06–0.08 at elbow/wrist and torso/hip pivots; sleeve contours, occlusion, perspective, and lack of articulated poses prevent precise placement. Reposition and validate each on the actual traced layers before rigging. These values are deliberately not written to `joints.json`.

| Landmark | Hi-res source pixel `(x,y)` | Front-view normalized `(u,v)` | Status/confidence | Validation note |
|---|---:|---:|---|---|
| Head/neck pivot | `(165,198)` | `(0.50,0.19)` | **ESTIMATED**, low | Approximate base-of-head/neck transition. Head and neck are fused in the flat art; inspect against collar before choosing pivot. |
| Right shoulder (anatomical; image-left) | `(78,215)` | `(0.16,0.21)` | **ESTIMATED**, low | Approximate sleeve root from front silhouette; concealed anatomy is unknown. |
| Left shoulder (anatomical; image-right) | `(255,215)` | `(0.85,0.21)` | **ESTIMATED**, low | Approximate sleeve root; perspective and outline thickness affect location. |
| Right elbow (anatomical; image-left) | `(55,378)` | `(0.07,0.41)` | **ESTIMATED**, very low | Sleeve has no visible articulated hinge; validate bend direction and overlap from new construction art. |
| Left elbow (anatomical; image-right) | `(278,378)` | `(0.94,0.41)` | **ESTIMATED**, very low | Same limitation; resting, desk-brace, and contact poses are absent. |
| Right wrist (anatomical; image-left) | `(68,485)` | `(0.12,0.55)` | **ESTIMATED**, very low | Approximate cuff/hand transition, not a wrist center measurement. |
| Left wrist (anatomical; image-right) | `(266,485)` | `(0.89,0.55)` | **ESTIMATED**, very low | Approximate cuff/hand transition, not a wrist center measurement. |
| Torso pivot | `(166,375)` | `(0.50,0.41)` | **ESTIMATED**, very low | Provisional torso-rotation center only; choose based on shot framing and deformation tests. |
| Hip pivot | `(166,485)` | `(0.50,0.55)` | **ESTIMATED**, very low | Approximate waist/pelvis transition; lower body may be out of frame in the medium close-up. |

The front reference may support placing rough construction guides, but it does not justify a measured joint map. Keep `joints.json` at `PARTIAL` / `not_measured` with an empty landmark list until landmarks have been placed on traced parts and visually validated. A future measured update should record the selected source view, coordinate convention, point-placement method, uncertainty, and reviewer status.

## 4. Layer hierarchy and transparency requirements

All entries below are required construction assets, not files that currently exist. Build real traced or explicitly reconstructed artwork on transparent canvases; retain the full original references unchanged. Do not derive production layers from the threshold mask. Preserve natural antialiased edges and extend hidden artwork beneath overlaps. No joint may depend on a visible gap being hidden by a fake patch.

### Suggested initial back-to-front hierarchy

1. **Background group:** approved study crop/fit.
2. **Optional desk foreground/occlusion group:** only if the shot requires hands or body to pass behind the desk edge. It must be a genuine separately reconstructed layer; otherwise keep the desk baked into the static plate.
3. **Rear arm group:** left/right upper arms and forearms where the chosen pose places them behind torso.
4. **Torso group:** torso/cardigan base, with shirt body where required by the traced source.
5. **Neck and back-hair group:** neck behind head; rear hair behind head/ears.
6. **Head group:** head/face base and ears.
7. **Collar group:** shirt collar over torso and around the base of neck; test head tilt.
8. **Front-hair group:** front hair/fringe/temple shapes over forehead, kept separate from rear hair where rotation or facial overlap requires it.
9. **Facial feature group:** left/right eyebrows; left/right eyes with iris/pupil; upper/lower eyelid controls or replacement shapes; mouth states.
10. **Front arm/hand group:** forearms and hands that cross the torso in the writing, chest-clutch, or brace pose. Which arm is in front is shot-specific.
11. **Prop/action group:** pen at the right-hand grip; ledger and brass key at their shot-specific depth. The key must pass/fall to the ledger without being baked into the background.

Depth order between anatomical left/right arms is a camera/layout decision. Do not assume anatomical left always means screen-left.

### Construction layer inventory

| Required layer/group | Source adaptation | Required overlap / transparency |
|---|---|---|
| Back hair | Trace rear hair mass from front/three-quarter/profile views. | Transparent RGBA; extend under head perimeter and ears so tilt/rotation reveals no empty edge. |
| Head | Trace head, face, jaw, and facial base separately from hair; choose a source view consistent with final scene orientation. | Transparent RGBA; maintain enough hidden side/temple coverage for head tilt. |
| Ears | Separate left/right ears if they need independent visibility under head rotation; otherwise retain as part of head group. | Extend head skin beneath ear roots; prevent seams. |
| Neck | Trace visible neck, then reconstruct concealed neck coverage needed by tilt. | Transparent RGBA; hidden under head and collar. No inferred unseen anatomy from the reference. |
| Front hair | Trace visible top/front/temple hair separately from back hair. | Transparent RGBA; overlap forehead/temples and rear-hair edge; avoid transparent holes when head tilts. |
| Left/right eyebrows | Trace/construct independently for expression control. | Transparent RGBA; retain position reference but validate brows at scene-scale. |
| Left/right eyes | Trace eyes separately, including iris/pupil controls if feasible. | Transparent RGBA or suitable eye masks; test gaze and blink without gaps or clipping. |
| Eyelids | Upper/lower lid or validated replacement/blink controls for each eye. | Must fully close over eye whites and reopen cleanly. The flat expressions do not provide separated lid art. |
| Mouth shapes | Rest/closed; whisper/speech states for both lines; alarm/open-mouth state. Additional visemes only after dialogue review. | Separate transparent replacement shapes or a validated deformable group; do not erase/fill over source eyes/nose/face. |
| Torso/cardigan | Trace front/three-quarter torso and visible cardigan details; construct hidden coverage for tilt. | Transparent RGBA; extend beneath collar and both shoulder roots, with sufficient side/back fill for planned torso pitch. |
| Shirt collar | Trace left/right collar flaps or a single group, based on the selected source view. | Transparent RGBA; overlaps neck and torso; validate during head and torso rotation. |
| Upper arms, left/right | Trace sleeve segments from selected view. | Transparent RGBA; extend beneath torso at shoulder and beneath forearm at elbow. |
| Forearms, left/right | Trace visible sleeve/forearm segments. | Transparent RGBA; extend beneath upper-arm cuff and hand at wrist. Action-specific shape adjustments may be needed. |
| Hands, left/right | Source hands are relaxed hanging hands only. Design separate grip, desk-rest/brace, and chest-contact poses as required. | Transparent RGBA; overlap cuffs. Pen grip, palm orientation, and planted desk contact require new art and review. |

## 5. Scene 1 action coverage

Episode 1 Scene 1 is “THE LAST ENTRY,” 19 seconds. `episode.json` identifies a private-study night scene, Richard writing, chest clutch, a brass key falling onto the ledger, and Richard collapsing. The requested right-hand pen and left-hand desk rest/brace are staging requirements; they are not established by the current rendered reference sheet.

| Beat | Can adapt from existing reference? | New construction needed |
|---|---|---|
| Upright base | Yes: front or three-quarter full-body view supplies costume and standing silhouette; three-quarter may help choose volume. | Compose a seated/desk pose and establish correct camera-facing side. The reference itself is not seated. |
| Writing with right hand and pen | No exact source pose. | Reconstruct pose-specific shoulder/elbow/wrist angles, right-hand pen grip, pen angle, ledger contact, and occlusion. |
| Left hand initially resting on desk | No exact source pose; only relaxed hanging hands appear. | Create hand/forearm desk-rest pose and desk contact; select whether it is visible or partly occluded. |
| Right hand moves to chest | No exact source pose. | Create chest-contact hand pose and an articulated travel path with validated arm overlap. This is a staging requirement; script does not name which hand. |
| Left hand braces during collapse | No exact source pose. | Reconstruct planted palm/fingers, wrist orientation, arm support line, and desk-edge occlusion. |
| Alarmed face | Partial visual adaptation: expression 6 is startled/open mouth; expression 3 is worried. | Trace/rebuild brows, lids, eyes and mouth as separable states. Combine and test an alarm expression against dialogue; source portraits are not layer assets. |
| Head/upper-body collapse | No: all full-body source poses are upright. | Reconstruct collapse silhouette and hidden body areas, author head/torso rotation and desk interaction. Timing, direction and final resting pose are outstanding shot decisions. |
| Key fall to ledger | No character-sheet reference. | Create separate brass-key asset and trajectory/landing staging; coordinate with ledger framing. |

## 6. Prop and background preparation

| Asset | Exists in repository? | Current use/readiness | Required work |
|---|---|---|---|
| Open leather ledger | No separate asset found; episode inventory lists it as missing. | Not production-ready. Background has desk-top papers, not a verified open leather ledger. | Reconstruct a controllable open-book prop with cover, page spread and writing area; validate readable orientation and key landing surface. |
| Pen | No verified separate asset. A pen-like object may appear on the flattened desk image, but it is not isolated or confirmed as Richard's writing pen. | Not production-ready. | Reconstruct as a transparent independent prop; design grip, scale, and contact. |
| Brass key | No separate asset; episode inventory lists it as missing. | Not production-ready. | Reconstruct as a transparent independent prop; design fall/landing pose and continuity. |
| Desk | Visible as part of the private-study illustration only. | Usable as fixed baked-in background; not independently movable. | Keep baked in for a static shot, or reconstruct desk/foreground occlusion if camera movement or hand/body depth interaction requires it. |
| Green banker lamp | Visible as part of the private-study illustration only. | Usable as a static baked-in background detail; not a separate prop layer. | No separate layer needed unless lighting or prop movement is approved; reconstruct if independent control is required. |

The study source is 1530 × 1980 px and is a complete page render containing broad white margins and following-page text below the illustration. Keep it unchanged. For 1080 × 1920, first determine and visually approve a separate crop around the entire study illustration. Then use proportional cover (`scale = max(1080/crop_width, 1920/crop_height)`) and crop the excess to frame, preserving window, desk, lamp, and contact area. If cover framing removes essential content, use proportional contain with an approved bar/fill treatment. Never stretch or overwrite the master. No crop bounds or final scene plate have been approved or created.

## 7. Asset readiness snapshot

| Category | Present | Reference available | Production-ready |
|---|---|---|---|
| Richard reference art | 902 × 505 and 1564 × 874 flattened images | Yes | No; source is not layered or transparent. |
| Richard foreground mask | Threshold-55 binary proxy exists | Limited analysis aid | No; not alpha, not semantic segmentation, not suitable as a cutout. |
| Facial expressions | Six portrait examples on sheet | Yes | No; need actual separated features or replacement shapes. |
| Scene 1 character puppet layers | None | Reference guides only | No; requires tracing and reconstruction listed above. |
| Private study | Full-page 1530 × 1980 image | Yes | Static source plate only; scene crop/fit not approved. |
| Ledger, pen, key | No separate assets | Text descriptions only; ambiguous background shapes are not assets | No; require reconstruction. |
| Desk and banker lamp | Baked into study image | Yes, as part of background | Static background details only; separate control requires reconstruction. |
| Scene 1 pose/animation | No action artwork or animation | Upright poses and expression references only | No; animation has not begun. |

## 8. Outstanding construction decisions

1. Select the medium-close-up camera angle and whether front or three-quarter view is the main tracing source.
2. Approve screen-side composition and anatomical-left/right mapping for the chosen camera.
3. Confirm right-hand writing/chest-clutch staging and left-hand desk-rest/brace staging; these are task requirements but the script does not specify those hand assignments.
4. Determine whether the desk remains a fixed background element or needs a reconstructed foreground/occlusion layer for hand contact and collapse.
5. Approve the ledger design, pen appearance/grip, brass-key design, key fall direction and landing position.
6. Approve study-plate crop/focal point for 1080 × 1920 and retain all required room/desk contact details.
7. During construction, place and test every estimated pivot on genuine traced layers. Replace estimates with measured/reviewed coordinates only if the geometry supports it.

## 9. Readiness decision

**Ready for careful manual tracing of visible reference shapes: yes, as a raster source.** The 1564 × 874 hi-res sheet is sharper than the old crop and visibly preserves all three full-body views and six expressions. This allows source-following tracing of visible contours.

**Ready for measured rig construction, independent puppet use, or animation: no.** Anatomy is flattened, hidden areas and action poses are absent, all joint values above are low-confidence estimates, the mask is not alpha, and required props/poses/background composition remain unfinished. The existing measurement report and `joints.json` remain **PARTIAL**; this blueprint does not promote them.

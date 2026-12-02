# Richard Hayes — Scene 1 Puppet Layer Specification

Status: preparation specification only. No artwork has been traced, separated, reconstructed, rigged, or animated for this document.

## 1. Source basis and limits

- Episode and scene facts: `episodes/ep01/episode.json`, Scene 1 `scene_1_the_last_entry` (“THE LAST ENTRY”), 19 seconds.
- Character reference: `episodes/ep01/characters/richard_hayes/reference/richard_hayes_reference_sheet.png` (902 × 505 px) and `episodes/ep01/characters/richard_hayes/reference/richard_hayes_reference_sheet_hires.png` (1564 × 874 px).
- Background source: `episodes/ep01/backgrounds/richards_private_study_night_page18.png` (1530 × 1980 px).
- Extraction and high-resolution render details: `episodes/ep01/reports/source_asset_extraction.md`.
- Measurement limits: `episodes/ep01/characters/richard_hayes/analysis_source_resolution_902x505/measurement_report.md` remains **PARTIAL**. `joints.json` remains **PARTIAL**, with `joints.status: not_measured` and an empty `landmarks` array. The reference sheet supports visual reference only; it does not supply measured anatomical pivots.
- The high-resolution sheet improves visible detail, but is still a flattened raster reference. The threshold-55 foreground mask is only a binary proxy, not production alpha. Neither is a set of puppet parts.

All left/right labels below mean Richard's anatomical left and right, not screen-left and screen-right. No coordinates, pivot locations, or limb lengths are asserted here. Every proposed pivot and overlap must be visually placed and validated during construction.

## 2. Character layers to prepare

Each item is a future, independently editable artwork layer or group. Names identify intended function, not existing assets.

| Layer/group | Preparation requirement | Construction and overlap notes |
|---|---|---|
| Hair back | Trace the rear hair mass from the reference; preserve the gray hair silhouette. | Place behind head/ears. Extend beneath the head edge enough to prevent exposed gaps during head rotation. |
| Head and neck | Trace head, ears, face, and neck as a coherent base; keep the neck connection compatible with the collar. | Head rotates at a neck pivot that is not yet measured. Extend neck beneath collar and head overlaps. |
| Left eyebrow | Separate facial control layer. | Preserve original shape and alignment; validate expression changes at final face scale. |
| Right eyebrow | Separate facial control layer. | Match the other brow's construction; asymmetry is allowed only where the chosen expression calls for it. |
| Left eye | Separate eye artwork, including iris/pupil treatment needed for gaze. | Keep eye socket/skin overlap available for blink and gaze changes. |
| Right eye | Separate eye artwork, including iris/pupil treatment needed for gaze. | Match scale and baseline to the left eye; validate independently for blink/gaze. |
| Eyelids | Upper/lower lid or equivalent mask/control for each eye. | Must close without leaving gaps or covering the wrong facial regions. The reference provides expression examples, not ready-made eyelid layers. |
| Mouth states | At minimum: closed/rest, whisper/speech shapes for the two Scene 1 lines, and alarmed/open-mouth state. Keep states replaceable rather than painting one expression into the head. | Final viseme set and mouth shapes require review against dialogue timing and the high-resolution portraits. Do not infer hidden mouth anatomy from the sheet. |
| Torso/cardigan | Main torso silhouette and cardigan as the body base. Preserve front-view costume details and the pale shirt area where visible. | Leave sufficient torso area beneath the collar and arms. Design extra coverage behind arm roots and any torso rotation edges. |
| Shirt collar | Separate left/right collar flaps if this improves the head/torso overlap; otherwise keep as a single collar group. | Collar sits above torso and below/around neck. Validate against head tilt and torso collapse. |
| Left upper arm | Trace as a separate limb segment. | Attach under the torso/shoulder edge; leave hidden shoulder-root coverage. |
| Right upper arm | Trace as a separate limb segment. | Attach under the torso/shoulder edge; allow the arm to move inward toward the chest. |
| Left forearm | Trace as a separate limb segment. | Overlap upper arm at elbow and hand at wrist; needs a desk-rest and desk-brace pose. |
| Right forearm | Trace as a separate limb segment. | Overlap upper arm at elbow and hand at wrist; needs writing and chest-clutch poses. |
| Left hand | Separate hand/palm and finger silhouette suitable for desk contact. | Provide a resting pose and a bracing pose. A distinct hand pose may need to be reconstructed; the upright sheet is not a desk-contact reference. |
| Right hand | Separate hand/palm and fingers; design a pen grip. | Provide a writing/grip pose and a chest-contact pose. The source sheet does not show either action pose. |

### Suggested initial depth order

Back hair; neck; torso/cardigan; upper arms where they pass behind the torso; head; shirt collar; face features; forearms; hands; hand-held pen. This is only a starting order. In each action pose, choose arm/torso ordering that preserves the intended overlap and keep the ledger, desk, and background as separate scene elements. Validate the order from the chosen camera view; do not infer screen-side ordering from the anatomical left/right labels.

## 3. Scene 1 pose and action requirements

The script establishes that Richard writes in his leather ledger in his private study, clutches his chest, the brass key falls onto the ledger, and Richard collapses. The detailed hand assignments and desk interactions below are required construction targets from this task; where they are not specified by the script or shown in the references, they remain design decisions to validate.

| Beat | Required construction target | Validation notes |
|---|---|---|
| Writing | Establish an upright seated/desk pose with the **right hand holding a pen** over an open ledger. The left hand initially rests on the desk. | Neither the reference sheet nor the background source supplies a cutout writing pose. Design the arm angles, grip, contact point, and ledger placement against the chosen camera framing. |
| Chest clutch | Move Richard's right hand from the writing area to his chest while preserving a readable shoulder/elbow/wrist path. | The script says “clutches his chest” but does not assign a hand. Right-hand use is a required staging choice here, not a measured/source pose. Design hand contact and forearm occlusion at construction. |
| Left-hand brace | Keep the left hand available to brace against the desk as the upper body drops. | This desk-brace action is a construction requirement, not a pose visible on the sheet. Design a planted palm/finger shape and prevent sliding or visible gaps. |
| Alarm | Transition brows, eyes/lids, and mouth to an alarmed expression. | The sheet includes a startled/open-mouth portrait and a worried portrait as visual references. Neither is a separated expression asset; trace and validate the chosen combination. |
| Upper-body collapse | Animate head and upper torso pitching/dropping after the chest clutch, with the left hand bracing. | The sheet contains upright views only. Collapse angle, final contact, timing, secondary motion, and any lower-body movement require authored staging and review; no coordinates are specified here. |
| Key continuity | Stage the brass key falling onto the ledger as required by the Scene 1 script. | The key and ledger must be independently controllable scene props; impact location and timing require shot/layout decisions. |

## 4. Joint and overlap requirements

`joints.json` currently contains no measured joint landmarks. The positions below are semantic attachment regions only, not pixel coordinates or implied measurements. Mark and validate them on the chosen traced construction artwork before rig setup.

| Joint/transition | Intended relationship | Validation required |
|---|---|---|
| Left shoulder pivot | Left upper arm to torso/cardigan. | Locate on traced silhouette; validate full resting and bracing arcs without a shoulder gap or torso clipping. |
| Right shoulder pivot | Right upper arm to torso/cardigan. | Locate on traced silhouette; validate writing-to-chest path and overlap at the chest. |
| Left elbow pivot | Left upper arm to left forearm. | Confirm bend direction, sleeve continuity, and no exposed joint through brace motion. |
| Right elbow pivot | Right upper arm to right forearm. | Confirm writing and chest-clutch bends; validate sleeve continuity throughout travel. |
| Left wrist pivot | Left forearm to left hand. | Validate desk contact and brace orientation without a visible cuff/skin gap. |
| Right wrist pivot | Right forearm to right hand. | Validate pen grip and chest-contact transitions; hand orientation needs pose-specific review. |
| Neck/head pivot | Head/neck relative to torso and collar. | Locate after tracing; test head tilt and collapse with hair, jaw, and collar overlaps intact. |

### Required overlap coverage

- Extend upper-arm artwork beneath the torso/cardigan at each shoulder root; do not terminate both pieces on the visible contour.
- Extend forearms beneath upper-arm/sleeve ends at elbows and hands beneath cuffs at wrists. Keep hidden coverage adequate for the full planned rotations.
- Extend the neck under both head and collar; extend the hair-back mass under the head silhouette.
- Keep collar edges beneath/around the neck and above the torso without a gap during head/torso movement.
- Use hidden overlap, not visible empty wedges, to cover joints. Do not add fabricated transparent pieces to the repository as a substitute for traced/reconstructed artwork.
- Record any joint position as unmeasured until placed on the high-resolution source and reviewed in the construction pose. Update analysis data only through a separately reviewed measurement pass; this specification does not change `joints.json`.

## 5. Scene 1 prop inventory

No separate Scene 1 prop artwork is recorded in the current repository inventory. The private-study illustration visibly includes a desk and green banker lamp as part of the flattened background, but they are not independently movable prop layers.

| Prop | Current state | Preparation requirement |
|---|---|---|
| Open leather ledger | No separate asset found. The script identifies Richard's leather ledger; its open state and readable placement are needed for writing and the key landing. | Reconstruct/illustrate as a separate controllable prop; design pages, cover, opening angle, writing area, and key contact surface. Do not treat background paper as the ledger without visual confirmation. |
| Pen | No verified separate pen asset. A pen-like object in the flattened study plate is not a confirmed isolated asset. | Reconstruct/illustrate as a separate prop; match the right-hand grip and writing angle. |
| Brass key | Episode inventory marks it missing; no separate asset found. Scene 1 script requires it to fall onto the ledger. | Reconstruct/illustrate as a separate controllable prop; validate silhouette, scale, fall path, and landing. |
| Desk | Present within the private-study background image, not separate. | Use the baked-in desk for a fixed composition. Reconstruct a separate desk only if camera movement, independent occlusion, or hand-contact motion requires it. |
| Green banker lamp | Present within the private-study background image, not separate. | Keep baked into the static plate unless a separate light/prop move is required; any such layer would need reconstruction. |

The current Episode 1 `prop_ids` for Scene 1 list `prop_leather_ledger` and `prop_brass_key`; they do not list the pen, desk, or lamp. This document does not modify that inventory or the episode schema.

## 6. Background preparation for 1080 × 1920

- Source: `episodes/ep01/backgrounds/richards_private_study_night_page18.png`, **1530 × 1980 px**. It is an unaltered full-page render with broad white page margins and a neighboring section heading below the study illustration. The study art itself contains the desk and banker lamp.
- Preserve this source file unchanged as the master. Do not stretch it or overwrite it.
- Make any future composition crop as a separate derived background asset. First crop to the full study illustration bounds, removing page margins and neighboring text while retaining important room and desk details. The current record does not contain approved illustration crop coordinates; determine and visually review them before export.
- For a full-bleed 1080 × 1920 scene, use a proportional **cover** fit on that cropped illustration: scale uniformly by `max(1080 / crop_width, 1920 / crop_height)`, then crop the excess dimension(s) to the target frame. Choose the crop/focal position to retain the window, desk surface, lamp, and useful contact area. Do not distort aspect ratio.
- If review shows that cover cropping would remove essential study details, use a proportional **contain** fit instead and fill the remaining bars with an approved background treatment; do not stretch to fill.
- No scene-ready crop or 1080 × 1920 background has been created as part of this preparation specification.

## 7. Asset readiness

“Reference available” means a source image exists for reference. “Production ready” means a traced/reconstructed, separately usable asset has been reviewed for the intended shot. These are intentionally distinct.

| Asset group | Reference available | Production ready | Work still required |
|---|---|---|---|
| Richard reference sheet, 902 × 505 | Yes | No | Keep as preserved lower-resolution source; do not overwrite. |
| Richard reference sheet, 1564 × 874 | Yes | No | Higher-resolution flattened reference only; trace required for production layers. |
| Threshold-55 foreground proxy | Yes | No | Not alpha; do not use as a puppet cutout. |
| Character layers listed in section 2 | Reference sheet exists | No | Trace/segment from source and validate each part; no parts exist yet. |
| Private study background, 1530 × 1980 | Yes | Partially usable as a static source plate; not ready as a 1080 × 1920 scene plate | Non-destructive crop, proportional framing, and visual review required. |
| Open leather ledger | No separate asset found | No | Reconstruct as a controllable prop. |
| Pen | No verified separate asset found | No | Reconstruct as a controllable prop and design right-hand grip. |
| Brass key | Episode inventory says missing | No | Reconstruct as a controllable prop and design fall/landing. |
| Desk and green banker lamp | Visible only in the flattened study image | Usable only as baked-in background details | Keep static, or reconstruct separately if shot requirements need independent movement/occlusion. |
| Scene 1 poses and animation | Pose concepts are described in this document; no action artwork exists | No | Construct writing, chest-clutch, left-hand brace, alarm, key fall, and head/upper-body collapse; animate and review timing/continuity. |

## 8. Episode inventory decision

`episodes/ep01/episode.json` is intentionally unchanged. Its asset schema permits `readiness: "reference"`, but the current production service computes character readiness from whether a linked asset file exists and treats any existing linked image as ready. Linking the flattened reference sheet as the character asset would therefore incorrectly report the puppet as ready, and the existing production test expects all Episode 1 character-readiness values to remain missing. Until readiness computation and its tests distinguish reference availability from production readiness, keep the production inventory unchanged. The table above records the two statuses separately without changing schema or runtime behavior.

## 9. Remaining work before puppet construction

1. Approve the Scene 1 staging/layout: camera orientation, desk contact points, ledger position, key fall/landing, and whether the desk/lamp remain baked into the background.
2. Trace the reference-sheet parts into genuine, reviewed transparent layers. Design/reconstruct action-specific hands, writing pose, chest-clutch pose, and collapse-only coverage where the sheet provides no source pose.
3. Place and visually validate shoulder, elbow, wrist, and neck/head pivots on the actual traced artwork. Record coordinates only after measurement and review; the current `joints.json` remains `PARTIAL` and `not_measured`.
4. Create separate ledger, pen, and brass-key assets; confirm whether the pen-like object in the study image is relevant before matching it.
5. Produce and review a non-destructive crop/fit of the private-study plate for 1080 × 1920.
6. Only after these assets and pivots pass review, begin rigging and Scene 1 animation. None of those construction or animation steps has been performed here.

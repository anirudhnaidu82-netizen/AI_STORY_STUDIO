# Krita Quick Guide — Richard Hayes Tracing Workspace

## Start safely

1. Open `richard_hayes_scene1_tracing.ora` in Krita.
2. In the Layers docker, leave `Reference Guide — Richard front view (LOCKED)` visible and locked.
3. Select the layer for the part you will trace. All character layers are blank; some are named by anatomy (for example, `Left Eye — anatomical left`) rather than suffixed with “empty tracing layer.” Retain the anatomical left/right labels.
4. Save your working document as a new `.kra` file. Do not overwrite either source reference image or the starter `.ora`.

## Trace a visible component

1. Select the layer for the part being traced, such as `Head and Face — empty tracing layer`.
2. Use the Freehand Brush tool (`B`) for a hand-drawn contour, or choose the Bezier Curve tool from the toolbox for controlled paths.
3. Trace only visible source shapes. Preserve the source outline and colors. Use the same registered canvas; do not resize the character to fit a layer.
4. For parts that overlap (hair/head, shoulder/torso, elbow/forearm, wrist/hand), leave adequate hidden overlap in the construction. Do not infer hidden anatomy; document and review any new reconstruction.

## Clean edges without damaging the reference

- Prefer a vector shape or selection on the active tracing layer, then fill/stroke on that layer.
- To clean an edge, use a selection and erase only on the active artwork layer. Keep the reference guide locked.
- For reversible cleanup, right-click the artwork layer and add a transparency mask if available in the context menu. Paint black on the mask to hide and white to restore; do not erase pixels from the reference layer.
- Toggle the guide visibility to inspect the artwork against transparency. The checkerboard indicates transparent canvas; do not fill the empty canvas unless the design explicitly requires an opaque background.

## Export one component as a transparent PNG

This method uses the regular canvas export and does not depend on an optional Krita export plugin:

1. Save the `.kra` document first.
2. In the Layers docker, hide every layer except the component to export. In particular, hide the locked reference guide and all other artwork layers.
3. Confirm the canvas shows transparency around the part (checkerboard).
4. Choose **File → Export…** or **File → Export As…**, enter a new `.png` filename, and select PNG format.
5. In PNG export options, retain alpha/transparency. Do not flatten onto a solid color.
6. After export, restore the visibility states and save the `.kra` again.

Each exported layer should remain at the full 800 × 1800 px canvas size to preserve registration. If a cropped component PNG is ever required, document its crop offset separately so it can still be aligned later.

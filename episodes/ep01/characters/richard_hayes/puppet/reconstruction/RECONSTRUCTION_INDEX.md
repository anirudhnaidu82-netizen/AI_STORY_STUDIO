# Richard Hayes reconstruction versions

The current manifest points to **`v5/`**. That folder contains the latest generated provisional reconstruction set, including the SVG clip-path master, registered PNG layers, OpenRaster file, and report.

- `../reconstruction/` contains the first baseline output, retained without overwriting.
- `v2/` contains the refined visible-mask pass. It corrects the front-hair exclusion from the head mask and extends the visible sleeve masks.
- `v3/` records corrected source-image/canvas coordinate metadata and mask bounds. It remains provisional and is not approved production artwork.
- `v4/` records source/output hashes and corrected provenance fields.
- `v5/` separates the visible shirt front from the collar flaps. It is the current manifest target, remains provisional, and is not approved production artwork.
- Rerun the generator with a new unused revision name; the generator refuses to replace existing files.

All versions reuse visible pixels from the extracted front view. They do not reconstruct unseen anatomy or Scene 1 action poses.

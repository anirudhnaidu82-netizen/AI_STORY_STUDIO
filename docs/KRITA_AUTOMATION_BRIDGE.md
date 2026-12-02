# Krita Automation Bridge

This bridge adds a small, in-process Krita Python docker for the Richard Hayes artwork workflow. Krita remains the editing and approval authority; the bridge does not generate character art, rig, animate, modify the renderer, or mark imported work approved automatically.

## What is included

- `tools/krita_plugin/ai_story_studio.desktop` and the adjacent `ai_story_studio/` package register the **AI STORY STUDIO** docker.
- `asset_workflow.py` resolves only the configured Richard project paths, reads and writes the asset manifest, validates RGBA PNG data, and safely finalizes exports.
- `reference_extraction.py` uses standard-library PNG decoding and a feathered color-key matte to extract three complete body-view references and six expression busts. It deliberately does not attempt unsafe internal puppet-part segmentation.
- `episodes/ep01/characters/richard_hayes/puppet/asset_manifest.json` lists planned production components and separate reference-only cutouts. Reference cutouts remain unapproved and are never production-ready.
- `puppet/source_layers/` is the import inbox for manually prepared/generated working PNGs. Only files whose basename matches a manifest asset ID can be imported.
- `puppet/exports/` is created when the first export is requested. It holds approved, validated PNGs and is kept separate from the source reference and editable Krita document.
- `puppet/candidates/` is the separate, non-production destination for traced-layer candidate PNGs and their export report. Candidate creation does not update the manifest.

The bridge intentionally does not modify `episode.json`, `joints.json`, the renderer, the OpenRaster tracing starter, or the source reference. The existing flattened Richard sheet and empty tracing layers are not production-ready character assets.

## Install in Krita 5.3.5

1. In Krita, open **Settings → Manage Resources…** and select **Open Resource Folder**. On this Windows setup, the executable is `C:\Program Files\Krita (x64)\bin\krita.exe`; use Krita's resource-folder command rather than guessing a profile path.
2. Close Krita.
3. In the resource folder, create `pykrita` if it is absent. Copy `tools/krita_plugin/ai_story_studio.desktop` into `pykrita/`, and copy the complete `tools/krita_plugin/ai_story_studio/` folder beside it. If an earlier bridge version is installed, replace its package with the updated files before restarting.
4. Start Krita. Open **Settings → Configure Krita → Python Plugin Manager**, enable **AI STORY STUDIO**, and restart Krita.
5. Open **Settings → Dockers → AI STORY STUDIO**.

Do not install packages. The plugin uses Krita's bundled Python, Qt, and scripting API. A user-wide plugin copy is not made by this repository change.

## Configure and connect

1. Select **Choose project folder…** and choose the repository root (the folder containing `episodes/ep01/episode.json`). The choice is saved in Krita's settings. If the active document is already inside the repository, the docker attempts to discover the root once.
2. Open the Richard tracing `.ora` or your saved `.kra`, then click **Connect / refresh document**. The panel shows the active document dimensions and a read-only layer hierarchy.
3. Put a reviewed working PNG directly in `episodes/ep01/characters/richard_hayes/puppet/source_layers/`. Its filename must match a manifest ID, for example `head.png`, `left_hand.png`, or `right_hand_pen_grip.png`.
4. Click **Refresh assets**, select one or more listed PNGs, and choose **Import selected PNGs**. Imports must be decodable, 8-bit RGBA PNGs with visible pixels and fully transparent pixels. A Krita paint layer is added with a stable `AI_STORY_STUDIO_ASSET:<id>` name; imported artwork remains pending and unapproved.

To regenerate the reference cutouts using only the existing Python environment, run from the repository root in PowerShell:

```powershell
$env:PYTHONPATH = ".\tools\krita_plugin"
& ".\backend\.venv\Scripts\python.exe" -m ai_story_studio.reference_extraction --project-root "$PWD"
```

In the docker, select **Refresh assets → Import all extracted references**. Krita organizes them in the hidden **REFERENCE ONLY — extracted source views (non-production)** group; toggle its visibility to consult a cutout. The body-view and expression cutouts retain native pixel scale, with placement offsets recorded in the manifest. The existing tracing canvas is 800 × 1800 px. A full-canvas PNG is placed at `(0, 0)`; a registered 290 × 840 px production layer is placed at `(255, 450)`. Other production-component sizes are rejected rather than guessed or stretched.

The extractor creates whole-view cutouts, not face, hair, clothing, limb, or hand layers. See the [extraction report](../episodes/ep01/characters/richard_hayes/puppet/specifications/automated_reference_extraction_report.md) and [source-layer notes](../episodes/ep01/characters/richard_hayes/puppet/source_layers/README.md).

Asset paths are confined to the selected repository's Richard `source_layers`, `exports`, `candidates`, and manifest locations. The bridge rejects path traversal, symbolic-link escapes, unknown asset IDs, and unsupported PNG data. The active document may be viewed even when unsaved, but its source-document path is recorded only if it is inside the configured project.

## Provisional vector reconstruction

The standard-library reconstruction command creates editable SVG clip-path groups plus registered RGBA working PNGs and a layered OpenRaster copy under `episodes/ep01/characters/richard_hayes/puppet/reconstruction/`. Existing output folders are never overwritten. The source raster stays embedded at native scale; the SVG masks are estimated segmentation paths, not a fully vector-redrawn character. Their joints are provisional estimates from the upright front view.

Run it with the configured backend interpreter:

```powershell
$env:PYTHONPATH = ".\tools\krita_plugin"
& ".\backend\.venv\Scripts\python.exe" -m ai_story_studio.puppet_reconstruction --project-root "$PWD" --revision v6
```

In the updated docker, **Import provisional reconstruction layers** adds the manifested PNGs to a clearly labeled group in the active RGBA8 document, preserving existing/reference layers. The document is not saved by the importer. The manifest records the generated source path and technical PNG validation but leaves approval pending and production readiness provisional. Hidden anatomy, writing/contact poses, articulated bends, and the collapse pose are not generated.

## Export traced candidates (non-production)

Use **Export traced candidates (non-production)** to read the current Krita document's paint layers and write eligible, non-empty layers to `puppet/candidates/<asset-id>.candidate.png`. This is a separate action from production export:

- A layer must be labeled exactly `AI_STORY_STUDIO_ASSET:<asset_id>`. For compatibility with the current tracing document only, the exact names `Left Eye — anatomical left`, `Right Eye — anatomical right`, `Left Eyelids — anatomical left`, and `Right Eyelids — anatomical right` map to their manifest IDs.
- Reference-only IDs, malformed/unknown labels, and untagged layers are skipped and listed in `traced_candidate_export_report.md`. Empty named layers are skipped. The exporter does not infer a body part from an arbitrary layer name.
- Eligible pixels are read from `(0, 0)` across the full document canvas. The PNG keeps the document dimensions and pixel registration; no crop or scaling is applied. Krita's 8-bit BGRA bytes are written as RGBA PNG pixels.
- Existing candidate PNGs are never replaced. Resolve name/path collisions before exporting again; do not delete candidates implicitly.
- The report records the source layer, full-canvas dimensions, alpha transparency, visible bounds, and SHA-256. It labels outputs as candidates and does not claim anatomical completeness or production readiness.
- The action does not save or change the `.kra`, and it does not change any approval, export, or validation fields in `asset_manifest.json`. Human review and the separate approval action remain required before production export.

## Human approval and export

1. For production artwork, visually inspect the imported layer in Krita, including its proportions, outline, transparent edges, and any reconstructed regions. Extracted view cutouts are reference-only and cannot be exported as production assets.
2. Select the corresponding layer(s) in Krita's Layers docker and click **Approve selected layer(s)…**. Confirm the dialog only after review. This is the only action that changes an imported asset to approved; imported or generated files are never auto-approved.
3. Select approved paint layer(s) and click **Export approved selected layer(s)**. The bridge supports RGBA 8-bit documents, validates the PNG bytes/CRC/decompression/dimensions/alpha, writes to `puppet/exports/<asset-id>.png`, and updates the manifest to `validated` only after successful validation.
4. An existing export is never replaced silently. The bridge asks for explicit confirmation; **No** preserves the existing file. Validation or filesystem errors are shown in the panel and in a warning dialog.

The export preserves the full document canvas registration and the selected paint layer's pixel alpha. Group, vector, mask, non-RGBA8, and incompatible layer data are rejected instead of flattened implicitly.

## Manifest and validation fields

Each component records its ID, character, component, anatomical side, source document/file, exported path, pixel dimensions, image format, transparency, workflow status, approval status, validation status, and timestamps. The initial manifest has no approved, exported, or validated assets. Status transitions are:

`planned → imported → approved → exported → validated`

The output is validated after it is atomically placed at its final path; a validation failure leaves the manifest at `exported`/`not_run` rather than reporting success. The backend episode inventory is not changed by this manifest and continues to determine its own readiness.

Automated validation requires a non-interlaced RGBA 8-bit PNG, valid chunk checksums, complete decompression, positive bounded dimensions, at least one fully transparent pixel, and at least one visible pixel. This catches opaque white/solid-background images that have no real transparent pixels; human visual review is still required for semantic mistakes such as a background painted inside an otherwise transparent edge.

## Tests and limitations

Run the focused checks from the repository root:

```powershell
& .\backend\.venv\Scripts\python.exe -m pytest .\backend\tests\test_krita_asset_workflow.py
```

The unit tests cover project-root resolution, traversal/symlink rejection, manifest state transitions, PNG decoding and alpha checks, reference matte output and fidelity, explicit overwrite confirmation, reference-only export rejection, full-canvas candidate registration, empty-layer skipping, exact labels, candidate overwrite refusal, and plugin metadata/package syntax.

The updated plugin files have not been reloaded into Krita for this change. Copy the updated package to Krita's resource folder and restart. In the active tracing document, smoke-test the candidate action, verify the report and transparent full-canvas PNGs, and confirm the `.kra` remains unsaved/unchanged. Also verify importing/organizing the nine cutouts, toggling their hidden group, and the reference-only production-export block. The reference cutouts are not independent Richard puppet-part artwork; no hidden anatomy or animation has been generated.

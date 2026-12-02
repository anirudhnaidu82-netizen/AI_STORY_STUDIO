# Episode 1 source asset extraction

Source: gemininew(2).pdf (21 pages; source SHA-256: A2ABE8D33DB865994B5D51201F2863C8BF67518D0A648034E4BC3FA8C04A0F32)
Source file used: C:\Users\Anirudh\AppData\Local\Temp\codex-file-preview-lnigs3\gemininew(2).pdf
Extraction date: 2026-12-02

## Richard Hayes reference sheet

- Repository file: episodes/ep01/characters/richard_hayes/reference/richard_hayes_reference_sheet.png
- Content verified visually: Richard Hayes character reference sheet.
- Source page: physical PDF page 15 (1-based). The prior conversation summary calls it page 16; physical page 16 begins the Ethan sheet. Page 15 is used because it visibly contains Richard, as labeled in the PDF.
- Method: rendered physical PDF page 15 with Poppler at 180 dpi, then cropped the Richard artwork region from that render; no redraw or tracing.
- Dimensions: 902 x 505 px
- SHA-256: 95BAEA7D16974BD609D135B153B868BDC3E8DF064145CD18F01BFB14299DF829

### High-resolution Richard Hayes reference sheet

- Repository file: `episodes/ep01/characters/richard_hayes/reference/richard_hayes_reference_sheet_hires.png`
- Source: `gemininew(2).pdf`, physical PDF page 15 (1-based); source PDF SHA-256: `A2ABE8D33DB865994B5D51201F2863C8BF67518D0A648034E4BC3FA8C04A0F32`.
- Render method: Chrome PDFium at 325% zoom with a 96 CSS-pixel/inch baseline and device scale factor 1, equivalent to approximately 312 DPI. The PDF page was visually verified as Richard Hayes's sheet.
- Crop coordinates: page-local raster rectangle `x=197, y=2175, width=1564, height=874` px. Equivalent coordinates in the render viewport were `x=515, y=2241, width=1564, height=874` px; the page origin in that viewport was `(318, 66)`.
- Dimensions: 1564 x 874 px; PNG resolution metadata: 311.988 x 311.988 DPI.
- The tight crop includes all three full-body views and all six expression portraits, without surrounding PDF page margins or neighboring text.
- SHA-256: `3FB742005B3D6B67F9BDD22FE7B1C6EFA243D5B123D85BD6C4CBA7D06DF13408`.
- Visual verification: the new render has clearer linework and about 1.73 times the linear pixel dimensions of the existing 902 x 505 px sheet. This is suitable as a detailed raster reference for puppet preparation, but it does not provide separated layers, hidden anatomy, or a production-ready rig.

## Richard's Private Study (Night)

- Repository file: episodes/ep01/backgrounds/richards_private_study_night_page18.png
- Content verified visually: Richard's Private Study (Night), matching the heading immediately before the image in the PDF.
- Source page: physical PDF page 18 (1-based).
- Method: rendered the complete PDF page with Poppler at 180 dpi; the page render is preserved as the asset to retain the source artwork without alteration.
- Dimensions: 1530 x 1980 px
- SHA-256: AD0816919BBD1187ED218801025BA7416C50E6F4ABF5EC776FE38848B054100B

All listed dimensions are raster pixel dimensions. No character measurements, joints, rigging landmarks, or inferred artwork values were created. The original PDF was read only and left unchanged.

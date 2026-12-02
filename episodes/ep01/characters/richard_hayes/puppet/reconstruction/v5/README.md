# Richard Hayes — Procedural Puppet Reconstruction (Provisional)

- Purpose: registered working layers for construction and animation layout; not approved production artwork.
- Source view: `episodes/ep01/characters/richard_hayes/puppet/source_layers/reference_front_full_body.png` (270 × 804 px).
- Source image: `episodes/ep01/characters/richard_hayes/reference/richard_hayes_reference_sheet_hires.png`; SHA-256 `3fb742005b3d6b67f9bdd22fe7b1c6efa243d5b123d85bd6c4cba7d06df13408`.
- Canvas: 800 × 1800 px; source crop placed without scaling at `(268, 473)`.
- Method: original antialiased RGB pixels are clipped by editable SVG vector paths. The source crop origin is `(33, 43)` in the high-resolution sheet; its canvas placement is `(268, 473)`. Each PNG uses the same full-canvas registration.
- Geometry: estimated from the visible front view; joint boundaries are provisional, not measured landmarks.
- Reconstruction: no hidden anatomy, writing grip, chest-contact pose, desk-rest/brace pose, or collapse pose is synthesized.
- Human approval remains pending. PNG validation covers decoding, RGBA alpha, dimensions and non-empty transparency only.

SVG master: `richard_hayes_puppet_reconstruction.svg`

| Asset | Source-derived visible part | Side | Source mask bbox (sheet px) | Canvas mask bbox (px) | Output | SHA-256 |
|---|---|---|---:|---:|---|---|
| `hair_back` | Back hair (visible silhouette) | not applicable | `(76, 45, 253, 165)` | `(311, 475, 488, 595)` | `hair_back.png` (800 × 1800) | `1087aa3f3f43062144a771c867dd99ce4343786a94e348259d6c74fbe3dd04af` |
| `hair_front` | Front hair (visible cap) | not applicable | `(103, 49, 236, 109)` | `(338, 479, 471, 539)` | `hair_front.png` (800 × 1800) | `1bc512c674f658d36830e51f4c1d41febfae780b1ede4030470328350421364a` |
| `head` | Head, ears and face base | not applicable | `(101, 74, 236, 217)` | `(336, 504, 471, 647)` | `head.png` (800 × 1800) | `4796344e40319cc83c6b8c2034f141b76602fd7a0bc5bb7b511c0c5cfe604458` |
| `left_eyebrow` | Left eyebrow (anatomical left / image-right) | left | `(184, 108, 218, 121)` | `(419, 538, 453, 551)` | `left_eyebrow.png` (800 × 1800) | `4eb058c7dd1bf67bd2a6428a251d74125bc518109ab4e494f7ac8a4ada3bfc34` |
| `right_eyebrow` | Right eyebrow (anatomical right / image-left) | right | `(119, 109, 155, 121)` | `(354, 539, 390, 551)` | `right_eyebrow.png` (800 × 1800) | `acf996f1aa29ff8104ff1689202da30bee4d8b9796e10f7a44f9be4d03310270` |
| `left_eye` | Left eye (anatomical left / image-right) | left | `(184, 122, 214, 138)` | `(419, 552, 449, 568)` | `left_eye.png` (800 × 1800) | `0350aa753b45c6f0f0f59a0a5b52cadc58638d2d571496ceef8beebf357fcd11` |
| `right_eye` | Right eye (anatomical right / image-left) | right | `(123, 122, 152, 138)` | `(358, 552, 387, 568)` | `right_eye.png` (800 × 1800) | `51cfc358971b2212234932a979cfd89fdb61923cd1de073a06514c5d5d8f6bce` |
| `left_eyelid` | Left eyelid (anatomical left / image-right) | left | `(181, 117, 218, 141)` | `(416, 547, 453, 571)` | `left_eyelid.png` (800 × 1800) | `7124900697ef5b62278ec72c94aeab3a18c2c6152291de453f0fbf92aafa9140` |
| `right_eyelid` | Right eyelid (anatomical right / image-left) | right | `(120, 117, 156, 141)` | `(355, 547, 391, 571)` | `right_eyelid.png` (800 × 1800) | `78bef1afffcf12588deb6f5d56cddbf33786d3d1c28bbff5c16f3b8aa22861c4` |
| `mouth_resting` | Resting mouth (source expression) | not applicable | `(144, 176, 188, 193)` | `(379, 606, 423, 623)` | `mouth_resting.png` (800 × 1800) | `a1a603482378700a9dcd31757c1bc73bd713a0b71d2f2baf4526f2b32f2fada1` |
| `neck` | Neck (visible) | not applicable | `(136, 186, 209, 255)` | `(371, 616, 444, 685)` | `neck.png` (800 × 1800) | `aaeb79f757b50ffa2bd72045f27037090585353db619945519d1f6a5708edacf` |
| `shirt_collar` | Shirt and collar (visible) | not applicable | `(133, 198, 210, 255)` | `(368, 628, 445, 685)` | `shirt_collar.png` (800 × 1800) | `769386f7b0e053d71e7f0645aee759cf1d1835fe276d2844bddfb7dea0bd8f9a` |
| `shirt_front` | Shirt front (visible) | not applicable | `(139, 232, 206, 344)` | `(374, 662, 441, 774)` | `shirt_front.png` (800 × 1800) | `3df4e020e8f049051a07e46d05dbf342e0c2341694c4c136abf2c372214aa857` |
| `torso_cardigan` | Torso and cardigan body | not applicable | `(82, 205, 256, 494)` | `(317, 635, 491, 924)` | `torso_cardigan.png` (800 × 1800) | `4bf01de283ab5d3c6e0bf081c64fa2ef728b209003c05a7ec5a77ac2794df66f` |
| `right_upper_arm` | Right upper arm (anatomical right / image-left) | right | `(40, 224, 117, 398)` | `(275, 654, 352, 828)` | `right_upper_arm.png` (800 × 1800) | `2386fb39d6f62c7c939c72bf3142ff947ee2d0ee1eeea349ed2f1a29bc00bd46` |
| `left_upper_arm` | Left upper arm (anatomical left / image-right) | left | `(222, 225, 297, 399)` | `(457, 655, 532, 829)` | `left_upper_arm.png` (800 × 1800) | `e01bfce11542dcda00c109d755b715da90f3d4a84b0edaf9da28af651b881af1` |
| `right_forearm` | Right forearm (anatomical right / image-left) | right | `(39, 373, 114, 491)` | `(274, 803, 349, 921)` | `right_forearm.png` (800 × 1800) | `93948d427a9bc4a4d472ebb08fbbc1caf7a7ff5100715d4b4e45a606ebf139cf` |
| `left_forearm` | Left forearm (anatomical left / image-right) | left | `(225, 373, 297, 491)` | `(460, 803, 532, 921)` | `left_forearm.png` (800 × 1800) | `021a92f067f5dac4876edea3c3960284a9f4a47f9b192148da656fa09505c602` |
| `right_hand` | Right hand (anatomical right / image-left) | right | `(75, 482, 113, 555)` | `(310, 912, 348, 985)` | `right_hand.png` (800 × 1800) | `52ff20813b0cc6e332e7287bde12c5a48d5b4ccf1583e71a7f762932689bdbfb` |
| `left_hand` | Left hand (anatomical left / image-right) | left | `(225, 482, 264, 555)` | `(460, 912, 499, 985)` | `left_hand.png` (800 × 1800) | `ada46083726fc3b76337daa1a6e23bc2090b8cd184e88275907e156c8d207dac` |
| `trousers` | Trousers waist and upper seat | not applicable | `(113, 474, 252, 548)` | `(348, 904, 487, 978)` | `trousers.png` (800 × 1800) | `85badf2d656a16f52557402ffd74ccda184fe3c5cd3258e54919151c32b867a5` |
| `right_leg` | Right trouser leg (anatomical right / image-left) | right | `(114, 525, 170, 800)` | `(349, 955, 405, 1230)` | `right_leg.png` (800 × 1800) | `0bc50d6abf840fbc6ae645cc42138bd9072dab542eb962f9141f5519d3e4cf47` |
| `left_leg` | Left trouser leg (anatomical left / image-right) | left | `(170, 525, 239, 801)` | `(405, 955, 474, 1231)` | `left_leg.png` (800 × 1800) | `33ab2736629a9ac379a1746416173f73891c02ba1bc7486fe68b2625d6e5f491` |
| `right_shoe` | Right shoe (anatomical right / image-left) | right | `(69, 781, 153, 844)` | `(304, 1211, 388, 1274)` | `right_shoe.png` (800 × 1800) | `e1ef088add09896f6399adecc1576cee444804b67f4ff6283723746c60ba57ff` |
| `left_shoe` | Left shoe (anatomical left / image-right) | left | `(184, 782, 264, 844)` | `(419, 1212, 499, 1274)` | `left_shoe.png` (800 × 1800) | `3f624b29b7521faa9a6e6e7c7d06b7179c459d72ea57508c98df7a09dd76449a` |

## Limitations and required validation

- Layer masks are conservative polygon segmentations over the reference raster, not newly authored vector character art. The embedded source artwork remains raster.
- The elbow, shoulder, wrist, waist and knee split positions are provisional. Mask overlap preserves only source-visible pixels and does not create complete hidden joints.
- Facial feature masks are approximate source excerpts; eye/lid masks are not production blink controls.
- The front-view hanging hands are not suitable for ledger writing, pen grip, chest clutch, desk contact or collapse.
- Inspect at the final render scale, check cut boundaries and test rotations before any production export. Keep the saved source KRA and original references unchanged.

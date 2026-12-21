# mas-max logo for the graduation sash

A metallic-gold version of the mas-max logo (eagle emblem and "mas -max", without the "BOOLEAN ROBOTICS" tagline) that matches the gold-on-black sash design.

| File | Use |
|---|---|
| `out/masmax_logo_gold.svg` | Vector logo in gold, transparent background. Give this to the sash designer. |
| `out/masmax_logo_gold.pdf` | The logo as a 10.9 × 15 cm PDF with a transparent background. It is the easiest file to send by WhatsApp (as a Document), and designers can open it. The gold shading is stored at 300 dpi. |
| `out/masmax_logo_gold.png` | The same logo, 1742 × 2400 px, transparent background (300 dpi at about 15 × 20 cm). |
| `make_sash_logo.py` | Makes the files above, plus a mock-up on a photo of the sash: `python3 make_sash_logo.py PHOTO.jpg` (needs `opencv-python-headless` and the `../cnc-logo` scripts). |

**Placement:** the top of the right-hand panel, in place of the single star, so it balances the institute emblem at the top of the left panel.

**Size:** on a sash panel about 12 cm wide, make the logo about 6–7 cm tall.

The strokes are slightly thicker than the CNC version so the logo stays bold at small sizes.

The mock-up (`out/sash_mockup.png`) is made from a personal photo and is not stored in the repository.

WhatsApp does not accept SVG as a photo. Send the PDF, or the PNG, as a **Document** (📎 → Document) so it is not compressed.

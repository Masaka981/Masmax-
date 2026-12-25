# mas-max Christmas greeting animation

A 10-second animated card for customers, built from the mas-max logo.

**What happens:** snow falls on a night sky; the eagle's bars fly in and lock together; "mas -max" drops in letter by letter; "BOOLEAN ROBOTICS" spreads out; a Santa hat bounces onto the eagle's head; "Merry Christmas" is written on in gold, followed by "& Happy New Year 2027", "Thank you for being with us this year" and "— the mas-max team —".

| File | Use |
|---|---|
| `out/masmax_christmas.mp4` | 1080 × 1920 (9:16), 30 fps, H.264, about 1.9 MB. For WhatsApp chats and Status, Instagram/Facebook Stories and TikTok. |
| `out/masmax_christmas_square.mp4` | 1080 × 1080. For Instagram/Facebook feed posts. |
| `out/masmax_christmas_poster.png` | The final frame as a still card. |
| `out/christmas.html` | The scene itself: open it in a browser and call `render(t)` for any time `t`. |
| `make_christmas.py`, `scene.html` | Build everything again: `python3 make_christmas.py` (needs Node with Playwright, and ffmpeg). Edit the wording at the top of `make_christmas.py`. |

Fonts: Great Vibes and Montserrat (SIL Open Font License, in `fonts/`), plus the logo's Orbitron lettering.

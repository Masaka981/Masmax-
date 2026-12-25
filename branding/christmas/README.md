# mas-max Christmas greeting animation

A 16.5-second animated card (in Swahili, with music) for customers, built from the mas-max logo.

**What happens:** snow falls on a night sky; the eagle's bars fly in and lock together; "mas -max" drops in letter by letter; "BOOLEAN ROBOTICS" spreads out; a Santa hat bounces onto the eagle's head; "Heri ya Krismasi" is written on in gold, followed by "na Mwaka Mpya 2027", "Asante kwa kuwa nasi mwaka huu" and "— Timu ya mas-max —"; finally the WhatsApp number 0654 946 787 and masmaxs.com pop in.

**Music:** a loud, bright "Jingle Bells" arrangement (bells, piano, bass, sleigh bells, kick) synthesised by `music.py`. The melody (1857) is public domain and every sound is generated, so there is no copyright problem posting it. Loudness is about −9 LUFS: louder than most phone videos.

| File | Use |
|---|---|
| `out/masmax_christmas.mp4` | 1080 × 1920 (9:16), 30 fps, H.264 + AAC audio, about 3.5 MB. For WhatsApp chats and Status, Instagram/Facebook Stories and TikTok. |
| `out/masmax_christmas_square.mp4` | 1080 × 1080. For Instagram/Facebook feed posts. |
| `out/masmax_christmas_poster.png` | The final frame as a still card. |
| `out/christmas.html` | The scene itself: open it in a browser and call `render(t)` for any time `t`. |
| `make_christmas.py`, `scene.html` | Build everything again: `python3 make_christmas.py` (needs Node with Playwright, and ffmpeg). Edit the wording, phone number and website at the top of `make_christmas.py`. |

Fonts: Great Vibes and Montserrat (SIL Open Font License, in `fonts/`), plus the logo's Orbitron lettering.

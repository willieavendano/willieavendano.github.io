# Manim pipeline

How the narrated concept videos for Physics get made: a Python scene file in this folder
is rendered with [Manim Community Edition](https://www.manim.community/), voiced with
ElevenLabs, and comes out the other end as an upload-ready `.mp4` plus a caption file.
There is no editing step — picture, narration, loudness and captions are all produced by
one command. Pairs with `docs/recording-kit.md`, which covers the two live-recorded
formats (tablet walkthroughs and phone demos).

## 1. Where it runs

Rendering happens on the Mac Mini (`lunalabmini`), which holds everything the pipeline
needs: Manim (`uv tool install manim`), ffmpeg, the three site fonts in `~/Library/Fonts`,
and the ElevenLabs API key (in `~/.hermes/.env`). The machine you edit on only needs `ssh`
and `rsync`. `render.sh` copies this folder to `~/render/phy-videos/` on the Mini, renders
there, and pulls the results back — the API key never leaves the Mini.

To set up a different render machine: `brew install ffmpeg cairo pango pkgconf uv`,
`uv tool install manim`, install Familjen Grotesk, Atkinson Hyperlegible Next and Fragment
Mono, and export `ELEVENLABS_API_KEY`. No LaTeX — see `eq()` below.

## 2. Rendering

From this directory:

```
./render.sh phy_u1_free_fall.py FreeFall            # draft: 720p15, silent, ~1 min, free
./render.sh phy_u1_free_fall.py FreeFall say        # draft with the macOS robot voice
./render.sh phy_u1_free_fall.py FreeFall final      # 1080p60 + ElevenLabs narration
```

Results land in `out/<SceneClass>/`:

- the `.mp4` — in `final` mode it is named by video code (`PHY-U1-free-fall.mp4`),
  loudness-normalized to −16 LUFS, with `PHY-U1-free-fall.srt` captions beside it;
- `sheet_NN.jpg` contact sheets — 3×3 tiles, one frame every 3 s — for checking layout
  without scrubbing through video.

`out/`, `media/` and `narration_cache/` are build output and are gitignored.

**Iterate in `draft`.** Draft mode estimates each line's length from its word count and
spends no ElevenLabs credits. Run `final` once the blocking and script are settled. Voice
clips are cached by content hash, so re-running `final` on an unchanged script is free;
editing one line re-voices that line and its two neighbors.

## 3. The narrator

`cushman.py` holds the voice settings. The current narrator is a stock ElevenLabs voice
("Brian") standing in until Willie's own voice clone exists in the account. To switch
every video to the clone, create `voice.env` in this folder:

```
ELEVEN_VOICE_ID=<voice id from the ElevenLabs voice library>
```

and re-run `final` for each scene. Audition clips of the stock candidates are in
`out/voice-auditions/`.

## 4. House style

The target is a blend of three teachers:

- **3Blue1Brown** — one idea per video, and the *picture* makes the argument. An equation
  appears as a description of something already on screen, never as a starting point.
- **The Organic Chemistry Tutor** — a concrete worked example with real numbers, every
  step shown, slowing down exactly where students slip.
- **Neil deGrasse Tyson** — open with wonder and stakes, talk *to* the viewer, short
  sentences, a little humor, and a reason this matters beyond the test.

Shape of a video (2½–4 minutes, roughly 400–600 spoken words):

1. **Hook** (≤15 s) — a question or image worth caring about. Miami flavor welcome.
2. **The one idea**, built visually.
3. **Worked example** in KDEA, using the same numbers as that week's slide deck so the
   video and the classroom agree.
4. **The trap** — the mistake most students make, named and defused.
5. **One-line recap**, then `self.end_card()`.

On screen: labels, numbers and key phrases only — never the narration transcript (the
`.srt` carries that). Something should move or change at least every ~5 seconds.

## 5. Writing a scene

Start from an existing `phy_u1_*.py`. The essentials, all from `cushman.py`:

```python
from cushman import *

class FreeFall(NarratedScene):
    VIDEO_CODE = "PHY-U1-free-fall"
    TITLE = "Free Fall"
    SUBTITLE = "Physics · Unit 1 · Kinematics"
    SCRIPT = {                       # ordered: beat name -> the words spoken
        "hook": "Drop a hammer and a feather on the Moon...",
        "g": "Near Earth's surface, that number is nine point eight...",
    }

    def construct(self):
        with self.narrate("hook") as b:          # audio starts here
            self.play(FadeIn(moon), run_time=b.span(0.3))   # ends 30% into the line
            b.until(0.7)                                    # hold for the punchline
            self.play(Indicate(hammer))
        # leaving the block waits out the rest of the line, then a short breath
        with self.narrate("g") as b:
            ...
        self.end_card()
```

- **`SCRIPT` is spoken text.** Write "nine point eight meters per second squared" and
  "v final", not "9.8 m/s²" and "v_f" — symbols go on screen, words go to the voice.
- **Never hardcode a line's length.** Pace with `b.span()`, `b.until()`, `b.remaining`;
  real audio differs from the draft estimate.
- **Equations without LaTeX:** `eq("v_f^2 = v_i^2 + 2aΔx")` gives real sub/superscripts
  in the site's mono face. Text helpers: `mono()`, `body()`, `display()`.
- **Geometry is computed, not eyeballed** — derive every position from the physics
  constants at the top of the file so the picture can't disagree with the numbers.
- **Stay in frame:** keep a 0.4-unit margin; `keep_in_frame()` fixes computed labels.

## 6. Palette

| Constant | Hex | Use |
|----------|-----|-----|
| `PAPER` | `#F7F7F4` | Scene background |
| `PAPER_DEEP` | `#EFEFEA` | Subtle panels |
| `INK` | `#141412` | Primary text, strokes |
| `INK_SOFT` | `#6E6E68` | Secondary text, reference axes |
| `LINE` | `#E3E3DE` | Hairline rules, grid |
| `BLUE` | `#0E406A` | The hero element, title-card band |
| `PALE_BLUE` | `#BDD4E7` | Soft fills |
| `C_POS` | `#0E406A` | Position / displacement |
| `C_VEL` | `#0B7A66` | Velocity |
| `C_ACC` | `#C8501A` | Acceleration, gravity |
| `C_HILITE` | `#B8860B` | A momentary "look here" |

The three series colors mean the same thing in every video, and are always paired with a
text label.

## 7. Upload (YouTube)

Follow **Upload workflow (YouTube)** in `docs/recording-kit.md` (title format, description
template, Unlisted by default). Upload `out/<Scene>/<VIDEO_CODE>.mp4`, add the `.srt` under
Subtitles, then paste the video id into the embed snippet in the course README's Materials
section.

## 8. Scenes

| File | Scene class | Video code | Serves |
|------|-------------|------------|--------|
| `phy_u0_vectors.py` | `VectorComponents` | `PHY-U0-vectors-components` | Unit 0 · Triangles & Vectors |
| `phy_u1_motion_graphs.py` | `MotionGraphs` | `PHY-U1-motion-graphs` | Unit 1 · Uniform Acceleration |
| `phy_u1_kinematic_equations.py` | `KinematicEquations` | `PHY-U1-kinematic-equations` | Unit 1 · Uniform Acceleration |
| `phy_u1_cart_lab.py` | `CartLabPreview` | `PHY-U1-cart-lab-preview` | Unit 1 · Cart Lab |
| `phy_u1_free_fall.py` | `FreeFall` | `PHY-U1-free-fall` | Unit 1 · Free Fall |
| `phy_u1_projectile.py` | `ProjectileMotion` | `PHY-U1-projectile-decomposition` | Unit 1 · Projectiles |

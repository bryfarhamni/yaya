# Style guide: learned writing pattern

Source: seven Goodnotes pages, "WWC 1"–"WWC 7" (interview profiles of
classmates), all written by Barry. Each page is A5 landscape (595×420 pt),
black fine pen on white. Each also has a pasted signature of the interviewee,
which is **not** part of the style and is never reproduced.

## Page layout

- **Centre:** "WWC n" in large capitals (cap height ≈ 35 px on a 900 px-wide page)
  inside a big rough rectangle. All main branches radiate from its edges.
- **Two kinds of nodes:**
  - *Labels* (category words) are **unboxed**: Nama, tempat, Asal Sekolah,
    Kelebihan, Kekurangan, disukai, tidak disukai, Alasan, Motivasi, Jalur
    masuk, Perasaan, ekspektasi, Pengalaman, Solusi, Harapan, Diri, Angkatan,
    tanggal, tahun, lokasi.
  - *Values* (the answers) are **boxed**, and are usually the leaf nodes.
- **Fixed positions** (clockwise from the top):
  - *Top:* Nama → full name (boxed, wide) → Nama panggilan → nickname.
  - *Top-right:* tempat → city → tanggal + tahun, each above its own box.
  - *Right:* Asal Sekolah → school → lokasi → city. Kelebihan and Kekurangan
    each fan out to 2–3 stacked boxes.
  - *Bottom:* disukai, tidak disukai, and Alasan → reason → Motivasi → motivation.
  - *Bottom-left:* Jalur masuk → SNBT/SIMAK → Perasaan → 2–4 small feeling boxes.
  - *Left:* ekspektasi, and Pengalaman → experience → Solusi → solution.
  - *Top-left:* Harapan splits into Diri and Angkatan, each with 2–3 boxes.
  - *Bottom-right:* left empty for a signature.
- Chains read label → value → sub-label → value.

## Letterforms

| trait | detail |
|---|---|
| Script | Fast **print**, letters mostly separate, never joined cursive |
| Stroke | Monoline, uniform width, round ends (Goodnotes fine pen) |
| Case | Mostly lowercase labels. Names and first words capitalised. Acronyms in caps (SMA, SNBT, IPK, FKUI, WWC) |
| **k** | Tall stem plus a detached "<", so it reads like "lc" ("lcelebihan") |
| **a** | Single-storey, open at the top, often looks like "u" ("Nama" ≈ "Nunu") |
| **g / y** | Same open descender hook; "tanggal" looks like "tanyyal" |
| **d** | Bowl plus a separate tall stem, like "cl" |
| **s** | Small, sometimes 3-like ("di3ukai") |
| **i / j** | Dot is a short dash, displaced to the right |
| **t** | Tall, the cross often extends to the right |
| **r** | A short hook |
| **W** | Wide, with rounded "U U" bottoms in "WWC" |
| **4** | Open-top "Ч"-like form |
| Size | Letter heights wobble ±10%. Capitals are sometimes used mid-word ("PerFeksionis") |
| Spacing | Loose letter spacing, broad round letters |
| Baseline | Drifts **uphill** to the right by a few degrees. Each word is slightly rotated on its own |
| Long words | Get squeezed toward the end, as if running out of room |

## Boxes

- Rough quadrilaterals, rarely axis-aligned; the top edge often tilts.
- Corners **overshoot**: lines extend past the corner and cross.
- The outline seldom closes cleanly. It is drawn as 1–4 strokes with gaps or overlaps.
- Some boxes are puffy blobs or cloud shapes, and some have a bracket-like left side.
- Padding is tight. Text sometimes touches the box edge.

## Connectors

- Single quick strokes, nearly straight, with a slight bend.
- They start at the edge of the parent and stop at (or just short of) the child.
- One label can fan out to several boxes; the lines sometimes cross other lines.

## Parameters in `hand.py` that encode this

`wide = 1.15` (broad letters), `gap = 0.24` (letter spacing),
`SPACE = 0.85` (word spacing), point jitter σ = 0.06, size jitter σ = 0.09,
uphill ≈ 2°, line height 2.7 × x-height in boxes, pen 1.6 / 900.

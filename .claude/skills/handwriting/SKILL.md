---
name: handwriting
description: Write in Barry's handwriting. Renders pages that look hand-drawn with a stylus in Goodnotes, learned from his WWC interview mind maps. Use when the user asks for something "in my handwriting", "handwritten", a new WWC profile or interview mind map, a hand-drawn mind map or concept map, or handwritten notes. Outputs PNG, SVG or PDF (A5 landscape).
---

# Handwriting (Barry's Goodnotes style)

Turns text or structured data into a page that looks like Barry drew it with a
stylus: monoline black pen, quick print letters, wobbly boxes and loose
connector lines. The style was learned from seven "WWC" interview mind maps;
`reference/style-guide.md` lists every trait it copies.

Everything is drawn from custom single-stroke glyphs (`scripts/hand.py`).
There is no font file and nothing to install beyond Python 3 + Pillow.

## Modes

All commands run from this skill's `scripts/` folder. The output format follows
the file extension: `.png`, `.svg` or `.pdf`.

### 1. `profile`: a WWC interview page (the sample format)

```bash
python3 handwrite.py profile ../examples/profile.json -o wwc8.png --seed 1
```

Profile JSON fields. All are optional; give a string or a list of strings. A list
becomes several stacked boxes.

| field | branch on the page |
|---|---|
| `number` | centre box "WWC n" |
| `nama`, `panggilan` | Nama → full-name box → Nama panggilan → nickname |
| `tempat`, `tanggal`, `tahun` | tempat → city → tanggal / tahun |
| `asal_sekolah`, `lokasi` | Asal Sekolah → school → lokasi |
| `kelebihan`, `kekurangan` | strengths / weaknesses (lists) |
| `disukai`, `tidak_disukai` | likes / dislikes |
| `alasan`, `motivasi` | Alasan → reason → Motivasi → motivation |
| `jalur_masuk`, `perasaan` | Jalur masuk → SNBT/SIMAK… → Perasaan → feelings |
| `ekspektasi` | expectation |
| `pengalaman`, `solusi` | Pengalaman → experience → Solusi → solution |
| `harapan_diri`, `harapan_angkatan` | Harapan → Diri / Angkatan |
| `extra` | `{"Label": ["value", …]}` for any additional branches |

To build a profile from interview notes, fill this JSON first, keeping the
interviewee's own short phrasing in Indonesian, as in the samples (2–5 words per box).

### 2. `map`: any mind map

```bash
python3 handwrite.py map ../examples/map.json -o map.png
```

Node spec: `{"canvas":[900,634], "nodes":[…]}`. Each node takes:
`id`, `text`, `x`, `y` (canvas units, 900×634), `size`
(`big`|`name`|`label`|`value`|`small` or a number = x-height),
`box` (`true`, or a style: `sides`|`two`|`loop`|`blob`), `parent` (the node
it connects to), `wrap` (max characters per line), `fixed` (never moved),
`align` (`left`|`center`), `spine` (`left`|`right`: children hang off one
vertical rule, as in tree-style pages), `link: "elbow"` (right-angled
connector to the parent, optional `elbow_x`).
Top-level extras: `"images": [{"id","src","x","y","w","h","parent"}]` pastes
a photo (fitted inside w×h, kept clear of text, and connectable by id), and
`"lines": [[x0,y0,x1,y1], …]` draws free pen strokes.
Follow the house convention: **category words are unboxed labels; answers
and values are boxed**. Overlapping nodes are pushed apart automatically.

### 3. `note`: handwritten text

```bash
python3 handwrite.py note "Teks catatan…" -o note.png      # or pass a .txt file
python3 handwrite.py note notes.txt -o note.pdf --ruled
```

## Options

- `--seed N`: the same seed gives the same page; change it for a fresh variation.
- `--messiness 0.5–1.5`: 1.0 matches the samples, lower is neater, higher is rushed.
- `--pen W`: stroke width (default 1.6, about the Goodnotes fine pen).

## Workflow

1. Gather the content (interview answers, notes, map structure).
2. Write the JSON (or text) to a scratch file and run the matching mode.
3. Open the PNG to check it. If boxes collide or text is cramped, shorten the
   phrases, add `wrap`, nudge `x`/`y`, or try another `--seed`.
4. Deliver the PNG/PDF.

## Rules

- **Never draw a signature.** Every sample page carries the interviewee's
  own signature, and those are not part of this style. The bottom-right
  corner is left empty for the real person to sign.
- Do not add the "Made with Goodnotes" watermark.
- Use this hand for the user's own notes and work. Do not present output as
  someone else's handwriting or as a signed original document.

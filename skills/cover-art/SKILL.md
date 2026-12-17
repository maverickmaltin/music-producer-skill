---
name: cover-art
description: "Make the cover art for the user's song: a 3000 by 3000 album cover with the title and the artist, in six looks (a diss track cover, mixtape, neon, 80s retro, minimal, soft pastel), with their own photo or without, ready for Spotify, Apple Music and the group chat. Optional AI artwork with Higgsfield after they okay the cost. Use for /cover-art, \"cover art\", \"album cover\", \"single cover\", \"artwork for my song\", \"make a cover\"."
argument-hint: "[the look you want, and a photo if you have one]"
---

# /cover-art

The cover for their song, at 3000 by 3000 (what Spotify and Apple Music ask for), in seconds.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/../sing-it/producer.py" cover --look neon
```

It's the `/sing-it` tool. If `${CLAUDE_SKILL_DIR}` isn't filled in, it's
`~/.claude/skills/sing-it/producer.py`. It works on the song they're on (`status` says which). No
song yet? `new "Title" --genre <genre> --artist "Their name"` first.

## 1. The look

| Look | What it is | Good for |
| --- | --- | --- |
| `diss` | red and black, the name huge, a "WARNING / CONTAINS FACTS" sticker | diss tracks |
| `mixtape` | gritty black, huge condensed type | rap, rock, punk |
| `neon` | dark, glowing type and a neon frame | EDM, synth-pop, reggaeton, K-pop |
| `retro` | an 80s sunset with a striped sun and a grid | synth-pop, disco, country, soul |
| `minimal` | one bold colour and clean type | anything: folk, jazz, Broadway |
| `soft` | a pastel gradient and an elegant serif | pop, R&B, ballads, love songs |

No look given? The genre picks one (`genres <genre>` says which). `--color "#E63946"` changes the main
colour.

## 2. A photo (optional)

`--art photo.jpg` puts their photo on it (an iPhone HEIC works on a Mac), treated to match the look:
red for diss, black and white for mixtape, pink and purple for neon. It's remembered, so `cover --look
neon` later keeps it, and `--art none` takes it off. A photo under 1400 pixels comes out soft on
streaming apps but fine on a phone.

Only a photo of someone who'd be happy on it.

## 3. Make it and look at it

Run `cover`, then open `cover/cover.jpg` and check: the title spelled right, nothing important
covered (like a face under the title), and it still reads when it's small. Show it. Not sure? Make two
other looks: each takes a few seconds.

## AI artwork (optional, credits)

For a painted or illustrated cover, make the art with Higgsfield first, then put the type on it:

1. Write the prompt: the scene, the style ("bold flat illustration, saturated colours", "35mm film
   photo"), square, and "no text, no letters". The tool adds the title, spelled right.
2. Price it with `estimate_image_cost` (square, 1:1), ask with the number (about a credit), and on a
   yes make it with `generate_image`. Download it and run `cover --art <file> --look minimal` (or
   another look).

Never an AI-made face of a real person (use their real photo instead), a celebrity, or a logo or
brand.

## The lines it won't cross

- **No logos, brands or the real parental advisory label.** The diss look has its own sticker.
- **Only photos of people who'd be happy on it.**
- **No credits without a yes** to the price.

The last line is the question: **want another look, or a photo on it?**

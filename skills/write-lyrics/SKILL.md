---
name: write-lyrics
description: "Write the lyrics for any song the user can imagine, in any genre: the hook, the verses, the chorus and the bridge, built for an AI music model to sing (section tags, choruses written out, lines that fit the beat) and checked line by line for flow and length. Use for /write-lyrics, \"write lyrics\", \"write a song about\", \"a song for my mom's birthday\", \"lyrics for\", \"rap about\", \"write a jingle\"."
argument-hint: "[what the song is about, who it's for, and the genre]"
---

# /write-lyrics

Any song they can imagine, written to be sung: the hook, the verses, the chorus and the bridge, in
their genre, with the details that make it theirs.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/../sing-it/producer.py" status
```

It's the `/sing-it` tool. If `${CLAUDE_SKILL_DIR}` isn't filled in, it's
`~/.claude/skills/sing-it/producer.py`. Read `songwriting.md` in the sing-it folder before you write:
the format the music models need, and the craft.

## What to ask (only what's missing)

- **What it's about, and who it's for:** a birthday, a wedding toast, a breakup, the dog, a joke for
  the group chat.
- **The genre**, or a feeling ("old-school 90s rap" is boom bap). `genres` lists all 31.
- **Two or three real details:** names, places, inside jokes. The details make the song.

No genre? Pick one that fits and say why in a line. Clean unless they ask for explicit.

## Write it

1. `new "Title" --genre <genre>`. The title is the hook: short and easy to sing. It writes
   `lyrics.txt` with the section tags for the genre's shape.
2. Write the lyrics into `lyrics.txt`: the chorus first (with the title in it), then the verses with
   the details, then the bridge.
3. Run `check`. Fix every FIX, look at each WARN, and run it again until it says LOOKS GOOD. It gives
   the length.
4. Show them the whole lyrics in chat, with the section names, then the length and the sound in one
   line.

## Then

Change what they want. Then offer the next step: sing it with real vocals (`/sing-it`), change the
beat (`/make-beat`), or make the cover (`/cover-art`).

## The lines it won't cross

- **Their own song:** never a real song's lyrics or melody, and no "in the style of" a named artist.
- **Clean by default**, and never slurs or hate.
- **Songs about real people are kind at heart.** A roast is fine when the person would laugh: that's
  `/diss-track`.

The last line is the question: **want to change anything, or shall I sing it?**

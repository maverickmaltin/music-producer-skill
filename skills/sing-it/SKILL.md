---
name: sing-it
description: "Sing the user's song with real vocals: from their lyrics and the sound they want, an AI music model sings it over a beat in their genre (on Higgsfield after the user okays the cost, or free by pasting into Suno or ElevenMusic). Then it masters the take they pick and hands back a finished track: an MP3 with the cover and the lyrics inside, and a video of it they can send in any group chat. Use for /sing-it, \"sing it\", \"sing my lyrics\", \"make the song\", \"turn this into a song\", \"real vocals\", \"finish the track\", \"master my song\"."
argument-hint: "[your lyrics, or the song you're working on]"
---

# /sing-it

The lyrics become a real song: the music model sings them over a beat in the genre, they pick the
take they love, and it comes back finished.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/producer.py" status
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, it's `~/.claude/skills/sing-it/producer.py`. It works on
the song they're on (`status` says which, `list` shows them all, `--song FOLDER` picks another).
Songs are saved in `~/Music/Music Producer/`.

Read `making.md` (in this folder) before you make anything: the Higgsfield steps, the free way, the
prices and how to check a take. The lyric rules are in `songwriting.md`.

## 1. The lyrics and the sound

- **They pasted lyrics:** `new "Title" --genre <genre>` (`genres` lists them), then put the lyrics in
  `lyrics.txt` in the format in `songwriting.md`: section tags, every chorus written out.
- **No lyrics yet:** write them together first (`/write-lyrics`).
- Run `check` until it says LOOKS GOOD. Fix every FIX, and go through each WARN with them.
- The sound (genre, tempo, instruments, voice, mood) is in `song.json`, and `check` prints it.
  `/make-beat` shapes it.

## 2. Make it

Run `make`. It writes the Higgsfield request and the free copy-paste page, and gives the price.
Higgsfield takes at most 31 lines with the [section] tags: over that, `make` writes no Higgsfield
request and says how many lines to cut (Suno takes it as it is).

- **With Higgsfield connected:** price it with `estimate_audio_cost`, ask with the number, and on a
  yes make it, wait for it and `add` it (the steps are in `making.md`).
- **Without it:** open `make.html` and take them through Suno, or ElevenMusic. When it's downloaded,
  `add --latest --from Suno`.

## 3. They listen

Open the take for them. You can't hear it, so ask the questions in `making.md`: every section there,
the words clear, the names right, a proper ending. Something off? Fix the lyrics or the sound, and make
another take (ask before paying again). `finish --take N` picks the one they like.

## 4. Finish it

No cover yet? Make one with `/cover-art` first (otherwise `finish` makes a plain one). Then run
`finish`. In `finished/` they get the MP3 with the cover and the lyrics inside, a video of it for the
group chat, and the lyrics. Open the folder for them.

## The lines it won't cross

- **No credits without a yes** to the price, and a new yes for each new take.
- **Their own song:** no real artist's name or voice in the sound, and never a real song's lyrics.
- **Clean by default**, and never slurs or hate.
- **It never sends or posts anything.**

The last line is the question: **is this the take, or shall I make another?**

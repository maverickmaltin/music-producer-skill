---
name: make-beat
description: "Make the beat in any genre the user wants: trap 808s, boom bap drums, pop-punk guitars, country banjo, lo-fi keys, reggaeton, K-pop, a sea shanty, 31 genres or anything they describe, with the tempo, key and instruments. It sets the sound their song gets sung over, or makes an instrumental beat on its own with an AI music model (Higgsfield after they okay the cost, or free in Suno or ElevenMusic), mastered and ready to use. Use for /make-beat, \"make a beat\", \"make me an instrumental\", \"trap beat\", \"lofi beat\", \"backing track\", \"change the genre\"."
argument-hint: "[the genre or the vibe, and whether it's for a song or just a beat]"
---

# /make-beat

The beat, in any genre. It does one of two jobs:

- **The sound for a song.** When there are lyrics, the music model makes the beat and the voice
  together, in one go. So this sets what it plays: the genre, the tempo, the key, the instruments, the
  voice and the mood. (To sing over a beat you already made, Suno's Add Vocals takes an uploaded
  beat, if their Suno plan has it: see `making.md`.)
- **A beat on its own:** an instrumental to rap over, for a video, a podcast intro, or studying.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/../sing-it/producer.py" genres
```

It's the `/sing-it` tool. If `${CLAUDE_SKILL_DIR}` isn't filled in, it's
`~/.claude/skills/sing-it/producer.py`. For making anything, read `making.md` in the sing-it folder.

## 1. The genre

`genres` lists all 31, and `genres trap` shows one: the tempo, the key, the instruments, the voice and
a tip. Match what they say: "old-school 90s rap" is `boom-bap`, "chill study music" is `lofi`, "make it
a sea shanty" is `shanty`. Nothing fits? Start from the closest one and describe the rest.

## 2. The sound

It's in `song.json`:

- `"genre"`, `"bpm"` (the tempo) and `"key"` (a minor key is darker);
- `"sound"`: the instruments and the feel, described, never named: "dusty boom bap drums, jazzy piano
  sample, upright bass, vinyl crackle";
- `"voice"`, for a song: "raspy female rock vocals, powerful belt";
- `"mood"`: "cocky and funny", "heartbroken but hopeful".

Empty fields come from the genre. Run `check` to see the full sound line: under about 450 characters,
with no artist or song names. "Faster", "darker", "more 2000s"? Change the tempo, the key, or add the
era to the sound.

## 3. Just a beat

```bash
python3 "${CLAUDE_SKILL_DIR}/../sing-it/producer.py" new "Late Night Study" --genre lofi
python3 "${CLAUDE_SKILL_DIR}/../sing-it/producer.py" make --beat --length 2:00
```

Then the steps in `making.md`: with Higgsfield, price it, ask, make it and `add` it with `--beat`. Or
free: in Suno, Custom mode with Instrumental on, then `add --latest --beat --from Suno`. They listen,
then `finish` makes `<Title> (Beat).mp3` and a video of it.

A 2-minute beat is about 17 credits on Higgsfield, or about 8 with `make --beat --cheap`.

## The lines it won't cross

- **No credits without a yes** to the price.
- **Describe the sound; never name an artist or a song**, and no "type beats" of a real artist.
- **Free beats come with rules:** Suno's free plan is personal use only, and ElevenMusic's needs a
  "Made with ElevenMusic" credit.

The last line is the question: **want it faster, darker, or in another genre?**

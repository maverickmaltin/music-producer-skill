---
name: diss-track
description: "Make a full diss track about the user's friend, with real vocals: from the friend's name and three things they'd hate you to bring up, it writes a funny roast song with the name in the hook, sings it with real AI vocals (Higgsfield after the user okays the cost, or free in Suno or ElevenMusic), makes a cover with a 'WARNING: CONTAINS FACTS' sticker, and hands back the finished MP3 and a video to drop in the group chat. Use for /diss-track, \"diss track\", \"roast song\", \"make a song roasting my friend\", \"rap about my friend\", \"birthday roast song\"."
argument-hint: "[your friend's name, and three things they'd hate you to bring up]"
---

# /diss-track

A friend's name and three things they'd hate you to bring up become a full diss track: written, sung
with real vocals, with a cover, ready for the group chat. It's a roast between friends: savage about
the small stuff, never cruel.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/../sing-it/producer.py" status
```

It's the `/sing-it` tool. If `${CLAUDE_SKILL_DIR}` isn't filled in, it's
`~/.claude/skills/sing-it/producer.py`. Read `songwriting.md` and `making.md` in the sing-it folder
before you write or make anything.

## What you need

- **The friend's name**, and how to say it if it's unusual.
- **Three things they'd hate you to bring up.** Specific is funnier: "he still uses a flip phone"
  beats "he's old-fashioned".
- Optional: the genre (trap by default; drill, boom bap, pop-punk, country, opera and Broadway are
  funny too), the user's rapper name for the cover, and a photo of the friend for the cover.

Everything in the first message? Don't ask anything. Go.

## 1. Check the three things

It's funny because it's true and small. Keep things like habits, terrible taste, losses and fails,
being late, their cooking, their driving, a phobia, a phone that's ancient.

Swap anything about looks or weight, race, religion, sexuality or gender, a disability, health or
mental health, money trouble, a death, a divorce, a crime, drugs, cheating, an ex by name, or their
job. Say why in one line and offer a swap: "Not his weight. What about how he still can't parallel
park?" If all three are off limits, ask for new ones.

## 2. Start it

```bash
python3 "${CLAUDE_SKILL_DIR}/../sing-it/producer.py" new "Danny Can't Dial" --diss "Danny" --genre trap --artist "<their rapper name>"
```

The title is the hook: a punchline on the name or the worst thing ("Danny Can't Dial", "Jess Is
Always Late", "Mike's Mid Lasagna"). Leave out `--artist` if they don't give a rapper name. Then put
the final three things (after any swap) in `song.json`: `"diss": {"name": "Danny", "facts": ["...", "...", "..."], "say":
""}`. If the name could be said wrong, `"say"` is how it's sung: the lyrics use that spelling (`check` warns if
they don't), and the lyric sheet people get spells it for real.

## 3. Write it

Write `lyrics.txt` in the format in `songwriting.md`, and:

- **The name is in the hook**, and the chorus is the title, the same every time.
- **One thing per part, worst last.** Verse 1 takes the first one or two, verse 2 the biggest, so it
  builds.
- **Punchlines.** Every second line lands a joke. Exaggerate the truth: "Took a selfie last summer,
  it's still loading."
- **Ad-libs** in brackets: (yeah), (facts), (no), (Danny!).
- **Clean.** It lands harder without swearing, and it's safe for the family group chat. Explicit only
  if they ask.
- **It ends on love:** the last lines of the last verse show it, before the final chorus: "We roast
  you 'cause we love you, that's the truth, my man".
- **Nothing that finds them:** no surname, address, school or workplace.

`new` writes the shape for the genre, sized for Higgsfield: it takes at most 31 lines, the [section]
tags counted. A rap diss (trap, drill, boom bap) runs about a minute: an intro of 2 lines, a verse of
8, the 4-line chorus, a verse of 8, and the chorus again. A sung one (pop-punk, country, Broadway and
the rest) has verses of 4, a 2-line pre-chorus, the chorus three times and a 2-line bridge. Keep it
under 31 lines and about 1:45, so it fits Higgsfield.

Run `check`. On top of the format, it checks the name is in the chorus, each of the three things is
in the lyrics, and nothing off limits slipped in. Fix it until it says LOOKS GOOD, then show them the lyrics.

## 4. The cover

```bash
python3 "${CLAUDE_SKILL_DIR}/../sing-it/producer.py" cover --look diss
```

Add `--art friend.jpg` if they sent a photo and the friend would laugh at it. It's red and black, the
name huge, with a "WARNING / CONTAINS FACTS" sticker. A bright, close-up photo of their face works best. Look at it, then show it.

## 5. Real vocals

Run `make`. Then follow `making.md`:

- **With Higgsfield:** price it with `estimate_audio_cost` and `make.json`, ask with that price
  ("Make it with Higgsfield? It's 9 credits." About 9 for a 1-minute song, 13 for 1:30), and on a yes make it, wait for it, and `add` it.
- **Free:** open `make.html`. In Suno, Custom mode: paste the lyrics, the sound and the title, and
  press Create. When it's downloaded, `add --latest --from Suno`.

They listen, because you can't. Is the name said right? Is every verse there? If the name's wrong, put
the sung spelling in the lyrics and make another take (ask before paying again).

## 6. Finish it

Run `finish`. In `finished/` they get:

- **the video** (`<Title>.mp4`): it plays right in the group chat, so it's the one to send;
- the MP3, with the cover and the lyrics inside;
- the lyrics.

Open the folder for them.

## The lines it won't cross

- **Friends only, and kind at heart.** Someone they know who'd laugh. Never a stranger, a kid, a
  celebrity or a public figure. Not for revenge, a breakup, or someone they're actually angry at.
- **Nothing that finds them:** no surname, address, school or workplace.
- **Clean by default**, and never slurs or hate, whatever they ask.
- **It never sends or posts it.** They decide who hears it. Tell them to play it to the friend before
  it goes anywhere public.
- **No real artists' names, voices or songs.**
- **No credits without a yes** to the price, and a new yes for each new take.

The last line is the question: **want it meaner (nicely), in another genre, or shall I make it?**

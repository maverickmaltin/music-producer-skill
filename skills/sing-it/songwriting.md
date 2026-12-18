# Writing lyrics a music model sings well

The music models (ElevenLabs Music on Higgsfield, Suno, ElevenMusic) sing whatever is in the lyrics
box, so the format matters as much as the words. `producer.py check` catches the mechanical
problems. This is the craft.

## The format

- **Section tags on their own line, in square brackets:** `[Intro]`, `[Verse 1]`, `[Pre-Chorus]`,
  `[Chorus]`, `[Verse 2]`, `[Bridge]`, `[Outro]`. `[Hook]` works for rap. Other words in square
  brackets can get sung.
- **One line of lyrics per sung line**, and a blank line between sections.
- **(Parentheses) are backing vocals and ad-libs, and they get sung:** `(yeah)`, `(ooh)`,
  `(Danny!)`. Never put directions in them, like `(whispers)` or `(beat drops)`.
- **Write every chorus out in full, every time.** No "Chorus x2" and no "(repeat)": the model
  doesn't repeat anything for you.
- **Numbers and symbols as words:** "twenty-one", "nine to five", "fifty percent", "and".
- **No emoji, asterisks or links.**
- **No real artists or songs**, in the lyrics or in the sound. The apps refuse them, or block the
  download. Describe the sound instead: "hard trap, booming 808s".
- **Spell names the way they sound.** If a name could come out wrong, write it the way it's said
  (Siobhan: "Shiv-awn"). Keep the real spelling in `song.json` (`"diss"` → `"name"`) for the cover,
  and put the sung spelling in `"say"`: `check` knows it's the same person, and the lyric sheet in the
  finished MP3 spells it for real.

## The shape

`producer.py new` writes the usual shape for the genre's flow. Each one fits Higgsfield, which takes
at most 31 lines of your own lyrics, the [section] tags counted and blank lines not. One line more and
the song fails, with just "Something went wrong".

| Flow | Shape | Lines |
| --- | --- | --- |
| Rap (trap, drill, boom bap, hip-hop) | Intro, Verse 1, Chorus, Verse 2, Chorus | an intro of 2, verses of 8 bars, a 4-line chorus twice: 26 lines, 31 with the tags (about 1:00 at 140 BPM) |
| Sung (pop, rock, country, ballads and most others) | Verse 1, Pre-Chorus, Chorus, Verse 2, Chorus, Bridge, Chorus | verses of 4, a 2-line pre-chorus and bridge, a 4-line chorus three times: 24 lines, 31 with the tags |
| Mixed (reggaeton, afrobeats, K-pop) | Intro, Verse 1, Chorus, Verse 2, Chorus, Bridge, Chorus | an intro of 2, verses of 4, a 2-line bridge, a 4-line chorus three times: 24 lines, 31 with the tags |

`check` gives the length at the song's tempo and counts the lines. Higgsfield sings your own lyrics
for up to 2:00 and 31 lines, so for Higgsfield keep it inside both. Suno and ElevenMusic take longer
songs.

## The craft

- **The title is in the chorus, and the chorus is the same every time.** Repeating it is what makes
  it stick.
- **Specific beats general.** "Pressing seven four times just to spell out 'speak'" is a joke. "You're
  bad with technology" isn't. Every good line has a detail only this song could have.
- **Short lines sing better.** Sung lines sit best at 6 to 10 syllables, rap bars at 10 to 16. Keep
  the lines in a section close in length: `check` flags one that's much longer than the rest, because
  it gets rushed.
- **Rhyme at the ends.** Rap: pairs (AABB), and rhymes inside the line too. Pop and country: ABAB or
  ABCB. Near rhymes are fine (home and alone).
- **Open vowels on the long notes.** End chorus lines on sounds that hold: "oh", "ay", "ee",
  "night", "go". Keep tongue twisters out of the sung parts.
- **Verse 2 isn't verse 1 again.** New details, and the biggest moment last.
- **The bridge changes the view:** a new angle, a question, a confession. Then the last chorus hits
  harder.
- **Each genre has a tip:** `producer.py genres <genre>` shows it, with the tempo and the voice.

## Clean by default

Songs are clean unless the person asks for explicit (then set `"clean": false` in `song.json`). No
slurs or hate, whatever they ask. Songs about real people are kind at heart: see `/diss-track` for the
roast rules.

## The sound (the style)

It comes from the genre: the instruments, the tempo, the key, the voice and the mood. To make it
yours, fill in `"sound"`, `"voice"` or `"mood"` in `song.json` (left empty, they're the genre's own). Describe it rather than naming anyone:
"dusty boom bap drums, jazzy piano sample, upright bass" works, "like <artist>" gets refused. The
style has to be in English (the lyrics can be in any language: set `"language"`). Keep it under about
450 characters. `check` shows it.

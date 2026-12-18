# A sample /diss-track run

A real run of `/diss-track`, on a made-up friend. Everything below came out of the tool, and the
song was made on Higgsfield for 8.72 credits (December 18, 2026).

## The ask

> /diss-track Danny (a made-up friend for this sample). He still uses a flip phone, he lost at chess
> to his eight-year-old sister, and he cried at a dog food commercial.

All three are small, true-sounding and his to laugh at, so all three stay. (Something about his looks,
his health or his money would have been swapped for something else, with a line saying why.)

```bash
producer.py new "Danny Can't Dial" --diss "Danny"
```

```
NEW        Danny Can't Dial (a diss track about Danny, Trap, 140 BPM)
NEXT       put the three things in song.json ("diss" -> "facts"), write lyrics.txt, then check
```

Trap is the default for a diss track: 140 BPM, booming 808s, a confident rap voice. The title is
the hook, and it's a punchline on the first thing.

## The lyrics

The name is in the hook, one thing gets each part, the worst (the dog food commercial) comes last,
and it ends on love. It's 26 lines, 31 with the section tags: the most Higgsfield takes.

```
[Intro]
Yo, this one's for Danny (Danny!)
Pick up the phone... oh wait, you can't (ha!)

[Verse 1]
Your phone's got a hinge and it snaps like a clam (snap)
Took a selfie last summer, it's still loading, man
You send one text and it takes you all week
Pressing seven four times just to spell out "speak"
And your little sister? Yeah, she's eight years old
Took your queen and your castle, now the story gets told
She was eating fruit snacks while she took you apart
Checkmate in four, Danny, right from the start

[Chorus]
Danny can't dial (no), Danny can't text (no)
Still on a flip phone, what's he flipping next?
Danny can't dial, so the group chat's dead
Every time we call him, it's a dial tone instead

[Verse 2]
But the best one, Danny, we were all on the couch
Dog food commercial, and the tears came out
Golden retriever running home in the rain
And you're sobbing in a hoodie like you lost at chess again
Thirty seconds long, and you cried for an hour
You were wilting on the couch like a sad little flower
We roast you 'cause we love you, that's the truth, my man
But your sister's undefeated, and she's got a plan

[Chorus]
Danny can't dial (no), Danny can't text (no)
Still on a flip phone, what's he flipping next?
Danny can't dial, so the group chat's dead
Every time we call him, it's a dial tone instead
```

## The check

A test draft with a "Chorus x2", a "2005", an emoji and a real rapper's name in it got all four
flagged (the music models sing "x2", skip emoji, and refuse real artists). The final version:

```
SONG       Danny Can't Dial (Trap, 140 BPM, a diss track about Danny)
SECTIONS   Intro 2 · Verse 1 8 · Chorus 4 · Verse 2 8 · Chorus 4  (26 lines)
LENGTH     about 0:56 at 140 BPM (a line a bar). Fits Higgsfield's 2:00 and 31 lines for your own lyrics.
SOUND      Hard-hitting trap, booming 808 bass, crisp rolling hi-hats, snappy claps, dark piano and bell melody, 140 BPM, C minor. Confident male rap vocals, punchy rhythmic delivery, hype ad-libs. Playful roast, cocky and funny, every line a punchline. (242 characters)
LOOKS GOOD
```

It also checked that Danny is named in the chorus, that each of the three things made it into the
lyrics, and that nothing off limits slipped in. A first draft of this sample ran to 42 lines, 49 with
the tags: `check` warns about that, and `make` won't write the Higgsfield request for it, because
Higgsfield fails on anything over 31 lines with just "Something went wrong".

## The cover

```bash
producer.py cover --look diss
```

![The diss track cover: DANNY in huge white letters on red, "A diss track for" above, the title below, and a "WARNING / CONTAINS FACTS" sticker](diss-track-sample.jpg)

It's 3000 by 3000 (this copy is smaller). Send a photo of the friend and it goes on the cover in red
and black.

## Making it sing

```bash
producer.py make
```

```
HIGGSFIELD elevenlabs_music_v2_5, 60 s, with your lyrics: about 9 credits (at December 2026 prices)
           a cheaper draft: make --cheap uses elevenlabs_music_v2, about 4 credits (v2.5 sings better)
FREE       make.html: copy the title, the sound and the lyrics into Suno or ElevenMusic
```

Higgsfield's own price check for this exact request: **8.72 credits** (December 18, 2026). The skill
asks before spending them. Free instead, `make.html` has copy buttons for the title, the sound and
the lyrics, and the steps for Suno's Custom mode.

On a yes, it makes the song on Higgsfield, waits for it and adds it:

```
TAKE 1     takes/take-1.mp3  (1:00, from Higgsfield, -12.8 LUFS): the one finish uses
```

## Finishing it

```bash
producer.py finish
```

```
MASTERED   take 1: 1:00 -> 1:00, -14.0 LUFS, peaks -1.0 dB
SONG       finished/Danny Can't Dial.mp3  (320 kbps MP3, 2.6 MB, the cover and the lyrics inside)
LYRICS     finished/Danny Can't Dial - lyrics.txt
VIDEO      finished/Danny Can't Dial.mp4  (1080x1920, 1:00: plays right in a group chat, Stories or TikTok)
```

The MP3 carries the cover, the lyrics, the title and the genre inside, so Apple Music shows them. The
video is the cover, the title, a moving sound wave and a progress bar, made to drop straight into the
group chat. Claude can't hear the song, so the skill asks you to listen: is the name said right, and
is every verse there?

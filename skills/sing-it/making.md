# Making the song: with Higgsfield, or free in Suno or ElevenMusic

`producer.py make` gets everything ready for both ways:

- `make.json` has the exact request for Higgsfield (its `"higgsfield"` part): the model, the sound as
  the prompt, the length, and the lyrics (or `"force_instrumental": true` for a beat).
- `make.html` is a page with copy buttons for the title, the sound and the lyrics, and the steps for
  Suno and ElevenMusic.

A song is made in one go, the music and the voice together, and a "beat" here is an instrumental.
To sing over a beat they already made, Suno has **Add Vocals**: upload the beat, paste the lyrics
and the sound, and `add` what comes back like any take. Check their Suno plan has it first.

## With Higgsfield (Claude makes it)

Use this when the Higgsfield connector is connected (its tools include `generate_audio` and
`estimate_audio_cost`).

1. **Price it.** Call `estimate_audio_cost` with `params` set to the `"higgsfield"` object in
   `make.json`, exactly. It gives the credits and a `quote_ref`.
2. **Ask, with the number:** "Make it with Higgsfield? It's about 13 credits for a 1:30 song." Offer
   the cheaper draft when it helps: `make --cheap` uses `elevenlabs_music_v2`, under half the price
   (v2.5 sings better). Nothing gets made until they say yes.
3. **Make it.** Call `generate_audio` with `params: {"ref": "<quote_ref>"}`, so it makes exactly
   what was priced. One take at a time. Leave `use_unlim` out: if the answer is an `unlim_choice`,
   ask them which balance to use, then call again with their answer.
4. **Wait for it.** Wait on the job (`jobs_wait` with its job id, index 0) until it's done. It gives
   the song's URL. If a call times out, check the job before trying again: never send it twice.
5. **Add it:** `producer.py add "<url>" --from Higgsfield`. It saves it as `takes/take-1.mp3` (then
   2, 3...) and says how long it is. No URL? Ask them to download it from the Higgsfield panel, then
   run `add --latest --from Higgsfield`.

**31 lines at most.** Both music models on Higgsfield take up to 31 lines of your own lyrics, the
[section] tags counted and blank lines not. One more fails with just "Something went wrong", however
long the song, so over 31 `make` writes no Higgsfield request (`"higgsfield": null`) and says how
many to cut: a shorter verse, a chorus fewer, or no intro or outro. Cut them, `check`, and `make`
again. Suno takes the long version as it is.

A job that fails says why: an artist or song name in the sound or the lyrics (take it out), or
something it won't sing (tone it down). Fix it, run `make`, and price it again. A failed job costs
nothing.

**Prices** (December 2026; always check the real price first): `elevenlabs_music_v2_5`, about 0.145
credits a second (1:00 is about 9 credits, 1:30 about 13, 2:00 about 17). `elevenlabs_music_v2`,
about 0.064 a second (2:00 is about 8). A song with your own lyrics can be up to 2:00 and 31 lines
on Higgsfield. A beat can be longer.

## Free: Suno or ElevenMusic (they paste it in)

Open `make.html` for them (`open` on a Mac, `start` on Windows). They copy and paste:

- **Suno** (suno.com/create): Custom mode takes your exact lyrics. The sound goes in Styles and the
  title in Title. Free: about 10 songs a day, and very few downloads, so they download only the keeper,
  or share the song's link.
- **ElevenMusic** (elevenmusic.io/studio, and an iPhone app): free, about 25 songs and 5 downloads a
  day. Paste the sound in. If it has a place for your own lyrics, paste them too; if it only takes a
  description, Suno is the one for exact words.

When it's downloaded, `producer.py add --latest --from Suno` takes the newest song file in Downloads
(or on the Desktop) from the last few hours. Or `add ~/Downloads/<file>.mp3`.

Songs from Suno's free plan are for personal use. ElevenMusic's free plan allows commercial use with a
"Made with ElevenMusic" credit. The finished MP3 says where it was made.

## Checking a take

Claude can't hear it, so they listen (open the take for them), and you ask:

- Is every section there, or did it skip some? (`add` warns when a take is much shorter than the
  lyrics need.)
- Are the words clear, and is the name said right? If not, put the sung spelling in the lyrics and
  make another take.
- Does the chorus come back each time, and does it end properly, not cut off?
- Does the voice fit? Change `"voice"` in `song.json` and make it again.

Every `add` is a new take, and `finish --take 2` picks one. Ask before every new paid take.

## Finishing

`producer.py finish` trims the silence, fades an ending that stops dead, and masters it to streaming
loudness (-14 LUFS, peaks under -1 dB). Then it makes, in `finished/`:

- `<Title>.mp3`, 320 kbps, with the cover, the lyrics, the title, the artist and the genre inside
  (Apple Music and most players show them);
- `<Title>.mp4`, a 1080 by 1920 video of it: the cover, the title, a moving sound wave and a progress
  bar. It plays right in a group chat, in Stories or on TikTok;
- `<Title> - lyrics.txt`.

`--wav` adds a 24-bit WAV for a distributor. `--no-video` skips the video. No cover yet? `finish`
makes one in the genre's look (`/cover-art` makes a better one).

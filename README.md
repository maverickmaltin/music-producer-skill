# The Music Producer skill

**Turn Claude into your own music producer. It writes, produces and sings any song you can
imagine.** It's completely free, and it's not just one skill. It's 5 of them, and every one does a
different job:

- **It writes the lyrics.** Any song, any genre: the hook, the verses, the chorus and the bridge,
  checked line by line so they fit the beat and get sung right.
- **It makes the beat in any genre you want.** Trap, drill, boom bap, pop-punk, country, lo-fi,
  reggaeton, K-pop, even a sea shanty or an opera: 31 genres, each with its own tempo, key and
  instruments. Or just a beat on its own.
- **It sings it with real vocals.** Your lyrics, sung over the beat by an AI music model, then
  mastered to streaming loudness, with the cover and the lyrics inside the MP3, plus a video of it you
  can send in any group chat.
- **It makes the cover art.** A 3000 by 3000 album cover in six looks, with your photo on it or not.
- **The diss track.** Give it your friend's name and three things they'd hate you to bring up, and it
  makes a full diss track about them, with real vocals, a cover with a "WARNING: CONTAINS FACTS"
  sticker, and a video to drop in the group chat.

Free and MIT, no API key. The lyrics, the beat's sound, the cover, the mastering and the video are
all made free on your computer. **The singing is done by an AI music model:** with Higgsfield, Claude
does it for you (about 17 credits for a 2-minute song, and it asks first), or free, by pasting it into
Suno or ElevenMusic (it makes you a page with everything to copy).

## Install in 30 seconds

1. Open the **Claude desktop app** and choose **Code**. Under the message box, keep **Local** picked
   and choose a folder.
2. Paste this in and press Enter:

```
https://github.com/maverickmaltin/music-producer-skill
Install this skill, then confirm /diss-track works.
```

Just the link and "install this skill" works too. Then start a new Code chat and type `/diss-track`.

You need a paid Claude plan (Pro or higher), because the Code tab isn't on the Free plan. It has to
be **Code**: pasting the link into a normal chat doesn't install anything.

### What "install this skill" does

It puts the 5 skill folders in `~/.claude/skills/`, where Claude Code finds your skills in every
session. On a Mac, Linux, or Windows with Git Bash, that's one command, and it doesn't need Git:

```bash
mkdir -p ~/.claude/skills && cd ~/.claude/skills && curl -fsSL https://github.com/maverickmaltin/music-producer-skill/archive/refs/heads/main.tar.gz | tar -xz && cp -R music-producer-skill-main/skills/* . && rm -rf music-producer-skill-main && ls -d write-lyrics make-beat sing-it cover-art diss-track
```

It downloads this repo, copies the 5 skill folders across, deletes the download and lists what's
installed: `write-lyrics`, `make-beat`, `sing-it`, `cover-art` and `diss-track`. To check the tool
works:

```bash
python3 ~/.claude/skills/sing-it/producer.py doctor
```

It lists what your computer has, and ends with `READY` when everything's there. If it says ffmpeg is
missing, it gives the one command to install it (below). Claude, if you're installing this for
someone: first check whether `~/.claude/skills/` already has a folder with one of those 5 names that
isn't from this pack, and ask before replacing it. Then run those two commands, install ffmpeg if
`doctor` asks for it (tell them first), and tell them to type `/diss-track` in a new Code chat, or
`/reload-skills` in this one.

After that:

- **New skills show up in a new Code chat.** If typing `/dis` shows nothing, start one, or type
  `/reload-skills`.
- **Python 3 runs the tool.** Check with `python3 --version`. On a Mac, if it's missing, a box from
  Apple offers to install it for free. Click Install, wait, and try again.
- **ffmpeg makes the cover, masters the song and makes the video.** It's free. On a Mac with
  Homebrew: `brew install ffmpeg` (no Homebrew? Get it at [brew.sh](https://brew.sh) first: its
  installer asks for your Mac password in Terminal). On Windows: `winget install --id Gyan.FFmpeg`.
  On Linux: `sudo apt install ffmpeg`. Writing the lyrics, the checks and the copy-paste page work
  without it.
- **To update**, run the same command again. Your songs, in `~/Music/Music Producer/`, are left
  alone.
- **To remove it all**, say "remove the music producer skills", or run
  `rm -rf ~/.claude/skills/{write-lyrics,make-beat,sing-it,cover-art,diss-track}`. Your songs stay in
  `~/Music/Music Producer/` until you delete them.

## The 5 skills

| Command | What it does |
| --- | --- |
| `/write-lyrics` | Writes any song you can imagine, in any genre, from what it's about and a few real details: the hook, the verses, the chorus and the bridge. It checks every line the way the music models need it (section tags, choruses written out, nothing too long to sing, no numbers or symbols) and says how long the song will run. |
| `/make-beat` | The beat in any of 31 genres, or one you describe: the tempo, the key, the instruments, the voice and the mood your song gets sung over. Or an instrumental beat on its own, made with Higgsfield or free in Suno, mastered and ready to use. |
| `/sing-it` | Sings your lyrics with real vocals. With Higgsfield, Claude makes it after telling you the price. Free, it opens a page with your title, sound and lyrics to paste into Suno or ElevenMusic. You pick the take, and it masters it and hands back the MP3 (with the cover and lyrics inside), a video for the group chat, and the lyrics. |
| `/cover-art` | The album cover, 3000 by 3000, in six looks: diss track, mixtape, neon, 80s retro, minimal and soft. With your photo (an iPhone photo works) or without. Or AI artwork from Higgsfield with your title on it. |
| `/diss-track` | Your friend's name and three things they'd hate you to bring up become a full diss track: the name in the hook, every one of the three things roasted, the worst one last. It keeps it friendly (it swaps out anything that crosses a line), then sings it with real vocals, makes the cover and the video, and hands it all back. |

See it work first: [a sample `/diss-track` run](examples/diss-track-sample.md).

## Your first 15 minutes

1. **Install it** (above). One minute.
2. **Roast a friend.** In a new Code chat, type `/diss-track` with your friend's name and three things
   they'd hate you to bring up. Or `/write-lyrics` with what your song is about.
3. **Read the lyrics.** Change anything. It checks every line and tells you how long the song runs.
4. **Make it sing.** With Higgsfield connected (below), Claude makes it after telling you the price.
   Or free: it opens a page with everything to copy into Suno. Then tell Claude it's in your
   Downloads.
5. **Send it.** You get the finished MP3 with the cover inside, and a video of it that plays right in
   the group chat.

## Connect Higgsfield (once)

The lyrics, the sound, the cover and the finishing all work without it. With it, Claude makes the
song right in the chat, with ElevenLabs Music: the beat and the vocals, sung from your lyrics.
Without it, you paste it into Suno or ElevenMusic yourself, for free.

To connect it, go to [higgsfield.ai/mcp](https://higgsfield.ai/mcp) and click **Add Higgsfield to
Claude**. It opens Claude's add-connector form already filled in: click **Add**, then **Connect**,
and sign in to Higgsfield. (Or add it by hand: click **Plugins** in Claude's left sidebar, then
**Add**, then **Add custom connector**. Name it **Higgsfield**, paste `https://mcp.higgsfield.ai/mcp`
as the URL, click **Continue**, then **Add**, and sign in. On some accounts it's **Customize**, then
**Connectors**, then **+ Add**.) Test it by asking "What is my Higgsfield credit balance?" It needs a
paid Higgsfield plan.

**What it costs** (December 2026; the skills always check the real price first): a song with vocals
is about 9 credits a minute, so a 2-minute song is about 17 credits, or about 8 with the cheaper
model. A beat costs the same per minute. AI cover art is about a credit. It asks before spending any.

**Free instead:** [Suno](https://suno.com) takes your exact lyrics in its Custom mode, about 10 songs
a day on a free account, with very few downloads (download the keeper, or share its link).
[ElevenMusic](https://elevenmusic.io) is free for about 25 songs and 5 downloads a day.

## The fine print

**It's AI, and you're the ears.** Claude can't hear the song, so you listen and pick the take.
Sometimes a word comes out mumbled or a name is said wrong: it spells the name the way it sounds and
you make another take.

**Friends only.** Diss tracks are for friends who'll laugh: nothing about looks, race, religion,
sexuality, health, money or family trouble, no surnames or addresses, and never a stranger, a kid or a
public figure. Play it to them before it goes anywhere public.

**Your own songs.** No real artist's name, voice or song goes into it. The apps refuse them, and it
keeps your song yours.

**Each app has its own rules.** Suno's free plan is for personal use only, ElevenMusic's free plan
needs a "Made with ElevenMusic" credit, and paid plans allow more. Check the app's terms before you
release a song.

**Nothing happens without you.** It never posts or sends anything, and no credits get spent until you
say yes.

**Not made by them.** This isn't affiliated with Higgsfield, ElevenLabs, Suno, Spotify or Apple.

## For power users

- **As a plugin**, inside Claude Code:
  `/plugin marketplace add maverickmaltin/music-producer-skill`, then
  `/plugin install music-producer@music-producer-skill`. Plugin commands get a prefix:
  `/music-producer:diss-track`.
- **For one project only:** copy the `skills/` folders into that project's `.claude/skills/`.
- **No Claude Code?** Paste any single `SKILL.md` at the top of a chat and it runs as a mode. You lose
  the Python tool, and with it the checks, the cover and the finishing.
- **Your songs somewhere else:** set `MUSIC_HOME` to a folder, or `producer.py new "Title" --folder
  ~/Desktop/my-song`.

The tool runs on plain Python 3.9 or newer with nothing else to install, plus ffmpeg for the cover,
the mastering and the video (on Windows, type `python` instead of `python3`). It reads HEIC photos
from an iPhone on a Mac.

```bash
python3 skills/sing-it/producer.py doctor                         # ffmpeg, MP3 and the fonts
python3 skills/sing-it/producer.py genres                         # the 31 genres: tempo, sound, voice
python3 skills/sing-it/producer.py new "Danny Can't Dial" --diss "Danny" --genre trap
python3 skills/sing-it/producer.py check                          # the lyrics, the length and the sound
python3 skills/sing-it/producer.py make                           # the Higgsfield request and the copy-paste page
python3 skills/sing-it/producer.py make --beat --length 2:00      # just a beat
python3 skills/sing-it/producer.py add --latest --from Suno       # the newest song in Downloads, as a take
python3 skills/sing-it/producer.py cover --look diss --art friend.jpg
python3 skills/sing-it/producer.py finish                         # mastered MP3, the video, the lyrics
python3 skills/sing-it/producer.py status                         # the song you're on, and what's next
```

## License

MIT. Use it, change it, share it.

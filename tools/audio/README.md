# Sound

Everything you hear is calculated here, with numpy and scipy. No samples, no downloads. The brief is [docs/AUDIO.md](../../docs/AUDIO.md).

```
python3 -I tools/audio/make_sfx.py            # every effect: renders, checks, draws .work/audio/sfx.png, updates the table below (a minute)
python3 -I tools/audio/make_sfx.py oi thud    # only these
python3 -I tools/audio/check_sfx.py           # the effects in the game: over the band, as a crowd, all at once (after a change of volumes or music)
python3 -I tools/audio/music.py               # all the music
```

Needs numpy, scipy and pillow. Same input, same bytes, every time.

## Music

One tune. Everything else is that tune asleep, under a quilt, marching, far away, or at breakfast. It is written down as text in [score.py](score.py), and these are its words:

```
 F#5   E5 D5  B5 . . .  | A5 F#5 A5 . .  -  | B5   A5 F#5  E5 . .  D5 | E5 . . . .  -
 Are   you a - WAKE?    | Yes or  no?       | Five more min-utes,  and | then ...
 F#5   E5 D5  D6 . . .  | B5 A5  B5 . .  -  | D6   B5 A5  F#5 . .  E5 | D5 . . . . .  -
 Are   you a - WAKE?    | Yes or  no?       | Five more min-utes,  and | sleep.
```

75 beats a minute. One bar is 3.2 s, one breath of the giant. Range D5 to D6; every line starts long, short, short, LONG; the first yawn is a sixth, the second one an octave.

| | Bar 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| `d_` dusk, five notes, no fourth | D | Bm7 | Gmaj9 | Asus | D | Bm7 | G A | D |
| `c_` covers, the tune at half speed, a C that does not belong | D | Gmaj7 | Bm7 | C6/9 | G | Em9 A7sus | D | C/D G/D |
| `s_` sunrise, the fourth is back and the last answer walks home | D | Bm | G Em | A7 | D | Bm | G A7 | D |

| Where | What |
|---|---|
| `score.py` | the composition. Every line as text, every bar is counted |
| `synth.py` | the instruments (strings, steel teeth, wood, throats, lips, cloth), the tape they are recorded on, and the rooms, which are tuned to the piece: in an ordinary reverb some notes of the tune hung 20 dB to one side |
| `parts.py` | who plays what: one function per file, with its loudness in the band in the line above it |
| `music.py` | plays, balances, checks, writes, draws. `music.py d_box` plays one part again, `music.py d_` one act, and balances all of them |
| `measure.py` `picture.py` | ears made of numbers, and pictures |
| `check_tune.py` | compares every tune with 108 old and famous ones: the longest run they share, and a kinship that forgives small differences. Famous tunes have their nearest relative among themselves at 6.1 (the median; one in ten is nearer than 7.6), ours have theirs at 5.3 to 6.4. It complains above 7. `--yardstick` measures the famous ones again |

To listen to how an act wakes up: `.work/audio/music/stages/journey_d.wav`, `_c`, `_s`. One more layer every eight bars.

### What the build checks

Same number of samples in all layers of an act; the loop closes (step and slope across the join no bigger than anywhere else nearby); every written note is found where it is written, within a few cents;
what is struck or plucked begins there, too; full band at -18 LUFS, in the middle between left and right, and every note of the tune with it; no true peak over -3 dBTP, whoever plays (every selection of layers, at every volume up to 1); no DC; nothing disappears on one speaker;
one-shots start at once and end in silence. It also says how much of the time each layer sticks out of all the others, and how far the tune is above its neighbours. If something is wrong, it exits with 1.

Loops have no seam because there is none: the tape is a ring, and the reverb goes round it, too.

### For the game

- **All layers at volume 1.** The balance is in the files. Any subset works; the order that was composed is the order in the table.
- **Start on a bar line, at (music time mod length).** Loop from the first sample to the last. Layers of an act: 8 bars. `title`: 8. `credits`: 16. `dream`: 12 bars of 3.2 s, which are 16 bars of waltz.
- **In for the first half of the bar, out for the second.** The bass is at its loudest 2.1 s after the bar line. A chest that moves with it is `-cos(2 pi * t / 3.2)`, with t = music time.
- **Hearts and feet.** `d_heart` beats at 0 and 1.6 s in the bar, `c_heart` the same with the second one smaller, `s_step` every .8 s; the giant's feet come down at 0 (left) and 1.6 s (right).
- **One-shots land on:** `st_ability` a high D at .8 s. `st_record` .4 s, full stop at .8. `st_size` at once, light on top at .8. `st_snooze` the pillow at 1.6. `st_end` the last chord at 3.42.
- **`st_twist` is the whole scene:** three notes of the tune at 0, .8 and 1.2 s, the fourth one is struck again and again from 1.6 on and becomes the alarm clock, the hand lands at exactly 4.8, silence after 6.2.
  It replaces `ring`, `hand` and `thud`, it does not go well on top of them. For a title card take `st_size`.
- **The tune has only the six notes of `pay_1..6`:** 3 2 1 5, 4 3 4, 5 4 3 2 1, 2, then 3 2 1 6, 5 4 5, 6 5 4 3 2, 1. A crowd that comes home in that order hums it.
- **PCM, ADPCM or Vorbis;** MP3 and AAC put a gap into the loops. 48 kHz, no resampling.

### All of them

<!-- music table: written by music.py -->
| File | What | Length | Loudness (LUFS) | True peak (dBTP) | Notes found, usual error |
|---|---|---|---|---|---|
| `d_snore` | the giant's breath and the bass: in for two beats, swelling out for two | 25.6 s, loops | -25.2 | -11.5 | 8, 1.9 cents |
| `d_heart` | kick drum: a resting heart, lub-dub on one and three | 25.6 s, loops | -26.6 | -13.6 |  |
| `d_pluck` | running figure, 3 + 3 + 2: pizzicato puts the foot down, kalimba answers | 25.6 s, loops | -24.7 | -13.2 | 52, 1.3 cents |
| `d_box` | the tune on a music box; one tooth of the comb sticks a little | 25.6 s, loops | -23.2 | -12.4 | 26, 0.3 cents |
| `d_brush` | sewing-box percussion, twice as fast: cotton, buttons in a tin, a thimble | 25.6 s, loops | -31.7 | -13.8 |  |
| `d_choir` | the crowd humming long notes, from mm to oh | 25.6 s, loops | -25.7 | -13.2 | 26, 2.2 cents |
| `d_march` | nearly awake: tuba and horns, a brushed drum, the glockenspiel answers from the next hill | 25.6 s, loops | -23.8 | -10.3 | 119, 1.1 cents |
| `c_snore` | the same breath, much closer: muffled and warm | 25.6 s, loops | -24.5 | -11.4 | 8, 1.7 cents |
| `c_heart` | an ear on a chest: one big slow lub-dub in every bar, a small one after it | 25.6 s, loops | -26.5 | -13.9 |  |
| `c_felt` | a felted piano, one slow chord per breath | 25.6 s, loops | -26.0 | -13.5 | 46, 0.2 cents |
| `c_glass` | glass harmonica in fourths, small bells, and pins with glass heads | 25.6 s, loops | -29.0 | -15.9 | 36, 1.3 cents |
| `c_pluck` | muted guitar in triplets | 25.6 s, loops | -26.0 | -14.0 | 50, 1.2 cents |
| `c_box` | the first question and the last answer at half speed, the music box wrapped in a blanket | 25.6 s, loops | -22.5 | -12.7 | 13, 0.3 cents |
| `c_brush` | palms on a quilt, a slow shuffle | 25.6 s, loops | -32.5 | -18.2 |  |
| `c_choir` | the crowd under the quilt, humming with its mouth closed | 25.6 s, loops | -24.7 | -13.2 | 26, 4.1 cents |
| `s_step` | giant footsteps every two beats, flannel between them, the heart awake on every beat | 25.6 s, loops | -25.7 | -12.1 |  |
| `s_brass` | a warm brass band: tuba, three horns, a euphonium with the second best tune | 25.6 s, loops | -24.2 | -14.1 | 151, 1.5 cents |
| `s_box` | the tune an octave higher: piccolo music box and somebody whistling, joined by a friend for the second half | 25.6 s, loops | -21.5 | -12.6 | 68, 1.0 cents |
| `s_drum` | a small marching drum with brushes, thimble rolls, the lid of the tin | 25.6 s, loops | -32.0 | -18.1 |  |
| `s_choir` | the crowd: oi oi oi | 25.6 s, loops | -24.7 | -12.2 | 36, 4.7 cents |
| `s_strings` | pizzicato in quavers and one long high line, climbing | 25.6 s, loops | -27.2 | -16.9 | 58, 1.4 cents |
| `title` | a hill breathes; far away somebody has left a music box open | 25.6 s, loops | -24.0 | -10.5 | 24, 0.5 cents |
| `dream` | breakfast in a dream: the tune as a lazy waltz for clarinet, teacups, spoon and toast | 38.4 s, loops | -18.0 | -5.7 | 71, 1.8 cents |
| `credits` | everybody: the lullaby once through while they come in, then the march, and back to sleep | 51.2 s, loops | -18.0 | -4.7 | 53, 0.6 cents |
| `st_ability` | a new move: the first question, quick and proud, up to a shimmering D | 3.2 s | -16.0 | -4.9 | 4, 0.9 cents |
| `st_record` | a record: yes or YES! A very small fanfare | 1.6 s | -17.0 | -5.9 | 4, 0.4 cents |
| `st_size` | the number has reached a new size: five fifths on top of each other | 3.2 s | -17.0 | -5.4 | 5, 1.7 cents |
| `st_twist` | are you a- ... the fourth note is an alarm clock. Then a hand | 6.4 s | -16.0 | -3.4 | 4, 0.4 cents |
| `st_snooze` | sinking back into the pillow | 3.2 s | -20.0 | -9.9 | 5, 0.5 cents |
| `st_end` | the last answer, and the last chord | 6.4 s | -17.0 | -4.7 | 6, 0.2 cents |
<!-- end of music table -->

## Effects

| Where | What |
|---|---|
| `sfx/dsp.py` | the sewing box: cloth, strings, bells, china, weights, rooms |
| `sfx/voice.py` | throats: one for Oi, one for the giant, one for the sheep |
| `sfx/everyday.py` | `jump` `land` `pay` `oi`, heard ten thousand times |
| `sfx/moves.py` `shop.py` `story.py` | everything else |
| `sfx/master.py` | the list of sounds and the last steps: length, fades, tuning, loudness, 16 bits |
| `sfx/measure.py` `sheet.py` | ears made of numbers, and pictures |

A sound is a function that returns samples, with a line above it that says how long and how loud it has to be:

```python
@sound("boing", .5, -22, "a bed spring that likes you, on D", notes=((NOTE["D4"], .28, .48),))
```

Randomness comes from `rng(name)`, so a change to one sound leaves all others as they are.

### What the build checks

Every file: exact length; starts within 2 ms; ends in silence; no DC; no click inside; true peak under -2.9 dBTP; loudness within half a unit of its target;
notes within 3 cents; the loop closes; stereo survives on one speaker. `jump`, `land`, `pay` and `oi` also have to be soft: whatever they have between 2 and 5 kHz
stays 12 dB under their loudest part. `oi` has to turn from an o into an i. If something is wrong, it says so and exits with 1.

### How loud

The number is the maximum momentary loudness (LUFS over 400 ms, with silence around the file). Most effects are much shorter than that window, which is why a jump reads
-28; over 100 ms the same jump is -22. The brief wished for -18, but then a jump would be nearly as loud as the thud and a landing would have to peak 1.5 dB over full scale.
So the scale hangs on the heaviest sounds, which peak at -3 to -4 dBTP, and everything else has its place below them.

`check_sfx.py` plays them over the full band of all three acts, with the default volumes and the gains in `Audio.cs`. Even in the worst tenth of all moments a jump stands
20 dB out of the band (measured where it stands out most), a landing 15, a Reflex close by 6 to 14. One at the edge of the screen is just there.

### For the game

- **Tuned, so no random pitch:** `pay` `oi` `start` `finish` `record` `line` `turn` `boing` `coffee` `pull` `buy` `spoon`. `jump` ends on A (once on B): ±1 % is plenty,
  it has three takes. (.97 to 1.04, as `Audio.cs` has it now, is up to 68 cents beside the band.)
- **Steps that stay in key:** pitch 2^(n/12) with n = 0, 2, 4, 7, 9, 12 for `buy`; 1.335 (a fourth up) for a second `ability`;
  .75 for turning back with `turn`; 1.26 or 1.5 for a higher `pull`. 1.2, .8 and 1.3 are beside the key.
- **`thud` has its landing built in.** `land` in the same frame adds nothing but peak.
- **`slam` stops dead after .2 s.** If the ground comes sooner, fade it out in 10 ms.
- **`hand` starts when the hand starts to fall;** the palm lands at .5 s. With `thud` and `shudder` on the same frame, play all three at .8.
- **`ring` hammers for 2.7 s and rings out,** so it can be played once or looped (3.2 s is one bar).
- **`wind` is made for a tenth to a half of the volume.** Three gusts in four bars, and between them hardly anything, so its loudness in the table is that of the strongest gust.
  Import it as PCM, ADPCM or Vorbis; MP3 and AAC put a gap into the loop.
- **`empty` is made for .4,** the volume the game gives it: there it is just heard under the full band.
- **Headroom:** with both sliders where they are in the beginning, band and effects together stay under -3.5 dBFS. With both at full, a thud on the loudest beat of the band
  can go 1 to 3 dB over full scale: take 3 dB off the output there, or put a limiter on it.
- **If more than three Reflexes a second are ever allowed to sound,** give each a volume of sqrt(3 / notes in the last second). The crowd then murmurs at -29 to -30, just under a jump, at any size.
- **Moments inside the files:** `back` pops at .166 s, `restart` at .096, `rewind` snaps shut at .2, `coffee` pings at .185, `zip` stops at .584, `rip` at .338, `finish` has its second note at .11,
  `record` its four at 0 .09 .18 .27, `tent` flaps at .45 .68 .86 1.0, the hem of `quilt` lands at 2.42.

### All of them

Loudness is the target in LUFS, true peak in dBTP. "Small speaker" is how many dB of loudness are lost on a loudspeaker with nothing below 250 Hz, like a phone.

<!-- sfx table: written by make_sfx.py -->
| File | What | Length | Loudness | True peak | Notes | Small speaker |
|---|---|---|---|---|---|---|
| `jump_1..3` | a soft cloth hop with a tiny rising pluck that ends on A (once on B): first the cotton, then the string climbs out of it | 0.15 s | -28 | -11.5 to -8.3 |  | -0.3 |
| `land_1..3` | a light felt thump, at home on D: flat, heel and toe, or on the toes | 0.12 s | -27 | -9.6 to -7.5 |  | -4.2 to -3.0 |
| `pay_1..6` | a Reflex coming home: one tiny kalimba note, the little sister of the one in the band | 0.2 s | -31 | -14.3 to -12.0 | D5 E5 F#5 A5 B5 D6 (± 0.1 ct) | -0.2 to -0.1 |
| `oi_1..8` | Oi itself: a tiny round creature singing its own name, every note by somebody else | 0.22 s | -29 | -18.3 to -16.3 | D4 F#4 A4 B4 D5 E5 F#5 A5 (± 0.6 ct) | -0.2 to 0.0 |
| `leap` | a jump out of a slide: a whoosh of cotton and a rising fifth, an octave below the small jump | 0.35 s | -25 | -11.0 |  | -0.1 |
| `line` | one quick pencil stroke on paper, and a faint ping on A | 0.22 s | -29 | -11.5 | A5 (± 0.1 ct) | 0.0 |
| `lean` | cotton sliding over cotton, low; the ribs of the cloth purr under it | 0.3 s | -27 | -10.0 |  | -1.0 |
| `slam` | a falling swoop that stops dead | 0.2 s | -26 | -8.7 |  | -2.4 |
| `thud` | a full stop dropped into a mattress: heavy, round, no click | 0.45 s | -16.6 | -3.2 |  | -4.8 |
| `rip` | a thick seam torn open: the cloth gives way thread by thread, and over it the stitches pop, faster and faster | 0.4 s | -22 | -5.6 |  | -1.7 |
| `boing` | a bed spring that likes you, on D | 0.5 s | -22 | -6.9 | D4 (± 0.7 ct) | -1.1 |
| `ouch` | a pin prick: a glassy tk and a squeak of thread that nearly says ow | 0.3 s | -24 | -12.8 |  | 0.0 |
| `back` | here again: a puff of cloth played backwards, and a pop | 0.25 s | -28 | -8.2 |  | -0.1 |
| `restart` | a quick rewinding flick and a pop | 0.2 s | -28 | -10.0 |  | 0.0 |
| `rewind` | a tape pulled back, with a music box note played from its end to its beginning; it snaps shut at .2 s, when Oi is there | 0.25 s | -27 | -11.3 |  | -0.1 |
| `turn` | gravity turns over: a slide whistle made of felt, up a fifth | 0.3 s | -26 | -14.9 | A5 (± 0.5 ct) | 0.0 |
| `coffee` | a sip and the ping of a cup | 0.35 s | -26 | -9.5 | D6 (± 0.3 ct) | 0.0 |
| `pull` | the tab of a zip is touched: a bright little tick on D | 0.15 s | -28 | -8.8 | D6 (± 0.1 ct) | 0.0 |
| `zip` | a whole zip opens | 0.7 s | -22 | -6.6 |  | -0.5 |
| `nerve` | swallowed by a nerve: two octaves of tiny bells, very fast | 0.5 s | -23 | -11.1 |  | -0.8 |
| `bonk` | head against quilt | 0.12 s | -28 | -7.7 |  | -1.6 |
| `loose` | a patch coming loose: stitches popping, one after the other | 0.25 s | -27 | -9.1 |  | -0.2 |
| `empty` | a move that is spent: a dull tap (the game plays it at .4) | 0.08 s | -30 | -10.2 |  | -1.9 |
| `start` | crossing the line: a thimble tick on D | 0.08 s | -31 | -7.7 | D6 (± 0.1 ct) | -0.1 |
| `finish` | a warm two-note chime, A then D, and a button shaking in a tin | 0.6 s | -23 | -11.2 | A5 D6 (± 0.6 ct) | 0.0 |
| `record` | a new best: four rising plucks and a shimmer | 0.9 s | -20 | -8.3 | D6 (± 0.1 ct) | 0.0 |
| `buy` | pressing a big sewing button: a soft clack and a pluck on D (the game raises the pitch step by step) | 0.16 s | -27 | -8.1 | D5 (± 0.1 ct) | -0.8 |
| `nope` | cannot afford it: two dull felt taps, the second one lower | 0.2 s | -28 | -8.2 |  | -3.3 |
| `ability` | magic dust for a new move; leaves the tune to st_ability | 1.6 s | -22 | -12.3 |  | 0.0 |
| `shudder` | the whole landscape shivers: deep rumble, rattling buttons | 1.6 s | -14.5 | -3.5 |  | -5.3 |
| `bump` | goosebumps rising: soft pops running up the skin from low to high, each one with a few small neighbours | 0.8 s | -24 | -10.1 |  | -1.6 |
| `count` | one tick of a number rolling up | 0.05 s | -36 | -8.9 |  | 0.0 |
| `click` | menu: a button goes in | 0.08 s | -32 | -6.3 |  | -1.4 |
| `open` | menu: cloth unfolds | 0.25 s | -30 | -10.8 |  | -0.7 |
| `close` | menu: cloth folds up | 0.25 s | -30 | -13.6 |  | -0.9 |
| `giggle_1..3` | the giant is ticklish: a huge, soft chuckle with the mouth closed, the belly and the quilt go with it | 1 s | -19 | -8.5 to -7.8 |  | -3.9 to -3.2 |
| `mumble_1..4` | five more minutes, with a mouth full of pillow | 1.6 s | -19 | -10.4 to -9.9 |  | -1.4 to -0.4 |
| `snore_in` | one breath in: a soft rattle behind a very large nose, and a catch at the top | 1.6 s | -21 | -6.2 |  | -2.1 |
| `snore_out` | and out again: puh, a long warm draught with a hum in it, and a very small whistle somewhere in a very large nose | 1.6 s | -22 | -9.9 |  | -1.3 |
| `ring` | an old alarm clock with two bells: hammered fifteen times a second for 2.7 s, then it takes a breath; can be looped, a bar long | 3.2 s, stereo | -15 | -5.1 |  | 0.0 |
| `hand` | a colossal hand comes down on the countryside: half a second of pushed air, the palm at .5 s, four fingers, the quilt, then the trees | 2.4 s | -15.5 | -3.7 |  | -5.0 |
| `quilt` | a quilt the size of a county is pulled over everything, from left to right, fold after fold | 3.2 s, stereo | -18 | -7.1 |  | -2.7 |
| `tent` | the quilt is lifted by thousands of tiny people: hup, stretch, flap | 1.2 s | -20 | -4.1 |  | -1.5 |
| `page` | a page of a story book is turned | 0.4 s | -27 | -9.3 |  | -0.1 |
| `toast` | toast landing on a plate, with two little bounces | 0.4 s | -25 | -6.3 |  | -0.9 |
| `spoon` | a spoon on a cup, ting ting | 0.4 s | -27 | -10.3 | A5 (± 0.3 ct) | 0.0 |
| `sheep` | a knitted sheep says meh | 0.5 s | -23 | -10.1 |  | -0.1 |
| `wind` | night air: three gusts in four bars, each one crosses the stage, opens, finds a gap to hum in and lies down again; the band plays it at 12 to 50 % | 12.8 s, stereo, loops | -24.5 | -14.2 |  | -0.4 |
<!-- end of sfx table -->

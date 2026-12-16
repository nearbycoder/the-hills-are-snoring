# The sound

Everything one hears is synthesised here, in Python with numpy and scipy. No samples, no downloads, no text-to-speech. How to run it, and the tune itself, note by note: [tools/audio](../tools/audio/README.md).

**One sentence:** a lullaby played by a sewing box, conducted by somebody's heartbeat, that very slowly turns into a march.

It was composed and mixed **by measuring**: spectrograms, loudness, true peak, onset times, the detected pitch of every note, the seam of every loop, and what the mix looks like when all layers play together. The scripts that check all that lie beside the generators, and they refuse to deliver a file that clicks, clips or drifts.

## Rules

- **75 BPM, 4/4, one bar = 3.2 s exactly** (153600 samples at 48 kHz). Everything that moves in the game moves in 1.6, 3.2 or 6.4 s, so the music is the clock of the world. It is felt as 150 when things get going.
- **Home key D major**, a lot of it pentatonic (D E F# A B). Act 2 in the same key with a different colour (D mixolydian / G lydian, warm and close). Act 3 bright, lifted to the same notes an octave up and with the fourth restored, a sunrise march. All pitched effects use D major pentatonic so that nothing
  ever clashes. A = 440 Hz.
- Loops are heard for hours. No harsh, busy, or attention-seeking parts; small variations inside a loop; lots of air. Charming at low volume on laptop and phone speakers: every bass note needs overtones between 150 and 500 Hz.
- The world is cloth, wood, thread, glass-headed pins, a steel spring, a tin, a music box, felt hammers. Instruments should sound like those things: felted piano, kalimba and music box, pizzicato strings, thimbles and buttons as percussion, brushes that are really hands on cotton, a soft tuba, a glass harmonica, humming.
- Files: 48 kHz, 16-bit WAV in `game/Assets/Resources/Audio/music/*.wav` and `game/Assets/Resources/Audio/sfx/*.wav`. Music stereo, effects mono unless noted. Generators in `tools/audio/`: same input, same bytes. Plots go to `.work/audio/`.

## Music: layered loops

All layers of an act have **exactly the same length (8 bars = 25.6 s = 1228800 samples), start together and loop without a seam** (render two passes and keep the second, so that tails wrap round). The game fades layers in and out as the body wakes, so every combination must work: each layer has its own register and place in the stereo field.
Normalise so that the full mix of an act sits at −18 LUFS integrated with true peak under −3 dBFS; single layers as loud as they should be in that mix (no per-file normalising).

**Act 1, dusk, `d_*`** (order in which they join):
1. `d_snore`: the bass. The giant breathes in for 1.6 s and out for 1.6 s: a soft tuba-like / bowed sub note that swells on the out-breath (D, then B, G, A over the bars), with airy cloth-like breath noise, never a comic snore. The whole piece rests on it.
2. `d_heart`: the kick drum is a resting heart: lub-dub on beat 1 and on beat 3, round, felt, 50 to 90 Hz with a soft knock at 200 to 300 Hz.
3. `d_pluck`: pizzicato and kalimba figure in quavers, sparse, syncopated, gives the running feeling.
4. `d_box`: the tune, on a music box. Eight bars that people can hum: question, answer, question, different answer. Simple enough for a lullaby, with a rhythm that can later be a march. The other acts quote it.
5. `d_brush`: percussion from a sewing box: brushed cotton, buttons in a tin, a thimble on the off-beats, double-time feel (150).
6. `d_choir`: the crowd humming long notes, "mmm" to "oh" (formant synthesis), warm, many small voices, wide.
7. `d_march`: tuba oompah plus snare-like brush rolls and a counter-melody on glockenspiel: the body is nearly awake. Joins last, must lift the whole thing.

**Act 2, under the covers, `c_*`**: `c_snore` (same breathing, closer, muffled, body-warm), `c_heart` (nearer and slower in feel, like an ear on a chest), `c_felt` (felted piano chords with lots of air), `c_glass` (glass harmonica and soft bells in fourths), `c_pluck` (muted guitar-like plucks, triplets), `c_box` (the tune in augmentation, half speed, music box wrapped in a blanket), `c_brush`, `c_choir`.
The game runs a low-pass filter over these that opens as the crowd lifts the quilt.

**Act 3, sunrise, `s_*`**: `s_step` (giant footsteps every two beats, soft and enormous, with the heart), `s_brass` (warm brass band, tuba and horns, oompah), `s_box` (the tune, proudly, piccolo music box plus whistling), `s_drum` (marching snare with brushes, thimble rolls, tin cymbal), `s_choir` (the crowd sings "oi oi oi"), `s_strings` (pizzicato and a high sustained line).

**Others**: `title` (25.6 s loop: snore, a few far-away music box notes of the tune, night air), `dream` (38.4 s loop for the breakfast table: the tune as a small lazy waltz in 3/4, spoon and teacup percussion, a clarinet-like lead), `credits` (51.2 s, everything we have, ends so that it can loop).

Short one-shots in the same folder, in key, starting on the beat: `st_ability` (3.2 s, a new move: a rising gesture, proud, ends on a shimmering D), `st_record` (1.6 s, fast little fanfare), `st_size` (3.2 s, the number has reached a new size: low, wide, awe), `st_twist` (6.4 s: the moment the moon turns out to be an alarm clock: the tune's first three notes turn into a ringing clapper bell, then a colossal soft thump and silence),
`st_snooze` (3.2 s, sinking back into the pillow), `st_end` (6.4 s, the last chord of the game, the tune's final answer).

## Effects

Peaks at −3 dBFS for the loudest (`thud`, `shudder`), the everyday ones much quieter (`jump`, `land` around −18 LUFS momentary): they are heard thousands of times. Start within 2 ms of the beginning of the file, end in silence. Cloth, pencil, thread, spring, felt. Short.

| Name | What | Length |
|---|---|---|
| `jump_1..3` | a soft cloth hop with a tiny rising pluck (D5 to A5 area) | .15 s |
| `land_1..3` | felt thump, light | .12 s |
| `leap` | jump out of a slide: longer, whoosh of cotton plus rising fifth | .35 s |
| `line` | one quick pencil stroke on paper, with a faint pitched ping (A5) | .22 s |
| `lean` | fabric slide, whoosh, low | .3 s |
| `slam` | falling swoop, ends abruptly | .2 s |
| `thud` | a full stop dropped into a mattress: heavy, round, no click | .45 s |
| `boing` | bed spring, friendly, pitched D | .5 s |
| `rip` | thick seam torn open | .4 s |
| `ouch` | a pin prick: short squeak of thread and a tiny glassy "tk", comic, never painful | .3 s |
| `back` | reappearing: reversed cloth puff, pop | .25 s |
| `restart` | quick rewind flick and a pop | .2 s |
| `coffee` | sip and ping | .35 s |
| `pull`, `zip` | zip pull touched (bright tick, rising by semitone steps is done in the game); a whole zipper opening | .15 s, .7 s |
| `nerve` | swallowed by a nerve: fast rising tingle, two octaves of tiny bells | .5 s |
| `rewind` | tape-like backwards swish with a music-box note played in reverse | .25 s |
| `turn` | gravity turns over: a slide whistle made of felt, up a fifth | .3 s |
| `bonk`, `loose`, `empty` | head against quilt; patch coming loose (stitches popping); a move that is spent (dull tap) | .12 s, .25 s, .08 s |
| `start` | crossing the line: a thimble tick, D6 | .08 s |
| `finish` | a warm two-note chime (A5, D6) with a button shaking in a tin | .6 s |
| `record` | four rising plucks and a shimmer | .9 s |
| `pay_1..6` | a Reflex coming home: tiny kalimba notes D5 E5 F#5 A5 B5 D6, very soft attack, they will play up to nine times a second | .2 s |
| `oi_1..8` | a tiny voice singing "oi", formant synthesis (o to i glide), cute, rounded, D4 F#4 A4 B4 D5 E5 F#5 A5 | .22 s |
| `buy` | jumping on a stool: soft clack and a pluck (the game raises the pitch step by step) | .16 s |
| `nope` | cannot afford it: two dull felt taps, going down | .2 s |
| `ability` | magic dust for a new move, 1.6 s, works together with `st_ability` | 1.6 s |
| `shudder` | the whole landscape shivers: deep rumble with rattling buttons | 1.6 s |
| `bump` | goosebumps rising: a row of soft pops from low to high | .8 s |
| `giggle_1..3` | the giant is ticklish: a huge, soft, closed-mouth chuckle, formants of a very large head, warm | 1.0 s |
| `mumble_1..4` | the giant says "five more minutes" with its mouth full of pillow: melody of speech without words, very low | 1.6 s |
| `snore_in`, `snore_out` | one real breath for story scenes | 1.6 s each |
| `ring` | an old alarm clock with two bells, 3.2 s, loops, stereo, loud but not piercing | 3.2 s |
| `hand` | a colossal hand lands on the countryside: sub, cloth, rattling trees | 2.4 s |
| `quilt` | a quilt the size of a county is pulled over everything, stereo | 3.2 s |
| `tent` | quilt lifted by thousands of tiny people: stretch and flap | 1.2 s |
| `count` | one tick of a number rolling up | .05 s |
| `click`, `open`, `close` | menu: button, cloth unfolding, folding | .08, .25, .25 s |
| `page`, `toast`, `spoon`, `sheep` | story book page; toast landing on a plate; spoon on a cup; a knitted sheep ("meh") | .4, .4, .4, .5 s |
| `wind` | night air, stereo, seamless loop of 12.8 s, barely there | 12.8 s |

## In the game

- `Audio.cs` fades the layers in and out as the body wakes, plays the effects in key and on the beat where that matters, and thins out the crowd: a thousand Reflexes are a choir, not a wall.
- `Deck.cs` plays the long files. In a browser it hands them to the page (`deck.jslib`), because they are far too large to unpack into the game's memory.
- Music and effects have a volume and an on/off switch each, and the game goes quiet when nobody is looking at it.

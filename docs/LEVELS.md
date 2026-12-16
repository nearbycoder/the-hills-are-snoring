# Building courses

Read [DESIGN.md](DESIGN.md) first (sections 1, 3, 4, 5 and 7). This page is how to build the maps. All fifteen are text files in `game/Assets/Resources/Maps`; `r01.txt` is the smallest.

## Tools

```
tools/sim.sh show  <map.txt>                            map with rulers; catches format errors
tools/sim.sh solve <map.txt> --kit u,ui,uib             fastest run per ability set: "good" decides every 0.1 s, "perfect" is frame-perfect
tools/sim.sh solve <map.txt> --kit u --rise 2           with goosebumps at level 2
tools/sim.sh solve <map.txt> --kit u --crowd 30         with 30 Reflexes underlining their best route
tools/sim.sh go    <map.txt> S x --kit u                can you get from one mark to another? (f = finish, in / out = the ways in and out of the hall)
tools/sim.sh draw  <map.txt> .work/me.png --kit u,uib   picture of the map and the routes, one dot per second
tools/sim.sh replay <map.txt> <route.txt> --world       runs a saved route at all places where the game puts the course
tools/guide.sh --check                                  the same for all routes the "?" in the game knows (tools/sim/routes)
```
Kit letters: `u` Underline, `i` Italic, `b` Bold, `r` Second Thought, `t` Upside Down (replaces u), `0` nothing. Add `--path` for an ascii route and `--quick` to skip the perfect time.
The solver tries everything that can be done at 0.1 s decisions with the real movement code, so **NO ROUTE means nobody can do it**, and its time is better than any person's.
A strong player needs about 1.3 times "good"; a first visit takes about 4 times. `.work/` is not in the repository, so it is the place for scratch files.

## What Oi can do (tiles and seconds; Oi is .54 wide, 1.2 tall, .62 tall while leaning)

| Move | Reach |
|---|---|
| Run | 9.2 tiles/s, full speed in .08 s, stops in a third of a tile |
| Full jump | 3.4 high (lands on a ledge 3 higher), .78 s, gap of 7 at a run. Comfortable for people: gap 5, ledge 2 |
| Tap jump | .8 high |
| Underline | 6.8 high in total (ledge of 6), gap of 13. The line is 3 tiles wide and lasts 1.15 s. Recharges on real ground, not on lines |
| Italic | slide: 5.4 tiles in .3 s at 20 tiles/s, fits under a ceiling 1 tile above the floor and keeps going until there is room to stand. Leap out of it: gap of 11, 2.6 high. In the air: a flat dive that stretches a jump to a gap of 11 |
| Italic leap + Underline | gap of 19 |
| Bold | drops at 32 tiles/s, then bounces 2.2 higher than the fall, 8.2 at most. From a flat jump: about 5.5 high. Hold down to stay on the ground. Rips `X` seams |
| Second Thought | back to where you were 2 s ago (never before the start of the run), keeps up to 18 tiles/s, refills everything |
| Upside Down | gravity turns over once per landing; ceilings are floors |
| Bed spring up | 7.4 high, 11.8 with Bold. Sideways: 20 tiles/s out, 10 up |
| Breath | carries you up at 10.5 tiles/s; drawn-in breath pulls you down |
| Nerve | 27 tiles/s along its path, leaves at 17 |
| There is no wall jump and no climbing. | A pit needs steps, a spring or breath to get out |
| Death | .46 s, back on the last firm ground (quilt, satin or ribbon; not pillows, lines or loose patches), clock keeps running |

## Map format

One text file per course: `game/Assets/Resources/Maps/r02.txt` and so on. Plain ASCII. `//` starts a comment line.

```
@room r2                      name
@title The Shin
@zone 2                       course number
@at 0 0                       leave at 0 0; the world builder places rooms
@set street 3                 height of the hall floor: the row in which you stand
@set view 24                   optional: how many tiles of height the camera shows (20)
@set pullhold 1.6             optional: zips close again this many seconds after the last pull was touched
@map                          top row first; every row the same length
...
@rise                         optional, same size as the map: digits 1-3 where goosebumps rise at that level, '.' elsewhere
...
@button 1 step2               things that stand somewhere: @kind <mark> <id> ["text"]. A mark is any character that is not a tile
@label a l2a "DO NOT IRON WHILE GIANT IS INSIDE"     a care label, at most 60 characters, dry and useful
@chalk b right                a chalk arrow that shows newcomers the way (left, right, up, down)
@tickle d t2                  a ticklish spot
@nerve path=xy two=1 tag=n2   nerve through marks x, y, ... ; with a tag it is numb until the game wakes it
@pillow path=pq w=3 speed=.3125 phase=0     moving platform between marks p and q; speed in round trips per second
@zed path=mn r=.6 speed=.3125 phase=.25     a Z that sways between m and n; orbit=1 circles m at the distance of n; drift=1 floats from m to n and starts again
@when h tag1 =                cells marked h become '=' while tag1 is on
@serve j jam pic=jam w=2.3    a thing on the breakfast table, w tiles wide: it stands there once jam has been bought (always = from the start)
```
Everything that moves repeats with the run clock. Use speeds .3125 (3.2 s), .625 (1.6 s) or .15625 (6.4 s) so that the room has one rhythm.

Tiles: `.` air, `#` quilt, `~` satin (solid, slippery), `=` ribbon (one-way: land from above, down+jump drops through), `-` sky (a solid lid that looks like open air, for the top and the outer
sides of outdoor rooms), `%` loose patch (falls .42 s after you stand on it, back after 3.2 s), `X` seam (solid until Bold lands on it, sews itself up after 4.6 s), `k` zip pull, `D` zip (opens when every pull of
the course has been touched in this run), `^ v < >` pins pointing that way (put them on the surface they grow out of; `<` has its wall on the right), `C c ( )` bed springs: up, hanging, throws left, throws right,
`U` rising breath, `u` breath drawn in, `W` snore (up for 1.6 s, down for 1.6 s), `o` coffee (refills Underline, Italic and Bold once until you land), `S` where a run is set up, `s` start strip, `f` finish (at least 3 × 3).
Free for marks: digits and the letters `a b d e g h i j l m n p q r t w x y z A B E F G H I J K L M N O P Q R T V Y Z` (each mark that a line refers to must be unique).

## One room = the hall and the course

- **The hall** is a band at street level: a flat floor with the stools, `S`, and the start strip. The way in is an opening 3 high in the left border at street level, the way out an opening 3 high in the right
  border at street level (leave the border cells there as `.`). Everything else on the border is solid: `#`, or `-` where there should be sky.
- **The start strip fills the opening between hall and course completely**, from floor to ceiling. A run starts when you leave the strip on the course side (the side away from `S`) and ends if you touch it
  again. So nobody can cheat from the hall side, as long as the strip is the only way from the hall into the course. Leave 3 or 4 tiles between `S` and the strip for a running start.
- **The finish drops you home**: from the finish you fall or hop back into the hall next to `S` within a second, and can run straight into the next attempt. A ledge the hall cannot reach back up from is fine.
- **Buttons** need their mark on the hall floor, 4 tiles between marks, 6 clear rows above. The ability comes last, next to the lock. They are solid from above (2.4 wide, half a tile high).
- **The lock** is a small obstacle between the hall and the way out that cannot be passed without the ability sold here and is easy with it. Prove both with `sim go <map> S out`.
- You should see Reflexes running while you shop: keep the first and last stretch of the course close to the hall.
- **Every outdoor room has a lid** of `-` along the top row. Keep the top lanes at least 5 rows below it.

## What makes a good course

1. **Readable at a glance.** Big shapes, wide lanes (3 or 4 high), one idea per stretch, three to six stretches. A newcomer always sees the next safe place to stand. `@chalk` at every turn that is not obvious.
   No blind drops onto pins. No mazes.
2. **It looks like its place.** A knee is a hill, a belly is round, a hand has fingers. Use rounded silhouettes (steps of 1 and 2), not boxes, where the player does not need a straight edge.
3. **Rhythm.** Run, jump, jump, slide, fall. No waiting, ever, except where the course is about waiting, and even then under half a second. Change direction two to four times and fold the lanes over each
   other so the whole room is used and you see where you will be next.
4. **A safe line and a fast line.** Every stretch has an obvious way and a better one that takes nerve, plus places where a *later* ability skips half of it. The table in DESIGN.md says what the solver needs for each.
5. **The new thing is taught by its place**: the first one is harmless and unavoidable, the second one asks for timing, the third one is the fun one.
6. **Kind.** Firm ground at least every 4 seconds. One-tile margins for people around pins. A failed jump usually costs a second, not the run. Every pit has a way out.
7. **Honest danger.** Pins are visible before you commit.
8. **Goosebumps.** Level 1 buries the pit or the pins that hurt beginners. Each level opens a visibly new line and takes 6 to 20% off the solver's time. They grow out of something solid, never float, never bury `S`, `s`, `f`,
   buttons, doors or pulls, and never block the old route.
9. **The ticklish spot** hides one step off the beaten path and needs the *next* ability, or sharp eyes.
10. **Underlines are part of the terrain.** Reflexes keep the lines of the best run alive, so check `--crowd 30`: it may be faster, it must not be a cheat (that is what the lid is for).
11. **Draw the shortcut long before it is possible.** A player should look at it and think "later", and later must come: old courses should fall to a third of their arrival time or less, II and III to about a fifth.
12. **First safe ground within 3 seconds, the hardest part never at the very end,** no finish that can be missed by a pixel, no respawn next to pins. A first visit takes people about four times the solver's time.

## After changing a map

1. `tools/sim.sh show` and `solve` for every kit the course is played with, then `tools/sim.sh check`.
2. New ways for the "?": save them with `--save` in `tools/sim/routes` (`r<course>_<kit>_<goosebumps>.txt`, and `out_r<course>_<kit>.txt` for the way out of the hall) and run `tools/guide.sh`.
3. `tools/tour.sh`: a robot plays the whole game from the first hop to the end, in a minute, and says where it gets stuck.
4. If the times have changed by more than a few percent, see [BALANCE.md](BALANCE.md).

# Balance

How the numbers of the game are found, what they aim at, and what to do when a course changes. The rules themselves are in [DESIGN.md](DESIGN.md), section 6. **Where the two pages name different numbers, this one and `Econ.cs` are right.**

## How the numbers are found

Nobody can play a game of two and a half hours a few hundred times after every change. So three made-up players do it: **sharp**, **typical** and **careful**. They play with the real rules (`game/Assets/Scripts/Core/Econ.cs`, the same class the game uses) and behave like people. Their first visit to a course takes two to four times as long as the best possible run, then every lap gets better. They wander about, hesitate, buy the wrong thing now and then, save up for a door, go back to old courses when those have become faster, snooze when they dare to, eat breakfast, sew things onto old courses and try the Wake-Up Call until it works. A few hundred such games take five seconds. What counts is always the median.

```
tools/sim.sh econ --check                    rules and targets. Exit code 1 when a rule is broken
tools/sim.sh econ                            the whole report: when everything happens, what doors cost, where it drags
tools/sim.sh econ --calendar --who careful   everything new in its order, long gaps marked
tools/sim.sh econ --v --who sharp            one game as a diary
tools/sim.sh econ --check --set "Way 5 1e23, Curve3 1 1.17"    tries other numbers without touching Econ.cs
```

All prices and factors are in `Econ.cs`. The times of the courses and the minute at which each thing should happen are at the top of `tools/sim/Balance.cs`, the players in `BalPlayer.cs`, rules and targets in `BalCheck.cs`, and the tool that turns prices by itself in `BalTune.cs`.

## What they aim at

Eight rules, from a close look at how the first hours of good incremental games are paced. They should hold for all three players:

1. The next purchase is at most 60 seconds away, at most 120 before one of the dearest stools.
2. A lap on the best course is worth at least half as much as standing around for the same time.
3. Each of the five dearest stools of act 1 costs 70 to 120 seconds of income.
4. The first finish of a new course pays at least 30 seconds of idling and 0.4 times what is in the bank. In act 1 it pays at most twice the bank, so that it does not make everything before it worthless.
5. Something new at least every 90 seconds on average, and never more than 3 minutes without.
6. The stool that looks best is never more than 5 times worse than the one that is best.
7. Forty winks never fill up during a first visit.
8. Act 1 ends between minute 40 and 56.

On top of that every beat has its minute (`Target` in Balance.cs). Those are wishes, not rules.

With the numbers in `Econ.cs` three of the 42 checks are missed, each of them by a hair: for the sharp player a lap is worth .46 of idling for a moment instead of .50, and the careful one once waits 192 seconds for something new instead of 180.

## A typical game

Minutes since the start:

| | sharp | typical | careful |
|---|---|---|---|
| **Act 1.** Underline (the dearest stool of I) | 4.4 | **5.4** | 6.5 |
| Italic (II) | 12.9 | **14.5** | 17.5 |
| Bold (III) | 22.8 | **25.9** | 30.6 |
| Second Thought (IV) | 32.1 | **36.3** | 43.8 |
| Wake Up (V), the quilt comes down | 40.9 | **46.6** | 56.2 |
| **Act 2.** I to V are awake again | 46 | **53** | 63 |
| VI finished for the first time, first snooze | 48 | **55** | 66 |
| VII, VIII, IX, X finished for the first time | 56, 65, 77, 88 | **64, 74, 85, 98** | 77, 89, 104, 116 |
| the first thing from the tin | 67 | **77** | 91 |
| Upside Down, the second twist | 94 | **107** | 127 |
| **Act 3.** XI finished for the first time | 97 | **110** | 131 |
| first Wake-Up Call (comes through the first courses) | 99 | **113** | 136 |
| XII, XIII, XIV, XV finished for the first time | 107, 116, 124, 129 | **121, 132, 139, 145** | 145, 155, 161, 169 |
| Five More Minutes | 130 | **147** | 171 |
| the Call that wakes him up | 134 | **150** | 175 |

How a hall works: the first Reflex and the first steps cost seconds, then the crowd carries the prices, and the dearest stool asks for a minute or two of everything you earn. From III on every new course pays ten thousand to a few hundred thousand times more than the one before, so it always feels like a leap. In act 2 the snoozes (×3 and ×30 in turn), eight slices of toast (×5 each) and the dome (×25) do the same from outside the halls. In act 3 every course that a Call reaches for the first time pays ×5 everywhere.

## When a course gets faster or slower

A few percent need nothing. With every course shifted at random by up to 5 % the sharp and the typical player stay within the rules nearly always, and the careful one now and then waits ten seconds longer than rule 5 allows. For more than that:

1. Measure the course for the kits and goosebumps in the table: `tools/sim.sh solve game/Assets/Resources/Maps/r07.txt --zone 7 --kit uibr --rise 0 --quick --cap 20000`.
2. Put the times into the table at the top of `tools/sim/Balance.cs`.
3. `tools/sim.sh econ --check`. If only a few of the 42 and 70 are missed, and those by a hair, that was it.
4. If not, let the tool turn the prices (the first line takes a minute, the second five):
   ```
   tools/sim.sh econ --tune --from 2 > .work/a.txt                               # --from 1 when the first course has changed
   tools/sim.sh econ --search --prices --from 2 --load .work/a.txt > .work/b.txt
   tools/sim.sh econ --check --load .work/b.txt
   ```
5. Copy `Dear`, `Way`, `NapNeed` and `TinPrice` from `b.txt` into `Econ.cs`, and run the check once more. `--seed 1000 --wobble 5` shows whether it also holds with other games and slightly different courses.

By hand, these are the right screws:

| What is wrong | What to turn |
|---|---|
| a door comes too early or too late | `Way` of that hall, about 10 % for 8 seconds in act 1 |
| a snooze comes too early or too late | `NapNeed` |
| a hall is bought empty too soon, or nothing is affordable | the rows of `Curve` (first price, growth) in act 1, `Dear` of that hall later |
| the first finish of a new course is a shrug, or makes everything before it worthless | `Base` of that course |
| things from the tin come too early or too late | `TinPrice` |
| the Wake-Up Call is won too early or seems hopeless | `CallPerReflex`, `CallPerWaking` |

## What the numbers take for granted

- Every hall sells everything that `Econ.cs` lists for it. The check warns when a map has no stool for something: without the Deep Breaths and Shudders of II to V act 1 would take 80 minutes instead of 46.
- Things from the tin make an old course pay again, but none of the maps has a new line for them. If such lines are drawn (`@when x tin3` in the map of III), the simulation notices and takes the course for 38 % faster. Act 3 then gets shorter, and the prices should be tuned again. `--lines` shows what it would be like with all nine.
- From the first finish of VI on people travel with the map, before that they walk.
- After the first Wake-Up Call people know that every Reflex holds the hand back. The game has to tell them.

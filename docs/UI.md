# The interface

Everything that is not scenery: the number, the things one can buy, the start, the finish, hints, keys, menus, touch controls.

## Rules

- **It flows with the world.** What stands in the world is made of the world's things (stuffed cotton, piping, felt, woven ribbon, wood, enamel, steel), is seen **straight from the side like the ground it stands on**, and has the same light. What lies on the glass is crisp and quiet. Nothing in between.
- **Soft giant, sharp punctuation.** Oi and the crowd are type, and so are the abilities: a formatting toolbar, **U I B ↶ ¡**.
- **One screen, one hero.** At any moment exactly one thing is the biggest and brightest. Blur the picture by 12 pixels: the number, Oi and the nearest thing to jump on must still stand out.
- **Everything is read at first sight.** The letters are plain and only their material is special. **Baloo 2** ExtraBold for headlines, names and numbers (sewn as stuffed letters when they are huge), **Nunito** Black for sentences. No grey or lilac text. Contrast with whatever is directly behind it at least 4.5 : 1.
- At 1080p the number is at least 72 px high, prices at least 34, sentences at least 26, nothing under 24. On a phone nothing is under 14 pt, and targets are at least 48 pt. Numbers do not jitter while they count.
- **Nothing overlaps.** The things to buy stand four tiles apart. The one you stand at grows, and its neighbours step back.
- Every picture is understood at 56 px. No stock icons, no emoji, no see-through boxes.

## What is said, and when

| State | Must be there, in this order | Must not |
|---|---|---|
| **Walking in a hall** | tingles now and per second, very big · the next big goal here: picture, name, price, how far along · the things to buy, in the world · my abilities and the key for each | statistics in the corner all the time |
| **Standing at something to buy** | its name, what it does to the things I can see (one line), its price | more than three lines |
| **Running** | the clock · my best, and whether I am ahead · which abilities are ready and which are spent | the shop, the goal, anything else |
| **Finish** | my time, the difference, the payout. A record is unmistakable and names the next target | covering Oi |
| **A number event** (Itch, Twitch, Fidget …) | the word, huge, and one short line | lying on top of the ground unreadably |
| **At the start** | the name and number of the course, my best, how many Reflexes run here: on a sign that stands in the world | |
| **Act 2** | the number can be negative · Winks (n of 40) and Notions appear beside it | |
| **Act 3** | a countdown, time held back and time won, abilities coming back one by one | |
| **Title, pause, settings, map, help** | few rows, big targets, working with keys, controller, mouse and finger | looking like a web form |
| **Phones** | left, right, jump, up to four abilities, pause, back to the start | a thumb on top of Oi |

## The things to buy

Each is a stool or a cushion that stands on the ground and says what it is by what lies on it: a sole, a second little "!", a worn track, a puff of breath. One jumps on it and stays on it to keep buying, faster and faster.

| Item | What it says when you stand on it |
|---|---|
| Firmer Step | each finish pays **20**, not 10 |
| Reflex | one more of you, makes **10** |
| Deeper Groove | a Reflex brings **14**, not 12 |
| Quick Ones | **15 %** of them run at double speed |
| Loud Ones | **10 %** of them shout: they pay ten times |
| Deep Breath | everything, everywhere, pays half as much again |
| Shudder | all the old courses pay like this one |
| the abilities | jump in mid-air, land on nothing · slide low, leap long · drop, and bounce higher than you fell · be where you were two seconds ago · up is down |

It shows whether it can be paid for and how far along that is, gives way under Oi, shakes its head when the money is missing, and closes for good when everything is bought.

## Keys, controllers, fingers

`Inp.cs` asks the Input System for actions, never for keys, and remembers what was touched last: keyboard and mouse, a controller, or a finger. Every hint on the screen changes with it at once. Controllers are shown with the symbols that are printed on them, A, B, X and Y. Everything can be rebound.
On a touch screen the buttons are pads of felt, as big as one likes, and only those one can use yet.

The browser version talks to the page (`tools/web`): full screen, the phone's own edges, and a pause when one looks away.

## Where things are

| File | What |
|---|---|
| `Hud.cs` `Num.cs` | what hangs on strings at the upper edge: the number, the goal, the abilities, the clock; the big words |
| `Shop.cs` | the things to buy and the board that says what they do |
| `Gate.cs` | the start with its sign, the hoop at the finish |
| `Menu.cs` `Settings.cs` `Hands.cs` | the title, the pages of the menu, the mouse, controllers that come and go |
| `Inp.cs` `Prompt.cs` `Touch.cs` | the actions behind all keys, their pictures inside a line of text, the pads on a touch screen |
| `Ui.cs` `Sheet.cs` `InkMesh.cs` | the bricks everything is built from |
| `tools/art/ui/kit` | the studio where all of it is sewn and photographed |

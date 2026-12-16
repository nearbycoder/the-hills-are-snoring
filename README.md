<p align="center">
  <a href="https://nearbycoder.github.io/the-hills-are-snoring/play/"><img src="docs/pictures/hero.webp" width="1000" alt="The Hills Are Snoring: patchwork hills turn from blue to gold while somebody very large sleeps behind them"></a>
</p>

<p align="center">
  <strong><a href="https://nearbycoder.github.io/the-hills-are-snoring/play/">Play in the browser</a></strong> ·
  <a href="https://github.com/nearbycoder/the-hills-are-snoring/releases/latest">Download</a> ·
  <a href="https://nearbycoder.github.io/the-hills-are-snoring/media/trailer.mp4">Trailer</a> ·
  <a href="https://nearbycoder.github.io/the-hills-are-snoring/">Website</a>
</p>

You are Oi, a small **!**, the urge to get up. You are awake in the little toe of a giant who has overslept, and whom everybody takes for hills.

Run a short course. The body learns your run by heart and repeats it for ever. Then there are two of you, then twenty, then thousands, and the land begins to stir. Beat your best time and the whole crowd learns the new run at once.

It is free, it runs on nearly everything, and it takes two to three hours. It mumbles "five more minutes" a lot.

<p align="center"><img src="docs/pictures/run.webp" width="640" alt="Oi runs the first course together with a crowd that repeats the best run"></p>

## Four moves, sold one by one

| | |
| --- | --- |
| <img src="docs/pictures/line.webp" width="420" alt="Underline: a line is drawn under Oi in mid-air"> | <img src="docs/pictures/lean.webp" width="420" alt="Italic: Oi leans in and slides through a low gap"> |
| **Underline.** Jump in mid-air. A line is drawn under your feet, and you land on it. | **Italic.** Lean in. Slide under what is too low, leap over what is too far. |
| <img src="docs/pictures/bold.webp" width="420" alt="Bold: Oi drops like a full stop and bounces"> | <img src="docs/pictures/back.webp" width="420" alt="Second Thought: Oi is back where it was two seconds ago"> |
| **Bold.** Drop like a full stop. Bounce back higher than you fell. | **Second Thought.** Be where you were two seconds ago, as fast as you are now. |

## Controls

| | Keyboard | Controller |
| --- | --- | --- |
| Run | A D or the arrows | Stick or D-pad |
| Jump, Underline | Space, and again in the air | A |
| Italic | Shift or X | X |
| Bold | C, in the air | B, in the air |
| Second Thought | V | Y |
| Start the course again | R | View |
| Spend everything | E | D-pad down, in the hall |
| Map | M | Press the left stick |
| Pause and settings | Esc | Menu |

On a touch screen there are pads for your thumbs, as big as you like. A mouse can buy things, too. Every key and button can be changed, and there are settings for sound, music, screen, the size of the writing, shaking, flashes, vibration and kinder jumps. Stuck? Pause, then *Show me the way*.

## Where to play

| | |
| --- | --- |
| **Browser** | [The whole game](https://nearbycoder.github.io/the-hills-are-snoring/play/), on computers, tablets and phones. It saves in the browser. |
| **Windows** | [ZIP](https://github.com/nearbycoder/the-hills-are-snoring/releases/latest/download/The-Hills-Are-Snoring-Windows.zip), Windows 10 or newer, 64-bit. Unpack it, open `The Hills Are Snoring.exe`. Windows will say that it protected your PC, because the game is not signed: *More info*, then *Run anyway*. |
| **macOS** | [ZIP](https://github.com/nearbycoder/the-hills-are-snoring/releases/latest/download/The-Hills-Are-Snoring-macOS.zip), Apple silicon, macOS 12 or newer. The game is not notarised, so macOS stops it the first time. Then *System Settings, Privacy & Security, Open Anyway*. On an Intel Mac, play in the browser. |
| **Linux** | [TAR.GZ](https://github.com/nearbycoder/the-hills-are-snoring/releases/latest/download/The-Hills-Are-Snoring-Linux.tar.gz), x86-64. Unpack it, run `./TheHillsAreSnoring.x86_64`. |
| **Android** | [APK](https://github.com/nearbycoder/the-hills-are-snoring/releases/latest/download/The-Hills-Are-Snoring-Android.apk), Android 8 or newer. Android asks whether your browser may install apps. |
| **iPhone, iPad** | [The browser version](https://nearbycoder.github.io/the-hills-are-snoring/play/): *Share*, then *Add to Home Screen*, and it fills the screen like an app. For people who build apps there is also an [unsigned IPA](https://github.com/nearbycoder/the-hills-are-snoring/releases/latest/download/The-Hills-Are-Snoring-iOS-unsigned.ipa) and a [build for the simulator](https://github.com/nearbycoder/the-hills-are-snoring/releases/latest/download/The-Hills-Are-Snoring-iOS-Simulator.zip). |

Checksums are in `SHA256SUMS`, next to the downloads.

## How it is made

Everything in here was made for this game, and the programs that made it are in here, too.

- **The game** is written in C# for **Unity 7** (7000.0.0b1, a beta). There is one nearly empty scene; the rest is built from code. Movement runs at 120 steps a second in plain C# without Unity, so it can be tested without Unity.
- **The courses** are [text files](game/Assets/Resources/Maps). A [solver](tools/sim/Solver.cs) tries every way through them, which is how we know that each can be finished, and how fast. Its routes also play the part of the "?" that shows you the way.
- **The pace** was set by simulated players, from very careful to very good: [docs/BALANCE.md](docs/BALANCE.md).
- **The cloth** is modelled and lit in Blender by Python scripts: [docs/ART.md](docs/ART.md), [tools/art](tools/art).
- **The music and all sounds** are synthesised: [docs/AUDIO.md](docs/AUDIO.md), [tools/audio](tools/audio).
- **A robot** plays the whole game from the first step to the last word after every larger change. It takes about a minute: [tools/tour.sh](tools/tour.sh).
- **The website** is plain HTML, CSS and JavaScript: [site](site). Its land is drawn the way the game draws it. [tools/publish.sh](tools/publish.sh) puts it online together with the browser version.

[docs/DESIGN.md](docs/DESIGN.md) explains the whole thing, and gives the story away. Play first. The other papers: [levels](docs/LEVELS.md), [interface](docs/UI.md).

## Building it

You need a Mac with Unity 7000.0.0b1 and the modules of the platforms you want. Open `game` in Unity, open `Assets/Scenes/Main.unity`, press Play. Or from the command line:

```sh
tools/build.sh Mac Windows Linux     # also: Web WebPhone Android Phone Simulator, or All. Everything lands in build/
tools/pack.sh                        # makes the downloads out of that
tools/sim.sh check                   # promises about the movement, without Unity
tools/guide.sh --check               # can every course still be finished?
tools/tour.sh                        # the robot plays the whole game
```

The first build of a platform takes a while, because Unity reads everything in once for each. `tools/build.sh` works on copies, so the editor can stay open. Keep the project in a folder without `--` in its path: this beta of Unity cannot compile there.

## Thanks

The idea of a platformer that plays itself better and better comes from *IGTAP* by Pepper Tango Games. Play that one, too. Nothing of theirs is in here: story, courses, pictures, sounds and words are our own.

The letters are [Baloo 2](https://github.com/EkType/Baloo2) and [Nunito](https://github.com/googlefonts/nunito), and the U, I and B on the badges are cut out of [Caprasimo](https://github.com/docrepair-fonts/caprasimo-fonts). All three are under the SIL Open Font License ([texts](tools/release/licences)). Made with Unity. Created in [T3 Code](https://t3.codes).

There is no licence for the rest yet. Look around and learn from it; please ask before you reuse it.

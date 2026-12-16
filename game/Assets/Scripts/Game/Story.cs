using System.Collections.Generic;
using Hills.Core;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>One thing worth knowing, with its picture.</summary>
    public readonly struct Lesson
    {
        public readonly string pic,
            name,
            text,
            keys;

        public Lesson(string pic, string name, string text, string keys = "")
        {
            this.pic = pic;
            this.name = name;
            this.text = text;
            this.keys = keys;
        }
    }

    /// <summary>Everything that happens once: the opening, what the giant does when the number reaches a new size, and the turns of the story.</summary>
    public sealed partial class Main
    {
        // ---------------------------------------------------------------- a tiny stage director

        IEnumerator<float> scene;
        readonly Queue<System.Func<IEnumerator<float>>> scenes = new Queue<System.Func<IEnumerator<float>>>();
        float wait,
            sd;
        public bool InScene => scene != null;
        bool urgent;

        /// <summary>Plays a scene as soon as nothing else is going on.</summary>
        void Tell(System.Func<IEnumerator<float>> s) => scenes.Enqueue(s);

        void Direct(float dt)
        {
            sd = dt;
            if (scene == null)
            {
                if (scenes.Count == 0 || running || title || finishT < 1.5f || hud.Busy)
                    return;
                scene = scenes.Dequeue()();
                wait = 0;
            }
            wait -= dt;
            int guard = 0;
            while (scene != null && wait <= 0 && guard++ < 99)
            {
                var now = scene;
                if (!now.MoveNext())
                {
                    if (scene == now)
                    {
                        scene = null;
                        Over();
                    }
                    return;
                }
                if (scene != now)
                {
                    wait = 0;
                    continue;
                }
                if (scene.Current <= 0)
                {
                    wait = 0;
                    return;
                }
                wait += scene.Current;
            }
        }

        // ---------------------------------------------------------------- the title and the first steps

        public bool title;
        float idleT,
            teachT,
            sinceBuy = 99;
        int badStarts,
            dull;

        public void ToTitle()
        {
            title = true;
            Inp.locked = true;
            running = false;
            hud.visible = 0;
            hud.Hush();
            menu.Show(Menu.Page.Title);
            Frame();
            cam.holdK = 1;
            cam.holdTo = 1;
        }

        /// <summary>Where the camera looks while the title is up: over the street towards the horizon.</summary>
        void Frame()
        {
            var rd = world.runs[zone > 0 ? zone : 1];
            float s = 12f;
            cam.holdSize = s;
            cam.hold = new Vector2(
                Mathf.Clamp(oi.pos.x + 7, rd.room.ox + s * cam.cam.aspect * .4f, rd.room.ox + rd.room.w),
                Street + s * .80f
            );
        }

        public void Begin()
        {
            if (!title)
                return;
            title = false;
            menu.Close();
            Sfx.Play("open");
            cam.holdTo = 0;
            hud.visible = InEar && !p.flags.Contains("end") ? 0 : 1;
            Inp.locked = staged;
            idleT = 0;
            if (p.act == 3 && p.waking == 0 && !calling)
                hud.Hint(Toe, 9, true);
            if (world.runs[zone] == null)
            {
                cam.holdK = 0;
                cam.Snap();
                shut = 1;
                shutTo = 0;
                shutV = 1.4f;
            } // the title looks at the street, and this is somewhere else
        }

        public void Forget()
        {
            Save.Wipe();
            tracks.Clear();
            UnityEngine.SceneManagement.SceneManager.LoadScene(UnityEngine.SceneManagement.SceneManager.GetActiveScene().buildIndex);
        }

        public IEnumerable<Lesson> Lessons()
        {
            bool touch = Inp.touchUsed;
            yield return new Lesson(
                "arrow",
                "Run and jump",
                touch
                    ? (
                        Prefs.Lefty
                            ? "Right thumb runs. Left thumb jumps and does everything else."
                            : "Left thumb runs. Right thumb jumps and does everything else."
                    )
                    : "Hold on to it to jump further.",
                "{run}{jump}"
            );
            yield return new Lesson("hoop", "The course", "Through the tape, into the hoop. Every finish pays.");
            yield return new Lesson(
                "arrow_left",
                "From the start",
                touch
                    ? "The bent arrow puts you back at the start, as often as you like."
                    : "Puts you back at the start, as often as you like.",
                "{restart}"
            );
            yield return new Lesson("seat_plum_full", "The stools", "Land on one to buy what it shows. Stay to buy more.");
            if (econ.Crowd() > 0 || tracks.Count > 0)
                yield return new Lesson("reflex", "Reflexes", "They repeat your best run. Beat it, and they all learn it at once.");
            if (kit.line)
                yield return new Lesson(
                    "badge_line",
                    "Underline",
                    "Jump again in mid-air. The line under your feet holds for a second.",
                    "{jump}{jump}"
                );
            if (kit.lean)
                yield return new Lesson("badge_lean", "Italic", "Slide low. Jump out of it to leap.", "{lean}");
            if (kit.bold)
                yield return new Lesson("badge_bold", "Bold", "Drop, and bounce higher than you fell. Hold down to stay.", "{bold}");
            if (kit.rewind)
                yield return new Lesson("badge_back", "Second Thought", "Be where you were two seconds ago.", "{rewind}");
            if (kit.turn)
                yield return new Lesson(
                    "badge_turn",
                    "Upside Down",
                    CanSwap
                        ? touch
                            ? "Jump in mid-air. The small button brings Underline back."
                            : "Jump in mid-air, and up is down. Or change over:"
                        : "Jump in mid-air, and up is down.",
                    CanSwap ? "{jump}{jump}  {swap}" : "{jump}{jump}"
                );
            else if (CanSwap)
                yield return new Lesson(
                    "badge_turn",
                    "Upside Down",
                    touch ? "Yours, too. The small button changes over." : "Yours, too. This key changes over.",
                    "{swap}"
                );
        }

        bool Once(string flag)
        {
            if (p.flags.Contains(flag))
                return false;
            p.flags.Add(flag);
            return true;
        }

        /// <summary>Says the one thing somebody needs to know next, and only if they do not seem to know it.</summary>
        void Teach(float dt)
        {
            if (title || menu.Open || InScene || calling)
                return;
            idleT += dt;
            sinceBuy += dt;
            var rd = world.runs[zone];
            bool touch = Inp.touchUsed;
            if (p.clears[1] == 0 && zone == 1)
            {
                if (!running && idleT > 1.6f && !hud.Hinting && teachT <= 0)
                {
                    hud.Hint(
                        touch
                            ? Prefs.Lefty
                                ? "right thumb runs, left thumb jumps"
                                : "left thumb runs, right thumb jumps"
                            : "{run} to run, {jump} to jump",
                        7,
                        true
                    );
                    teachT = 9;
                }
            }
            else if (p.act == 1 && econ.Lv("step1") == 0 && p.bank >= 1 && !running && finishT > 2.6f && !hud.Hinting && teachT <= 0)
            {
                hud.Hint("land on one to buy it", 5);
                teachT = 7;
            }
            teachT -= dt;
        }

        float napT,
            eatT,
            fullT,
            fullNext;

        /// <summary>In acts 2 and 3 nobody gets far without the pillow and breakfast. Whoever passes them by is reminded of them from time to time.</summary>
        void Nudge(float dt)
        {
            if (p.act < 2 || p.bank < 0 || title || running || calling || InScene || hud.Hinting || hud.Busy || menu.Open)
                return;
            string there = Inp.touchUsed ? "pause, and go somewhere else" : "{map} takes you there";
            napT -= dt;
            eatT -= dt;
            if (p.naps == 0)
            {
                if (p.clears[6] > 0 && napT <= 0 && finishT > 3)
                {
                    napT = 90;
                    hud.Hint(
                        zone == 6
                            ? "the big pillow costs nothing, and after a snooze everything pays more"
                            : "the pillow in The Spine costs nothing, and after a snooze everything pays more. " + there,
                        8
                    );
                }
                return;
            }
            if (zone == 0)
                return;
            if (Once("map"))
            {
                hud.Hint(
                    Inp.touchUsed
                        ? "you can go anywhere from now on: pause, and go somewhere else"
                        : "{map} takes you anywhere you have been, and back into the dream",
                    8
                );
                return;
            }
            if (econ.Lv("toast") == 0 && p.winks >= 3)
            {
                if (eatT <= 0)
                {
                    eatT = 90;
                    hud.Hint("there is toast in the dream, and it makes everything pay more. " + there, 8);
                }
                return;
            }
            if (p.winks < Econ.MaxWinks)
            {
                fullT = fullNext = 0;
                return;
            }
            fullT += dt;
            if (fullNext == 0)
                fullNext = p.flags.Contains("night") ? 240 : 2;
            if (fullT < fullNext)
                return;
            fullNext = fullT + 300;
            p.flags.Add("night");
            hud.Hint("a full night of winks, and there is no room for more. spend them on breakfast in the dream", 8);
        }

        // ---------------------------------------------------------------- numbers that happen

        static readonly string[] Deeds =
        {
            "Itch",
            "Twitch",
            "Fidget",
            "Stir",
            "Stretch",
            "Yawn",
            "Groan",
            "Roll",
            "Grumble",
            "Scratch",
            "Sniff",
            "Smack",
            "Blink",
            "Squint",
            "Sit",
            "Stand",
            "Sway",
            "Step",
            "March",
            "Rise",
            "Shine",
            "Wake",
            "Shuffle",
            "Stumble",
            "Stroll",
            "Strut",
            "Skip",
            "Hop",
            "Jig",
            "Twirl",
            "Gallop",
            "Leap",
            "Whistle",
            "Sing",
            "Shout",
        }; // from the twenty-third on it walks in its sleep
        static readonly string[] Count =
        {
            "a hundred",
            "a thousand",
            "a million",
            "a billion",
            "a trillion",
            "a quadrillion",
            "a quintillion",
            "a sextillion",
            "a septillion",
            "an octillion",
            "a nonillion",
            "a decillion",
            "an undecillion",
            "a duodecillion",
            "a tredecillion",
            "a quattuordecillion",
            "a quindecillion",
            "a sexdecillion",
            "a septendecillion",
            "an octodecillion",
            "a novemdecillion",
            "a vigintillion",
            "an unvigintillion",
            "a duovigintillion",
            "a tresvigintillion",
            "a quattuorvigintillion",
            "a quinvigintillion",
            "a sesvigintillion",
            "a septemvigintillion",
            "an octovigintillion",
            "a novemvigintillion",
            "a trigintillion",
            "an untrigintillion",
            "a duotrigintillion",
            "a trestrigintillion",
        };

        static double DeedAt(int n) => n == 0 ? 100 : System.Math.Pow(1000, n);

        /// <summary>Which course gets goosebumps when, and how many.</summary>
        static readonly int[] none = new int[0];
        static readonly int[][] Bumps =
        {
            new[] { 1, 1 },
            new[] { 1, 2 },
            new[] { 2, 1 },
            new[] { 2, 2, 3, 1 },
            new[] { 3, 2 },
            new[] { 4, 1, 3, 3 },
            new[] { 4, 2, 2, 3 },
            new[] { 5, 1, 4, 3 },
            new[] { 5, 2 },
            new[] { 6, 1, 5, 3 },
            new[] { 7, 1 },
            new[] { 7, 2, 6, 2 },
            new[] { 8, 1 },
            new[] { 8, 2, 9, 1 },
            new[] { 9, 2 },
            new[] { 10, 1 },
            new[] { 10, 2 },
            none,
            none,
            none,
            none,
            none,
            none,
            none,
            new[] { 11, 1 },
            none,
            new[] { 12, 1 },
            none,
            new[] { 13, 1 },
            none,
            new[] { 14, 1 },
            new[] { 15, 1 },
        };
        static readonly string[] Mumbles =
        {
            "mmh",
            "five more minutes",
            "not yet",
            "whose foot is that",
            "five more minutes",
            "it is Sunday",
            "just resting my eyes",
            "five more minutes",
            "tell them I am ill",
            "ten more minutes",
            "who is running",
            "five more minutes",
        };

        void RaiseAll()
        {
            for (int n = 0; n < p.deeds && n < Bumps.Length; n++)
                Raise(n, false);
        }

        bool Raise(int deed, bool show)
        {
            if (deed >= Bumps.Length)
                return false;
            var b = Bumps[deed];
            bool any = false;
            for (int i = 0; i < b.Length; i += 2)
            {
                int z = b[i],
                    l = b[i + 1];
                if (world.runs[z] == null || grid.rise[z] >= l)
                    continue;
                grid.rise[z] = l;
                if (!HasBump(z, l))
                    continue;
                any = true;
                if (show)
                    foreach (var r in rooms)
                        if (r.room.zone == z)
                            r.Reshape();
            }
            if (show && any)
                Unstick();
            return any;
        }

        bool HasBump(int z, int l)
        {
            for (int i = 0; i < grid.riseAt.Length; i++)
                if (grid.riseAt[i] == l && grid.zone[i] == z)
                    return true;
            return false;
        }

        /// <summary>The ground has just swollen up around Oi: let it ride up with it.</summary>
        void Unstick()
        {
            for (int i = 0; i < 40 && Inside(oi.pos); i++)
                oi.pos.y += .25f;
            before = oi.pos;
            if (Inside(oi.pos))
            {
                var rd = world.runs[zone];
                if (rd != null)
                    Put(rd.spawn);
            }
        }

        bool Inside(V2 q)
        {
            for (float y = -.55f; y <= .56f; y += .55f)
            for (float x = -.25f; x <= .26f; x += .5f)
                if (grid.Solid(Mathf.FloorToInt(q.x + x), Mathf.FloorToInt(q.y + y), oi))
                    return true;
            return false;
        }

        /// <summary>The first time the number reaches a new size the giant does something, and old courses change for good.</summary>
        void Sizes()
        {
            while (p.deeds < Deeds.Length && (p.deeds == 0 ? p.total : p.peak) >= DeedAt(p.deeds))
            {
                int n = p.deeds++;
                Tell(() => Deed(n));
            }
        }

        IEnumerator<float> Deed(int n)
        {
            var b = n < Bumps.Length ? Bumps[n] : new int[0];
            bool rose = Raise(n, true);
            string where = "";
            for (int i = 0; i < b.Length && where.Length == 0; i += 2)
                if (world.runs[b[i]] != null && HasBump(b[i], b[i + 1]))
                    where = world.runs[b[i]].title;
            float k = Mathf.Clamp01(.45f + n * .08f);
            cam.Shake(k);
            backdrop.Jolt(Mathf.Min(2, .6f + n * .12f));
            Sfx.Play("shudder", 1, Mathf.Clamp01(.4f + n * .08f));
            hud.Grand(
                Deeds[n].ToUpperInvariant(),
                Count[n] + " tingles" + (rose ? ".  " + where + " has goosebumps" : ""),
                3.4f,
                Look.Cream
            );
            Sfx.Play("st_size");
            foreach (var r in rooms)
                if (r.Shown)
                    r.Wake(oi.pos.U(), 34, 1);
            yield return .7f;
            if (rose)
                Sfx.Play("bump");
            hud.Mumble(Mumbles[n % Mumbles.Length]);
            Sfx.Play("mumble", 1, 1);
            yield return 2.4f;
            Store();
        }
    }
}

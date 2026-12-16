using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using Hills.Core;
using Hills.Game;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Progress = Hills.Core.Progress;

namespace Hills.EditorTools
{
    /// <summary>
    /// A robot that plays the whole game, from the first jump to the last word: it runs the courses along the best routes, jumps onto the stools, walks from hall to hall, naps, has breakfast, answers the Wake-Up Call and gets the giant out of bed.
    /// Everything it does it does with the buttons of the game, and time passes as fast as the computer can count. It writes a diary with the minute of everything that happens and a list of everything that went wrong.
    /// tools/tour.sh starts it. The routes come from the solver: folder/r07_uibr_1.txt (a run, with one lot of goosebumps), folder/out_r07_uibr.txt (from the hall to the way out).
    /// </summary>
    public static class Tour
    {
        const BindingFlags Any = BindingFlags.NonPublic | BindingFlags.Public | BindingFlags.Instance;
        const float Dt = 1 / 60f;
        static Main M;
        static StringBuilder diary;
        static readonly List<string> wrong = new List<string>();
        static string folder,
            live;
        static double t;
        static string last = "";
        static Vector2 was;
        static readonly Dictionary<string, int> helped = new Dictionary<string, int>();

        static object Get(string n) => typeof(Main).GetField(n, Any).GetValue(M);

        static List<ShopButton> Stools => (List<ShopButton>)Get("buttons");
        static bool Staged => (bool)Get("staged");
        static Econ E => M.econ;
        static Progress P => M.econ.p;
        static Vector2 Pos => new Vector2(M.oi.pos.x, M.oi.pos.y);
        static int Dir => P.act == 2 ? -1 : 1;

        static string Clock(double s) => (int)(s / 60) + ":" + ((int)(s % 60)).ToString("00");

        static System.Diagnostics.Stopwatch real;
        static double wrote;
        const double Patience = 2400;

        static void Say(string what)
        {
            last = what;
            diary.AppendLine($"{Clock(t), 7}  {what, -44} {Num.Text(P.bank), 10}  {Num.Text(E.Rate()), 10}/s");
            double s = real.Elapsed.TotalSeconds;
            if (live != null && s - wrote > 3)
            {
                wrote = s;
                File.WriteAllText(live, string.Join("\n", wrong) + "\n\n" + diary);
            }
        }

        static void Bad(string what)
        {
            string s = Clock(t) + "  " + what + "   (after: " + last + ", act " + P.act + ", hall " + M.here + ", at " + Pos + ")";
            if (wrong.Count < 200)
                wrong.Add(s);
            diary.AppendLine("  !!!    " + s);
        }

        static void Heard(string text, string trace, LogType type)
        {
            if (type == LogType.Log)
                return;
            string s = type + ": " + text.Split('\n')[0];
            if (wrong.Count(w => w.Contains(s)) < 2)
                Bad(s + " | " + string.Join(" < ", trace.Split('\n').Take(4)));
        }

        // ---------------------------------------------------------------- time and buttons

        static void Tick()
        {
            if (M.running && !crowded)
            {
                var lines = (System.Collections.IList)Get("lines");
                if (lines.Count > 0)
                {
                    lines.Clear();
                    ((Hills.Core.Grid)Get("grid")).SetLines(null);
                }
            }
            M.Tick(Dt);
            t += Dt;
            var p = Pos;
            if (float.IsNaN(p.x) || float.IsNaN(p.y) || double.IsNaN(P.bank) || double.IsInfinity(P.bank))
                throw new Exception("a number has gone mad: " + p + " " + P.bank);
            if (p.y < -5 || p.y > 400)
                throw new Exception("fell out of the world at " + was);
            was = p;
            if (real.Elapsed.TotalSeconds > Patience)
                throw new Exception("that has to be enough");
        }

        static bool Until(Func<bool> done, float max)
        {
            for (float s = 0; s < max; s += Dt)
            {
                if (done())
                    return true;
                Tick();
            }
            return done();
        }

        static void Wait(float s) => Until(() => false, s);

        static void Press(string s, bool loop = true) => Qa.Play(s, loop);

        static void Free()
        {
            Qa.Script = null;
        }

        /// <summary>Lets a scene play to its end.</summary>
        static void Watch(float max = 60)
        {
            Free();
            if (!Until(() => !M.InScene && !Staged, max))
                Bad("a scene does not end");
        }

        // ---------------------------------------------------------------- walking

        /// <summary>Walks and jumps like somebody who looks only at the spot: towards it, over whatever is in the way.</summary>
        static bool Walk(float x, Func<bool> there, float max, float near = 2.6f, bool holes = false)
        {
            var grid = (Hills.Core.Grid)Get("grid");
            bool Floor(float at)
            {
                int c = Mathf.FloorToInt(at);
                for (int y = Mathf.FloorToInt(Pos.y - .7f), n = 0; n < 4; n++, y--)
                {
                    var q = grid.At(c, y);
                    if (q == Tile.Solid || q == Tile.Satin || q == Tile.Ribbon || q == Tile.Loose || q == Tile.Zip)
                        return true;
                }
                return false;
            } // would one fall there?
            float still = 0;
            string now = "";
            bool hold = false;
            float since = 9,
                from = Pos.x;
            for (float s = 0; s < max; s += Dt)
            {
                if (there())
                {
                    Free();
                    return true;
                }
                float d = x - Pos.x,
                    v = M.oi.vel.x;
                bool ground = M.oi.Grounded;
                string k;
                if (ground)
                {
                    hold = false;
                    float stop = v * Mathf.Abs(v) * .012f;
                    k =
                        Mathf.Abs(d) < .25f ? ""
                        : d - stop > 0 ? "r"
                        : "l";
                    since += Dt;
                    still = k.Length > 0 && Mathf.Abs(v) < .6f ? still + Dt : 0;
                    if (
                        since > .12f
                        && (
                            still > .1f
                            || Mathf.Abs(d) < near && Mathf.Abs(d) > .5f
                            || holes && k.Length > 0 && Mathf.Abs(v) > 5 && !Floor(Pos.x + Mathf.Sign(v) * .75f)
                        )
                    )
                    {
                        hold = true;
                        since = 0;
                        still = 0;
                    }
                }
                else
                {
                    float want = Mathf.Clamp(d * 5, -9, 9);
                    k =
                        v < want - 1.2f ? "r"
                        : v > want + 1.2f ? "l"
                        : "";
                    since += Dt;
                    if (since > .5f)
                        hold = false;
                }
                string next = k + (hold ? "j" : "");
                if (next.Length == 0)
                    next = ".";
                if (next != now)
                {
                    now = next;
                    Press(next + "1");
                }
                Tick();
            }
            Free();
            return there();
        }

        static void Help(string what, Action a)
        {
            helped.TryGetValue(what, out int n);
            helped[what] = n + 1;
            if (n < 3)
                diary.AppendLine("  ...    helped: " + what + " at " + Pos);
            a();
        }

        static bool Low => Pos.y < Main.Street + 2.5f;

        /// <summary>In some halls the start is on a balcony. The way down is at the side one comes from.</summary>
        static void Down()
        {
            var r = M.world.runs[M.here].room;
            float x = Dir > 0 ? r.ox + 1.6f : r.ox + r.w - 1.6f;
            if (Walk(x, () => Low || Mathf.Abs(Pos.x - x) < .4f && M.oi.Grounded, 5, 0) && Low)
                return;
            for (int n = 0; n < 4 && !Low; n++)
            {
                Press("d4 dj6 d8 .1", false);
                Wait(.2f);
                Until(() => Low || M.oi.Grounded, 2);
            }
            bool low = Low;
            Free();
            if (!low)
                Help("down from the balcony of " + M.here, () =>
                {
                    M.Put(new V2(x, Main.Street + .62f));
                });
        }

        static ShopButton Stool(string id) => Stools.FirstOrDefault(b => b.item.id == id);

        /// <summary>Goes to a stool, jumps onto it and stays until it has been bought "times" times.</summary>
        static bool Buy(string id, int times = 1, bool walk = true)
        {
            var b = Stool(id);
            if (b == null)
            {
                Bad("no stool for " + id);
                return false;
            }
            var i = b.item;
            int had = E.Lv(id);
            bool On() => Get("standing") == b;
            bool Has() => E.Lv(id) >= had + times || i.ability.Length > 0 && E.Has(i.ability) || Staged || M.calling && i.stat == Stat.Call;
            if (walk && !On())
            {
                if (!Until(() => M.oi.Grounded && Mathf.Abs(Pos.y - Main.Street - .6f) < 1.3f, 1.6f))
                {
                    M.Restart();
                    Tick();
                }
                if (!Low)
                    Down();
            }
            if (walk && !On() && !Walk(b.at.x, () => On() || Has(), 14, 2.6f, true))
                Help("onto the stool " + id, () => Qa.On(id));
            else if (!walk)
                Qa.On(id);
            Press(".1");
            bool ok = Until(() => Has() || !E.CanBuy(i) && i.stat != Stat.Call, 1 + times * .4f);
            Free();
            if (E.Lv(id) == had && !Has())
            {
                if (!E.CanBuy(i) && i.stat != Stat.Call)
                    return false;
                Bad(
                    "could not buy " + id + " (price " + Num.Text(E.Price(i)) + ", purse " + Num.Text(E.Purse(i)) + ", on it: " + On() + ")"
                );
                return false;
            }
            return true;
        }

        // ---------------------------------------------------------------- courses

        static readonly Dictionary<string, List<MotorInput>> roads = new Dictionary<string, List<MotorInput>>();
        static readonly Dictionary<string, float> should = new Dictionary<string, float>();

        static List<MotorInput> Road(string file)
        {
            if (roads.TryGetValue(file, out var r))
                return r;
            Qa.Route(file);
            r = Qa.Script;
            Qa.Script = null;
            roads[file] = r;
            string[] head = File.ReadLines(file).First().Split(' ');
            should[file] = float.Parse(head[5], CultureInfo.InvariantCulture);
            return r;
        }

        static void Follow(string file, bool turned)
        {
            var r = Road(file);
            Qa.Play(".");
            if (turned)
                r = r.Select(q =>
                    {
                        q.x = (sbyte)-q.x;
                        return q;
                    })
                    .ToList();
            Qa.Script = r;
        }

        /// <summary>The best known route through a course with what Oi can do now. One that was found with fewer abilities is still good, because it never presses the other buttons, but a jump in mid-air does something as soon as there is Underline.</summary>
        static string Best(int z, string what = "r", int bumps = 0)
        {
            string end = what == "r" ? "_" + bumps : "";
            string kit =
                (M.kit.line ? "u" : "")
                + (M.kit.lean ? "i" : "")
                + (M.kit.bold ? "b" : "")
                + (M.kit.rewind ? "r" : "")
                + (M.kit.turn ? "t" : "");
            foreach (string k in new[] { "ibrt", "uibr", "uib", "ui", "u", "0" })
            {
                if (k == "0" ? M.kit.line || M.kit.turn : k.Any(c => !kit.Contains(c)))
                    continue;
                string f = folder + "/" + what + z.ToString("00") + "_" + k + end + ".txt";
                if (File.Exists(f))
                    return f;
            }
            return null;
        }

        static bool crowded;
        static readonly Dictionary<string, float> laps = new Dictionary<string, float>();

        /// <summary>One run, as the solver would do it. The crowd keeps its underlines to itself, because the routes were found without them.</summary>
        static bool Lap(int z)
        {
            var grid = (Hills.Core.Grid)Get("grid");
            int rise = grid.rise[z];
            string f = rise > 0 ? Best(z, "r", rise) : null;
            bool flat = f == null;
            f ??= Best(z);
            if (f == null)
            {
                Bad("no route for course " + z + " with this kit");
                return false;
            }
            if (M.here != z)
            {
                Bad("wanted to run " + z + " but stands in " + M.here);
                return false;
            }
            if (flat)
                grid.rise[z] = 0;
            M.Restart();
            Free();
            Tick();
            M.Restart();
            Follow(f, P.act == 2);
            int had = P.clears[z];
            double best = P.best[z];
            float len = should[f];
            bool done = false;
            float s = 0;
            for (; s < len + 6 && !done; s += Dt)
            {
                if (flat)
                {
                    rise = Mathf.Max(rise, grid.rise[z]);
                    grid.rise[z] = 0;
                }
                Tick();
                done = P.clears[z] > had;
                if (Qa.Script == null && !M.running && s > len + 3)
                    break;
            }
            Free();
            if (flat)
                grid.rise[z] = rise;
            else if (!done && grid.rise[z] != rise)
            {
                diary.AppendLine("         (the ground got goosebumps in the middle of a run)");
                return Lap(z);
            }
            string key = Path.GetFileNameWithoutExtension(f) + (P.act == 2 ? " turned" : "");
            if (!done)
            {
                Bad("route " + key + " does not finish");
                laps[key] = -1;
                return false;
            }
            float T = (float)Get("runTime");
            if (!laps.ContainsKey(key))
                laps[key] = T;
            if (Mathf.Abs(T - len) > .06f && laps[key] != -2)
            {
                Bad("route " + key + " takes " + T.ToString("0.000") + ", the solver says " + len.ToString("0.000"));
                laps[key] = -2;
            }
            if (best <= 0)
                Say("first " + Econ.Roman[z] + " in " + Num.Clock(T));
            return true;
        }

        /// <summary>From the hall of z into the next one, the way the solver has found, and then straight on.</summary>
        static bool Cross(int z)
        {
            var grid = (Hills.Core.Grid)Get("grid");
            int rise = grid.rise[z];
            grid.rise[z] = 0;
            bool ok = Walks(z);
            grid.rise[z] = rise;
            return ok;
        }

        static bool Walks(int z)
        {
            string f = Best(z, "out_r");
            int to = z + 1;
            M.Restart();
            Free();
            Tick();
            M.Restart();
            if (M.world.runs[to] == null)
            {
                Bad("there is no course " + to);
                return false;
            }
            float goal = M.world.runs[to].spawn.x;
            if (f != null)
            {
                Follow(f, P.act == 2);
                Until(() => Qa.Script == null || M.here == to, should[f] + 1);
            }
            Press(Dir > 0 ? "r1" : "l1");
            if (!Until(() => M.here == to || Staged, 3) && !Walk(goal, () => M.here == to || Staged, 10, 0))
            {
                Bad("cannot get from " + z + " to " + to);
                Help("into hall " + to, () =>
                {
                    M.Put(M.world.runs[to].spawn);
                    M.here = to;
                });
                Tick();
                return false;
            }
            if (Staged)
                return true;
            if (!Walk(goal, () => Mathf.Abs(Pos.x - goal) < 1, 14, 0))
                Help("to the start of " + to + " on foot", () => M.Put(M.world.runs[to].spawn));
            Say("walked into hall " + Econ.Roman[to]);
            return true;
        }

        // ---------------------------------------------------------------- shopping

        static Item Door(int z) =>
            Stools
                .Select(b => b.item)
                .FirstOrDefault(i =>
                    i.zone == z
                    && (
                        i.ability.Length > 0 && !E.Has(i.ability)
                        || i.stat == Stat.Alarm
                        || i.stat == Stat.Next && E.Lv(i.id) == 0
                        || i.id == "five" && E.Lv("five") == 0
                    )
                );

        /// <summary>Buys what pays for itself soonest, until the way on can be bought. True when it has been.</summary>
        static bool Shop(int z, double patience = 70)
        {
            for (int n = 0; n < 60; n++)
            {
                var door = Door(z);
                double r = E.Rate();
                if (door != null && E.CanBuy(door))
                {
                    double price = E.Price(door);
                    if (!Buy(door.id))
                        return false;
                    Say("bought " + door.name);
                    return true;
                }
                if (door != null && r > 0 && (E.Price(door) - P.bank) / r < patience)
                    return false;
                Item best = null;
                double pay = 240;
                foreach (var b in Stools)
                {
                    var i = b.item;
                    if (
                        i.zone != z
                        || i.ability.Length > 0
                        || i.coin != Coin.Tingles
                        || i.stat == Stat.Alarm
                        || i.stat == Stat.Next
                        || i.stat == Stat.Snooze
                        || i.stat == Stat.Call
                        || i.id == "five"
                        || !E.CanBuy(i)
                    )
                        continue;
                    double v = E.Payback(i);
                    if (v < 0)
                        v = -v * 5;
                    if (i.stat == Stat.Shudder || i.stat == Stat.Breath)
                        v = 1;
                    if (v <= 0)
                        continue;
                    if (v < pay)
                    {
                        pay = v;
                        best = i;
                    }
                }
                if (best == null)
                    return false;
                bool fresh = E.Lv(best.id) == 0;
                if (!Buy(best.id))
                    return false;
                if (fresh)
                    Say("first " + best.name + " " + Econ.Roman[Mathf.Max(1, best.zone)]);
            }
            return false;
        }

        static readonly string[] Breakfast =
        {
            "toast",
            "butter",
            "toast",
            "egg",
            "toast",
            "tea",
            "pancakes",
            "toast",
            "jam",
            "daydream",
            "toast",
            "honey",
            "spoon",
            "toast",
            "daydream",
            "pancakes",
            "toast",
            "honey",
            "daydream",
            "cloche",
            "toast",
            "egg",
            "pancakes",
            "daydream",
            "milk",
            "honey",
            "tea",
        };
        static int eaten;

        /// <summary>The pillow in VI, then breakfast, then back to where we were.</summary>
        static void Nap()
        {
            int back = M.here;
            if (M.here != 6)
            {
                if (!M.CanTravel)
                {
                    Bad("cannot travel to the pillow");
                    return;
                }
                M.Travel(6);
                Watch();
            }
            if (M.here != 6)
            {
                Bad("the map did not bring me to VI");
                return;
            }
            int naps = P.naps;
            if (!Buy("snooze"))
                return;
            Watch();
            if (P.naps != naps + 1)
                Bad("the snooze did not count");
            if (!(bool)typeof(Main).GetProperty("InDream", Any).GetValue(M))
            {
                Bad("not in the dream after the snooze");
                return;
            }
            Say("nap " + P.naps);
            Eat();
            foreach (var d in M.world.ents)
                if (d.kind == "door" && d.id == "wake")
                {
                    if (!Walk(d.pos.x, () => Staged, 14))
                        Help("to the toaster", () => M.Put(d.pos));
                }
            Tick();
            Watch();
            Say("awake in hall " + Econ.Roman[M.here]);
            if (M.here != back && back != 6)
                diary.AppendLine("         (was in " + back + ")");
        }

        /// <summary>Down to the kitchen whenever the winks are enough for the next dish, not only after a nap.</summary>
        static void Snack(int z)
        {
            if (!M.CanDream || P.naps == 0)
                return;
            var i = Wanted();
            bool tin = Stools.Any(b => b.item.stat == Stat.Tin && E.CanBuy(b.item));
            if (!(i != null && E.CanBuy(i)) && !tin)
                return;
            M.Travel(0);
            Watch();
            Eat();
            foreach (var d in M.world.ents)
                if (d.kind == "door" && d.id == "wake")
                {
                    if (!Walk(d.pos.x, () => Staged, 14))
                        Help("to the toaster", () => M.Put(d.pos));
                }
            Tick();
            Watch();
            if (M.here != z)
            {
                M.Travel(z);
                Watch();
            }
        }

        static Item Wanted()
        {
            for (int k = eaten; k < Breakfast.Length; k++)
            {
                var i = E.Find(Breakfast[k]);
                if (i == null)
                {
                    Bad("no dish " + Breakfast[k]);
                    eaten++;
                    continue;
                }
                if (E.Maxed(i))
                {
                    if (k == eaten)
                        eaten++;
                    continue;
                }
                return i;
            }
            var t = E.Find("toast");
            return E.Maxed(t) ? null : t;
        }

        static void Eat()
        {
            for (int n = 0; n < 40; n++)
            {
                var want = Wanted();
                if (want == null || !E.CanBuy(want))
                    break;
                if (!Buy(want.id, 1, false))
                    break;
                eaten++;
                Say("breakfast: " + want.name + " " + E.Lv(want.id));
            }
            foreach (var b in Stools.ToList())
                if (b.item.stat == Stat.Tin && E.CanBuy(b.item))
                {
                    if (Buy(b.item.id, 1, false))
                        Say("tin: " + b.item.name);
                }
        }

        // ---------------------------------------------------------------- the whole story

        static bool Course(int z, float minutes)
        {
            double from = t;
            int bad = 0;
            while (t - from < minutes * 60)
            {
                if (P.act >= 2 && E.CanBuy(E.Find("snooze")) && M.CanTravel)
                {
                    Nap();
                    if (M.here != z)
                    {
                        M.Travel(z);
                        Watch();
                    }
                }
                Snack(z);
                if (P.act == 3 && P.best[z] > 0 && P.waking < 10 && E.CallTime > called + 6)
                {
                    Ringing(false);
                    if (M.here != z)
                    {
                        M.Travel(z);
                        Watch();
                    }
                }
                if (!Lap(z))
                {
                    if (++bad > 3)
                    {
                        Bad("gives up on course " + z);
                        return false;
                    }
                    Wait(1);
                    continue;
                }
                Wait(.8f);
                if (Shop(z))
                    return true;
                if (Staged)
                    Watch();
            }
            Bad("course " + z + " takes longer than " + minutes + " minutes");
            var d = Door(z);
            if (d != null)
            {
                Help("with the money for " + d.name, () => E.Earn(E.Price(d) * 1.01 - P.bank));
                return Shop(z);
            }
            return false;
        }

        static void Story()
        {
            M.Begin();
            Wait(1);
            Say("begins");
            for (int z = 1; z <= 5; z++)
            {
                Course(z, 30);
                if (z < 5)
                    Cross(z);
            }
            Watch(120);
            if (P.act != 2)
            {
                Bad("no second act after the alarm");
                return;
            }
            Say("UNDER THE COVERS");
            Wait(4);
            for (int z = 1; z <= 5; z++)
            {
                Lap(z);
                Wait(2);
                if (E.Asleep(z))
                    Bad("course " + z + " is still asleep");
                if (z < 5 || P.open > 5)
                    Cross(z);
                else
                    Bad("the way to VI is closed");
            }
            for (int z = 6; z <= 10; z++)
            {
                Course(z, 45);
                Watch();
                if (z < 10)
                    Cross(z);
            }
            Say("goes through the eyelid");
            Cross10();
            Watch(200);
            if (P.act != 3)
            {
                Bad("no third act after the eyelid");
                return;
            }
            Say("ACT THREE");
            Wait(2);
            for (int z = 11; z <= 15; z++)
            {
                Course(z, 60);
                Watch();
                if (z < 15)
                    Cross(z);
            }
            Ringing(true);
        }

        static double called;

        static void Cross10()
        {
            M.Restart();
            Free();
            Tick();
            M.Restart();
            string f = Best(10, "out_r");
            if (f != null)
            {
                Follow(f, true);
                Until(() => Qa.Script == null || Staged, should[f] + 1);
            }
            Press("l1");
            if (!Until(() => Staged, 3) && !Walk(Pos.x - 60, () => Staged, 10, 0))
            {
                Bad("cannot get out of X");
                foreach (var w in (System.Collections.IEnumerable)Get("ways"))
                    if ((int)w.GetType().GetField("z").GetValue(w) == 10)
                    {
                        var at = (Vector2)w.GetType().GetField("at").GetValue(w);
                        M.Put(new V2(at.x, at.y + .62f));
                    }
                Tick();
            }
            Free();
        }

        /// <summary>Answers the Wake-Up Call and gets as far as the hand allows. Every course that nobody has reached before makes everything pay five times as much.</summary>
        static void Ringing(bool last)
        {
            called = E.CallTime;
            int far = P.waking;
            if (M.here != 1)
            {
                M.Travel(1);
                Watch();
            }
            if (M.here != 1)
            {
                Bad("the map did not bring me to I");
                return;
            }
            if (!Buy("clock"))
                return;
            Until(() => M.calling, 2);
            if (!M.calling)
            {
                Bad("the clock does not ring");
                return;
            }
            Say((last ? "THE WAKE-UP CALL, " : "the Wake-Up Call, ") + Num.Clock((float)Get("callT")) + " on the clock");
            var gain = new Dictionary<int, string>
            {
                { 1, "clock" },
                { 2, "lean" },
                { 3, "bold" },
                { 4, "rewind" },
            };
            Wait(.5f);
            for (int z = 1; z <= 10; z++)
            {
                if (!Lap(z))
                {
                    Wait(1);
                    if (!Lap(z))
                    {
                        M.HangUp();
                        return;
                    }
                }
                if (z == 10)
                    break;
                Wait(.4f);
                if (gain.TryGetValue(z, out string id))
                {
                    var b = Stool(id);
                    Func<bool> has = () => M.kit.line && z == 1 || M.kit.lean && z == 2 || M.kit.bold && z == 3 || M.kit.rewind && z == 4;
                    if (!Low)
                        Until(() => Low, 1);
                    if (!Low)
                    {
                        M.Restart();
                        Tick();
                        if (!Low)
                            Down();
                    }
                    if (!Walk(b.at.x, has, 14, 2.6f, true))
                        Help("to get back " + id, () => Qa.On(id));
                    Until(has, 2);
                    if (!has())
                        Bad("did not get back " + id);
                }
                if (!M.late)
                    Cross(z);
                if (M.late)
                {
                    if (last)
                        Bad("the hand has come down in " + z);
                    M.HangUp();
                    Wait(1);
                    Say("the hand comes down in " + Econ.Roman[z] + ", woken up to " + P.waking);
                    if (!last && P.waking <= far && far < 10)
                        diary.AppendLine("         (no further than before)");
                    return;
                }
            }
            if (!Until(() => M.InEar && !M.InScene, 30))
            {
                Bad("no ear after the tenth course");
                return;
            }
            Say("IN THE EAR");
            foreach (var d in M.world.ents)
                if (d.kind == "door" && d.id == "end")
                    if (!Walk(d.pos.x, () => Staged, 30, 0))
                        Help("into the gap", () => M.Put(d.pos));
            Tick();
            Watch(400);
            Say("THE END");
            Wait(5);
            if (!P.flags.Contains("end"))
                Bad("the end was not written down");
        }

        /// <summary>For tools/tour.sh: starts the game, plays it, writes the diary to $HILLS_DIARY and leaves with an error if anything went wrong or the robot had to be helped.</summary>
        public static void Run()
        {
            SessionState.SetBool("tour", true);
            EditorSceneManager.OpenScene("Assets/Scenes/Main.unity");
            Wake();
            EditorApplication.EnterPlaymode();
        }

        [InitializeOnLoadMethod]
        static void Wake()
        {
            EditorApplication.update -= Go;
            if (SessionState.GetBool("tour", false))
                EditorApplication.update += Go;
        }

        static void Go()
        {
            if (!EditorApplication.isPlaying || Main.I == null)
                return;
            EditorApplication.update -= Go;
            SessionState.EraseBool("tour");
            string file = Environment.GetEnvironmentVariable("HILLS_DIARY");
            string s = Play(Path.GetFullPath(Environment.GetEnvironmentVariable("HILLS_ROUTES")), file + ".live");
            File.WriteAllText(file, s);
            File.Delete(file + ".live");
            EditorApplication.Exit(wrong.Count + helped.Count > 0 || !s.Contains("THE END") ? 1 : 0);
        }

        /// <summary>Plays and returns the diary. "routes" is the folder with the routes, "diaryNow" a file to follow it in.</summary>
        public static string Play(string routes, string diaryNow = null)
        {
            M = Main.I;
            if (M == null)
                return "start play mode first";
            folder = routes;
            live = diaryNow;
            diary = new StringBuilder();
            wrong.Clear();
            roads.Clear();
            laps.Clear();
            helped.Clear();
            t = 0;
            eaten = 0;
            last = "nothing yet";
            Save.off = true;
            Qa.Manual = true;
            Qa.Script = null;
            Application.logMessageReceived += Heard;
            real = System.Diagnostics.Stopwatch.StartNew();
            wrote = called = 0;
            var clock = real;
            try
            {
                Story();
            }
            catch (Exception e)
            {
                Bad(e.GetType().Name + ": " + e.Message + "\n" + e.StackTrace);
            }
            finally
            {
                Application.logMessageReceived -= Heard;
                Qa.Script = null;
            }
            var o = new StringBuilder();
            o.AppendLine(
                $"played {Clock(t)} in {clock.Elapsed.TotalSeconds:0} s, act {P.act}, {P.naps} naps, {P.clears.Sum()} courses finished, {wrong.Count} things went wrong"
            );
            foreach (var w in wrong)
                o.AppendLine("  - " + w);
            foreach (var h in helped)
                o.AppendLine("  helped " + h.Value + " times: " + h.Key);
            o.AppendLine();
            o.Append(diary);
            return o.ToString();
        }
    }
}

using System;
using System.Collections.Generic;
using System.Linq;
using Hills.Core;

namespace Hills.Sim
{
    /// <summary>The eight rules of the pacing study (.work/study/progression.md, section 3.10) and after them the targets of the three acts. Every number is the median of many games, one for each kind of player. Only the rules decide whether the check passes.</summary>
    sealed class Check
    {
        public int act,
            rule;
        public string name,
            fmt = "0";
        public double[] v;
        public double lo,
            hi,
            scale,
            weight; // rule: its number in the study, 0: a target. scale: how far off is bad, weight: how much the search cares
        const double No = double.NaN,
            Any = 1e9;

        /// <summary>The number as it is printed decides, the study has whole seconds and minutes as well.</summary>
        bool Ok(int k)
        {
            if (double.IsNaN(v[k]))
                return true;
            double x = double.Parse(v[k].ToString(fmt));
            return x >= lo - 1e-9 && x <= hi + 1e-9;
        }

        public bool Good => Enumerable.Range(0, v.Length).All(Ok);

        double Miss(int k) => Ok(k) ? 0 : .25 + Math.Min(6, Math.Max(lo - v[k], v[k] - hi) / scale);

        /// <summary>Right at a limit it would only hold with these very games: the last tenth before it costs a little.</summary>
        const double Margin = .1;

        double Tight(int k)
        {
            if (double.IsNaN(v[k]) || lo == hi)
                return 0;
            double a = lo > 0 ? (lo * (1 + Margin) - v[k]) / (lo * Margin) : 0,
                b = hi > 0 && hi < Any ? (v[k] - hi * (1 - Margin)) / (hi * Margin) : 0;
            return .12 * Math.Max(0, Math.Min(1, Math.Max(a, b)));
        }

        public static double Score(List<Check> l)
        {
            double M(Check c, int k) => c.Miss(k) + (c.rule > 0 ? c.Tight(k) : 0);
            return l.Sum(c => c.weight * (c.rule > 0 ? 2 : 1) * (M(c, 0) * .7 + M(c, 1) + M(c, 2) * .7));
        }

        public static List<Check> All(Life[][] all, int last)
        {
            var o = new List<Check>();
            double Max(IEnumerable<double> x) => x.DefaultIfEmpty(No).Max();
            double Min(IEnumerable<double> x) => x.DefaultIfEmpty(No).Min();
            void Add(
                int rule,
                int act,
                string name,
                double lo,
                double hi,
                double scale,
                double weight,
                Func<Life, double> f,
                string fmt = "0",
                bool typical = false
            )
            {
                if (act <= last)
                    o.Add(
                        new Check
                        {
                            rule = rule,
                            act = act,
                            name = name,
                            lo = lo,
                            hi = hi,
                            scale = scale,
                            weight = weight,
                            fmt = fmt,
                            v = all.Select((a, k) => typical && k != 1 ? No : Report.Often(a, f)).ToArray(),
                        }
                    );
            }
            double Door(Life g, string id, Func<Door, double> f) => g.doors.Where(d => d.id == id).Select(f).DefaultIfEmpty(No).First();
            double First(Life g, int z, Func<First, double> f) => g.firsts.Where(x => x.z == z).Select(f).DefaultIfEmpty(No).First();

            // ------------------------------------------------ the study
            for (int a = 1; a <= 3; a++)
            {
                int act = a;
                Add(1, act, "the next purchase is at most .. s away", 0, 60, 30, 1, g =>
                    Max(g.aways.Where(x => x.act == act && !x.door).Select(x => x.s))
                );
                Add(1, act, "or, if that is one of the dearest or comes with the first finish of a new course, .. s", 0, 120, 60, 1, g =>
                    Max(g.aways.Where(x => x.act == act && x.door).Select(x => x.s))
                );
            }
            for (int a = 1; a <= 2; a++)
            {
                int act = a;
                Add(
                    2,
                    act,
                    "a lap on the best course against idling, at the worst of the dearest buttons",
                    .5,
                    Any,
                    .1,
                    1,
                    g => Min(g.doors.Where(d => Report.Act(g, d.t - 1) == act && d.value > 0).Select(d => d.value)),
                    "0.00"
                );
                Add(
                    2,
                    act,
                    "the same at any moment, but for the worst 5% of them",
                    .5,
                    Any,
                    .1,
                    1,
                    g => Balance.Part(g.moments.Where(x => Report.Act(g, x.t) == act).Select(x => x.value), .05),
                    "0.00"
                );
            }
            foreach (
                var (id, name) in new[]
                {
                    ("line", "Underline"),
                    ("lean", "Italic"),
                    ("bold", "Bold"),
                    ("rewind", "Second Thought"),
                    ("alarm", "Wake Up"),
                }
            )
                Add(3, 1, name + " costs .. s of income", 70, 120, 20, 1.5, g => Door(g, id, d => d.seconds));
            for (int z = 2; z <= Econ.Courses; z++)
            {
                int c = z,
                    act = z <= 5 ? 1
                    : z <= 10 ? 2
                    : 3,
                    rule = act < 3 ? 4 : 0;
                Add(rule, act, "the first clear of " + Econ.Roman[z] + " pays .. s of idling", 30, Any, 15, .5, g =>
                    First(g, c, f => f.idle > 0 ? f.pay / f.idle : No)
                );
                Add(
                    rule,
                    act,
                    "and .. times what is in the bank",
                    .4,
                    act == 1 ? 2 : Any,
                    .5,
                    .5,
                    g => First(g, c, f => f.had > 0 ? f.pay / f.had : No),
                    "0.00"
                ); // the upper limit was made for act 1. Later a new course is meant to be a leap, and in act 3 a Call may come in between
            }
            for (int a = 1; a <= 3; a++)
            {
                int act = a;
                Add(5, act, "something new every .. s", 0, 90, 30, .5, g => Report.Fresh(g, act).avg);
                if (act <= last)
                    o.Add(
                        new Check
                        {
                            rule = 5,
                            act = act,
                            name = "never more than .. s without anything new",
                            hi = 180,
                            scale = 60,
                            weight = 1,
                            v = all.Select(l => Report.Widest(l, act)).ToArray(),
                        }
                    );
                Add(0, act, "longest without anything new in a single game, s", 0, 240, 60, 1, g => Report.Fresh(g, act).max);
            }
            Add(
                6,
                1,
                "the best buy against the best-looking one, worst 5%",
                0,
                5,
                2,
                .5,
                g => Balance.Part(g.odds.Where(x => Report.Act(g, x.t) == 1).Select(x => x.v), .95),
                "0.0"
            );
            Add(7, 2, "first clears that fill a wallet that was less than half full", 0, 0, 1, 1, g =>
                g.firsts.Count(f => f.z >= 6 && f.z <= 10 && f.filled)
            );
            Add(8, 1, "act 1 ends at minute", 40, 56, 1, 4, g => Report.At(g, "Wake Up"));

            // ------------------------------------------------ the three acts
            foreach (var b in Balance.Target)
            {
                string k = b.Key;
                int act =
                    b.Value < 47 ? 1
                    : b.Value <= 108 ? 2
                    : 3;
                double room =
                    k.StartsWith("tin") ? 5
                    : act == 1 ? .8
                    : act == 2 ? 1.6
                    : 3;
                Add(
                    0,
                    k.StartsWith("tin") ? Math.Max(2, act) : act,
                    k + " at minute",
                    b.Value - room,
                    b.Value + room,
                    1,
                    .7,
                    g => Report.At(g, k),
                    "0.0",
                    true
                );
            }
            Add(0, 2, "first income after the twist, s", 0, 20, 5, 1, g => g.firstIncome < 0 ? No : g.firstIncome);
            Add(0, 2, "courses I to V awake again after .. min", 4, 7, 1, 1, g => Report.At(g, "woken V") - g.twistT / 60, "0.0");
            Add(0, 2, "past the old bank after the first two snoozes, s", 0, 180, 30, 1, g =>
                Max(g.naps.Take(2).Where(x => x.back >= 0).Select(x => x.back))
            );
            Add(0, 2, "past the old bank after the next six, middle of them, s", 0, 60, 20, 1, g =>
                Balance.Med(g.naps.Skip(2).Take(6).Where(x => x.back >= 0).Select(x => x.back))
            );
            Add(0, 2, "the same, slowest, s", 0, 120, 30, .5, g => Max(g.naps.Skip(2).Take(6).Where(x => x.back >= 0).Select(x => x.back)));
            Add(0, 2, "longest between two things on the breakfast table, s", 0, 240, 60, 1, g => Meals(g).gap, "0", true);
            Add(
                0,
                2,
                "things on the table at the end of act 2",
                Breakfast,
                Any,
                2,
                1,
                g => g.beats.Count(b => b.id.StartsWith("dream ") && (g.act3T <= 0 || b.t < g.act3T)),
                "0",
                true
            );
            Add(
                0,
                2,
                "minutes of act 2 left when breakfast is paid",
                0,
                14,
                4,
                1,
                g => (g.act3T > 0 ? g.act3T / 60 : Report.Span(g, 1) / 60 + Report.Span(g, 2) / 60) - Meals(g).end,
                "0.0",
                true
            );
            Add(0, 2, "winks lost, %", 0, 35, 10, .5, g => 100 * g.lost[2] / Math.Max(1, g.made[2]));
            Add(
                0,
                2,
                "a thing from the tin multiplies the income by",
                1.3,
                4,
                .5,
                1,
                g => Balance.Med(g.tins.Where(x => x.Key <= 5).Select(x => x.Value)),
                "0.0"
            );
            Add(0, 2, "the largest number, a power of ten", 0, 63, 2, 1, g => Math.Log10(Math.Max(1, g.most[2])), "0.0");
            Add(0, 3, "things from the tin", 9, 9, 1, 1, g => g.tins.Count);
            Add(0, 3, "the first Call comes through .. courses", 4, 5, 1, 2, g => g.tries.Count > 0 ? g.tries[0].reached : No, "0", true);
            Add(0, 3, "the second", 6, 8, 1, 1, g => g.tries.Count > 1 ? g.tries[1].reached : No, "0", true);
            Add(0, 3, "s missing for all ten courses when the last five minutes are bought", -15, 25, 10, 2, g => g.shortBy, "0", true);
            Add(0, 3, "Calls before that", 3, 6, 1, 1, g => g.tries.Count - 1);
            Add(0, 3, "the largest number, a power of ten", 0, 290, 10, 1, g => Math.Log10(Math.Max(1, g.most[3])));
            if (last >= 3)
                o.Add(
                    new Check
                    {
                        act = 3,
                        name = "games that come to the end, %",
                        lo = 100,
                        hi = 100,
                        scale = 5,
                        weight = 3,
                        v = all.Select(a => 100.0 * a.Count(g => g.at.ContainsKey("GET UP")) / a.Length).ToArray(),
                    }
                );
            return o;
        }

        /// <summary>The breakfast table: the longest time between two purchases, when there have been as many of them as there are things for one good breakfast, and how many it were. Toast goes on after that: a full night of winks always buys one more slice.</summary>
        static (double gap, double end, double n) Meals(Life g)
        {
            var t = g.beats.Where(b => b.id.StartsWith("dream ")).Select(b => b.t).ToList();
            double m = 0;
            for (int i = 1; i < t.Count && (g.act3T <= 0 || t[i] < g.act3T); i++)
                m = Math.Max(m, t[i] - t[i - 1]);
            return (
                t.Count < 2 ? No : m,
                t.Count >= Breakfast ? t[Breakfast - 1] / 60
                : t.Count == 0 ? No
                : g.t / 60,
                t.Count
            );
        }

        const int Breakfast = 31;

        /// <summary>Prints everything and says whether the eight rules hold.</summary>
        public static bool Print(List<Check> l)
        {
            for (int part = 0; part < 2; part++)
            {
                var of = l.Where(c => c.rule > 0 == (part == 0)).ToList();
                Console.WriteLine(
                    $"\n{(part == 0 ? "RULES OF THE STUDY, rule and act" : "TARGETS OF THE ACTS, act"), -94}  sharp typical careful    wanted"
                );
                foreach (var c in of.OrderBy(c => c.rule).ThenBy(c => c.act))
                {
                    string want =
                        c.hi >= Any ? "at least " + c.lo.ToString(c.fmt)
                        : c.lo == c.hi ? c.lo.ToString(c.fmt)
                        : c.lo == 0 ? "at most " + c.hi.ToString(c.fmt)
                        : c.lo.ToString(c.fmt) + " to " + c.hi.ToString(c.fmt);
                    Console.WriteLine(
                        $"{(c.Good ? "  " : "! ")}{(c.rule > 0 ? c.rule + ". " : "")}{c.act}  {c.name, -86}"
                            + string.Concat(
                                Enumerable
                                    .Range(0, 3)
                                    .Select(k => $"{(double.IsNaN(c.v[k]) ? "" : c.v[k].ToString(c.fmt)) + (c.Ok(k) ? " " : "!"), 8}")
                            )
                            + "   "
                            + want
                    );
                }
                int bad = of.Count(c => !c.Good);
                Console.WriteLine(bad == 0 ? $"all {of.Count} are met" : $"{bad} of {of.Count} are missed");
            }
            return l.All(c => c.rule == 0 || c.Good);
        }
    }
}

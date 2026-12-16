using System;
using System.Collections.Generic;
using System.Linq;
using Hills.Core;

namespace Hills.Sim
{
    /// <summary>What came out of many games, on two pages. Three numbers side by side are always the sharp, the typical and the careful player.</summary>
    static class Report
    {
        const double No = double.NaN;

        static string F(double v, string f) => double.IsNaN(v) ? "-" : v.ToString(f);

        /// <summary>The median of the games in which it happened, if those were more than half of them.</summary>
        public static double Often(Life[] a, Func<Life, double> f)
        {
            var v = a.Select(f).Where(x => !double.IsNaN(x)).ToList();
            return v.Count * 2 > a.Length ? Balance.Med(v) : No;
        }

        static string Three(Life[][] all, Func<Life, double> f, string fmt = "0") =>
            string.Concat(all.Select(a => $"{F(Often(a, f), fmt), 7}")) + "    ";

        static double Of<T>(IEnumerable<T> l, Func<T, double> f) => l.Select(f).DefaultIfEmpty(No).First();

        public static double At(Life g, string k) => g.at.TryGetValue(k, out double t) ? t / 60 : No;

        // ---------------------------------------------------------------- beats

        static readonly (string head, string kind)[] Small =
        {
            ("the number reaches", "size "),
            ("woken again", "woken "),
            ("ticklish spots", "tickle "),
            ("the first", "Firmer Step "),
            ("the first", "Reflex "),
            ("the first", "Deeper Groove "),
            ("the first", "Quick Ones "),
            ("the first", "Loud Ones "),
            ("breakfast", "dream "),
            ("a much faster way through", "faster "),
        };

        static bool Minor(string k) => k.EndsWith(" rings") || k.StartsWith("call reaches") || Small.Any(s => k.StartsWith(s.kind));

        static string List(Life[] a, Func<string, bool> which, Func<string, string> name)
        {
            var l = a.SelectMany(g => g.at.Keys)
                .Distinct()
                .Where(which)
                .Select(k => (k, t: Often(a, g => At(g, k))))
                .Where(x => !double.IsNaN(x.t))
                .OrderBy(x => x.t)
                .Select(x => name(x.k) + " " + x.t.ToString("0.0"))
                .ToList();
            string o = "",
                line = "";
            foreach (var s in l)
            {
                if (line.Length + s.Length > 118)
                {
                    o += line + "\n" + new string(' ', 28);
                    line = "";
                }
                line += s + (s == l[l.Count - 1] ? "" : " · ");
            }
            return o + line;
        }

        static void Beats(Life[][] all)
        {
            Console.WriteLine("\nBEATS, minute                 sharp typical careful    wanted   typical, 10% to 90% of the games");
            var T = all[1];
            foreach (
                var k in all.SelectMany(a => a)
                    .SelectMany(g => g.at.Keys)
                    .Distinct()
                    .Where(k => !Minor(k))
                    .Where(k => all.Any(a => !double.IsNaN(Often(a, g => At(g, k)))))
                    .OrderBy(k => all.Select(a => Often(a, g => At(g, k))).Where(v => !double.IsNaN(v)).Average())
            )
            {
                var t = T.Select(g => At(g, k)).Where(v => !double.IsNaN(v)).ToList();
                Console.WriteLine(
                    $"  {k, -25} {Three(all, g => At(g, k), "0.0")}{(Balance.Target.TryGetValue(k, out double w) ? w.ToString("0.0") : ""), 6}   {F(Balance.Part(t, .1), "0.0"), 6} .. {F(Balance.Part(t, .9), "0.0")}"
                );
            }
            Console.WriteLine("  and between them, typical:");
            foreach (var (head, kind) in Small)
            {
                string l = List(
                    T,
                    k => k.StartsWith(kind),
                    k =>
                        kind == "size " ? k.Substring(5)
                        : kind == "faster " ? k.Substring(7).Split(',')[0] + " (" + k.Split(',')[1].Trim().Replace(" abilities", "") + ")"
                        : k.Substring(kind.Length)
                );
                if (l.Length > 0)
                    Console.WriteLine($"  {(head == "the first" ? head + " " + kind.Trim() : head), -26}{l}");
            }
        }

        // ---------------------------------------------------------------- the page

        public static void Print(Life[][] all)
        {
            var T = all[1];
            Console.WriteLine($"medians of {T.Length} games each");
            Beats(all);
            Console.WriteLine(
                "\nTHE DEAREST BUTTONS            cost in s of income       s since anything was bought   best lap against idling   typical has bought next to it: steps, Reflexes, grooves, quick, loud, others"
            );
            foreach (var d in T.SelectMany(g => g.doors).GroupBy(d => d.id).Select(d => d.First()).OrderBy(d => d.z))
            {
                double D(Life g, Func<Door, double> f) => Of(g.doors.Where(x => x.id == d.id), f);
                var same = T.SelectMany(g => g.doors).Where(x => x.id == d.id).ToList();
                Console.WriteLine(
                    $"  {Econ.Roman[d.z] + " " + T[0].e.Find(d.id).name, -25} {Three(all, g => D(g, x => x.seconds))}{Three(all, g => D(g, x => x.wait))}{Three(all, g => D(g, x => x.value), "0.00")}   "
                        + string.Join(
                            " ",
                            Enumerable.Range(0, d.shop.Length).Select(i => F(Balance.Med(same.Select(x => (double)x.shop[i])), "0"))
                        )
                );
            }
            Console.WriteLine(
                "\nCOURSES                   first clear, s           pays × what is in the bank    and so many s of idling    laps in all              best lap against idling meanwhile"
            );
            for (int z = 1; z <= Econ.Courses; z++)
                if (T.Any(g => g.firsts.Any(f => f.z == z)))
                {
                    double C(Life g, Func<First, double> f) => Of(g.firsts.Where(x => x.z == z), f);
                    Console.WriteLine(
                        $"  {Econ.Roman[z], -23} {Three(all, g => C(g, f => f.lap))}{Three(all, g => C(g, f => f.had > 0 ? f.pay / f.had : No), "0.00")}{Three(all, g => C(g, f => f.idle > 0 ? f.pay / f.idle : No))}{Three(all, g => g.runs[z])}{Three(all, g => g.moments.Where(m => m.cur == z).Select(m => m.value).DefaultIfEmpty(No).Average(), "0.00")}"
                    );
                }
            if (T.Any(g => g.naps.Count > 0))
            {
                Console.WriteLine("\nSNOOZES                   minutes since the last   s until the bank is past its old size");
                for (int k = 1; k <= Econ.NapNeed.Length; k++)
                    if (T.Count(g => g.naps.Count >= k) * 2 > T.Length)
                        Console.WriteLine(
                            $"  {k + ", ×" + Econ.NapGain[k - 1], -23} {Three(all, g => g.naps.Count >= k ? (g.naps[k - 1].t - (k > 1 ? g.naps[k - 2].t : g.twistT)) / 60 : No, "0.0")}{Three(all, g => g.naps.Count >= k && g.naps[k - 1].back >= 0 ? g.naps[k - 1].back : No)}"
                        );
                Console.WriteLine(
                    $"  winks gathered, act 1+2 {Three(all, g => g.made[2])}  of them lost because there were forty already, % {Three(all, g => 100 * g.lost[2] / Math.Max(1, g.made[2]))}"
                );
            }
            if (T.Any(g => g.tins.Count > 0))
            {
                Console.WriteLine("\nTHE TIN                   income right after sewing, two laps and some shopping, times");
                for (int z = 1; z <= 9; z++)
                    if (T.Count(g => g.tins.ContainsKey(z)) * 2 > T.Length)
                        Console.WriteLine(
                            $"  {T[0].e.Find("tin" + z).name + " on " + Econ.Roman[z], -23} {Three(all, g => g.tins.TryGetValue(z, out double v) ? v : No, "0.0")}"
                        );
            }
            if (T.Any(g => g.tries.Count > 0))
            {
                Console.WriteLine(
                    "\nTHE WAKE-UP CALL          came through             s on the clock           s needed for all ten     Reflexes holding the hand"
                );
                for (int k = 1; k <= 12; k++)
                    if (all.Any(a => a.Count(g => g.tries.Count >= k) * 2 > a.Length))
                    {
                        Func<Life, double> Y(Func<Try, double> f) => g => g.tries.Count >= k ? f(g.tries[k - 1]) : No;
                        Console.WriteLine(
                            $"  try {k, -19} {Three(all, Y(x => x.reached))}{Three(all, Y(x => x.budget))}{Three(all, Y(x => x.need))}{Three(all, Y(x => x.crowd))}"
                        );
                    }
                Console.WriteLine(
                    $"  s in Calls altogether   {Three(all, g => g.callTime)}  s that are still missing when the last five minutes are bought {Three(all, g => g.shortBy)}"
                );
            }
            Console.WriteLine(
                "\nWHERE IT DRAGS            the widest gaps between new things in the calendar of each player (econ --calendar shows all of it)"
            );
            foreach (var l in all)
                for (int a = 1; a <= 3; a++)
                {
                    var c = Calendar(l, a);
                    if (c.Count > 0)
                        Console.WriteLine(
                            $"  {l[0].h.name + ", act " + a, -23} "
                                + string.Join(
                                    ", ",
                                    c.OrderByDescending(x => x.gap).Take(4).Select(x => $"{x.gap:0} s until {x.id} at {x.t / 60:0.0}")
                                )
                        );
                }
            Console.WriteLine("\nPACE                                           act 1                     act 2                     act 3");
            string Acts(Func<Life, int, double> f, string fmt = "0") =>
                string.Concat(new[] { 1, 2, 3 }.Select(a => " " + Three(all, g => f(g, a), fmt)));
            void P(string name, Func<Life, int, double> f, string fmt = "0") =>
                Console.WriteLine($"  {name, -37}" + Acts((g, a) => double.IsNaN(Span(g, a)) ? No : f(g, a), fmt));
            P("minutes", (g, a) => Span(g, a) / 60, "0.0");
            P("longest wait without a purchase, s", (g, a) =>
                g.gaps.Where(x => x.act == a && !x.door).Select(x => x.s).DefaultIfEmpty(No).Max()
            );
            P("the same, before one of the dearest", (g, a) =>
                g.gaps.Where(x => x.act == a && x.door).Select(x => x.s).DefaultIfEmpty(No).Max()
            );
            P("next purchase away at most, s", (g, a) =>
                g.aways.Where(x => x.act == a && !x.door).Select(x => x.s).DefaultIfEmpty(No).Max()
            );
            P("something new every .. s", (g, a) => Fresh(g, a).avg);
            Console.WriteLine(
                $"  {"widest gap in the calendar, s", -37}"
                    + string.Concat(
                        new[] { 1, 2, 3 }.Select(a => " " + string.Concat(all.Select(l => $"{F(Widest(l, a), "0"), 7}")) + "    ")
                    )
            );
            P("longest without anything new, s", (g, a) => Fresh(g, a).max);
            P(
                "best lap against idling, worst 5%",
                (g, a) => Balance.Part(g.moments.Where(x => Act(g, x.t) == a).Select(x => x.value), .05),
                "0.00"
            );
            P("purchases", (g, a) => g.buys[a]);
            P("laps", (g, a) => Enumerable.Range(1, Econ.Courses).Sum(z => g.runsIn[a, z]));
            P("largest number, a power of ten", (g, a) => Math.Log10(Math.Max(1, g.most[a])));
            for (int d = 0; d < Life.Doing.Length; d++)
            {
                int n = d;
                P(Life.Doing[n] + ", min", (g, a) => g.spent[a, n] / 60, "0.0");
            }
        }

        // ---------------------------------------------------------------- one game, and one kind of player minute by minute

        static string Clock(double t) => $"{(int)t / 60}:{(int)t % 60:00}";

        /// <summary>Where one game dragged.</summary>
        public static void Slow(Life g)
        {
            Console.WriteLine(
                "\nlongest waits without a purchase: "
                    + string.Join(
                        ", ",
                        g.gaps.OrderByDescending(x => x.s)
                            .Take(12)
                            .Select(x => $"{x.s:F0} s until {Clock(x.t)}{(x.door ? " (one of the dearest)" : "")}")
                    )
            );
            var f = g.beats.Where(b => b.fresh).ToList();
            Console.WriteLine(
                "furthest next purchases: "
                    + string.Join(
                        ", ",
                        g.aways.Where(x => !x.door)
                            .OrderByDescending(x => x.s)
                            .Take(12)
                            .Select(x => $"{x.s:F0} s at {Clock(x.t)} in {Econ.Roman[g.moments.LastOrDefault(m => m.t <= x.t)?.cur ?? 1]}")
                    )
            );
            Console.WriteLine(
                "longest without anything new: "
                    + string.Join(
                        ", ",
                        f.Skip(1)
                            .Select((b, i) => (s: b.t - f[i].t, a: f[i], b))
                            .OrderByDescending(x => x.s)
                            .Take(12)
                            .Select(x => $"{x.s:F0} s from \"{x.a.id}\" to \"{x.b.id}\" at {Clock(x.b.t)}")
                    )
            );
        }

        public static void Curve(Life[] all)
        {
            Console.WriteLine("minute  income/s   grows in 2 min   newest course       games in the middle of 150 s without anything new");
            double before = 0;
            for (int m = 1; m < 200; m += 2)
            {
                var l = all.Select(g => g.moments.LastOrDefault(x => x.t <= m * 60 && x.t > m * 60 - 400))
                    .Where(x => x != null && x.t > 0)
                    .ToList();
                if (l.Count * 2 <= all.Length)
                {
                    if (m > 10)
                        break;
                    continue;
                }
                double v = Math.Pow(10, Balance.Med(l.Select(x => Math.Log10(Math.Max(1e-3, x.idle)))));
                double dull = all.Average(g =>
                {
                    double from = 0;
                    foreach (var b in g.beats)
                    {
                        if (!b.fresh)
                            continue;
                        if (b.t > m * 60)
                            return b.t - from > 150 ? 1 : 0;
                        from = b.t;
                    }
                    return 0;
                });
                Console.WriteLine(
                    $"{m, 5}  {Num.Text(v), 9}  {(before > 0 ? "×" + (v / before).ToString(v / before < 10 ? "0.00" : "0") : ""), 12}     {Econ.Roman[(int)Balance.Med(l.Select(x => (double)x.cur))], -18} {dull, 5:0%} {new string('#', (int)(dull * 40))}"
                );
                before = v;
            }
        }

        // ---------------------------------------------------------------- shared with the checks

        public static int Act(Life g, double t) =>
            g.twistT < 0 || t < g.twistT ? 1
            : g.act3T < 0 || t < g.act3T ? 2
            : 3;

        public static double Span(Life g, int a) =>
            a == 1 ? (g.twistT > 0 ? g.twistT : g.t)
            : a == 2 ? (g.twistT < 0 || g.lastAct < 2 ? No : (g.act3T > 0 ? g.act3T : g.t) - g.twistT)
            : g.act3T < 0 ? No
            : g.t - g.act3T;

        /// <summary>Seconds between things that have never been there before: on average and at most. The minutes in Wake-Up Calls do not count, a Call is a run against the clock and not a wait for something.</summary>
        public static (double avg, double max) Fresh(Life g, int a)
        {
            var (from, to) = Loop(g, a);
            if (double.IsNaN(to))
                return (No, No);
            var t = g.beats.Where(b => b.fresh && b.loop >= from && b.loop <= to && Act(g, b.t) == a).Select(b => b.loop).ToList();
            return ((to - from) / Math.Max(1, t.Count), Widest(t, from, to));
        }

        static (double from, double to) Loop(Life g, int a)
        {
            double len = Span(g, a),
                from = a == 1 ? 0
                : a == 2 ? g.twistT
                : g.act3T;
            return double.IsNaN(len) ? (No, No) : (from, from + len - (a == 3 ? g.callTime : 0));
        }

        static double Widest(IEnumerable<double> x, double from, double to)
        {
            double m = 0,
                last = from;
            foreach (double t in x.Append(to).OrderBy(v => v))
            {
                m = Math.Max(m, t - last);
                last = t;
            }
            return m;
        }

        /// <summary>All games of one kind of player in one calendar, as the study did it: the middle minute of every new thing, and how long nothing new has happened before it.</summary>
        static List<(string id, double t, double gap)> Calendar(Life[] all, int a)
        {
            var when = new Dictionary<string, List<double>>();
            foreach (var g in all)
            {
                var seen = new HashSet<string>();
                int eaten = 0;
                foreach (var b in g.beats)
                { // everybody eats in another order, so breakfast is counted: the first thing on the table, the second ...
                    if (!b.fresh)
                        continue;
                    string id = b.id.StartsWith("dream ") ? "breakfast, no. " + ++eaten : b.id;
                    if (Act(g, b.t) != a || !seen.Add(id))
                        continue;
                    if (!when.TryGetValue(id, out var l))
                        when[id] = l = new List<double>();
                    l.Add(b.loop);
                }
            }
            var o = new List<(string, double, double)>();
            var ends = all.Select(g => Loop(g, a)).Where(x => !double.IsNaN(x.to)).ToList();
            if (ends.Count * 2 <= all.Length)
                return o;
            double last = Balance.Med(ends.Select(x => x.from));
            foreach (
                var x in when.Where(x => x.Value.Count * 2 > all.Length)
                    .Select(x => (id: x.Key, t: Balance.Med(x.Value)))
                    .Append((id: "the end of act " + a, t: Balance.Med(ends.Select(x => x.to))))
                    .OrderBy(x => x.t)
            )
            {
                o.Add((x.id, x.t, x.t - last));
                last = x.t;
            }
            return o;
        }

        public static double Widest(Life[] all, int a) => Calendar(all, a).Select(x => x.gap).DefaultIfEmpty(No).Max();

        public static void Days(Life[] all)
        {
            for (int a = 1; a <= 3; a++)
                foreach (var x in Calendar(all, a))
                    Console.WriteLine(
                        $"{x.t / 60, 6:F1}  {"+" + x.gap.ToString("0"), 5} s  {x.id}{(x.gap > 150 ? "   <- nothing new for a long time" : "")}"
                    );
        }
    }
}

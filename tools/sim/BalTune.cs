using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Hills.Core;

namespace Hills.Sim
{
    /// <summary>Finds numbers: plays many games, turns something a little, plays again. Nothing is written anywhere; what it prints can be pasted into Econ.cs.</summary>
    static class Tuner
    {
        static readonly (string name, double[] a)[] tables = new[]
        {
            ("Way", Econ.Way),
            ("NapNeed", Econ.NapNeed),
            ("TinPrice", Econ.TinPrice),
            ("Base", Econ.Base),
            ("Dear", Econ.Dear),
            ("Sewn", Econ.Sewn),
            ("Breath", Econ.Breath),
            ("Again", Econ.Again),
            ("Shudder", Econ.Shudder),
            ("Toast", Econ.Toast),
        }
            .Concat(Econ.Curve.Select((c, i) => ("Curve" + i, c)))
            .ToArray();

        static double D(string s) => double.Parse(s, CultureInfo.InvariantCulture);

        /// <summary>--set "Base 2 430, Curve3 1 1.17": other numbers for this run, without touching Econ.cs.</summary>
        public static void Set(string list)
        {
            foreach (var x in list.Split(',', StringSplitOptions.RemoveEmptyEntries))
            {
                var w = x.Split(' ', StringSplitOptions.RemoveEmptyEntries);
                var to = w.Length == 3 ? tables.FirstOrDefault(t => t.name == w[0]).a : null;
                if (to == null || !int.TryParse(w[1], out int i) || i < 0 || i >= to.Length)
                {
                    Console.WriteLine(
                        "--set takes \"table number value, ...\" with the tables "
                            + string.Join(", ", tables.Select(t => t.name))
                            + ", and not \""
                            + x.Trim()
                            + "\""
                    );
                    Environment.Exit(2);
                    return;
                }
                to[i] = D(w[2]);
            }
        }

        /// <summary>--load file: the numbers that --tune or --search has printed there.</summary>
        public static void Load(string file)
        {
            int row = 0;
            foreach (var l in System.IO.File.ReadAllLines(file))
            {
                int a = l.IndexOf("{ "),
                    b = l.IndexOf(" }");
                if (a < 0 || b < a || !l.Contains("double[]"))
                    continue;
                string name = l.Contains(" = ") ? l.Substring(0, l.IndexOf(" = ")).Split(' ').Last() : "Curve" + row++;
                var to = tables.FirstOrDefault(t => t.name == name).a;
                var v = l.Substring(a + 2, b - a - 2).Split(',').Select(D).ToArray();
                if (to != null)
                    Array.Copy(v, to, Math.Min(v.Length, to.Length));
            }
        }

        // ---------------------------------------------------------------- prices of doors, snoozes and the tin: every one is responsible for one beat

        sealed class Knob
        {
            public string name,
                beat;
            public double minute,
                slope = .35,
                lastX = double.NaN,
                lastD,
                err;
            public double[] a;
            public int i;
            public double X
            {
                get => Math.Log10(Math.Max(a[i], 1e-9));
                set => a[i] = Math.Pow(10, value);
            }
        }

        static readonly Dictionary<string, double> slopes = new Dictionary<string, double>();

        static double Time(Life[] g, string beat) => Balance.Med(g.Select(x => x.at.TryGetValue(beat, out double t) ? t / 60 : 999));

        static double Round(double v)
        {
            if (v <= 0)
                return v;
            double e = Math.Pow(10, Math.Floor(Math.Log10(v)) - 1);
            return Math.Round(v / e) * e;
        }

        static int Act(Knob k) =>
            k.a == Econ.Way && k.i <= 5 ? 1
            : k.a == Econ.Way && k.i > 10 || k.a == Econ.NapNeed && k.i >= 8 || k.a == Econ.TinPrice && k.i > 5 ? 3
            : 2;

        static List<Knob> Knobs(int from, int act)
        {
            var all = new List<Knob>();
            void K(double[] a, int i, string beat, string name)
            {
                if (!Balance.Target.TryGetValue(beat, out double m))
                    return;
                var k = new Knob
                {
                    name = name + i,
                    beat = beat,
                    minute = m,
                    a = a,
                    i = i,
                    slope = a == Econ.TinPrice ? .04 : .35,
                };
                if (slopes.TryGetValue(k.name, out double s))
                    k.slope = s;
                if (Act(k) >= from && Act(k) <= act)
                    all.Add(k);
            }
            string[] door =
            {
                "",
                "Underline",
                "Italic",
                "Bold",
                "Second Thought",
                "Wake Up",
                "first VII",
                "first VIII",
                "first IX",
                "first X",
                "Upside Down",
                "first XII",
                "first XIII",
                "first XIV",
                "first XV",
                "Five More Minutes",
            };
            for (int z = 1; z < door.Length; z++)
                K(Econ.Way, z, door[z], "Way");
            for (int k = 2; k <= Econ.NapNeed.Length; k++)
                K(Econ.NapNeed, k - 1, "snooze " + k, "NapNeed");
            for (int z = 1; z <= 9; z++)
                K(Econ.TinPrice, z, "tin " + z, "TinPrice");
            return all.OrderBy(k => k.minute).ToList();
        }

        /// <summary>Turns the prices until every beat comes at its minute. Each of them answers for the time since the beat before it, and learns on the way how strongly it works. The best round counts.</summary>
        static double Relax(int n, int rounds, int from, int act, bool trace = false)
        {
            var all = Knobs(from, act);
            double[][] prices =  { Econ.Way, Econ.NapNeed, Econ.TinPrice },
                best = null;
            double least = 1e9;
            if (all.Count == 0)
                return 0;
            for (int r = 0; r < rounds; r++)
            {
                var g = Balance.Games(n, Habits.All[1], act);
                double slip = 0,
                    sum = 0;
                string line = "";
                foreach (var k in all)
                {
                    bool own = k.a == Econ.TinPrice;
                    double t = Math.Min(Time(g, k.beat), k.minute + slip + 12),
                        off = t - k.minute,
                        d = own ? off : off - slip,
                        x = k.X;
                    if (!own)
                        slip = Math.Max(-12, Math.Min(25, off));
                    sum += Math.Abs(off);
                    line += $" {off, 5:F1}";
                    if (!double.IsNaN(k.lastX) && Math.Abs(x - k.lastX) > (own ? .005 : .02))
                    {
                        double s = (d - k.lastD) / (x - k.lastX);
                        double lo = own ? .015 : .06,
                            hi = own ? .12 : 1.2;
                        if (s > .2)
                            k.slope = Math.Max(lo, Math.Min(hi, .5 * k.slope + .5 / s));
                        else
                            k.slope = Math.Min(hi, k.slope * 1.3);
                    }
                    k.lastX = x;
                    k.lastD = d;
                    k.err = d;
                    if (k.a == Econ.Way && k.i > 5 && d > -1)
                    {
                        double cost = Balance.Med(g.SelectMany(q => q.doors).Where(q => q.z == k.i).Select(q => q.seconds));
                        if (cost < (k.i == Econ.Courses ? 6 : 15))
                            k.err = -1;
                    } // a door that costs nothing is no door, only the last one may be quick
                }
                if (sum < least)
                {
                    least = sum;
                    best = prices.Select(a => (double[])a.Clone()).ToArray();
                }
                if (trace)
                    Console.WriteLine($"{r, 3}  off by {sum / all.Count, 5:F2} min |{line}");
                if (r == rounds - 1)
                    break;
                foreach (var k in all)
                    k.X += Math.Max(-1.5, Math.Min(1.5, -k.err * k.slope * (r < rounds / 2 ? .8 : .4) * (Act(k) >= 3 ? .6 : 1)));
                for (int z = 1; z <= 9; z++)
                    Econ.TinPrice[z] = Math.Max(Econ.TinPrice[z], z == 1 ? 300 : Econ.TinPrice[z - 1] * 1.1); // in the order of the courses, otherwise they only take the notions from each other
            }
            foreach (var k in all)
                slopes[k.name] = k.a == Econ.TinPrice ? k.slope : Math.Max(.1, Math.Min(.8, k.slope));
            for (int t = 0; t < prices.Length; t++)
            for (int i = 0; i < prices[t].Length; i++)
                prices[t][i] = Round(best[t][i]);
            return least / all.Count;
        }

        public static void Tune(int n, int rounds, int from, int act)
        {
            Console.WriteLine("minutes off, " + string.Join(", ", Knobs(from, act).Select(k => k.beat)));
            double off = Relax(n, rounds, from, act, true);
            Console.WriteLine($"\noff by {off:F2} min on average. For Econ.cs:\n");
            Print(false);
        }

        // ---------------------------------------------------------------- shapes: turn something else, let the prices settle again, keep it when fewer rules are missed

        sealed class Var
        {
            public string name;
            public Func<double> get;
            public Action<double> set;
            public double lo,
                hi,
                step;
            public bool log;
        }

        static List<Var> Vars(int from, int act)
        {
            var o = new List<Var>();
            void A(string name, double[] a, int i, double lo, double hi, double step) =>
                o.Add(
                    new Var
                    {
                        name = name + i,
                        get = () => a[i],
                        set = v => a[i] = v,
                        lo = lo,
                        hi = hi,
                        step = step,
                        log = true,
                    }
                );
            void Shop(int row)
            {
                string[] of = { "step", "reflex", "groove", "quick", "loud" };
                var c = Econ.Curve[row];
                for (int i = 0; i < c.Length; i++)
                {
                    int k = i;
                    bool first = i % 3 == 0;
                    o.Add(
                        new Var
                        {
                            name =
                                of[i / 3]
                                + (
                                    first ? " price "
                                    : i % 3 == 1 ? " growth "
                                    : " creep "
                                )
                                + "row "
                                + row
                                + " ",
                            get = () => c[k],
                            set = v => c[k] = v,
                            lo =
                                first ? c[k] / 30
                                : i % 3 == 1 ? 1.1
                                : 1,
                            hi =
                                first ? c[k] * 30
                                : i % 3 == 1 ? 5
                                : i < 6 ? 1.05
                                : 2,
                            step =
                                first ? .1
                                : i < 6
                                    ? i % 3 == 1 ? .01
                                        : .001
                                : i % 3 == 1 ? .05
                                : row < 5 ? .01
                                : .05,
                            log = first,
                        }
                    );
                }
            }
            void Ratio(int z) =>
                o.Add(
                    new Var
                    {
                        name = "Base from ",
                        get = () => Econ.Base[z] / Econ.Base[z - 1],
                        set = v =>
                        {
                            double k = v * Econ.Base[z - 1] / Econ.Base[z];
                            for (int i = z; i <= Econ.Courses; i++)
                                Econ.Base[i] *= k;
                        },
                        lo = 100,
                        hi = 1e13,
                        step = .12,
                        log = true,
                    }
                );
            if (from <= 1)
            {
                for (int z = 1; z <= 5; z++)
                    Shop(z - 1);
                for (int z = 2; z <= 5; z++)
                    A("Base", Econ.Base, z, Econ.Base[z] / 10, Econ.Base[z] * 10, .08);
                foreach (int z in new[] { 2, 3, 5 })
                {
                    A("Breath", Econ.Breath, z, 10, 1000, .12);
                    A("Again", Econ.Again, z, 4, 500, .12);
                }
                A("Shudder", Econ.Shudder, 3, 1e3, 3e5, .12);
                A("Shudder", Econ.Shudder, 4, 1e3, 3e5, .12);
            }
            if (from <= 2 && act >= 2)
            {
                Shop(5);
                for (int z = 6; z <= 10; z++)
                {
                    Ratio(z);
                    A("Dear", Econ.Dear, z, 1, 1e20, .15);
                }
                for (int z = 1; z <= 5; z++)
                    A("Sewn", Econ.Sewn, z, .001, 1, .12);
            }
            if (act >= 3)
            {
                Shop(6);
                for (int z = 11; z <= Econ.Courses; z++)
                {
                    Ratio(z);
                    A("Dear", Econ.Dear, z, 1, 1e60, .15);
                }
                for (int z = 6; z <= 9; z++)
                    A("Sewn", Econ.Sewn, z, .001, 1, .12);
            }
            return o;
        }

        static double Score(int n, int act, int from, out List<Check> c, bool wide = false)
        { // wide: on three kinds of ground, so that the numbers still fit when a map is changed a little
            double sum = 0;
            c = null;
            for (int k = 0; k < (wide ? 3 : 1); k++)
            {
                if (wide)
                    Balance.Wobble(k == 0 ? 0 : 6, k);
                var all = Habits.All.Select(h => Balance.Games(n, h, act, k * 1000)).ToArray();
                var l = Check.All(all, act).Where(x => x.act >= from).ToList();
                c ??= l;
                sum += Check.Score(l);
            }
            if (wide)
                Balance.Wobble(0, 0);
            return sum / (wide ? 3 : 1) + Sceptic.Score(from, act);
        }

        public static void Search(int n, double secs, int from, int act, int seed, bool prices)
        {
            var vars = prices
                ? Knobs(from, act)
                    .Select(k => new Var
                    {
                        name = k.name,
                        get = () => k.a[k.i],
                        set = v => k.a[k.i] = v,
                        lo = 1,
                        hi = 1e300,
                        step = k.a == Econ.TinPrice ? .04 : .12,
                        log = true,
                    })
                    .ToList()
                : Vars(from, act);
            var r = new Random(seed);
            var clock = System.Diagnostics.Stopwatch.StartNew();
            double[][] Take() => tables.Select(t => (double[])t.a.Clone()).ToArray();
            void Put(double[][] s)
            {
                for (int t = 0; t < tables.Length; t++)
                    Array.Copy(s[t], tables[t].a, s[t].Length);
            }
            if (prices && act >= 3)
            {
                void A(string name, double[] a, int i, double lo, double hi, double step) =>
                    vars.Add(
                        new Var
                        {
                            name = name + i,
                            get = () => a[i],
                            set = v => a[i] = v,
                            lo = lo,
                            hi = hi,
                            step = step,
                            log = true,
                        }
                    );
                for (int z = 11; z <= Econ.Courses; z++)
                    A("Dear", Econ.Dear, z, 1, 1e60, .12);
            }
            if (!prices)
                Relax(n, 8, from, act);
            bool wide = false;
            double best = Score(n, act, from, out var checks);
            var top = Take();
            Console.WriteLine($"{vars.Count} things to turn, score {best:F2}");
            int tries = 0,
                hits = 0;
            while (clock.Elapsed.TotalSeconds < secs)
            {
                Put(top);
                if (prices && !wide && clock.Elapsed.TotalSeconds > secs * .6)
                {
                    wide = true;
                    best = Score(n, act, from, out checks, true);
                }
                string what = ""; // first quickly, then on three kinds of ground
                for (int i = 1 + r.Next(3); i > 0; i--)
                {
                    var v = vars[r.Next(vars.Count)];
                    double a = v.get(),
                        by = v.step * (r.NextDouble() * 4 - 2),
                        b = Math.Max(v.lo, Math.Min(v.hi, v.log ? a * Math.Pow(10, by) : a + by));
                    b = v.log ? Round(b) : Math.Round(b / v.step) * v.step;
                    v.set(b);
                    what += $"  {v.name.Trim()} {Short(a)} → {Short(b)}";
                }
                if (!prices)
                    Relax(n, 4, from, act);
                for (int z = 2; z <= 9; z++)
                    Econ.TinPrice[z] = Math.Max(Econ.TinPrice[z], Econ.TinPrice[z - 1] * 1.02);
                double s = Score(n, act, from, out var c, prices && clock.Elapsed.TotalSeconds > secs * .6);
                tries++;
                if (s < best)
                {
                    best = s;
                    top = Take();
                    checks = c;
                    hits++;
                    Console.WriteLine($"{clock.Elapsed.TotalSeconds, 5:F0} s  {best, 7:F2} {what}");
                }
            }
            Put(top);
            Console.WriteLine($"{tries} tries, {hits} of them better\n");
            Print(true);
            Check.Print(checks);
        }

        // ----------------------------------------------------------------

        static string Short(double v) => v.ToString(v < 1000 ? "0.####" : "0.#e0", CultureInfo.InvariantCulture);

        static string List(double[] a) => "{ " + string.Join(", ", a.Select(Short)) + " }";

        static void Print(bool all)
        {
            foreach (var (name, a) in tables.Take(all ? tables.Length : 3))
                Console.WriteLine(
                    name.StartsWith("Curve")
                        ? "            new double[] " + List(a) + ","
                        : "        public static readonly double[] " + name + " = " + List(a) + ";"
                );
        }
    }
}

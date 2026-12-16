using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using Hills.Core;

namespace Hills.Sim
{
    /// <summary>
    /// Plays the whole game with three made-up players and the real rules (Econ.cs) and says how that feels by the clock. All results are medians of many games.
    ///   econ                      the report
    ///   econ --check              the rules of the pacing study (section 3.10) and the targets of the three acts. Exit code 1 when a rule of the study is broken
    ///   econ --v                  one game as a diary (--who careful, --seed 3)
    ///   econ --calendar           everything new in the order in which it comes, and where nothing comes for a long time (--who careful)
    ///   econ --curve              how the income grows, minute by minute
    ///   econ --tune               when the table of times has changed: turns the prices of doors, snoozes and the tin until every beat is back at its minute and prints them for Econ.cs (--from 2 --act 2: only act 2)
    ///   econ --sceptic            the same numbers in the hands of some fifty other people, from very good to hopeless, lazy or odd: where they get, and the longest stretch in which nothing happens (BalSkeptic.cs). --check asks thirteen of them as well
    ///   econ --search             tries other shapes for the shops and keeps what breaks fewer rules (--secs 300, --from 1 --act 1). With --prices it only turns what --tune turns, but looks at all rules and all three players: the last step after --tune
    /// With all of them: --n 48 games for each player, --act 1 stops at the twist, --set "Base 2 430, Curve3 1 1.17" tries other numbers than those in Econ.cs, --load file takes those that --tune or --search has printed, --wobble 5 makes every course up to 5 % longer or shorter than measured, differently for every --seed. --lines plays as if every thing from the tin opened a new, faster line on its course.
    /// </summary>
    static class Balance
    {
        // ================================================================ the only place where course times live
        // The solver's "good" times: tools/sim.sh solve <map> --zone <course> --kit <kit> --rise <goosebumps> --quick. A height that has not been measured has the time of the one below.
        // When a map has changed: put its times in and run "econ --check". Courses that are 5 to 10 % off change little. If it fails, three steps:
        //   econ --tune --from 2 > a.txt                                   brings every beat back to its minute (--from 1 when one of I to V has changed)
        //   econ --search --prices --from 2 --load a.txt > b.txt           five minutes of small changes that look at all rules and all three players
        //   econ --check --load b.txt                                      and if that is right, paste Dear, Way, NapNeed and TinPrice from b.txt into Econ.cs
        // Measured on 15 December 2026 from the ways in tools/sim/routes, every one of them proven at all places where the game puts its course (replay --world).
        const string Times =
            @"
            course  goosebumps  nothing  U     UI     UIB    UIBR  IBRT      (- : no way through yet)
            1       0           3.36     1.24  .84    .84    .84   0.77
            1       1           1.49     1.21  .84    .84    .84   .84
            1       2           1.57     1.21  .84    .84    .84   .84
            2       0           -        9.75  5.88   5.03   3.74  0.55
            2       1           -        8.07  6.03   5.03   3.36  .56
            2       2           -        7.87  1.44   1.45   1.44  .56
            2       3           -        6.24  1.34   1.44   1.44  .56
            3       0           -        -     11.93  7.56   6.37  6.28
            3       1           -        -     11.23  7.65   6.28  6.28
            3       2           -        -     10.38  7.65   6.28  6.28
            3       3           -        -     10.35  7.65   6.28  6.28
            4       0           -        -     -      15.22  9.31  6.72
            4       1           -        -     -      14.62  9.26  6.78
            4       2           -        -     -      13.82  9.26  6.78
            4       3           -        -     -      6.21   6.32  6.33
            5       0           -        -     -      -      17.64 9.46
            5       1           -        -     -      -      16.3  9.47
            5       2           -        -     -      -      15.53 9.94
            5       3           -        -     -      -      12.12 10.1
            6       0           -        -     -      -      4.81  3.83
            6       1           -        -     -      -      4.61  3.83
            6       2           -        -     -      -      4.49  3.83
            7       0           -        -     -      -      14.54 9.71
            7       1           -        -     -      -      11.95 9.51
            7       2           -        -     -      -      10.26 9.51
            8       0           -        -     -      -      18.36 11.36
            8       1           -        -     -      -      16.39 11.26
            8       2           -        -     -      -      14.56 11.42
            9       0           -        -     -      -      21.9  12.13
            9       1           -        -     -      -      18.63 12.15
            9       2           -        -     -      -      15.88 12.15
            10      0           -        -     -      -      19.15 12.2
            10      1           -        -     -      -      17.85 12.3
            10      2           -        -     -      -      16.37 12.3
            11      0           -        -     -      -      -     9
            11      1           -        -     -      -      -     8.12
            12      0           -        -     -      -      -     11
            12      1           -        -     -      -      -     10.49
            13      0           -        -     -      -      -     12.59
            13      1           -        -     -      -      -     11.38
            14      0           -        -     -      -      -     14.32
            14      1           -        -     -      -      -     13
            15      0           -        -     -      -      -     18.02
            15      1           -        -     -      -      -     16.62";

        /// <summary>The first visit of the typical player against the solver's time on arrival, looking around included. I is a straight dash and VI a single screen; everywhere else people need about four times as long (study, section 4.1).</summary>
        public static readonly double[] FirstVisit = { 0, 1.9, 3, 3.9, 3.8, 3.3, 2.3, 4, 4, 4, 4, 4, 4, 4, 4, 4 };

        // seconds: on foot from hall to hall, a first look round in a hall (the study reckons 45 to 60 s from one gate to the next start), between two courses of a Wake-Up Call, the alarm and the hand, the quilt coming down, the credits
        public const double Walk = 7,
            NewHall = 30,
            CallWalk = 4,
            AlarmScene = 17,
            TwistScene = 2.7,
            Credits = 55;

        /// <summary>What the new line of a thing from the tin would make of a course time. A course only has one if its map says "@when mark tin3 ..."; --lines plays as if all nine had.</summary>
        const double NewLine = .62;
        static bool lines;
        static readonly bool[] drawn = Enumerable
            .Range(0, Econ.Courses + 1)
            .Select(z =>
            {
                string f = Path.Combine(Program.MapDir, "r" + z.ToString("00") + ".txt");
                return File.Exists(f)
                    && Regex.IsMatch(File.ReadAllText(f), @"^@when[ \t]+\S+[ \t]+tin" + z + @"\b", RegexOptions.Multiline);
            })
            .ToArray();

        public static double SewnTime(int z) => lines || drawn[z] ? NewLine : 1;

        // ================================================================ when things should happen, in minutes of the typical player
        public static readonly Dictionary<string, double> Target = new Dictionary<string, double>
        {
            { "Underline", 5.4 },
            { "Italic", 14.6 },
            { "Bold", 26.2 },
            { "Second Thought", 37.1 },
            { "Wake Up", 46.5 },
            { "first VI", 55 },
            { "snooze 1", 56 },
            { "snooze 2", 60 },
            { "first VII", 64 },
            { "snooze 3", 65.5 },
            { "snooze 4", 70 },
            { "first VIII", 74 },
            { "snooze 5", 78 },
            { "first IX", 85 },
            { "snooze 6", 88 },
            { "first X", 96 },
            { "snooze 7", 98 },
            { "snooze 8", 105 },
            { "Upside Down", 107.6 },
            { "tin 1", 76 },
            { "tin 2", 80.5 },
            { "tin 3", 86 },
            { "tin 4", 91.5 },
            { "tin 5", 100.5 },
            { "tin 6", 104 },
            { "tin 7", 110 },
            { "tin 8", 125 },
            { "tin 9", 138 },
            { "first XI", 111.5 },
            { "snooze 9", 117.5 },
            { "first XII", 121.5 },
            { "snooze 10", 124 },
            { "first XIII", 129 },
            { "snooze 11", 132 },
            { "first XIV", 136.5 },
            { "snooze 12", 139 },
            { "first XV", 143.5 },
            { "Five More Minutes", 145.5 },
            { "GET UP", 150 },
        };

        // ---------------------------------------------------------------- goosebumps: which size of the number raises which course to which height. Read from the game itself, so that both always agree
        static readonly int[][] Bumps = ReadBumps();
        public const int Deeds = 35;

        static int[][] ReadBumps()
        {
            string s = "";
            try
            {
                s = File.ReadAllText(Path.Combine(Program.Root, "game", "Assets", "Scripts", "Game", "Story.cs"));
            }
            catch (IOException) { }
            var m = Regex.Match(s, @"int\[\]\[\] Bumps = \{(.*?)\};", RegexOptions.Singleline);
            string list = m.Success
                ? m.Groups[1].Value
                : "{ 1, 1 } { 1, 2 } { 2, 1 } { 2, 2, 3, 1 } { 3, 2 } { 4, 1, 3, 3 } { 4, 2, 2, 3 } { 5, 1, 4, 3 } { 5, 2 } { 6, 1, 5, 3 } { 7, 1 } { 7, 2, 6, 2 } { 8, 1 } { 8, 2, 9, 1 } { 9, 2 } { 10, 1 } { 10, 2 }";
            return Regex
                .Matches(list, @"\{([\d\s,]*)\}|none")
                .Select(x => x.Groups[1].Value.Split(',', StringSplitOptions.RemoveEmptyEntries).Select(v => int.Parse(v)).ToArray())
                .ToArray();
        }

        public static double DeedAt(int n) => n == 0 ? 100 : Math.Pow(1000, n);

        public static IEnumerable<int> Bumped(int deed)
        {
            if (deed < Bumps.Length)
                for (int i = 0; i < Bumps[deed].Length; i += 2)
                    yield return Bumps[deed][i];
        }

        static readonly double[,,] good = Parse();
        static readonly int[,] risen = Rises();

        static double[,,] Parse()
        {
            var g = new double[Econ.Courses + 1, 4, 6];
            foreach (var l in Times.Split('\n'))
            {
                var w = l.Split(' ', StringSplitOptions.RemoveEmptyEntries);
                if (w.Length < 8 || !int.TryParse(w[0], out int z))
                    continue;
                int b = int.Parse(w[1]);
                for (int k = 0; k < 6; k++)
                    g[z, b, k] = w[2 + k] == "-" ? 0 : double.Parse(w[2 + k], CultureInfo.InvariantCulture);
            }
            for (int z = 1; z <= Econ.Courses; z++)
            for (int b = 1; b < 4; b++)
            for (int k = 0; k < 6; k++)
                if (g[z, b, k] == 0)
                    g[z, b, k] = g[z, b - 1, k];
            return g;
        }

        static int[,] Rises()
        {
            var o = new int[Deeds + 1, Econ.Courses + 1];
            for (int n = 0; n < Deeds; n++)
            {
                for (int z = 0; z <= Econ.Courses; z++)
                    o[n + 1, z] = o[n, z];
                if (n < Bumps.Length)
                    for (int i = 0; i < Bumps[n].Length; i += 2)
                        o[n + 1, Bumps[n][i]] = Math.Max(o[n + 1, Bumps[n][i]], Bumps[n][i + 1]);
            }
            return o;
        }

        public static int Risen(int z, int deeds) => risen[deeds, z];

        /// <summary>The solver's time for course z with the first so many abilities and goosebumps of that height.</summary>
        public static double Good(int z, int kit, int rise)
        {
            double v = good[z, rise, kit];
            while (v == 0 && kit < 5)
                v = good[z, rise, ++kit];
            return v * off[z];
        }

        static readonly double[] off = Enumerable.Repeat(1.0, Econ.Courses + 1).ToArray();

        /// <summary>Makes every course up to so many per cent longer or shorter than measured. Maps change, and the numbers should survive that.</summary>
        public static void Wobble(double percent, int seed)
        {
            var r = new Random(seed * 31 + 7);
            for (int z = 1; z < off.Length; z++)
                off[z] = 1 + percent / 100 * (r.NextDouble() * 2 - 1);
        }

        public static double Arrival(int z) => Good(z, Math.Min(z - 1, 4), 0);

        /// <summary>How much somebody wants a thing on the breakfast table. "Everything pays five times as much" is easy to want, three times a little less.</summary>
        public static double Appeal(Item i, int had)
        {
            switch (i.id)
            {
                case "toast":
                    return had < 8 ? 5 : 3;
                case "cloche":
                    return 8;
                case "jam":
                    return 4;
                case "tea":
                    return 3;
                case "spoon":
                    return 3;
                case "daydream":
                    return 2.5;
                case "milk":
                    return 1;
                default:
                    return 2;
            }
        }

        // ================================================================

        static readonly ParallelOptions Cores = new ParallelOptions
        {
            MaxDegreeOfParallelism = Math.Max(1, Math.Min(8, Environment.ProcessorCount)),
        }; // leaves room for whoever else is working here (tools/dotnet.sh sets how many there are)

        public static Life[] Games(int n, Habits h, int act, int from = 0)
        {
            var g = new Life[n];
            Parallel.For(0, n, Cores, s => g[s] = new Life(h, from + s) { lastAct = act }.Play());
            return g;
        }

        public static double Med(IEnumerable<double> x)
        {
            var l = x.Where(v => !double.IsNaN(v)).OrderBy(v => v).ToList();
            return l.Count == 0 ? double.NaN
                : l.Count % 2 == 1 ? l[l.Count / 2]
                : (l[l.Count / 2 - 1] + l[l.Count / 2]) / 2;
        }

        /// <summary>The value that this part of all values stays below.</summary>
        public static double Part(IEnumerable<double> x, double q)
        {
            var l = x.OrderBy(v => v).ToList();
            return l.Count == 0 ? double.NaN : l[Math.Min(l.Count - 1, (int)(q * l.Count))];
        }

        /// <summary>The numbers count on everything that Econ sells. This says what no hall has a button for, and which names on the buttons mean nothing to Econ: the game leaves those out and only writes a line into its log.</summary>
        static void Unsold()
        {
            string dir = Program.MapDir;
            if (!Directory.Exists(dir))
                return;
            var e = new Econ(new Progress());
            var sold = new HashSet<string>();
            var odd = new List<string>();
            foreach (var f in Directory.GetFiles(dir, "*.txt").OrderBy(x => x))
            foreach (Match m in Regex.Matches(File.ReadAllText(f), @"^@button[ \t]+\S+[ \t]+(\w+)", RegexOptions.Multiline))
            {
                string id = m.Groups[1].Value,
                    at = Path.GetFileNameWithoutExtension(f);
                sold.Add(id);
                var i = e.Find(id);
                if (i == null)
                    odd.Add(id + " in " + at + " (unknown)");
                else if (i.stat != Stat.Dream && i.stat != Stat.Tin && at != "r" + i.zone.ToString("00"))
                    odd.Add(id + " in " + at + " (belongs to " + Econ.Roman[i.zone] + ")");
            }
            var none = e.items.Where(i => !sold.Contains(i.id)).Select(i => i.id).ToList();
            if (none.Count + odd.Count == 0)
                return;
            Console.WriteLine(
                "\nCAREFUL, the maps and Econ.cs do not agree, and the numbers above are only true when they do"
                    + (none.Count == 0 ? "" : "\n  no hall has a button for: " + string.Join(", ", none))
                    + (odd.Count == 0 ? "" : "\n  buttons in the wrong place: " + string.Join(", ", odd))
            );
        }

        public static void Play(Dictionary<string, string> opt)
        {
            int I(string k, int d) => opt.TryGetValue(k, out var v) ? int.Parse(v) : d;
            int n = I("n", opt.ContainsKey("check") ? 240 : 48),
                act = I("act", 3),
                seed = I("seed", 0);
            var who = Habits.All.FirstOrDefault(h => h.name.StartsWith(opt.GetValueOrDefault("who", "typical"))) ?? Habits.All[1];
            if (opt.TryGetValue("load", out var file))
                Tuner.Load(file);
            if (opt.TryGetValue("set", out var list))
                Tuner.Set(list);
            if (opt.ContainsKey("wobble"))
                Wobble(I("wobble", 5), Math.Max(1, seed));
            lines = opt.ContainsKey("lines");
            if (opt.ContainsKey("sceptic"))
            {
                Sceptic.Run(opt);
                return;
            }
            if (opt.ContainsKey("v"))
            {
                Report.Slow(new Life(who, Math.Max(1, seed), true) { lastAct = act }.Play());
                return;
            }
            if (opt.ContainsKey("calendar"))
            {
                Report.Days(Games(n, who, act, seed));
                return;
            }
            if (opt.ContainsKey("curve"))
            {
                Report.Curve(Games(n, who, act, seed));
                return;
            }
            if (opt.ContainsKey("tune"))
            {
                Tuner.Tune(I("n", 64), I("rounds", 14), I("from", 1), act);
                return;
            }
            if (opt.ContainsKey("search"))
            {
                Tuner.Search(
                    I("n", opt.ContainsKey("prices") ? 96 : 32),
                    I("secs", 300),
                    I("from", 1),
                    act,
                    I("seed", 1),
                    opt.ContainsKey("prices")
                );
                return;
            }
            var all = Habits.All.Select(h => Games(n, h, act, seed)).ToArray();
            if (!opt.ContainsKey("check"))
            {
                Report.Print(all);
                Unsold();
                return;
            }
            bool good = Check.Print(Check.All(all, act)) & Sceptic.Check(act);
            Unsold();
            if (!good)
                Environment.Exit(1);
        }
    }
}

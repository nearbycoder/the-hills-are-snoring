using System;
using System.Collections.Generic;

namespace Hills.Core
{
    public enum Stat : byte
    {
        Step,
        Reflex,
        Groove,
        Quick,
        Loud,
        Breath,
        Shudder,
        Ability,
        Alarm,
        Next,
        Snooze,
        Dream,
        Tin,
        Call,
    }

    public enum Coin : byte
    {
        Tingles,
        Winks,
        Notions,
    }

    /// <summary>One thing that can be bought.</summary>
    public sealed class Item
    {
        public string id,
            name,
            ability = "";
        public int zone;
        public Stat stat;
        public Coin coin;
        public double c0,
            growth = 1,
            creep = 1;
        public double[] first;
        public int cap = 1,
            from = 1; // first: prices of the first few, from: the act in which it appears

        public double Cost(int n)
        {
            if (first != null)
            {
                if (n < first.Length)
                    return first[n];
                n -= first.Length;
            }
            return c0 * Math.Pow(growth, n) * Math.Pow(creep, n * (n - 1) * .5);
        }
    }

    /// <summary>Everything that has to be remembered between sessions and that the economy works with.</summary>
    public sealed class Progress
    {
        public int act = 1,
            naps,
            deeds,
            open = 1,
            waking; // open: the furthest course that can be reached. waking: how many courses the Wake-Up Call has come through
        public double bank,
            total,
            peak,
            winks,
            notions,
            high; // high: the most that was in the bank since the last snooze
        public Dictionary<string, int> level = new Dictionary<string, int>(); // item id -> bought levels
        public double[] best = new double[Grid.Zones]; // best time per course, 0 = never finished
        public int[] clears = new int[Grid.Zones];
        public HashSet<string> tickles = new HashSet<string>(),
            flags = new HashSet<string>(),
            abilities = new HashSet<string>(),
            asleep = new HashSet<string>();
        public double played,
            call; // call: best time of a complete Wake-Up Call
    }

    /// <summary>The rules of growth. No engine code in here, so the balance tool plays by exactly the same rules as the game.</summary>
    public sealed class Econ
    {
        public Progress p;
        public int warm; // the course that has just been run: its Reflexes earn double
        public readonly List<Item> items = new List<Item>();
        readonly Dictionary<string, Item> byId = new Dictionary<string, Item>();
        public const int Courses = 15;
        public const double WarmTime = 45,
            WarmGain = 2,
            BreathGain = .5,
            TickleGain = .25,
            LoudGain = 10;

        // All numbers were found by playing: tools/sim.sh econ. When a course has become faster or slower, tools/sim/Balance.cs says at its table of times what to do.
        // what one finish by hand pays before anything is bought   I  II   III    IV      V     VI      VII     VIII    IX      X     XI..XV standing up
        public static readonly double[] Base =
        {
            0,
            1,
            500,
            4.5e6,
            3.3e11,
            8e16,
            1.1e23,
            9.6e27,
            1.1e32,
            2.9e36,
            3.2e40,
            7.9e45,
            2.4e50,
            1e55,
            3e59,
            7.9e63,
        };

        // what the habits sold in its hall cost, for every tingle of that. Snoozes, toast and Calls multiply everything that comes in, so the later halls have to ask for more
        public static readonly double[] Dear = { 0, 1, 1, 1, 1, 1, 1.4, 1.6e4, 7.4e6, 5.5e8, 8.5e10, 3e13, 1.8e15, 8.8e17, 2.4e19, 1.5e21 };

        // the dearest button of every hall: an ability, the alarm, the way on, the last five minutes
        public static readonly double[] Way =
        {
            0,
            790,
            1.2e7,
            1.7e12,
            5.1e17,
            1.2e23,
            1.9e32,
            8.8e40,
            4.4e47,
            2.9e55,
            1.2e62,
            1.7e73,
            1.9e82,
            8.6e88,
            1.5e96,
            1.9e100,
        };

        // the habits of the halls I to V, of VI to X and of XI to XV. Three numbers each: the first price, how much dearer the next one is, and how much faster that grows from one to the next
        public static readonly double[][] Curve =
        {
            //             Firmer Step       Reflex             Deeper Groove    Quick Ones       Loud Ones
            new double[] { 9, 1.14, 1.001, 5, 1.63, 1 },
            new double[] { 1.2, 1.17, 1, 2, 1.27, 1.001, 9, 2.1, 1 },
            new double[] { 1.2, 1.15, 1.003, 1.8, 1.28, 1.002, 16, 2.6, 1, 60, 1.75, 1 },
            new double[] { 1.2, 1.16, 1.002, 1.5, 1.22, 1.001, 5, 2.5, 1, 6, 1.7, 1, 40, 1.4, 1 },
            new double[] { .9, 1.15, 1, 1.6, 1.18, 1.007, 5, 1.9, 1, 5, 1.35, 1.01, 7, 1.3, 1 },
            new double[] { .5, 1.25, 1.02, 2.5, 1.25, 1.014, 9, 3, 1.5, 6, 2, 1.2, 8, 2, 1.2 },
            new double[] { 1.2, 1.25, 1.015, 2.5, 1.25, 1.01, 9, 3, 1.3, 6, 2, 1.15, 8, 2, 1.15 },
        };

        // Deep Breath and Shudder, in finishes of the hall where they are sold, and how many times dearer the second Deep Breath is
        public static readonly double[] Breath =  { 0, 0, 120, 100, 0, 400 },
            Again =  { 0, 0, 23, 12, 0, 180 },
            Shudder =  { 0, 0, 0, 2.5e4, 2.6e5 };
        public static readonly string[] Roman =
        {
            "",
            "I",
            "II",
            "III",
            "IV",
            "V",
            "VI",
            "VII",
            "VIII",
            "IX",
            "X",
            "XI",
            "XII",
            "XIII",
            "XIV",
            "XV",
        };

        // ---- act 2
        public const double UnderCovers = 30; // how much more courses I to V pay once they are under the quilt
        public const double MaxWinks = 40,
            WinkEvery = 5,
            TeaGain = .35; // nobody has ever had more than forty
        public static readonly double[] NapGain = { 3, 30, 3, 30, 3, 30, 3, 30, 3, 30, 3, 30 }; // small, huge, small, huge
        public static readonly double[] NapNeed =
        {
            1e23,
            3.6e29,
            1.1e33,
            3e38,
            1.6e45,
            5.6e51,
            8.1e57,
            2e61,
            1.9e72,
            2.3e79,
            3.2e82,
            1.4e89,
        }; // the first one is as good as free: the first finish of VI always pays more than that
        public static readonly double[] Toast =
        {
            5,
            5,
            5,
            5,
            5,
            5,
            5,
            5,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
        }; // eight slices belong to breakfast. After that every full night of winks buys one more, so that winks are never in vain and nobody who is slow stands before a door for ever

        // the tin: prices in notions, and which part of the newest course's worth an old course gets. Its hall is cheap by then, its crowd is there already and a short course comes round more often, so a part is plenty
        public static readonly double[] TinPrice = { 0, 1.4e3, 3.1e3, 6.9e3, 1e4, 2.2e4, 2.7e4, 2.8e4, 5.5e4, 6.2e4 };
        public static readonly double[] Sewn = { 0, 1, .2, .2, .04, .05, .04, .1, .2, .2 };

        // ---- act 3: the crowd hangs on the minute hand and holds it back
        public const double CallBase = 15,
            CallPerReflex = .04,
            CallPerWaking = 10,
            FiveMinutes = 300;

        public Econ(Progress p)
        {
            this.p = p;
            Build();
        }

        Item Add(Item i)
        {
            items.Add(i);
            byId[i.id] = i;
            return i;
        }

        public Item Find(string id) => byId.TryGetValue(id, out var i) ? i : null;

        public int Lv(string id) => p.level.TryGetValue(id, out int v) ? v : 0;

        public bool Has(string ability) => p.abilities.Contains(ability);

        void Build()
        {
            for (int z = 1; z <= Courses; z++)
            {
                double b = Base[z] * Dear[z];
                var c = Curve[
                    z <= 5 ? z - 1
                    : z <= 10 ? 5
                    : 6
                ];
                Add(
                    new Item
                    {
                        id = "step" + z,
                        name = "Firmer Step",
                        zone = z,
                        stat = Stat.Step,
                        first = z == 1 ? new double[] { 1, 2, 3, 4, 5, 6, 7, 8 } : null,
                        c0 = b * c[0],
                        growth = c[1],
                        creep = c[2],
                        cap = z == 1 ? 40 : 50,
                    }
                );
                Add(
                    new Item
                    {
                        id = "reflex" + z,
                        name = "Reflex",
                        zone = z,
                        stat = Stat.Reflex,
                        c0 = b * c[3],
                        growth = c[4],
                        creep = c[5],
                        cap = z == 1 ? 40 : 45,
                    }
                );
                if (z >= 2)
                    Add(
                        new Item
                        {
                            id = "groove" + z,
                            name = "Deeper Groove",
                            zone = z,
                            stat = Stat.Groove,
                            c0 = b * c[6],
                            growth = c[7],
                            creep = c[8],
                            cap = 10,
                        }
                    );
                if (z >= 3)
                    Add(
                        new Item
                        {
                            id = "quick" + z,
                            name = "Quick Ones",
                            zone = z,
                            stat = Stat.Quick,
                            c0 = b * c[9],
                            growth = c[10],
                            creep = c[11],
                            cap = 20,
                        }
                    );
                if (z >= 4)
                    Add(
                        new Item
                        {
                            id = "loud" + z,
                            name = "Loud Ones",
                            zone = z,
                            stat = Stat.Loud,
                            c0 = b * c[12],
                            growth = c[13],
                            creep = c[14],
                            cap = 20,
                        }
                    );
            }
            foreach (int z in new[] { 2, 3, 5 })
                Add(
                    new Item
                    {
                        id = "breath" + z,
                        name = "Deep Breath",
                        zone = z,
                        stat = Stat.Breath,
                        c0 = Base[z] * Breath[z],
                        growth = Again[z],
                        cap = 2,
                    }
                );
            Ability("line", "Underline", 1);
            Ability("lean", "Italic", 2);
            Ability("bold", "Bold", 3);
            Ability("rewind", "Second Thought", 4);
            Add(
                new Item
                {
                    id = "alarm",
                    name = "Wake Up",
                    zone = 5,
                    stat = Stat.Alarm,
                    c0 = Way[5],
                }
            );
            Add(
                new Item
                {
                    id = "shudder3",
                    name = "Shudder",
                    zone = 3,
                    stat = Stat.Shudder,
                    c0 = Base[3] * Shudder[3],
                }
            );
            Add(
                new Item
                {
                    id = "shudder4",
                    name = "Shudder",
                    zone = 4,
                    stat = Stat.Shudder,
                    c0 = Base[4] * Shudder[4],
                }
            );

            // act 2: the crowd lifts the quilt off the way ahead
            for (int z = 6; z < 10; z++)
                Add(
                    new Item
                    {
                        id = "next" + z,
                        name = "Lift the Quilt",
                        zone = z,
                        stat = Stat.Next,
                        c0 = Way[z],
                        from = 2,
                    }
                );
            Ability("turn", "Upside Down", 10);
            Find("turn").from = 2;
            Add(
                new Item
                {
                    id = "snooze",
                    name = "Snooze",
                    zone = 6,
                    stat = Stat.Snooze,
                    cap = NapNeed.Length,
                    from = 2,
                }
            );

            // the dream: breakfast, paid in winks
            Dream("jam", "Jam", 1);
            Dream(
                "toast",
                "Toast",
                3,
                18,
                24,
                28,
                30,
                32,
                34,
                36,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40,
                40
            );
            Dream("butter", "Butter", 4, 16, 22, 26, 28);
            Dream("egg", "A Soft Egg", 6, 26, 32);
            Dream("tea", "Tea", 8, 26);
            Dream("pancakes", "Pancakes", 12, 28, 34);
            Dream("honey", "Honey", 14, 26, 30, 32);
            Dream("spoon", "The Good Spoon", 10);
            Dream("milk", "Warm Milk", 5);
            Dream("daydream", "Daydreams", 18, 30);
            Dream("cloche", "Under the Dome", 40);

            // the tin: things to sew onto old courses, paid in notions
            string[] sew =
            {
                "",
                "A Tape Measure",
                "Red Wool",
                "A Spare Spring",
                "Strong Thread",
                "A Big Button",
                "A Safety Pin",
                "A Thimble",
                "A Full Bobbin",
                "A Crochet Hook",
            };
            for (int z = 1; z <= 9; z++)
                Add(
                    new Item
                    {
                        id = "tin" + z,
                        name = sew[z],
                        zone = z,
                        stat = Stat.Tin,
                        coin = Coin.Notions,
                        c0 = TinPrice[z],
                        from = 2,
                    }
                );

            // act 3: standing up
            for (int z = 11; z < Courses; z++)
                Add(
                    new Item
                    {
                        id = "next" + z,
                        name = "One Step Up",
                        zone = z,
                        stat = Stat.Next,
                        c0 = Way[z],
                        from = 3,
                    }
                );
            Add(
                new Item
                {
                    id = "five",
                    name = "Five More Minutes",
                    zone = 15,
                    stat = Stat.Call,
                    c0 = Way[15],
                    from = 3,
                }
            );
        }

        void Ability(string id, string name, int zone) =>
            Add(
                new Item
                {
                    id = id,
                    name = name,
                    ability = id,
                    zone = zone,
                    stat = Stat.Ability,
                    c0 = Way[zone],
                }
            );

        void Dream(string id, string name, params double[] prices) =>
            Add(
                new Item
                {
                    id = id,
                    name = name,
                    stat = Stat.Dream,
                    coin = Coin.Winks,
                    first = prices,
                    cap = prices.Length,
                    from = 2,
                }
            );

        // ---------------------------------------------------------------- what things are worth

        static string[] Ids(string a)
        {
            var o = new string[Courses + 1];
            for (int i = 0; i < o.Length; i++)
                o[i] = a + i;
            return o;
        } // made once, so that asking for the income never allocates

        static readonly string[] step = Ids("step"),
            reflex = Ids("reflex"),
            groove = Ids("groove"),
            quick = Ids("quick"),
            loud = Ids("loud"),
            tin = Ids("tin"),
            sewn = Ids("sewn"),
            breath = Ids("breath"),
            course = Ids("c");
        static readonly int[] breaths = { 2, 3, 5 };

        /// <summary>What multiplies every tingle, everywhere.</summary>
        public double Global()
        {
            double g = 1;
            foreach (int z in breaths)
                g += BreathGain * Lv(breath[z]);
            g += TickleGain * p.tickles.Count;
            for (int n = 0; n < p.naps && n < NapGain.Length; n++)
                g *= NapGain[n];
            for (int n = 0, t = Lv("toast"); n < t; n++)
                g *= Toast[n];
            if (Lv("cloche") > 0)
                g *= 25;
            for (int n = 0; n < p.waking; n++)
                g *= 5;
            return g;
        }

        /// <summary>The worth of a course before levels. A Shudder lifts everything that came before to the worth of the course it was bought in; something from the tin lifts one old course to a part of the worth of the newest one that had been finished when it was bought (level["sewn3"] = 8: III counts like a part of VIII), or of the next one if it was bought too early for that.</summary>
        public double Worth(int z)
        {
            int top = Lv(sewn[z]);
            if (top == 0 && Lv(tin[z]) > 0)
                for (int n = Courses; n > z; n--)
                    if (p.best[n] > 0)
                        top = n;
            if (top > 0)
                return Base[top] * Sewn[z] * (top <= 5 ? UnderCovers : 1);
            double b =
                z < 4 && Lv("shudder4") > 0 ? Base[4]
                : z < 3 && Lv("shudder3") > 0 ? Base[3]
                : Base[z];
            return z <= 5 && p.act >= 2 ? b * UnderCovers : b;
        }

        /// <summary>What finishing course z by hand pays.</summary>
        public double Pay(int z) => Worth(z) * (1 + Lv(step[z])) * Global();

        /// <summary>What one ordinary Reflex brings home each time.</summary>
        public double Bring(int z)
        {
            double v = Pay(z) * Share(z);
            return v < 1 ? 1 : v;
        }

        public bool Asleep(int z) => p.asleep.Contains(course[z]);

        public int Reflexes(int z) => p.best[z] <= 0 || Asleep(z) ? 0 : Lv(reflex[z]) + (p.act >= 2 ? 5 * Lv("butter") : 0);

        public double Share(int z) => .1 * (1 + Lv(groove[z]));

        public double QuickPart(int z) => Math.Min(1, .05 * Lv(quick[z]));

        public double LoudPart(int z) => Math.Min(1, .05 * Lv(loud[z]));

        public int Quick(int z) => Part(Reflexes(z), QuickPart(z));

        public int Loud(int z) => Part(Reflexes(z), LoudPart(z));

        /// <summary>Daydreamers bring an idea instead of tingles.</summary>
        public int Dreamers(int z) => p.act < 2 ? 0 : Part(Reflexes(z), .1 * Lv("daydream"));

        static double Some(int n, double share) => share <= 0 ? 0 : Math.Max(1, n * share);

        static int Part(int n, double share) => share <= 0 || n == 0 ? 0 : Math.Max(1, (int)Math.Round(n * share));

        /// <summary>Honey: the crowd has had breakfast and runs faster than you did.</summary>
        public double Pace => 1 + .25 * Lv("honey");
        public double Warmth => WarmGain * Math.Pow(2, Lv("egg"));

        bool Warm(int z) => z == warm && (z > 1 || p.act >= 2);

        /// <summary>Tingles per second from the crowd of course z.</summary>
        public double Rate(int z)
        {
            int n = Reflexes(z);
            if (n == 0)
                return 0;
            double q = QuickPart(z); // in shares, not in whole Reflexes: one more of them must never make a crowd poorer
            return (n + Some(n, q) + (LoudGain - 1) * Some(n, LoudPart(z)) * (1 + q))
                * (1 - .1 * Lv("daydream"))
                * Bring(z)
                / p.best[z]
                * Pace
                * (Warm(z) ? Warmth : 1);
        }

        public double Rate()
        {
            double r = 0;
            for (int z = 1; z <= Courses; z++)
                r += Rate(z);
            return r;
        }

        public double NotionRate()
        {
            double r = 0;
            for (int z = 1; z <= Courses; z++)
                if (p.best[z] > 0)
                    r += Dreamers(z) / p.best[z] * Pace;
            return r;
        }

        public double WinkRate => p.naps == 0 ? 0 : (1 + TeaGain * Lv("tea")) / WinkEvery;

        public int Crowd()
        {
            int n = 0;
            for (int z = 1; z <= Courses; z++)
                n += Reflexes(z);
            return n;
        }

        /// <summary>Seconds on the clock at the start of a Wake-Up Call.</summary>
        public double CallTime =>
            CallBase + Math.Floor(Crowd() * CallPerReflex) + CallPerWaking * p.waking + (Lv("five") > 0 ? FiveMinutes : 0);
        public double AwayShare => Lv("milk") > 0 ? 1 : .5;
        public double AwayHours => Lv("milk") > 0 ? 24 : 8;

        // ---------------------------------------------------------------- buying

        public int Cap(Item i) => i.cap + (i.stat == Stat.Reflex ? 15 * Lv("pancakes") : 0);

        public bool Shown(Item i) => p.act >= i.from && !(i.ability.Length > 0 && Has(i.ability));

        public bool Maxed(Item i) => Lv(i.id) >= Cap(i) || i.ability.Length > 0 && Has(i.ability);

        public double Price(Item i) =>
            i.stat == Stat.Snooze ? NapNeed[Math.Min(p.naps, NapNeed.Length - 1)] : Math.Ceiling(i.Cost(Lv(i.id)) - 1e-9);

        public double Purse(Item i) =>
            i.coin == Coin.Winks ? p.winks
            : i.coin == Coin.Notions ? p.notions
            : i.stat == Stat.Snooze ? p.high
            : p.bank;

        public bool CanBuy(Item i) => !Maxed(i) && p.act >= i.from && Purse(i) >= Price(i);

        public bool Buy(Item i)
        {
            if (!CanBuy(i))
                return false;
            double c = Price(i);
            if (i.stat == Stat.Snooze)
            {
                Nap();
                return true;
            }
            if (i.coin == Coin.Winks)
                p.winks -= c;
            else if (i.coin == Coin.Notions)
                p.notions -= c;
            else
                p.bank -= c;
            p.level[i.id] = Lv(i.id) + 1;
            if (i.ability.Length > 0)
                p.abilities.Add(i.ability);
            if (i.stat == Stat.Tin)
                for (int z = i.zone + 1; z <= Courses; z++)
                    if (p.best[z] > 0)
                        p.level[sewn[i.zone]] = z;
            if (i.stat == Stat.Next || i.stat == Stat.Ability)
                p.open = Math.Max(p.open, i.zone + 1);
            return true;
        }

        public void Earn(double v)
        {
            p.bank += v;
            p.total += v;
            if (p.bank > p.peak)
                p.peak = p.bank;
            if (p.bank > p.high)
                p.high = p.bank;
        }

        /// <summary>Time passing: winks gather, up to forty.</summary>
        public void Pass(double dt)
        {
            if (p.winks < MaxWinks)
                p.winks = Math.Min(MaxWinks, p.winks + WinkRate * dt);
        }

        // ---------------------------------------------------------------- turning over

        static bool Habit(Stat s) => s == Stat.Step || s == Stat.Groove || s == Stat.Quick || s == Stat.Loud || s == Stat.Shudder;

        void Drop(Func<Item, bool> which)
        {
            foreach (var i in items)
                if (which(i))
                    p.level.Remove(i.id);
        }

        /// <summary>The alarm has been snoozed: the quilt comes down, everything that was only a habit is forgotten and the whole crowd falls asleep. You owe it some sleep, too.</summary>
        public void Cover()
        {
            p.act = 2;
            Drop(i => Habit(i.stat));
            for (int z = 1; z <= 5; z++)
                p.asleep.Add(course[z]);
            p.open = 1;
            warm = 0;
            p.high = 0;
            p.bank = -3 * Pay(1);
        }

        /// <summary>A snooze on purpose: the bank and the shops start again, everything pays much more afterwards.</summary>
        public void Nap()
        {
            bool keep = Lv("spoon") > 0;
            Drop(i => Habit(i.stat) || i.stat == Stat.Reflex && !keep);
            p.naps++;
            p.level["snooze"] = p.naps;
            p.bank = 0;
            p.high = 0;
            warm = 0;
        }

        /// <summary>Finishing a course by hand wakes its crowd and, under the quilt, opens the way on.</summary>
        public bool Rouse(int z)
        {
            if (!p.asleep.Remove(course[z]))
                return false;
            if (z < 5 || z == 5)
                p.open = Math.Max(p.open, z + 1);
            return true;
        }

        /// <summary>Seconds until a purchase has earned its price back, or minus the number of finishes by hand when nobody repeats your run yet.</summary>
        public double Payback(Item i)
        {
            if (i.coin != Coin.Tingles || i.stat == Stat.Snooze)
                return 0;
            double c = Price(i),
                before = Rate(),
                pay = i.zone > 0 ? Pay(i.zone) : 0;
            p.level[i.id] = Lv(i.id) + 1;
            double gain = Rate() - before,
                more = i.zone > 0 ? Pay(i.zone) - pay : 0;
            if (p.level[i.id] == 1)
                p.level.Remove(i.id);
            else
                p.level[i.id]--;
            if (gain > 0)
                return c / gain;
            return more > 0 ? -Math.Ceiling(c / more) : 0;
        }
    }
}

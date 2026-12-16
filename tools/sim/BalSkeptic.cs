using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Hills.Core;

namespace Hills.Sim
{
    /// <summary>One way of playing, sensible or not.</summary>
    sealed class Quirk
    {
        public string name;
        public double pace = 1.3,
            first = 2.7,
            wander = .25,
            quit,
            save = 75; // a lap he knows and a first visit against the solver's time; seconds of doing nothing per second of running; part of his runs that he gives up; stops buying small things when the door is this many seconds away
        public string buy = "best",
            run = "new",
            nap = "soon",
            eat = "cheap",
            call = "try";
        public bool tours = true,
            sews = true;
        public Func<Item, bool> shuns = i => false; // visits old halls; what he never buys
        public Func<int, bool> skips = k => false; // which snoozes he leaves out for as long as he gets on without them
        public double sleepAt = -1; // goes to bed at this minute and comes back ten hours later
        public int most = 999,
            crowd = 999; // at most so many of one thing, at most so many Reflexes in one hall

        public Quirk Copy() => (Quirk)MemberwiseClone();
    }

    /// <summary>
    /// A second, simpler player, written to doubt the first one (BalPlayer.cs): other lap times, other habits, and strategies that nobody should use but somebody will. It only asks whether the game survives them.
    ///   econ --sceptic            all strategies: when they get where, and the longest stretch in which nothing happens at all
    ///   econ --sceptic --who idle     one of them as a diary
    ///   econ --sceptic --without      the same player without one thing after the other: what is missed, what is a trap (--without dream: only what is on the breakfast table)
    ///   econ --sceptic --numbers      prices, debts and clocks at the odd moments
    /// --dull says where nothing happens for a long time, --laps where the laps go, --n 48 plays that many games. Some of them (the table "limits") are also part of econ --check.
    /// </summary>
    sealed class Sceptic
    {
        sealed class Dull
        {
            public double s,
                t,
                door;
            public int act,
                cur;
            public string until;
        }

        readonly Quirk q;
        readonly Random r;
        readonly bool talk;
        public readonly Progress p = new Progress();
        public readonly Econ e;
        public double t;
        public readonly Dictionary<string, double> at = new Dictionary<string, double>();
        readonly List<Dull> dull = new List<Dull>();
        public readonly double[] loose = new double[4]; // loose: seconds with forty winks and nothing left to eat
        readonly Item[] door = new Item[Econ.Courses + 1];
        readonly List<Item>[] shop = new List<Item>[Econ.Courses + 1];
        readonly Item snooze;
        readonly List<Item> table = new List<Item>();
        readonly double[] extra = new double[Econ.Courses + 1],
            known = new double[Econ.Courses + 1];
        int cur = 1,
            here = 1,
            lastZ,
            calls;
        double warmTill,
            rate,
            notion,
            last,
            lastCall = -1e9,
            lastTour,
            bought;
        bool stale = true,
            over,
            slept;
        Item goal;
        string lastWhat = "";
        int lastAct = 3;
        public readonly double[] earns = new double[13],
            buys = new double[13],
            back = new double[13];
        double napT = -1,
            napRate;
        public readonly int[] runs = new int[Econ.Courses + 1],
            late = new int[Econ.Courses + 1];
        public int Laps,
            Buys,
            Records;

        public double Worst(int act) => dull.Where(d => d.act == act).Select(d => d.s).DefaultIfEmpty(0).Max();

        public int Calls => calls;

        public Sceptic(Quirk q, int seed, bool talk = false)
        {
            this.q = q;
            this.talk = talk;
            r = new Random(seed * 6007 + 3);
            e = new Econ(p);
            for (int z = 0; z < shop.Length; z++)
                shop[z] = new List<Item>();
            foreach (var i in e.items)
            {
                if (i.stat == Stat.Ability || i.stat == Stat.Alarm || i.stat == Stat.Next || i.stat == Stat.Call)
                    door[i.zone] = i;
                else if (i.stat == Stat.Snooze)
                    snooze = i;
                else if (i.stat == Stat.Dream)
                {
                    if (!q.shuns(i))
                        table.Add(i);
                }
                else if (i.stat != Stat.Tin && !q.shuns(i))
                    shop[i.zone].Add(i);
            }
        }

        double Roll(double a, double b) => a + (b - a) * r.NextDouble();

        bool Maybe(double c) => r.NextDouble() < c;

        // ---------------------------------------------------------------- time passes

        void Pass(double dt)
        {
            while (dt > 1e-9)
            {
                double s = Math.Min(dt, 3);
                if (e.warm != 0)
                {
                    double left = warmTill - t;
                    if (left <= 1e-9)
                    {
                        e.warm = 0;
                        stale = true;
                        continue;
                    }
                    s = Math.Min(s, left);
                }
                if (stale)
                {
                    rate = e.Rate();
                    notion = e.NotionRate();
                    stale = false;
                    if (double.IsNaN(rate) || double.IsInfinity(rate) || rate < 0)
                        throw new Exception("the income is " + rate);
                }
                e.Earn(rate * s);
                if (p.naps > 0)
                {
                    if (earns[p.naps] == 0 && p.bank > 0)
                        earns[p.naps] = t - napT;
                    if (back[p.naps] == 0 && rate >= napRate)
                        back[p.naps] = t - napT;
                }
                e.Pass(s);
                p.notions += notion * s;
                t += s;
                dt -= s;
                if (p.naps > 0 && p.winks >= Econ.MaxWinks - 1e-6 && table.All(i => e.Maxed(i)))
                    loose[p.act] += s;
                Sizes();
            }
        }

        void Sizes()
        {
            while (p.deeds < Balance.Deeds && (p.deeds == 0 ? p.total : p.peak) >= Balance.DeedAt(p.deeds))
                New("size " + p.deeds++);
        }

        /// <summary>Something has happened: a purchase that counts, a record, something new.</summary>
        void Event(string what)
        {
            double s = t - last;
            if (s > 20)
                dull.Add(
                    new Dull
                    {
                        s = s,
                        t = t,
                        act = p.act,
                        cur = cur,
                        until = lastWhat + " .. " + what,
                        door = Dearest != null ? Away(Dearest) : -1,
                    }
                );
            last = t;
            lastWhat = what;
        }

        void New(string id, string note = "")
        {
            if (at.ContainsKey(id))
                return;
            at[id] = t;
            Event(id);
            Say(id, note);
        }

        void Say(string id, string note = "")
        {
            if (talk)
                Console.WriteLine(
                    $"{(int)t / 60, 4}:{(int)t % 60:00}  {id, -26} {Num.Text(p.bank), 10} {Num.Text(e.Rate()), 10}/s  crowd {e.Crowd(), 4}  winks {p.winks, 4:0}  notions {p.notions, 7:0}  {note}"
                );
        }

        // ---------------------------------------------------------------- running

        double Good(int z) => Math.Max(.45, Balance.Good(z, Math.Min(p.abilities.Count, p.act >= 3 ? 5 : 4), Balance.Risen(z, p.deeds)));

        double Lasts(int z) => Good(z) * q.pace * (1 + extra[z]) * 1.04;

        void Go(int z)
        {
            if (here == z)
                return;
            Pass(here == 0 || z == 0 || p.best[6] > 0 ? 4 : 7.5 * Math.Abs(here - z));
            here = z;
        }

        void Lap(int z)
        {
            Go(z);
            double good = Good(z);
            bool first = p.best[z] <= 0;
            if (known[z] == 0)
                extra[z] = z == 1 ? .6 : q.first - 1;
            else if (good < known[z] * .97)
                extra[z] = Math.Max(extra[z], .4);
            known[z] = good;
            double T = Lasts(z) / 1.04 * Roll(.97, 1.11);
            if (Maybe(q.quit))
            {
                Pass(T * Roll(.2, .9) + 1);
                extra[z] *= .75;
                return;
            }
            Pass(T);
            Finish(z, T, first);
            extra[z] *= first ? .4 : .5;
            lastZ = z;
            Laps++;
            runs[z]++;
            if (p.act == 3)
                late[z]++;
            Pass(1.6 + T * q.wander * Roll(0, 2));
        }

        void Finish(int z, double T, bool first)
        {
            double pay = e.Pay(z);
            p.clears[z]++;
            e.warm = z;
            warmTill = t + Econ.WarmTime;
            e.Earn(pay);
            stale = true;
            if (e.Rouse(z))
                New("woken " + Econ.Roman[z]);
            if (first || T < p.best[z] - .0005)
            {
                p.best[z] = T;
                int n = e.Reflexes(z);
                if (first)
                    New("first " + Econ.Roman[z], "in " + T.ToString("0.0") + " s, pays " + Num.Text(pay));
                else
                {
                    e.Earn(e.Bring(z) * (n + e.Loud(z) * (Econ.LoudGain - 1)));
                    Records++;
                    Event("record on " + Econ.Roman[z]);
                }
            }
            Sizes();
            if (z >= 2 && !p.tickles.Contains("t" + z) && Maybe(p.abilities.Count >= Math.Min(z, 4) ? .1 : .01))
            {
                Pass(6);
                p.tickles.Add("t" + z);
                stale = true;
                New("tickle " + Econ.Roman[z]);
            }
        }

        // ---------------------------------------------------------------- shops

        Item Dearest
        {
            get
            {
                var d = door[cur];
                return d != null && e.Shown(d) && !e.Maxed(d) ? d : null;
            }
        }
        double Income => e.Rate() + (q.run == "idle" || p.best[cur] <= 0 ? 0 : e.Pay(cur) / (Lasts(cur) * (1 + q.wander) + 2));

        double Away(Item i) => Math.Max(0, (e.Price(i) - e.Purse(i)) / Math.Max(Income, 1e-9));

        double Gain(Item i, out double share)
        {
            int n = e.Lv(i.id),
                z = i.zone;
            double was = e.Rate() + Hand(z);
            p.level[i.id] = n + 1;
            double g = e.Rate() + Hand(z) - was;
            if (n == 0)
                p.level.Remove(i.id);
            else
                p.level[i.id] = n;
            share = was > 0 ? g / was : 1;
            return g;
        }

        double Hand(int z) => q.run == "idle" ? 0 : e.Pay(z) / (Lasts(z) + 2);

        double Pays(Item i)
        {
            if (q.buy == "key")
            {
                if (i.stat == Stat.Breath || i.stat == Stat.Shudder)
                    return 0;
                double v = e.Payback(i);
                return v < 0 ? -v * 3
                    : v == 0 ? 1e18
                    : v;
            }
            double g = Gain(i, out _);
            return g > 0 ? e.Price(i) / g : 1e18;
        }

        Item Pick(int z, double limit)
        {
            Item b = null;
            double bv = double.MaxValue;
            foreach (var i in shop[z])
                if (e.Shown(i) && e.CanBuy(i) && e.Lv(i.id) < (i.stat == Stat.Reflex ? Math.Min(q.crowd, q.most) : q.most))
                {
                    double v;
                    switch (q.buy)
                    {
                        case "cheap":
                            v = e.Price(i);
                            break;
                        case "dear":
                            v = 1 / e.Price(i);
                            break;
                        case "any":
                            v = r.NextDouble();
                            break;
                        case "crowd":
                            v =
                                i.stat == Stat.Reflex ? 0
                                : i.stat == Stat.Quick ? 1
                                : i.stat == Stat.Loud ? 2
                                : 3;
                            break;
                        default:
                            v = i.stat == Stat.Shudder ? 0 : Pays(i);
                            if (v > limit || v > 1e17)
                                continue;
                            break;
                    }
                    if (v < bv)
                    {
                        bv = v;
                        b = i;
                    }
                }
            return b;
        }

        bool Shop(int z)
        {
            bool any = false;
            Item was = null;
            int held = 0,
                guard = 0;
            var d = Dearest;
            while (guard++ < 500)
            {
                if (z == cur && d != null && e.CanBuy(d) && p.best[cur] > 0 && q.buy != "cheap")
                    break;
                double limit =
                    d != null && Away(d) < q.save ? 20
                    : q.buy == "key" ? 1e16
                    : 900;
                var i = Pick(z, limit);
                if (i == null)
                    break;
                if (z == cur && d != null && q.buy == "cheap" && e.CanBuy(d) && e.Price(d) < e.Price(i))
                    break;
                Go(z);
                if (i != was)
                {
                    Pass(q.buy == "key" ? .06 : .8);
                    held = 0;
                    was = i;
                }
                else
                    Pass(q.buy == "key" ? .055 : Math.Max(.035, .34 * Math.Pow(.86, held++)));
                if (!e.CanBuy(i))
                    continue;
                Gain(i, out double share);
                double before = e.Rate();
                e.Buy(i);
                if (e.Lv("jam") > 0 && i.cap > 1)
                    for (int n = 0; n < 99 && e.Buy(i); n++) { }
                stale = true;
                Buys++;
                any = true;
                bought = t;
                if (p.naps > 0 && buys[p.naps] == 0)
                    buys[p.naps] = t - napT;
                if (e.Lv(i.id) == 1)
                    New(i.name + " " + Econ.Roman[z]);
                else if (share > .01)
                    Event(i.name + " " + Econ.Roman[z]);
            }
            return any;
        }

        /// <summary>Old halls: is there anything that pays back soon?</summary>
        void Tour()
        {
            if (!q.tours || t - lastTour < 25)
                return;
            lastTour = t;
            var d = Dearest;
            if (d != null && Away(d) < 12)
                return;
            string was = q.buy;
            if (was == "cheap")
                q.buy = "best";
            for (int z = cur - 1; z >= 1; z--)
                if (p.best[z] > 0 && !e.Asleep(z))
                {
                    var i = Pick(z, was == "key" ? 60 : 30);
                    if (
                        i != null
                        && Gain(i, out double g) > 0
                        && (g > .01 || Pays(i) < 6 && e.Rate(z) < Income * 50 && e.Pay(z) * 30 > Income)
                    )
                    {
                        double s = q.save;
                        q.save = 1e9;
                        if (was != "best")
                            q.buy = "best";
                        Shop(z);
                        q.save = s;
                        q.buy = was;
                    }
                }
            q.buy = was;
        }

        // ---------------------------------------------------------------- doors, snoozes, breakfast, the tin, the Call

        void Open(Item d)
        {
            Go(cur);
            Pass(1.5);
            double cost = e.Price(d) / Math.Max(1e-9, Income);
            e.Buy(d);
            stale = true;
            Buys++;
            New(d.name + (d.stat == Stat.Next ? " " + Econ.Roman[cur] : ""), "cost " + Num.Seconds(cost) + " of income");
            if (d.stat == Stat.Alarm)
            {
                Pass(17);
                e.Cover();
                stale = true;
                cur = here = 1;
                New("under the covers");
                if (lastAct < 2)
                {
                    over = true;
                    return;
                }
                Pass(2.7);
                for (int z = 1; z <= 5; z++)
                    extra[z] = .8;
                return;
            }
            if (d.stat == Stat.Call)
            {
                p.bank = 0;
                return;
            }
            if (d.id == "turn")
            {
                Pass(55);
                e.Rise();
                stale = true;
                New("act 3");
                if (lastAct < 3)
                {
                    over = true;
                    return;
                }
            }
            cur++;
            Go(cur);
            if (cur > 1)
                Pass(12);
        }

        bool Nappy()
        {
            if (p.act < 2 || p.best[6] <= 0 || q.nap == "never" || !e.CanBuy(snooze))
                return false;
            int k = p.naps;
            double off = Dearest != null ? Away(Dearest) : 1e9;
            if (q.skips(k + 1) && off < 600)
                return false;
            switch (q.nap)
            {
                case "now":
                    return true;
                case "late":
                    return off > 300;
                case "door":
                    return p.best[cur] <= 0 || off > 600;
                default:
                    return off > (Econ.NapGain[k] >= 10 ? 15 : 45);
            }
        }

        void Nap()
        {
            Go(6);
            Pass(2);
            double was = e.Rate(),
                bank = p.bank;
            e.Buy(snooze);
            stale = true;
            napT = t;
            napRate = was;
            New("snooze " + p.naps, "×" + Econ.NapGain[p.naps - 1] + ", gave up " + Num.Text(bank) + " and " + Num.Text(was) + "/s");
            Pass(4);
            Eat();
            Go(cur);
            Shop(cur);
            lastTour = 0;
            Tour();
            if (p.best[1] > 0 && e.Rate() <= 0 && !Enumerable.Range(1, cur).Any(z => p.best[z] > 0 && shop[z].Any(e.CanBuy)))
            {
                Lap(cur > 1 && p.best[cur] <= 0 ? cur - 1 : cur);
            }
        }

        Item Wish()
        {
            var l = table.Where(i => !e.Maxed(i)).ToList();
            if (l.Count == 0 || q.eat == "never")
                return null;
            double V(Item i)
            {
                double c = e.Price(i);
                switch (q.eat)
                {
                    case "toast":
                        return i.id == "toast" ? -1
                            : i.id == "cloche" ? 0
                            : c;
                    case "dear":
                        return -c;
                    case "any":
                        return r.NextDouble();
                    case "useful":
                        return c / Balance.Appeal(i, e.Lv(i.id));
                    default:
                        return c - (i.id == "cloche" ? .5 : 0);
                }
            }
            return l.OrderBy(V).First();
        }

        bool Hungry()
        {
            goal ??= Wish();
            return p.naps > 0 && goal != null && p.winks >= e.Price(goal);
        }

        void Eat()
        {
            Go(0);
            Pass(1);
            for (int n = 0; n < 12; n++)
            {
                goal ??= Wish();
                if (goal == null || !e.CanBuy(goal))
                    break;
                Pass(2);
                e.Buy(goal);
                stale = true;
                int k = e.Lv(goal.id);
                New("dream " + goal.name + (k > 1 ? " " + k : ""));
                goal = null;
            }
        }

        Item Sewable()
        {
            if (!q.sews)
                return null;
            Item b = null;
            for (int z = 1; z < cur && z <= 9; z++)
            {
                var i = e.Find("tin" + z);
                if (!e.Maxed(i) && p.best[z] > 0 && e.CanBuy(i) && (b == null || e.Price(i) < e.Price(b)))
                    b = i;
            }
            return b;
        }

        double Speed => q.pace * (1.12 + .25 * Math.Pow(.5, calls));

        int Reach(double f, double budget, double noise)
        {
            double used = 0;
            for (int z = 1; z <= 10; z++)
            {
                used +=
                    Balance.Good(z, Math.Min(z - 1, 4), Balance.Risen(z, p.deeds)) * f * (1 + noise * Roll(-.6, 1.2)) + Balance.CallWalk;
                if (used > budget)
                    return z - 1;
                if (z > p.waking && z < 10)
                    budget += Econ.CallPerWaking;
            }
            return 10;
        }

        bool Calling()
        {
            if (p.act < 3)
                return false;
            if (e.Lv("five") > 0)
                return t - lastCall > 5;
            if (q.call == "never" || p.best[11] <= 0 || t - lastCall < 60)
                return false;
            if (calls == 0)
                return t - at["act 3"] > 120;
            int n = Reach(Speed, e.CallTime, 0);
            return n > p.waking && (n >= Math.Min(10, p.waking + 2) || t - lastCall > 150);
        }

        void Call()
        {
            Go(1);
            Pass(2);
            double had = e.CallTime;
            calls++;
            int n = Reach(Speed, had, .1),
                was = p.waking;
            for (int z = 1; z <= Math.Min(10, n + 1); z++)
            {
                Pass(Balance.Good(z, Math.Min(z - 1, 4), Balance.Risen(z, p.deeds)) * Speed + Balance.CallWalk);
                if (z <= n && z > p.waking)
                {
                    p.waking = z;
                    stale = true;
                    New("Call reaches " + Econ.Roman[z]);
                }
            }
            Pass(4);
            lastCall = t;
            here = 1;
            Event("call");
            Say("call " + calls, "had " + had.ToString("0") + " s, came through " + n);
            if (n == 10)
            {
                New("GET UP");
                over = true;
            }
        }

        // ---------------------------------------------------------------- a whole game

        public Sceptic Play(double hours = 12)
        {
            int still = 0;
            double then = -1;
            while (!over && t < hours * 3600)
            {
                Step();
                if (t == then)
                {
                    if (++still > 50)
                        throw new Exception("time stands still");
                }
                else
                    still = 0;
                then = t;
            }
            return this;
        }

        void Step()
        {
            if (q.sleepAt > 0 && !slept && t > q.sleepAt * 60)
            {
                slept = true;
                double part = Math.Min(36000, e.AwayHours * 3600),
                    v = e.Rate() * (60 + (part - 60) * e.AwayShare);
                e.Pass(36000);
                e.Earn(v);
                Sizes();
                New("good morning", "+" + Num.Text(v));
                lastTour = 0;
            }
            if (p.act == 2 && cur <= 5)
            {
                while (e.Asleep(cur))
                    Lap(cur);
                Shop(cur);
                cur++;
                return;
            }
            var d = Dearest;
            if (
                d != null
                && e.CanBuy(d)
                && (p.best[cur] > 0 || q.run == "idle" && d.stat == Stat.Next && p.best[cur] > 0)
                && (q.buy != "cheap" || !shop[cur].Any(i => !e.Maxed(i) && e.Price(i) < e.Price(d)))
            )
            {
                Open(d);
                return;
            }
            if (Nappy())
            {
                Nap();
                return;
            }
            if (Calling())
            {
                Call();
                return;
            }
            if (Hungry() && (d == null || Away(d) > 15))
            {
                Eat();
                return;
            }
            if (Sewable() is Item s && (d == null || Away(d) > 15))
            {
                int z = s.zone;
                Go(z);
                Pass(2.5);
                e.Buy(s);
                stale = true;
                New("tin " + z, s.name);
                Shop(z);
                if (q.run != "idle")
                {
                    Lap(z);
                    Shop(z);
                }
                return;
            }
            if (p.best[cur] <= 0)
            {
                Shop(cur);
                Lap(cur);
                Shop(cur);
                Tour();
                return;
            }
            int c = cur;
            switch (q.run)
            {
                case "idle":
                    if (Soonest() > 45 || t - bought > 40)
                    {
                        Lap(cur);
                        Shop(cur);
                    }
                    else
                        Pass(8);
                    Shop(cur);
                    Tour();
                    return;
                case "one":
                    c = 1;
                    break;
                case "back":
                    c = Math.Max(1, cur - 1);
                    break;
                case "turns":
                    c = 1 + Laps % cur;
                    break;
                case "earn":
                {
                    double bv = 0;
                    for (int z = 1; z <= cur; z++)
                        if (p.best[z] > 0 && !e.Asleep(z))
                        {
                            double v =
                                (e.Pay(z) / (Lasts(z) + 2) + (z > 1 || p.act > 1 ? (e.Warmth - 1) * Cold(z) : 0)) * (z == here ? 1.1 : 1);
                            if (v > bv)
                            {
                                bv = v;
                                c = z;
                            }
                        }
                    break;
                }
            }
            if (p.best[c] <= 0 || e.Asleep(c))
                c = cur;
            Lap(c);
            Shop(c);
            if (c != cur)
                Shop(cur);
            Tour();
        }

        /// <summary>Seconds until anything can be bought by waiting, here or in an old hall.</summary>
        double Soonest()
        {
            double r = e.Rate(),
                b = 1e18;
            if (r <= 0)
                return b;
            for (int z = 1; z <= cur; z++)
                if (p.best[z] > 0 && (z == cur || q.tours))
                    foreach (var i in shop[z])
                        if (e.Shown(i) && !e.Maxed(i) && (z == cur || Pays(i) < 60))
                            b = Math.Min(b, Math.Max(0, e.Price(i) - p.bank) / r);
            if (Dearest != null)
                b = Math.Min(b, Math.Max(0, e.Price(Dearest) - p.bank) / r);
            return b;
        }

        double Cold(int z)
        {
            int w = e.warm;
            e.warm = 0;
            double v = e.Rate(z);
            e.warm = w;
            return v;
        }

        // ================================================================ what comes out

        static bool Is(Item i, params Stat[] s) => s.Contains(i.stat);

        public static readonly Quirk[] All =
        {
            new Quirk { name = "plain" },
            new Quirk
            {
                name = "ace",
                pace = 1.1,
                first = 2,
                wander = .05,
            },
            new Quirk
            {
                name = "weak",
                pace = 2,
                quit = .25,
                wander = .4,
            },
            new Quirk
            {
                name = "hopeless",
                pace = 3,
                first = 3,
                quit = .4,
                wander = .6,
            },
            new Quirk { name = "idle", run = "idle" },
            new Quirk { name = "only the first course", run = "one" },
            new Quirk { name = "always one behind", run = "back" },
            new Quirk { name = "all in turns", run = "turns" },
            new Quirk { name = "what earns most", run = "earn" },
            new Quirk { name = "cheapest first", buy = "cheap" },
            new Quirk { name = "dearest first", buy = "dear" },
            new Quirk { name = "anything", buy = "any" },
            new Quirk { name = "crowd first", buy = "crowd" },
            new Quirk
            {
                name = "E all the time",
                buy = "key",
                save = 0,
            },
            new Quirk
            {
                name = "E, saves at the end",
                buy = "key",
                save = 60,
            },
            new Quirk { name = "hoards", save = 600 },
            new Quirk { name = "at most 10 of a thing", most = 10 },
            new Quirk { name = "at most 5 of a thing", most = 5 },
            new Quirk { name = "never saves", save = 0 },
            new Quirk { name = "no Reflexes", shuns = i => Is(i, Stat.Reflex) },
            new Quirk { name = "no steps", shuns = i => Is(i, Stat.Step) },
            new Quirk { name = "only steps and Reflexes", shuns = i => !Is(i, Stat.Step, Stat.Reflex, Stat.Dream) },
            new Quirk { name = "no breath, no shudder", shuns = i => Is(i, Stat.Breath, Stat.Shudder) },
            new Quirk { name = "never back", tours = false },
            new Quirk { name = "snoozes at once", nap = "now" },
            new Quirk { name = "snoozes late", nap = "late" },
            new Quirk { name = "snoozes after doors", nap = "door" },
            new Quirk { name = "never snoozes", nap = "never" },
            new Quirk { name = "one snooze only", skips = k => k > 1 },
            new Quirk { name = "only huge when stuck", skips = k => k % 2 == 1 && k > 1 },
            new Quirk { name = "no breakfast", eat = "never" },
            new Quirk { name = "toast first", eat = "toast" },
            new Quirk { name = "dearest dish first", eat = "dear" },
            new Quirk { name = "any dish", eat = "any" },
            new Quirk { name = "no tin", sews = false },
            new Quirk
            {
                name = "no dream, no tin",
                eat = "never",
                sews = false,
            },
            new Quirk { name = "never answers the Call", call = "never" },
            new Quirk { name = "a night after 12", sleepAt = 12 },
            new Quirk { name = "a night after 30", sleepAt = 30 },
            new Quirk { name = "a night after 60", sleepAt = 60 },
            new Quirk { name = "a night after 100", sleepAt = 100 },
            new Quirk
            {
                name = "small crowd",
                crowd = 15,
                shuns = i => i.id == "butter" || i.id == "pancakes",
            },
            new Quirk
            {
                name = "weak, small crowd",
                pace = 2,
                quit = .25,
                crowd = 15,
                shuns = i => i.id == "butter" || i.id == "pancakes",
            },
            new Quirk
            {
                name = "weak and idle",
                pace = 2,
                quit = .25,
                run = "idle",
            },
            new Quirk
            {
                name = "weak, no tin",
                pace = 2,
                quit = .25,
                sews = false,
            },
            new Quirk
            {
                name = "weak, never calls",
                pace = 2,
                quit = .25,
                call = "never",
            },
            new Quirk
            {
                name = "weak, E, no tin",
                pace = 2,
                quit = .25,
                buy = "key",
                save = 0,
                sews = false,
            },
        };

        static Quirk Copy(Quirk q) => q.Copy();

        static Sceptic[] Many(Quirk q, int n, double hours = 12, int last = 3)
        {
            var g = new Sceptic[n];
            Parallel.For(0, n, new ParallelOptions { MaxDegreeOfParallelism = Math.Max(1, Math.Min(8, Environment.ProcessorCount)) }, s =>
                g[s] = new Sceptic(Copy(q), s + 1) { lastAct = last }.Play(hours)
            );
            return g;
        }

        static double At(Sceptic[] g, string k) => Balance.Med(g.Select(x => x.at.TryGetValue(k, out double v) ? v / 60 : 9999));

        static string M(double v) => v > 9000 ? "never" : v.ToString(v >= 100 ? "0" : "0.0");

        static readonly (string id, string head)[] beats =
        {
            ("Underline", "I"),
            ("Italic", "II"),
            ("Bold", "III"),
            ("Second Thought", "IV"),
            ("Wake Up", "V"),
            ("first VI", "VI in"),
            ("snooze 1", "nap 1"),
            ("first VII", "VII in"),
            ("first VIII", "VIII in"),
            ("first IX", "IX in"),
            ("first X", "X in"),
            ("Upside Down", "turn"),
            ("Five More Minutes", "five"),
            ("GET UP", "GET UP"),
        };

        // ---------------------------------------------------------------- what the check asks of them: slow or odd is fine, but nobody may run into a wall

        /// <summary>For each act: the quietest stretch that is still all right, in seconds, and how many minutes the act may take. 0: no limit.</summary>
        static readonly (string who, double[] quiet, double[] minutes, double weight)[] limits =
        {
            ("plain", new double[] { 150, 150, 180 }, new double[] { 56, 70, 45 }, 1),
            ("ace", new double[] { 150, 150, 180 }, new double[] { 50, 70, 45 }, 1),
            ("weak", new double[] { 180, 180, 180 }, new double[] { 75, 85, 60 }, 2),
            ("hopeless", new double[] { 300, 300, 300 }, new double[] { 125, 110, 75 }, 1),
            ("idle", new double[] { 240, 240, 240 }, new double[] { 130, 90, 60 }, .5),
            ("E all the time", new double[] { 180, 180, 240 }, new double[] { 70, 75, 45 }, .5),
            ("cheapest first", new double[] { 180, 180, 240 }, new double[] { 75, 75, 45 }, .5),
            ("snoozes after doors", new double[] { 180, 300, 240 }, new double[] { 60, 80, 45 }, .5),
            ("toast first", new double[] { 180, 180, 240 }, new double[] { 60, 70, 75 }, .5),
            ("no tin", new double[] { 180, 180, 240 }, new double[] { 60, 75, 60 }, 1),
            ("weak, no tin", new double[] { 180, 180, 240 }, new double[] { 75, 85, 75 }, 1),
            ("small crowd", new double[] { 240, 180, 240 }, new double[] { 75, 85, 60 }, 1),
            ("never answers the Call", new double[] { 150, 150, 240 }, new double[] { 56, 70, 75 }, 1),
        };

        static double Quiet(Sceptic[] g, int act) =>
            Balance.Med(g.Select(x => x.over || x.at.ContainsKey(act == 1 ? "under the covers" : "act 3") ? x.Worst(act) : 9999));

        static double Length(Sceptic[] g, int act) =>
            Balance.Med(
                g.Select(x =>
                {
                    double T(string k, double no) => x.at.TryGetValue(k, out double v) ? v / 60 : no;
                    double a = act == 1 ? 0 : T(act == 2 ? "under the covers" : "act 3", 9999),
                        b = T(
                            act == 1 ? "under the covers"
                                : act == 2 ? "act 3"
                                : "GET UP",
                            9999
                        );
                    return b - a;
                })
            );

        /// <summary>How far they are from that, for the search.</summary>
        public static double Score(int from, int last, int n = 8)
        {
            double sum = 0;
            foreach (var l in limits.Where(l => from < 3 || l.weight >= 1))
            {
                var g = Many(All.First(q => q.name == l.who), n, 5.5, last);
                for (int a = from; a <= last; a++)
                    sum +=
                        l.weight
                        * (
                            Math.Max(0, Math.Log(Quiet(g, a) / l.quiet[a - 1], 2) + .1) * 2
                            + Math.Max(0, Math.Log(Math.Max(1, Length(g, a)) / l.minutes[a - 1], 2) + .05) * 4
                        );
            }
            return sum;
        }

        public static bool Check(int last, int n = 24)
        {
            Console.WriteLine($"\n{"WHOEVER ELSE PLAYS, act", -40}  longest with nothing at all, s      minutes");
            int bad = 0,
                all = 0;
            foreach (var l in limits)
            {
                var g = Many(All.First(q => q.name == l.who), n, 8, last);
                for (int a = 1; a <= last; a++)
                {
                    double s = Quiet(g, a),
                        m = Length(g, a);
                    bool ok = s <= l.quiet[a - 1] && m <= l.minutes[a - 1];
                    all++;
                    if (!ok)
                        bad++;
                    Console.WriteLine(
                        $"{(ok ? "  " : "! ")}{a}  {l.who, -36}{s, 6:0}, at most {l.quiet[a - 1], -5:0}         {m, 6:0}, at most {l.minutes[a - 1]:0}"
                    );
                }
            }
            Console.WriteLine(bad == 0 ? $"all {all} are met" : $"{bad} of {all} are missed");
            return bad == 0;
        }

        public static void Run(Dictionary<string, string> opt)
        {
            int n = opt.TryGetValue("n", out var s) ? int.Parse(s) : 24,
                seed = opt.TryGetValue("seed", out s) ? int.Parse(s) : 1;
            string who = opt.TryGetValue("who", out s) ? s : "";
            var some = All.Where(q => who.Length == 0 || q.name == who).ToList();
            if (some.Count == 0)
                some = All.Where(q => q.name.Contains(who)).ToList();
            if (opt.TryGetValue("without", out s))
            {
                Without(n, some[0], s.Length > 1 ? s : "");
                return;
            }
            if (opt.ContainsKey("numbers"))
            {
                Numbers(n);
                return;
            }
            if (opt.ContainsKey("v"))
            {
                var g = new Sceptic(Copy(some[0]), seed, true).Play();
                foreach (var d in g.dull.OrderByDescending(x => x.s).Take(15))
                    Console.WriteLine(
                        $"  {d.s, 5:0} s with nothing at all until {(int)d.t / 60}:{(int)d.t % 60:00} in {Econ.Roman[d.cur]}: {d.until}, door {d.door:0} s away"
                    );
                return;
            }
            Console.WriteLine(
                $"{"minute of (median of " + n + ")", -26}"
                    + string.Concat(beats.Select(b => $"{b.head, 7}"))
                    + "    quietest stretch, s: acts 1, 2, 3   laps  buys naps calls  winks idle, min"
            );
            foreach (var q in some)
            {
                var g = Many(q, n);
                Console.WriteLine(
                    $"{q.name, -26}"
                        + string.Concat(beats.Select(b => $"{M(At(g, b.id)), 7}"))
                        + "   "
                        + string.Concat(new[] { 1, 2, 3 }.Select(a => $"{Balance.Med(g.Select(x => x.Worst(a))), 7:0}"))
                        + $"{Balance.Med(g.Select(x => (double)x.Laps)), 14:0}{Balance.Med(g.Select(x => (double)x.Buys)), 6:0}{Balance.Med(g.Select(x => (double)x.p.naps)), 5:0}{Balance.Med(g.Select(x => (double)x.calls)), 5:0}{Balance.Med(g.Select(x => (x.loose[2] + x.loose[3]) / 60)), 8:0}"
                );
                if (opt.ContainsKey("laps"))
                    Console.WriteLine(
                        "        laps in I to XV: "
                            + string.Join(
                                " ",
                                Enumerable.Range(1, 15).Select(z => Balance.Med(g.Select(x => (double)x.runs[z])).ToString("0"))
                            )
                            + ", of them in act 3: "
                            + string.Join(
                                " ",
                                Enumerable.Range(1, 15).Select(z => Balance.Med(g.Select(x => (double)x.late[z])).ToString("0"))
                            )
                    );
                if (opt.ContainsKey("dull"))
                    foreach (
                        var d in g.SelectMany(x => x.dull)
                            .GroupBy(x => x.act + " " + Econ.Roman[x.cur] + ": " + x.until)
                            .Select(x => (x.Key, n: x.Count(), s: Balance.Med(x.Select(y => y.s))))
                            .Where(x => x.n * 4 >= n)
                            .OrderByDescending(x => x.s)
                            .Take(6)
                    )
                        Console.WriteLine($"        {d.s, 5:0} s in {d.n} of {n}: act {d.Key}");
            }
        }

        /// <summary>Everything that could look wrong on a price tag, on the plate or on the clock.</summary>
        static void Numbers(int n)
        {
            int odd = 0;
            void Odd(string what)
            {
                if (odd++ < 40)
                    Console.WriteLine("! " + what);
            }
            bool Fine(double v) => !double.IsNaN(v) && !double.IsInfinity(v) && v >= 0;
            double most = 0;
            foreach (int act in new[] { 1, 2, 3 })
            {
                var e = new Econ(new Progress { act = act });
                foreach (var i in e.items)
                {
                    double was = -1;
                    for (int k = 0; k < i.cap + (i.stat == Stat.Reflex ? 45 : 0); k++)
                    {
                        double c = i.stat == Stat.Snooze ? Econ.NapNeed[k] : Math.Ceiling(i.Cost(k) - 1e-9);
                        most = Math.Max(most, c);
                        if (!Fine(c) || c == 0 && i.stat != Stat.Snooze)
                            Odd($"{i.id} no. {k + 1} costs {c}");
                        if (c <= was && i.stat != Stat.Dream)
                            Odd($"{i.id} no. {k + 1} costs {Num.Text(c)}, not more than the one before");
                        if (i.coin == Coin.Winks && c > Econ.MaxWinks)
                            Odd($"{i.id} no. {k + 1} costs more winks than there can be");
                        was = c;
                    }
                }
                for (int z = 1; z <= Econ.Courses; z++)
                {
                    e.p.best[z] = 5;
                    if (!Fine(e.Pay(z)) || !Fine(e.Bring(z)) || !Fine(e.Rate()))
                        Odd("course " + z + " in act " + act + " pays " + e.Pay(z));
                }
                foreach (var i in e.items)
                {
                    int cap = e.Cap(i);
                    if (i.stat != Stat.Ability && i.stat != Stat.Snooze)
                        e.p.level[i.id] = cap;
                }
                e.p.naps = act > 1 ? 12 : 0;
                e.p.waking = act > 2 ? 10 : 0;
                for (int k = 0; k < 14; k++)
                    e.p.tickles.Add("t" + k);
                if (!Fine(e.Rate()))
                    Odd("everything bought in act " + act + ": " + e.Rate());
                Console.WriteLine(
                    $"everything bought in act {act}: {Num.Text(e.Rate()), 9}/s, a day of it {Num.Text(e.Rate() * 86400)}, crowd {e.Crowd()}, clock of the Call {e.CallTime} s"
                );
            }
            Console.WriteLine(
                $"dearest price {Num.Text(most)}; {odd} odd prices\n\nAFTER THE TWIST  debt, what one finish pays, finishes by hand until it is paid, what the first things cost"
            );
            foreach (int breaths in new[] { 0, 6 })
            {
                var p = new Progress { act = 1 };
                var e = new Econ(p);
                if (breaths > 0)
                    foreach (int z in new[] { 2, 3, 5 })
                        p.level["breath" + z] = 2;
                e.Cover();
                double debt = p.bank;
                Console.WriteLine(
                    $"  Deep Breaths {breaths}: {Num.Text(debt)}, {Num.Text(e.Pay(1))}, {Math.Ceiling(-debt / e.Pay(1))}, {Num.Text(e.Price(e.Find("step1")))} and {Num.Text(e.Price(e.Find("reflex1")))}"
                );
            }
            Console.WriteLine(
                "\nTHE CLOCK OF THE CALL  Reflexes: seconds, and how many courses somebody comes through who needs 1.3, 1.9, 2.6, 3.5 times the solver's time"
            );
            foreach (int crowd in new[] { 0, 10, 50, 100, 200, 400, 700, 1000, 1500 })
            {
                var p = new Progress { act = 3 };
                p.best[1] = 5;
                p.level["reflex1"] = crowd;
                var e = new Econ(p);
                string line = $"  {crowd, 5}: {e.CallTime, 4:0} s ";
                foreach (double f in new[] { 1.3, 1.9, 2.6, 3.5 })
                {
                    p.waking = 0;
                    int tries = 0,
                        at;
                    string steps = "";
                    do
                    {
                        at = Through(f, e.CallTime, p.waking);
                        steps += (tries == 0 ? "" : ">") + at;
                        if (at <= p.waking)
                            break;
                        p.waking = at;
                    } while (++tries < 9);
                    p.level["five"] = 1;
                    line += $"   {steps, -14} with five {Through(f, e.CallTime, p.waking), 2}";
                    p.level.Remove("five");
                    p.waking = 0;
                }
                Console.WriteLine(line);
            }
            Console.WriteLine("\nAFTER EACH SNOOZE  seconds until there is income, until the first purchase, until the old income is back");
            foreach (string who in new[] { "plain", "weak", "dearest dish first", "idle" })
            {
                var g = Many(All.First(q => q.name == who), n, 6);
                Console.WriteLine(
                    $"  {who, -20}"
                        + string.Concat(
                            Enumerable
                                .Range(1, 12)
                                .Select(k =>
                                {
                                    string M(Func<Sceptic, double> f)
                                    {
                                        var v = g.Where(x => x.p.naps >= k).Select(f).ToList();
                                        return v.Count * 2 < g.Length ? "-" : Balance.Med(v).ToString("0");
                                    }
                                    return $"  {M(x => x.earns[k])}/{M(x => x.buys[k])}/{M(x => x.back[k])}";
                                })
                        )
                );
            }
        }

        static int Through(double f, double budget, int waking)
        {
            double used = 0;
            for (int z = 1; z <= 10; z++)
            {
                used += Balance.Good(z, Math.Min(z - 1, 4), 3) * f + Balance.CallWalk;
                if (used > budget)
                    return z - 1;
                if (z > waking && z < 10)
                    budget += Econ.CallPerWaking;
            }
            return 10;
        }

        /// <summary>The same player, but there is one thing he never buys.</summary>
        static void Without(int n, Quirk q, string only)
        {
            string[] ends = { "Wake Up", "Upside Down", "GET UP" };
            var g0 = Many(q, n);
            double[] t0 = ends.Select(k => At(g0, k)).ToArray();
            Console.WriteLine($"{q.name}: " + string.Join(", ", ends.Select((k, i) => k + " " + M(t0[i]))) + "\nminutes later without");
            var e = new Econ(new Progress());
            var all = e
                .items.Where(i =>
                    i.stat != Stat.Ability
                    && i.stat != Stat.Alarm
                    && i.stat != Stat.Next
                    && i.stat != Stat.Snooze
                    && i.stat != Stat.Tin
                    && i.id != "five"
                )
                .Select(i => (name: i.id, f: (Func<Item, bool>)(x => x.id == i.id)))
                .Concat(
                    new[] { Stat.Step, Stat.Reflex, Stat.Groove, Stat.Quick, Stat.Loud, Stat.Breath, Stat.Shudder }.Select(st =>
                        (name: "every " + st, f: (Func<Item, bool>)(x => x.stat == st))
                    )
                )
                .Where(x => only.Length == 0 || e.Find(x.name)?.stat.ToString().ToLower() == only)
                .ToList();
            foreach (var (name, f) in all)
            {
                var c = Copy(q);
                var old = q.shuns;
                c.shuns = i => old(i) || f(i);
                var g = Many(c, n, 8);
                Console.WriteLine(
                    $"  {name, -14}"
                        + string.Concat(
                            ends.Select((k, i) => $"{(At(g, k) > 9000 ? "never" : (At(g, k) - t0[i]).ToString("+0.0;-0.0")), 8}")
                        )
                );
            }
        }
    }
}

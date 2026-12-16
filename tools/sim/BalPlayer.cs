using System;
using System.Collections.Generic;
using System.Linq;
using Hills.Core;

namespace Hills.Sim
{
    /// <summary>The habits of one kind of player. The first four rows come from the pacing study (.work/study/plan.py), the rest extends them to acts 2 and 3.</summary>
    sealed class Habits
    {
        public string name;
        public double slop,
            trip,
            explore,
            save; // an ordinary lap against the best he could do now; seconds of looking around after a purchase; seconds of wandering per second of running; starts to save when the dearest button is this many seconds away
        public double skill = 1.3; // the time he settles at, against the solver's "good"
        public double turn = 2,
            aim = 1,
            read = 2.5; // seconds: from the finish to the next start, from button to button, a label he has never read
        public double keen = 1,
            spree = .3,
            clever = .35; // how strictly he buys what pays back soonest; chance that he lets E do it; chance that he runs what earns most
        public double curious,
            doubt,
            hope; // chance that he goes back when something has changed; seconds he thinks before he presses something that takes everything away; how long he would rather wait for the next door first
        public double call,
            callFirst; // a good Wake-Up Call against the solver's times on arrival; seconds into act 3 before he tries it

        public static readonly Habits[] All =
        {
            new Habits
            {
                name = "sharp",
                slop = 1.15,
                trip = 3,
                explore = .05,
                save = 100,
                curious = .75,
                doubt = 12,
                hope = 25,
                call = 1.32,
                callFirst = 60,
            },
            new Habits
            {
                name = "typical",
                slop = 1.30,
                trip = 6,
                explore = .25,
                save = 70,
                curious = .65,
                doubt = 50,
                hope = 40,
                call = 1.45,
                callFirst = 160,
            },
            new Habits
            {
                name = "careful",
                slop = 1.60,
                trip = 9,
                explore = .50,
                save = 60,
                curious = .55,
                doubt = 110,
                hope = 60,
                call = 1.68,
                callFirst = 300,
            },
        };
    }

    sealed class Beat
    {
        public double t,
            loop;
        public string id;
        public bool fresh;
    } // loop: the time without the minutes spent in Wake-Up Calls. fresh: something that has never been there before

    sealed class Door
    {
        public string id;
        public int z;
        public double t,
            seconds,
            wait,
            value;
        public int[] shop;
    } // seconds: what it cost in income. wait: since the last purchase. value: the best lap against idling. shop: what had been bought next to it

    sealed class First
    {
        public int z;
        public double t,
            lap,
            pay,
            had,
            idle,
            global;
        public bool spilled,
            filled;
    } // had: what he would have in the bank if he had not spent it on arrival. spilled: winks were lost meanwhile. filled: the wallet was less than half full at the start

    sealed class Nap
    {
        public double t,
            old,
            back = -1;
    } // old: what has to be passed again. back: seconds until it was

    sealed class Try
    {
        public double t,
            budget,
            need;
        public int reached,
            crowd;
    }

    sealed class Gap
    {
        public double t,
            s;
        public bool door;
        public int act;
    }

    sealed class Moment
    {
        public double t,
            idle,
            own,
            sewn,
            value,
            here,
            away;
        public int cur,
            best;
    } // at the start of a lap. own, sewn: shares of the income. value: a lap on the best course against idling, here: on the newest. away: seconds to the dearest button

    /// <summary>One simulated game, played with the real rules (<see cref="Econ"/>) by somebody who gets better, wanders, hesitates, buys the wrong thing and goes back to old places.</summary>
    sealed class Life
    {
        public readonly Habits h;
        public readonly Econ e;
        public readonly Progress p;
        readonly Random r;
        readonly bool talk;
        public double t;
        double off; // off: time in which nobody could buy anything (scenes, the Wake-Up Call)
        public readonly List<Beat> beats = new List<Beat>();
        public readonly Dictionary<string, double> at = new Dictionary<string, double>();
        public readonly List<Door> doors = new List<Door>();
        public readonly List<First> firsts = new List<First>();
        public readonly List<Nap> naps = new List<Nap>();
        public readonly List<Try> tries = new List<Try>();
        public readonly List<Gap> gaps = new List<Gap>(),
            aways = new List<Gap>();
        public readonly List<Moment> moments = new List<Moment>();
        public readonly List<(double t, double v)> odds = new List<(double, double)>();
        public readonly Dictionary<int, double> tins = new Dictionary<int, double>();
        public readonly int[] runs = new int[Econ.Courses + 1],
            buys = new int[4];
        public readonly int[,] runsIn = new int[4, Econ.Courses + 1];
        public readonly double[,] spent = new double[4, 9];
        public readonly double[] made = new double[4],
            lost = new double[4],
            most = new double[4]; // winks gathered and lost because there were forty already, and the largest number: in acts 1, 2, 3
        public double callTime,
            shortBy = double.NaN,
            twistT = -1,
            firstIncome = -1,
            act3T = -1;
        public bool over;
        public int lastAct = 3; // shortBy: how many seconds a Call would have been short when the last five minutes were bought
        public static readonly string[] Doing =
        {
            "standing about",
            "running",
            "between laps, wandering",
            "walking",
            "looking at a new hall",
            "buying",
            "breakfast",
            "scenes and Calls",
            "thinking",
        };

        readonly double[] line = new double[Econ.Courses + 1],
            old = new double[Econ.Courses + 1],
            extra = new double[Econ.Courses + 1],
            came = new double[Econ.Courses + 1],
            cameAt = new double[Econ.Courses + 1];
        readonly int[] mirror = new int[Econ.Courses + 1],
            dull = new int[Econ.Courses + 1];
        readonly List<Item>[] shop = new List<Item>[Econ.Courses + 1];
        readonly Item[] door = new Item[Econ.Courses + 1];
        readonly Item snooze;
        readonly List<Item> table = new List<Item>();
        readonly HashSet<string> read = new HashSet<string>();
        readonly HashSet<int> seen = new HashSet<int>();
        readonly List<(int z, int laps, bool now)> errands = new List<(int, int, bool)>();
        int here = 1,
            cur = 1,
            doing,
            held;
        double warmTill,
            rate,
            notion,
            lastBuy,
            lastOff,
            napSince = -1,
            lastCall = -1e9;
        bool stale = true,
            broke;
        Item goal,
            lastItem;

        public Life(Habits h, int seed, bool talk = false)
        {
            this.h = h;
            this.talk = talk;
            r = new Random(seed * 7919 + 17);
            p = new Progress();
            e = new Econ(p);
            for (int z = 0; z < shop.Length; z++)
                shop[z] = new List<Item>();
            foreach (var i in e.items)
                switch (i.stat)
                {
                    case Stat.Ability:
                    case Stat.Alarm:
                    case Stat.Next:
                    case Stat.Call:
                        door[i.zone] = i;
                        break;
                    case Stat.Snooze:
                        snooze = i;
                        break;
                    case Stat.Dream:
                        table.Add(i);
                        break;
                    case Stat.Tin:
                        break;
                    default:
                        shop[i.zone].Add(i);
                        break;
                }
        }

        // ---------------------------------------------------------------- time

        double Roll(double a, double b) => a + (b - a) * r.NextDouble();

        bool Maybe(double chance) => r.NextDouble() < chance;

        double Late(double mean) => -Math.Log(1 - r.NextDouble()) * mean; // mostly short, now and then long

        /// <summary>How far a lap stays behind the best he could do: two of three are clean, the others go wrong somewhere, and so much that it comes to his slop on average. Records therefore come nearly as soon for everybody, as in the study.</summary>
        double Slip()
        {
            const double clean = .66;
            return Maybe(clean) ? Roll(0, .12) : Late((h.slop - 1 - clean * .06) / (1 - clean));
        }

        double Rate
        {
            get
            {
                if (stale)
                {
                    rate = e.Rate();
                    notion = e.NotionRate();
                    stale = false;
                }
                return rate;
            }
        }

        double Idle()
        {
            int w = e.warm;
            e.warm = 0;
            double v = e.Rate();
            e.warm = w;
            return v;
        }

        double Idle(int z)
        {
            int w = e.warm;
            e.warm = 0;
            double v = e.Rate(z);
            e.warm = w;
            return v;
        }

        void Wait(double dt)
        {
            spent[p.act, doing] += dt;
            while (dt > 1e-9)
            { // in steps, so that the warm course cools down and the giant stirs at the right moment
                double s = dt;
                if (e.warm != 0)
                {
                    double left = warmTill - t;
                    if (left <= 1e-9)
                    {
                        e.warm = 0;
                        stale = true;
                        continue;
                    }
                    if (left < s)
                        s = left;
                }
                double v = Rate;
                if (v > 0 && p.deeds < Balance.Deeds)
                {
                    double need = p.deeds == 0 ? 100 - p.total : Balance.DeedAt(p.deeds) - p.bank;
                    if (need > 0 && need / v < s)
                        s = need / v * (1 + 1e-9) + 1e-6;
                }
                if (p.naps > 0)
                {
                    double had = p.winks,
                        make = e.WinkRate * s;
                    e.Pass(s);
                    made[p.act] += make;
                    lost[p.act] += make - (p.winks - had);
                }
                p.notions += notion * s;
                t += s;
                dt -= s;
                if (v > 0)
                    Earn(v * s);
            }
        }

        void While(int what, double dt)
        {
            int was = doing;
            doing = what;
            Wait(dt);
            doing = was;
        }

        void Scene(double dt)
        {
            While(7, dt);
            off += dt;
        }

        void Earn(double v)
        {
            e.Earn(v);
            if (p.bank > most[p.act])
                most[p.act] = p.bank;
            if (p.act == 2 && firstIncome < 0 && v > 0)
                firstIncome = t - twistT;
            while (p.deeds < Balance.Deeds && (p.deeds == 0 ? p.total : p.peak) >= Balance.DeedAt(p.deeds))
                Deed(p.deeds++);
            if (naps.Count > 0 && naps[naps.Count - 1].back < 0 && p.high >= naps[naps.Count - 1].old)
            {
                var n = naps[naps.Count - 1];
                n.back = t - n.t;
            }
        }

        /// <summary>The number has reached a new size: the giant does something and old courses get goosebumps.</summary>
        void Deed(int n)
        {
            New("size " + (n == 0 ? "100" : Num.Text(Balance.DeedAt(n), true)));
            foreach (int z in Balance.Bumped(n))
                if (z != cur && p.best[z] > 0 && !e.Asleep(z) && Maybe(h.curious * (p.act == 1 ? 1 : .6)))
                    Plan(z, 2, false);
        }

        void Say(string id, string note = "", bool fresh = false)
        {
            if (!at.ContainsKey(id))
                at[id] = t;
            beats.Add(
                new Beat
                {
                    t = t,
                    loop = t - callTime,
                    id = id,
                    fresh = fresh,
                }
            );
            if (talk)
                Console.WriteLine($"{(int)t / 60, 4}:{(int)t % 60:00}  {id, -34} {Num.Text(p.bank), 10} {Num.Text(Rate), 10}/s  {note}");
        }

        void New(string id, string note = "")
        {
            if (!at.ContainsKey(id))
                Say(id, note, true);
        }

        // ---------------------------------------------------------------- running

        int Skills => p.abilities.Count;

        double Good(int z)
        {
            double s = Balance.Good(z, Math.Min(Skills, p.act >= 3 ? 5 : 4), Balance.Risen(z, p.deeds));
            return e.Lv("tin" + z) > 0 ? Math.Max(Math.Min(s, .5), s * Balance.SewnTime(z)) : s;
        }

        double Usual(int z) => h.skill * h.slop * (line[z] > 0 ? Math.Min(line[z], Good(z) * 1.2) : Good(z)) + h.turn; // an ordinary lap, door to door

        void Go(int z)
        {
            if (here == z)
                return;
            double s = p.best[6] > 0 || here == 0 ? 3.5 : Balance.Walk * Math.Abs(here - z) + 1;
            While(3, s * Roll(.9, 1.25));
            here = z;
            lastItem = null;
            if (seen.Add(z))
                Look(z);
        }

        /// <summary>A new hall: where am I, and what do these buttons do?</summary>
        void Look(int z)
        {
            double s = z == 1 ? 0 : Balance.NewHall;
            foreach (var i in shop[z])
                s += h.read * (read.Add(i.stat.ToString()) ? 1 : .3);
            if (door[z] != null && e.Shown(door[z]))
                s += h.read;
            While(4, s * Roll(.7, 1.3));
        }

        void Lap(int z)
        {
            Go(z);
            Note();
            double good = Good(z),
                T,
                spilt = lost[p.act],
                full = p.winks;
            bool first = p.best[z] <= 0;
            if (first)
            {
                line[z] = good;
                T = good * Balance.FirstVisit[z] * (1 + h.explore) / 1.25 * Roll(.85, 1.2);
                extra[z] = z == 1 ? .2 : .42;
            }
            else
            { // a faster way has opened: he takes it as soon as he notices. After that every lap comes closer to his best
                if (good < line[z] * .985 && Maybe(.5 + h.curious * .5))
                {
                    double k = line[z] / good;
                    line[z] = good;
                    old[z] = p.best[z];
                    extra[z] = Math.Max(extra[z], Math.Min(.45, .12 + .6 * (k - 1)));
                    dull[z] = 0;
                }
                T = h.skill * line[z] * (1 + extra[z]) * (1 + Slip());
                extra[z] *= extra[z] > .1 ? .53 : .75;
                if (mirror[z] > 0)
                    T *= mirror[z]-- == 2 ? 2 : 1.5;
            }
            int was = doing;
            doing = 1;
            Wait(T);
            Finish(z, T, first, lost[p.act] > spilt + .5, full);
            doing = 2;
            Wait(h.turn * Roll(.8, 1.3));
            if (!first)
                Wait(Late(T * h.explore));
            Tickle(z);
            doing = was;
        }

        void Finish(int z, double T, bool first, bool spilled, double full)
        {
            double pay = e.Pay(z);
            if (first)
            {
                double idle = Idle();
                firsts.Add(
                    new First
                    {
                        z = z,
                        t = t,
                        lap = T,
                        pay = pay,
                        had = came[z] + idle * (t - cameAt[z]),
                        idle = idle,
                        global = e.Global(),
                        spilled = spilled,
                        filled = spilled && full < Econ.MaxWinks / 2,
                    }
                );
            }
            Earn(pay);
            p.clears[z]++;
            runs[z]++;
            runsIn[p.act, z]++;
            if (e.Rouse(z))
                New("woken " + Econ.Roman[z]);
            e.warm = z;
            warmTill = t + Econ.WarmTime;
            stale = true;
            if (first || T < p.best[z] - .0005)
            { // a record: the crowd learns it and pays one whole round at once
                double was = p.best[z];
                int n = e.Reflexes(z);
                p.best[z] = T;
                dull[z] = 0;
                if (first)
                {
                    New("first " + Econ.Roman[z], Num.Clock(T) + ", pays " + Num.Text(pay));
                    return;
                }
                if (T < old[z] * .8)
                {
                    New(
                        "faster " + Econ.Roman[z] + ", " + p.abilities.Count + " abilities, goosebumps " + Balance.Risen(z, p.deeds),
                        "×" + (old[z] / T).ToString("0.0") + " since the new way through"
                    );
                    old[z] = 0;
                }
                if (n > 0)
                    Earn(e.Bring(z) * (n + e.Loud(z) * (Econ.LoudGain - 1)));
            }
            else
                dull[z]++;
        }

        /// <summary>One ticklish spot per course: needs the next ability, or sharp eyes.</summary>
        void Tickle(int z)
        {
            if (z < 2 || p.tickles.Contains("t" + z) || !Maybe((.05 + .1 * h.curious) * (Skills >= Math.Min(z, 5) ? 1 : .12)))
                return;
            Wait(Roll(5, 14));
            p.tickles.Add("t" + z);
            stale = true;
            New("tickle " + Econ.Roman[z]);
        }

        /// <summary>What it is worth, per second, to keep running course z.</summary>
        double Value(int z) => e.Pay(z) / Usual(z) + (z > 1 || p.act >= 2 ? (e.Warmth - 1) * Idle(z) : 0);

        void Note()
        {
            var m = new Moment
            {
                t = t,
                cur = cur,
                idle = Idle(),
            };
            if (m.idle <= 0)
                return;
            for (int c = 1; c <= Econ.Courses; c++)
                if (p.best[c] > 0 && !e.Asleep(c))
                {
                    double v = Value(c) / m.idle;
                    if (v > m.value)
                    {
                        m.value = v;
                        m.best = c;
                    }
                    if (c == cur)
                        m.here = v;
                    if (e.Lv("tin" + c) > 0)
                        m.sewn += Idle(c) / m.idle;
                }
            m.own = Idle(cur) / m.idle;
            m.away = Dearest != null ? Away(Dearest) : 0;
            moments.Add(m);
        }

        /// <summary>Mostly the newest course; the longer it has brought nothing new, the more he looks for the one that earns most.</summary>
        int Choose()
        {
            if (p.best[cur] <= 0 || !Maybe(Math.Min(.9, h.clever + .08 * dull[cur])))
                return cur;
            int b = cur;
            double bv = 0;
            for (int z = 1; z <= Econ.Courses; z++)
                if (p.best[z] > 0 && !e.Asleep(z))
                {
                    double v = Value(z) * (z == cur ? 1 : .8),
                        gain = p.best[z] / (h.skill * Good(z) * 1.08);
                    if (gain > 1.04)
                        v += Idle(z) * (gain - 1) * 2;
                    if (v > bv)
                    {
                        bv = v;
                        b = z;
                    }
                }
            return b;
        }

        // ---------------------------------------------------------------- buying

        double Income => Rate + (p.best[cur] > 0 ? e.Pay(cur) / (Usual(cur) * (1 + h.explore) + h.trip * .5) : 0);
        Item Dearest => door[cur] != null && e.Shown(door[cur]) && !e.Maxed(door[cur]) ? door[cur] : null;

        double Away(Item i) => (e.Price(i) - p.bank) / Math.Max(Income, 1e-9);

        /// <summary>Seconds until the thing he is saving for can be paid: the way on, a Shudder, the next snooze.</summary>
        double Saving()
        {
            double s = Dearest != null ? Away(Dearest) : 1e18;
            foreach (var i in shop[cur])
                if (i.stat == Stat.Shudder && !e.Maxed(i))
                    s = Math.Min(s, Away(i));
            return p.act >= 2 && p.naps > 0 && !e.Maxed(snooze) && p.high < e.Price(snooze) ? Math.Min(s, Away(snooze)) : s;
        }

        /// <summary>Seconds until a purchase has earned its price back, with the next laps by hand counted in.</summary>
        double Payback(Item i)
        {
            int z = i.zone,
                n = e.Lv(i.id);
            bool all = i.stat == Stat.Breath;
            double c = e.Price(i),
                was = all ? e.Rate() : e.Rate(z),
                pay = e.Pay(z);
            p.level[i.id] = n + 1;
            double gain = (all ? e.Rate() : e.Rate(z)) - was + (e.Pay(z) - pay) / Usual(z);
            if (n == 0)
                p.level.Remove(i.id);
            else
                p.level[i.id] = n;
            return gain > 0 ? c / gain : 1e18;
        }

        void Press(Item i)
        {
            if (i != lastItem)
            {
                Wait(h.aim * Roll(.7, 1.4));
                held = 0;
                lastItem = i;
            }
            Wait(Math.Max(.035, .34 * Math.Pow(.86, held++)));
            Buy(i);
            if (e.Lv("jam") > 0)
                while (i.stat < Stat.Breath && e.CanBuy(i))
                    Buy(i); // jam: one press, as many as the bank can pay
        }

        void Buy(Item i)
        {
            if (!e.Buy(i))
                return;
            stale = true;
            Bought(i == door[cur] || i.stat == Stat.Shudder);
            if (i.stat <= Stat.Shudder)
            {
                if (e.Lv(i.id) == 1)
                    New(i.name + " " + Econ.Roman[i.zone]);
                else if (i.stat == Stat.Breath)
                    New(i.name + " " + Econ.Roman[i.zone] + " again");
            }
            if (i.stat == Stat.Shudder && p.act == 1)
                for (int z = i.zone - 1; z >= 1; z--)
                    Plan(z, z == 1 && i.zone > 3 ? 1 : 2, true); // now the old courses are worth a visit
        }

        void Bought(bool big)
        {
            buys[p.act]++;
            double gap = t - off - (lastBuy - lastOff);
            if (gap > 1)
                gaps.Add(
                    new Gap
                    {
                        t = t,
                        s = gap,
                        act = p.act,
                        door = big,
                    }
                );
            lastBuy = t;
            lastOff = off;
        }

        void Plan(int z, int laps, bool now)
        {
            for (int k = 0; k < errands.Count; k++)
                if (errands[k].z == z)
                {
                    errands[k] = (z, Math.Max(laps, errands[k].laps), now || errands[k].now);
                    return;
                }
            errands.Add((z, laps, now));
        }

        readonly List<(double s, Item i)> offers = new List<(double, Item)>();

        void Shop(int z)
        {
            Go(z);
            int was = doing;
            doing = 5;
            bool any = false,
                spree = Maybe(h.spree);
            if (!spree && p.act >= 2 && z != cur)
                spree = Maybe(h.spree + .4);
            if (tries.Count > 0)
            {
                var more = e.Find("reflex" + z);
                while (e.CanBuy(more) && e.Price(more) < p.bank * .05)
                {
                    any = true;
                    Press(more);
                }
            } // every Reflex holds the minute hand back a little, whatever it brings
            while (true)
            {
                var d = Dearest;
                if (z == cur && d != null && p.best[cur] > 0 && e.CanBuy(d))
                    break;
                double limit = Saving() < h.save ? 25
                    : p.act == 1 ? 900
                    : 600,
                    looks = 1e18;
                offers.Clear();
                foreach (var i in shop[z])
                {
                    if (!e.Shown(i) || !e.CanBuy(i))
                        continue;
                    if (i.stat == Stat.Shudder)
                    {
                        offers.Clear();
                        offers.Add((0, i));
                        break;
                    }
                    double s = Payback(i);
                    if (s > 1e17)
                        continue;
                    offers.Add((s, i));
                    if (i.stat == Stat.Reflex || i.stat == Stat.Quick || i.stat == Stat.Loud)
                        looks = Math.Min(looks, s);
                }
                if (offers.Count == 0)
                    break;
                offers.Sort((a, b) => a.s.CompareTo(b.s));
                if (offers[0].s > 0 && looks < 1e17 && z == cur)
                    odds.Add((t, looks / offers[0].s));
                if (offers[0].s > limit)
                    break;
                int k = 0;
                if (!spree)
                {
                    double sum = 0;
                    for (int n = 0; n < offers.Count; n++)
                        sum += Math.Pow(1 + n, -h.keen);
                    double x = r.NextDouble() * sum;
                    while (k < offers.Count - 1 && (x -= Math.Pow(1 + k, -h.keen)) > 0)
                        k++;
                }
                if (offers[k].s > limit)
                    k = 0;
                var pick = offers[k].i;
                double other = offers.Count > 1 ? offers[k == 0 ? 1 : 0].s : limit;
                any = true;
                if (spree)
                {
                    if (lastItem == null)
                        Wait(h.aim * .5);
                    lastItem = pick;
                    Wait(.055);
                    Buy(pick);
                    continue;
                } // E held down: the best one, again and again
                Press(pick);
                if (pick.stat >= Stat.Breath)
                    continue;
                while (e.CanBuy(pick))
                {
                    double s = Payback(pick);
                    if (s > limit || Maybe(s > other * 1.5 ? .6 : .12))
                        break;
                    Press(pick);
                } // stays on the button until something else is clearly better, or a little longer
            }
            if (any)
            {
                doing = 8;
                Wait(h.trip * Roll(.2, .8));
                if (z == cur)
                    Next();
            }
            lastItem = null;
            if (z == cur)
                broke = !any;
            doing = was;
        }

        /// <summary>How long until anything on sale here can be paid again? Somebody who has one of the dearest buttons in reach is saving for it. A course that has never been finished is run first, and that pays: this one run may take longer than a minute.</summary>
        void Next()
        {
            double inc = Income,
                best = 1e18;
            if (inc <= 0)
                return;
            bool first = p.best[cur] <= 0;
            double lap = first ? Good(cur) * Balance.FirstVisit[cur] : 0,
                pay = first ? e.Pay(cur) : 0;
            double In(double price, double purse)
            {
                double s = Math.Max(0, (price - purse) / inc);
                return s <= lap || !first ? s : Math.Max(lap, s - pay / inc);
            }
            foreach (var i in shop[cur])
                if (e.Shown(i) && !e.Maxed(i) && Payback(i) < 1e17)
                    best = Math.Min(best, In(e.Price(i), p.bank));
            double save = Dearest != null ? In(e.Price(Dearest), p.bank) : 1e18;
            if (p.act >= 2 && p.best[6] > 0 && !e.Maxed(snooze))
                save = Math.Min(save, In(e.Price(snooze), p.high));
            best = Math.Min(best, save);
            if (best < 1e17)
                aways.Add(
                    new Gap
                    {
                        t = t,
                        s = best,
                        door = save <= 120 || first && best <= lap + .01,
                        act = p.act,
                    }
                );
        }

        /// <summary>The hall of a sewn course is worth a visit now and then: which one sells something that pays back soon?</summary>
        int Tempting()
        {
            int b = 0;
            double best = 45;
            for (int z = 1; z < cur && z <= 9; z++)
                if (e.Lv("sewn" + z) >= cur - 1)
                    foreach (var i in shop[z])
                        if (i.stat < Stat.Breath && e.Shown(i) && e.CanBuy(i))
                        {
                            double s = Payback(i);
                            if (s < best)
                            {
                                best = s;
                                b = z;
                            }
                        }
            return b;
        }

        // ---------------------------------------------------------------- doors, the twist and errands

        void Open(Item d)
        {
            Go(cur);
            Wait(h.aim * Roll(1, 2));
            if (!e.CanBuy(d))
                return;
            double inc = Income,
                idle = Idle(),
                best = 0;
            for (int c = 1; c <= Econ.Courses; c++)
                if (p.best[c] > 0 && !e.Asleep(c))
                    best = Math.Max(best, Value(c));
            doors.Add(
                new Door
                {
                    id = d.id,
                    z = cur,
                    t = t,
                    seconds = e.Price(d) / inc,
                    wait = t - off - (lastBuy - lastOff),
                    value = best / idle,
                    shop = shop[cur].Select(i => e.Lv(i.id)).ToArray(),
                }
            );
            string note = "cost " + Num.Seconds(e.Price(d) / inc) + " of income";
            Buy(d);
            New(d.name + (d.stat == Stat.Next ? " " + Econ.Roman[d.zone] : ""), note);
            if (p.act < 3)
                errands.RemoveAll(x => !x.now);
            switch (d.stat)
            {
                case Stat.Alarm:
                    Twist();
                    return;
                case Stat.Call:
                    p.bank = 0;
                    Reach(Speed, 0, 0, out _, out double need);
                    shortBy = need - (e.CallTime - Econ.FiveMinutes) - Econ.CallPerWaking * Math.Max(0, 9 - p.waking);
                    Wait(3);
                    return; // it costs everything there is
                case Stat.Ability when d.id == "turn":
                    if (lastAct < 3)
                    {
                        over = true;
                        return;
                    }
                    Scene(Balance.Credits);
                    e.Rise();
                    act3T = t;
                    stale = true;
                    New("act 3");
                    for (int z = 10; z >= 1; z--)
                        if (p.best[z] > h.skill * Good(z) * 1.25 && Maybe(h.curious))
                            Plan(z, 2, false);
                    break; // upside down through old courses, whenever there is nothing better to do
                case Stat.Ability:
                    Wait(2 + h.read);
                    for (int k = Maybe(h.curious) ? 3 : 2; k > 0; k--)
                    {
                        Lap(cur);
                        Shop(cur);
                    } // he tries it at once, on ground he knows
                    for (int z = cur - 1; z >= 1; z--)
                        if (p.best[z] > h.skill * Good(z) * 1.25 && Maybe(h.curious * .5))
                        {
                            Plan(z, 2, true);
                            Errand();
                            break;
                        }
                    break;
            }
            On();
        }

        void On()
        {
            cur++;
            came[cur] = p.bank;
            cameAt[cur] = t;
            Go(cur);
        }

        void Twist()
        {
            Scene(Balance.AlarmScene);
            e.Cover();
            stale = true;
            twistT = t;
            New("the quilt comes down");
            if (lastAct < 2)
            {
                over = true;
                return;
            }
            Scene(Balance.TwistScene);
            errands.Clear();
            here = cur = 1;
            for (int z = 1; z <= 5; z++)
                mirror[z] = 2;
            lastItem = null; // mirrored courses: two slow laps each
        }

        void Errand()
        {
            int k = 0;
            for (int i = 1; i < errands.Count; i++)
                if (
                    p.best[6] > 0
                        ? Idle(errands[i].z) / Math.Max(1e-9, p.best[errands[i].z]) > Idle(errands[k].z)
                        : Math.Abs(errands[i].z - here) < Math.Abs(errands[k].z - here)
                )
                    k = i;
            var (z, n, now) = errands[k];
            errands.RemoveAt(k);
            if (p.best[z] <= 0 || e.Asleep(z))
                return;
            if (now)
                Shop(z);
            for (int i = 0; i < n; i++)
            {
                Lap(z);
                Shop(z);
            }
        }

        // ---------------------------------------------------------------- snoozes, breakfast and the tin

        /// <summary>Is it time to give everything up? Quickly for ×30, after some thought for ×3, and with less of it every time, because the old bank is passed again within a minute. But not when the next door is nearly paid or a new course has never been run.</summary>
        bool Snoozy()
        {
            if (p.act < 2 || p.best[6] <= 0 || p.best[cur] <= 0 || !e.CanBuy(snooze))
            {
                napSince = -1;
                return false;
            }
            if (napSince < 0)
                napSince = t;
            bool huge = Econ.NapGain[p.naps] >= 10;
            if (t - napSince < h.doubt * (p.naps == 0 ? 1 : (huge ? .2 : .5) * Math.Pow(.85, p.naps - 1)))
                return false;
            return Dearest == null || Away(Dearest) >= h.hope * (huge ? .6 : 1.5);
        }

        void Snooze()
        {
            Go(6);
            Wait(h.aim + 1.5);
            double need = e.Price(snooze),
                bank = p.bank,
                gain = Econ.NapGain[p.naps];
            if (!e.Buy(snooze))
                return;
            stale = true;
            Bought(true);
            napSince = -1;
            naps.Add(new Nap { t = t, old = Math.Max(bank, need) });
            New("snooze " + p.naps, "×" + gain + ", gave up " + Num.Text(bank));
            Table(true);
            for (int z = 1; z < cur; z++)
                if (e.Lv("sewn" + z) >= cur - 1 && Maybe(.5 + h.curious * .5))
                    Plan(z, z <= 2 ? 1 : 0, true);
            if (Rate > 0)
            {
                Shop(cur);
                if (errands.Count > 0)
                    Errand();
            }
        }

        /// <summary>What is on sale around the breakfast table. With four abilities every stool can be reached at once (Maps/dream.txt), so only the prices put the things in order.</summary>
        IEnumerable<Item> Served() => table.Where(i => !e.Maxed(i));

        Item Wish()
        {
            double sum = 0;
            var l = Served().Select(i => (i, w: Balance.Appeal(i, e.Lv(i.id)) / Math.Pow(e.Price(i), 1.1))).ToList();
            foreach (var x in l)
                sum += x.w;
            if (l.Count == 0)
                return null;
            double q = r.NextDouble() * sum;
            foreach (var x in l)
                if ((q -= x.w) <= 0)
                    return x.i;
            return l[l.Count - 1].i;
        }

        bool Hungry()
        {
            if (p.naps == 0)
                return false;
            goal ??= Wish();
            return goal != null && (p.winks >= e.Price(goal) || p.winks >= Econ.MaxWinks - .5) && Maybe(.45 + .5 * h.curious);
        }

        void Table(bool asleep)
        {
            int was = doing;
            doing = 6;
            Wait(asleep ? 3 : 4.5);
            double patience = p.naps == 1 && asleep ? 16 * Roll(.6, 1.4) : 6;
            while (true)
            {
                goal ??= Wish();
                if (goal == null)
                    break;
                if (!e.CanBuy(goal) && p.winks >= Econ.MaxWinks * .8)
                {
                    var c = Served().Where(e.CanBuy).OrderByDescending(i => Balance.Appeal(i, e.Lv(i.id))).FirstOrDefault();
                    if (c != null)
                        goal = c;
                }
                if (e.CanBuy(goal))
                {
                    Wait(2 + (read.Add(goal.id) ? h.read : 0));
                    Buy(goal);
                    int n = e.Lv(goal.id);
                    Say("dream " + goal.name + (n > 1 ? " " + n : ""), "", true);
                    goal = null;
                    continue;
                }
                double s = (e.Price(goal) - p.winks) / Math.Max(e.WinkRate, 1e-9);
                if (s > patience)
                    break;
                patience -= s;
                Wait(s + .01);
            }
            here = 0;
            lastItem = null;
            doing = was;
        }

        Item Sewable()
        {
            Item b = null;
            for (int z = 1; z < cur && z <= 9; z++)
            {
                var i = e.Find("tin" + z);
                if (!e.Maxed(i) && p.best[z] > 0 && e.CanBuy(i) && (b == null || e.Price(i) < e.Price(b)))
                    b = i;
            }
            return b;
        }

        void Sew(Item i)
        {
            int z = i.zone;
            Go(z);
            Wait(h.aim + h.read);
            double before = Idle();
            Buy(i);
            Shop(z);
            Lap(z);
            Shop(z);
            Lap(z);
            Shop(z);
            tins[z] = Idle() / Math.Max(before, 1e-9);
            New("tin " + z, i.name + " on " + Econ.Roman[z] + ", income ×" + tins[z].ToString("0.0"));
        }

        // ---------------------------------------------------------------- the Wake-Up Call

        double Speed => h.call * (1 + .3 * Math.Pow(.5, tries.Count)); // the first tries are slower: running without Underline, and which way was it again?

        /// <summary>How far somebody comes who needs f times the solver's time. A Call starts with nothing and gives the abilities back one by one, but the goosebumps stay where they are. Every course reached for the first time adds a little.</summary>
        int Reach(double f, double budget, double noise, out double used, out double need)
        {
            used = need = 0;
            int n = 0;
            bool late = false;
            for (int z = 1; z <= 10; z++)
            {
                double s =
                    Balance.Good(z, Math.Min(z - 1, 4), Balance.Risen(z, p.deeds))
                        * f
                        * (noise > 0 ? Roll(1 - noise * .8, 1 + noise * 1.2) : 1)
                    + Balance.CallWalk;
                need += s;
                if (late || used + s > budget)
                {
                    late = true;
                    continue;
                }
                used += s;
                n = z;
                if (z > p.waking && z < 10)
                    budget += Econ.CallPerWaking;
            }
            if (late)
                used = budget;
            return n;
        }

        /// <summary>He tries again when two more courses are in reach, or one when it has been a while.</summary>
        bool Calling()
        {
            if (p.act < 3 || p.best[11] <= 0)
                return false;
            if (e.Lv("five") > 0)
                return true;
            if (Dearest != null && Away(Dearest) < 30)
                return false;
            if (tries.Count == 0)
                return t - act3T > h.callFirst;
            int n = Reach(Speed, e.CallTime, 0, out _, out _);
            return t - lastCall > 60 && (n >= Math.Min(10, p.waking + 2) || n > p.waking && t - lastCall > 200);
        }

        void Call()
        {
            Go(1);
            Wait(2 + (tries.Count == 0 ? h.read * 2 : 0));
            double budget = e.CallTime;
            int had = p.waking,
                crowd = e.Crowd(),
                n = Reach(Speed * Roll(.97, 1.05), budget, .08, out double used, out double need);
            Say("call " + (tries.Count + 1) + " rings", "", true);
            for (int z = 1; z <= Math.Min(10, n + 1); z++)
            {
                double leg = used / Math.Min(10, n + 1);
                Scene(leg);
                callTime += leg;
                if (z > had && z <= n)
                {
                    p.waking = z;
                    stale = true;
                    Say("call reaches " + Econ.Roman[z], "", true);
                }
            }
            Scene(4);
            lastCall = t;
            here = 1;
            tries.Add(
                new Try
                {
                    t = t,
                    budget = budget + Econ.CallPerWaking * Math.Max(0, Math.Min(9, n) - had),
                    need = need,
                    reached = n,
                    crowd = crowd,
                }
            );
            Say(
                "call " + tries.Count,
                "had " + budget.ToString("0") + " s, needed " + need.ToString("0") + " s, came through " + n + " courses, crowd " + crowd,
                n > had
            );
            if (n == 10)
            {
                New("GET UP");
                over = true;
                return;
            }
            for (int z = 1; z < cur; z++)
                if (!e.Maxed(e.Find("reflex" + z)) && p.best[z] > 0 && Maybe(.35 + .6 * h.curious))
                    Plan(z, 0, true); // every Reflex is a little more time
        }

        // ---------------------------------------------------------------- a whole game

        public Life Play(double limit = 6 * 3600)
        {
            Look(1);
            seen.Add(1);
            while (!over && t < limit)
                Step();
            if (!over)
                Say("gave up");
            return this;
        }

        void Step()
        {
            if (p.act == 2 && cur <= 5)
            {
                Lap(cur);
                Shop(cur);
                if (Maybe(.5))
                {
                    Lap(cur);
                    Shop(cur);
                }
                On();
                return;
            } // under the covers: one finish wakes a crowd and opens the way
            var d = Dearest;
            if (d != null && e.CanBuy(d) && p.best[cur] > 0)
            {
                Open(d);
                return;
            } // a new course is run once before the next one is opened
            if (Snoozy())
            {
                Snooze();
                return;
            }
            if (Calling())
            {
                Call();
                return;
            }
            if (d == null || Away(d) >= 20)
            {
                if (Hungry())
                {
                    Table(false);
                    return;
                }
                if (Sewable() is Item s && Maybe(.3 + .6 * h.curious))
                {
                    Sew(s);
                    return;
                }
                if (
                    p.best[cur] > 0 && errands.Exists(x => x.now)
                    || errands.Count > 0 && runs[cur] >= (p.act < 3 ? 4 : 2) && (broke || dull[cur] > 1)
                )
                {
                    Errand();
                    return;
                } // but a new course comes first
            }
            if (p.best[cur] <= 0)
                Shop(cur);
            int z = Choose();
            Lap(z);
            Shop(z);
            if (z != cur && Maybe(.5))
                Shop(cur);
            if (p.act >= 2 && p.best[6] > 0 && Maybe(h.clever))
            {
                int b = Tempting();
                if (b > 0)
                    Shop(b);
            }
        }
    }
}

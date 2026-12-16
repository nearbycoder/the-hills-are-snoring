using System.Collections.Generic;
using Hills.Core;
using TMPro;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>
    /// A footstool in the hall, each kind in its own cotton. Too dear: it is asleep, cool and short of stuffing. Once you can afford it, it fills up and wants to be jumped on.
    /// The price tag under it turns gold from the left while you save. Land on it to buy, stay on it to keep buying.
    /// </summary>
    public sealed class ShopButton
    {
        public readonly Item item;
        public readonly Ent ent;
        public readonly Vector2 at; // on the ground, in the middle
        readonly Econ econ;
        readonly Transform root;
        readonly TextMeshPro price,
            count;
        readonly string face,
            cloth;
        readonly float tall;
        readonly bool soft; // a stool, and not a clock or a tent
        public float stand,
            wait,
            gap,
            near,
            aim;
        public bool aimed; // the mouse is on it
        float soak = -1,
            awake,
            sit = 1,
            sitV,
            swing,
            swingV,
            wrong,
            hop,
            show,
            gold,
            refresh,
            drop,
            countW,
            knock = 1;
        bool was,
            could,
            done;
        string shown = "";
        int owned = -1;
        public static Sheet Sheet => Hills.Game.Sheet.Kit;

        static readonly Dictionary<Stat, string> pictures = new Dictionary<Stat, string>
        {
            { Stat.Step, "pic_foot" },
            { Stat.Reflex, "pic_reflex" },
            { Stat.Groove, "pic_groove" },
            { Stat.Quick, "pic_quick" },
            { Stat.Loud, "pic_loud" },
            { Stat.Breath, "pic_breath" },
            { Stat.Shudder, "pic_shudder" },
            { Stat.Alarm, "pic_alarm" },
            { Stat.Next, "pic_tent" },
            { Stat.Snooze, "pic_snooze" },
            { Stat.Call, "pic_alarm" },
            { Stat.Tin, "pic_notion" },
            { Stat.Dream, "pic_wink" },
        };
        static readonly Dictionary<Stat, string> cloths = new Dictionary<Stat, string>
        {
            { Stat.Step, "teal" },
            { Stat.Reflex, "plum" },
            { Stat.Groove, "brick" },
            { Stat.Quick, "green" },
            { Stat.Loud, "wine" },
            { Stat.Breath, "denim" },
            { Stat.Shudder, "rose" },
            { Stat.Ability, "night" },
            { Stat.Alarm, "clock" },
            { Stat.Next, "fort" },
            { Stat.Snooze, "pillow" },
            { Stat.Call, "clock" },
            { Stat.Tin, "tin" },
            { Stat.Dream, "linen" },
        };

        /// <summary>The picture that stands for a thing, here and on the glass.</summary>
        public static string Picture(Item i)
        {
            string n =
                i.ability.Length > 0 ? "badge_" + (i.ability == "rewind" ? "back" : i.ability)
                : Sheet.Has("pic_" + i.id) ? "pic_" + i.id
                : pictures[i.stat];
            return Sheet.Has(n) ? n : "badge_line";
        }

        public ShopButton(Transform parent, Econ econ, Item item, Ent ent)
        {
            this.econ = econ;
            this.item = item;
            this.ent = ent;
            drop = Away ? 1 : 0;
            at = new Vector2(ent.pos.x, ent.pos.y - .5f);
            tall = ent.kv.TryGetValue("h", out var h)
                ? float.Parse(h, System.Globalization.CultureInfo.InvariantCulture)
                : MapText.ButtonHeight;
            face = Picture(item);
            cloth = "seat_" + cloths[item.stat];
            soft = Sheet.Has(cloth + "_slack") && Sheet.Has(cloth + "_flat");
            root = new GameObject("stool " + item.id).transform;
            root.SetParent(parent, false);
            root.localPosition = at;
            price = Line(Type.Round, .80f, Look.Ink);
            count = Line(Type.Round, .52f, Look.Ink);
        }

        TextMeshPro Line(TMP_FontAsset f, float size, Color c)
        {
            var t = Type.World(root, "text", f, size, Look.Label + 1);
            t.color = c;
            t.rectTransform.sizeDelta = new Vector2(4, 1);
            return t;
        }

        /// <summary>How far the top has given way under somebody's feet, in tiles.</summary>
        public float Sink => tall * (1 - Mathf.Min(1.1f, sit));

        /// <summary>An ability goes with whoever has bought it, and its stool is put away. The tin stays shut until somebody has had an idea.</summary>
        bool Away =>
            item.ability.Length > 0 && econ.Maxed(item) && !Lost
            || item.stat == Stat.Tin && econ.Lv("daydream") == 0 && econ.p.notions <= 0;

        /// <summary>While the Wake-Up Call rings, the stool is back until the ability has been picked up again.</summary>
        bool Lost => Main.I != null && Main.I.Lost(item);
        public bool Gone => drop > .6f;
        public Vector2 Top => at + new Vector2(0, tall * sit);

        public bool Over(Vector2 feet) => Mathf.Abs(feet.x - at.x) < 1.45f;

        /// <summary>Whether a point is on the stool or on its price tag.</summary>
        public bool Under(Vector2 p) => !Gone && Mathf.Abs(p.x - at.x) < 1.5f && p.y > at.y - 1.7f && p.y < at.y + tall + .7f;

        /// <summary>Called while Oi stands on it. Returns true on the steps in which something should be bought.</summary>
        public bool Hold(float dt)
        {
            if (!was)
            {
                gap = .34f;
                wait = .05f;
                sitV -= 4.6f;
                swingV += 60;
            }
            was = true;
            stand += dt;
            wait -= dt;
            if (wait > 0)
                return false;
            wait += gap;
            gap = Mathf.Max(.035f, gap * .86f);
            return true;
        }

        public void Leave()
        {
            was = told = false;
            if (stand > 0)
                sitV += 1.6f;
            stand = 0;
        }

        public void Bought()
        {
            told = false;
            sitV -= Mathf.Lerp(1.4f, 3.2f, Mathf.Clamp01(gap / .34f));
            hop = 1;
            knock = -knock;
            swingV = Mathf.Clamp(swingV + knock * 110, -190, 190);
            refresh = 0;
        }

        bool told;

        /// <summary>Not enough. It says so once, however long somebody goes on standing there.</summary>
        public bool Refuse()
        {
            if (told)
                return false;
            told = true;
            wrong = 1;
            sitV -= 1.2f;
            return true;
        }

        /// <summary>What it would change, in words about things you can see.</summary>
        public string Effect()
        {
            int z = item.zone,
                n = econ.Lv(item.id);
            string G(string s) => "<color=#FFCB52>" + s + "</color>";
            string N(double v) => Num.Text(v);
            string P(double v) => Mathf.RoundToInt((float)v * 100) + "%";
            if (econ.Maxed(item))
                switch (item.stat)
                { // nothing more to promise, so it says what there is
                    case Stat.Step:
                        return "each finish pays " + G(N(econ.Pay(z)));
                    case Stat.Reflex:
                        return "there are " + G(econ.Reflexes(z).ToString()) + " of you here";
                    case Stat.Groove:
                        return "a Reflex brings " + G(N(econ.Bring(z)));
                    case Stat.Quick:
                        return G(P(econ.QuickPart(z))) + " of them run at double speed";
                    case Stat.Loud:
                        return G(P(econ.LoudPart(z))) + " of them shout: they pay ten times";
                    case Stat.Tin:
                        return "each finish of " + Old + " pays " + G(N(econ.Pay(z)));
                }
            switch (item.stat)
            {
                case Stat.Step:
                {
                    double a = econ.Pay(z) / (1 + n);
                    return "each finish pays " + G(N(a * (n + 2))) + ", not " + N(a * (n + 1));
                }
                case Stat.Reflex:
                    return n == 0 ? "repeats your best run, for ever" : "one more of you, makes " + G((n + 1).ToString());
                case Stat.Groove:
                    return "a Reflex brings " + G(N(econ.Pay(z) * (econ.Share(z) + .1))) + ", not " + N(econ.Bring(z));
                case Stat.Quick:
                    return G(P(econ.QuickPart(z) + .05)) + " of them run at double speed";
                case Stat.Loud:
                    return G(P(econ.LoudPart(z) + .05)) + " of them shout: they pay ten times";
                case Stat.Breath:
                    return "everything, everywhere, pays " + G(P(Gain() - 1)) + " more";
                case Stat.Shudder:
                    return "all the old courses pay like this one";
                case Stat.Alarm:
                    return "surely it has slept enough";
                case Stat.Next:
                    return "the crowd holds up the way to the next course";
                case Stat.Ability:
                    return item.id == "line" ? "jump again in mid-air"
                        : item.id == "lean" ? "slide low, leap long"
                        : item.id == "bold" ? "drop, and bounce higher than you fell"
                        : item.id == "rewind" ? "be where you were two seconds ago"
                        : "up is down";
                case Stat.Snooze:
                    return "start again, and everything pays far more";
                case Stat.Tin:
                {
                    double more = Gain();
                    return Old + (more > 1.01 ? " pays " + G("×" + N(more)) : " pays far more, once you have finished a later one");
                }
                case Stat.Call:
                    return item.id == "five"
                        ? "five minutes more on the clock, and everybody runs with you"
                        : "from toe to ear, starting with nothing";
                default:
                    return Dish(item.id, n);
            }
        }

        string Old => Main.I.world.runs[item.zone]?.title ?? "an old course";

        /// <summary>How many times more one finish of its course pays with one more of these.</summary>
        double Gain()
        {
            int n = econ.Lv(item.id),
                z = item.zone;
            double was = econ.Pay(z);
            string sewn = "sewn" + z;
            int old = econ.Lv(sewn);
            econ.p.level[item.id] = n + 1;
            if (item.stat == Stat.Tin)
                for (int k = z + 1; k <= Econ.Courses; k++)
                    if (econ.p.best[k] > 0)
                        econ.p.level[sewn] = k;
            double now = econ.Pay(z);
            if (n == 0)
                econ.p.level.Remove(item.id);
            else
                econ.p.level[item.id] = n;
            if (old == 0)
                econ.p.level.Remove(sewn);
            else
                econ.p.level[sewn] = old;
            return was > 0 ? now / was : 1;
        }

        static string Dish(string id, int n)
        {
            switch (id)
            {
                case "jam":
                    return "one jump on a stool buys all you can afford";
                case "toast":
                {
                    double all = 1;
                    foreach (double t in Econ.Toast)
                        all *= t;
                    return "everything pays ×" + Num.Text(n < Econ.Toast.Length ? Econ.Toast[n] : all);
                }
                case "butter":
                    return "five Reflexes on every course, for nothing";
                case "egg":
                    return "the course you ran last pays double, and double again";
                case "tea":
                    return "winks gather faster";
                case "pancakes":
                    return "room for fifteen more Reflexes on every course";
                case "honey":
                    return "the whole crowd runs a quarter faster";
                case "spoon":
                    return "Reflexes stay when you snooze";
                case "milk":
                    return "the crowd runs at full pace while you are away, all day";
                case "daydream":
                    return "one Reflex in ten wanders off and brings back a notion";
                case "cloche":
                    return "nobody knows what it is. everything pays ×25";
                default:
                    return "";
            }
        }

        /// <summary>The smallest line: when it will have paid for itself, or when you can have it.</summary>
        public string Pays()
        {
            if (item.id == "clock" && Main.I != null && Main.I.calling)
                return Main.I.kit.line ? "yours"
                    : Main.I.Ready(item) ? "Underline is in here, take it along"
                    : "finish the course first";
            if (item.id == "clock")
                return "the hand will leave you " + Num.Seconds(econ.CallTime) + ". every Reflex holds it back a little";
            if (Lost)
                return Main.I.Ready(item) ? "it is yours, take it along" : "finish the course first";
            if (econ.Maxed(item))
                return item.ability.Length > 0 ? "yours" : "that is all there is";
            double p = econ.Price(item),
                r = econ.Rate();
            if (!econ.CanBuy(item))
            {
                double miss = p - econ.Purse(item);
                string unit =
                    item.coin == Coin.Winks ? " winks short"
                    : item.coin == Coin.Notions ? " notions short"
                    : " short";
                double rate =
                    item.coin == Coin.Winks ? econ.WinkRate
                    : item.coin == Coin.Notions ? econ.NotionRate()
                    : r;
                return Num.Text(System.Math.Ceiling(miss)) + unit + (rate > 0 ? ", " + Num.Seconds(miss / rate) + " to go" : "");
            }
            if (item.stat >= Stat.Breath)
                return "";
            double b = econ.Payback(item);
            return b > 0 ? "has paid for itself in " + Num.Seconds(b)
                : b < 0 ? "has paid for itself after " + (-b).ToString("0") + (b == -1 ? " finish" : " finishes")
                : "";
        }

        static void Spring(ref float x, ref float v, float to, float k, float d, float dt)
        {
            v += ((to - x) * k - v * d) * dt;
            x += v * dt;
        }

        const float Slack = .78f,
            Flat = .55f,
            Wide = 2.14f; // how high the pictures of a tired and of a squashed stool are, and the room for a price

        public void Tick(float dt, float clock, Vector2 hero)
        {
            bool lost = Lost;
            done = econ.Maxed(item) && !lost;
            bool can = lost ? Main.I.Ready(item) : econ.CanBuy(item);
            double c = econ.Price(item);
            float part =
                done ? 0
                : can ? 1
                : c <= 0 || lost ? 0
                : (float)System.Math.Max(0, System.Math.Min(1, econ.Purse(item) / c));
            if (soak < 0)
            {
                soak = part;
                could = can;
                awake = can ? 1 : 0;
                sit = can ? 1 : Slack;
            }
            soak = part < soak ? Mathf.Lerp(soak, part, 1 - Mathf.Exp(-dt * 9)) : Mathf.MoveTowards(soak, part, dt * 2.4f);
            if (can && !could && soak > .98f)
            {
                could = true;
                sitV += 5.2f;
                swingV += 120;
                gold = 1;
            }
            if (!can)
                could = false;
            awake = Mathf.MoveTowards(awake, could ? 1 : 0, dt * (could ? 9 : 3));
            gold = Mathf.MoveTowards(gold, 0, dt * 1.6f);
            hop = Mathf.MoveTowards(hop, 0, dt * 4.5f);
            wrong = Mathf.MoveTowards(wrong, 0, dt * 1.8f);
            show = Mathf.MoveTowards(show, Main.I.title ? 0 : 1, dt * 2.4f);
            drop = Mathf.MoveTowards(drop, Away ? 1 : 0, dt * 3);
            float u = Mathf.Repeat(clock * .42f + at.x * .13f, 1),
                beg = could && !was ? Mathf.Sin(Mathf.Clamp01(u * 5) * Mathf.PI) * .035f : 0; // now and then it stretches a little: here I am
            float want = was
                ? could
                    ? .84f
                    : soft
                        ? Slack - .08f
                        : .86f
                : could
                    ? 1 + beg
                    : soft
                        ? done
                            ? Slack - .03f
                            : Mathf.Lerp(Slack, Slack + .05f, soak)
                        : .95f;
            for (int i = 0; i < 2; i++)
            {
                Spring(ref sit, ref sitV, want, 300, 13, dt * .5f);
                Spring(ref swing, ref swingV, Mathf.Sin(clock * 1.3f + at.x) * 1.4f, 60, 5, dt * .5f);
            }
            sit = Mathf.Clamp(sit, .42f, 1.18f);
            aim = aimed ? aim + dt : 0;
            near = Mathf.Lerp(near, was || aimed ? 1 : 0, 1 - Mathf.Exp(-dt * 14));
            refresh -= dt;
            if (refresh > 0)
                return;
            refresh = .15f;
            string q = done || lost ? "" : Num.Text(c);
            if (q != shown)
            {
                price.text = shown = q;
                price.fontSize = .80f * Type.K;
                float w = price.preferredWidth,
                    most = q.Length > 5 ? Wide + .74f : Wide;
                if (w > most)
                    price.fontSize *= most / w;
            }
            int n = item.ability.Length > 0 ? 0 : econ.Lv(item.id);
            if (n != owned)
            {
                owned = n;
                count.text = n.ToString();
                count.fontSize = (n > 99 ? .44f : .54f) * Type.K;
                countW = count.preferredWidth;
            }
        }

        /// <summary>Light that falls on the ground around it. Cloth is awake where you can use something.</summary>
        public void Light(RoomView room)
        {
            if (awake > 0)
                room.Wake(at + new Vector2(0, -.9f), 2.5f, awake * .92f);
        }

        static readonly Color cool = new Color(.66f, .70f, .92f),
            spent = new Color(.50f, .50f, .74f);

        public void Draw(Cutouts m, InkMesh glow, float clock)
        {
            var s = Sheet;
            float k = show * show * (3 - 2 * show),
                y = sit,
                x = Mathf.Pow(y, -.45f),
                a = 1 - drop,
                w = k * a;
            bool on = a > 0;
            if (root.gameObject.activeSelf != on)
                root.gameObject.SetActive(on);
            if (drop > .6f && item.ability.Length > 0)
                for (int i = -4; i <= 4; i++)
                    glow.Put(
                        Shape.Dot,
                        at + new Vector2(i * .31f, -.19f - (i & 1) * .05f),
                        .045f,
                        .045f,
                        0,
                        new Color(.07f, .05f, .18f, .42f * drop)
                    ); // it was sewn on here
            if (!on)
                return;
            var p = at + new Vector2(Mathf.Sin(wrong * 26) * wrong * .16f, -.02f);
            float tilt = Mathf.Sin(wrong * 21) * wrong * .05f,
                unit = tall / 2;
            Vector2 X = new Vector2(x, 0) * unit,
                Y = new Vector2(tilt, y) * unit;
            var tint = Color.Lerp(done ? spent : cool, Color.white, Mathf.Max(awake, done ? 0 : near * .35f)).A(a);
            if (awake > 0)
                glow.Glow(
                    at + new Vector2(0, tall * .55f),
                    3.0f + gold * 1.4f,
                    Look.Gold,
                    (.20f + .06f * Mathf.Sin(clock * 2.6f + at.x) + gold * .5f) * awake * a
                );

            // the stool, in one of three poses
            void Pose(string pose, float height, Color c)
            {
                if (c.a > 0)
                {
                    float f = 1 / height;
                    m.Drop(s[cloth + pose], p, new Vector2(X.x * Mathf.Lerp(1, height, .3f), 0), Y * f, c);
                }
            }
            if (!soft)
                m.Drop(s[cloth + (awake < .5f && s.Has(cloth + "_slack") ? "_slack" : "_full")], p, X, Y, tint);
            else if (y < .66f)
                Pose("_flat", Flat, tint);
            else if (awake <= .5f)
                Pose("_slack", Slack, tint);
            else
                Pose("_full", 1, tint);

            float pop = 1 + hop * hop * .22f + gold * .12f;
            if (soft || item.stat == Stat.Tin)
            {
                float size = item.ability.Length > 0 ? .98f
                    : item.stat == Stat.Dream ? 1.30f
                    : item.stat == Stat.Tin ? 1.02f
                    : .86f,
                    high = item.stat == Stat.Tin ? .74f : .77f;
                var c = done
                    ? new Color(.74f, .72f, .90f, a)
                    : Color.Lerp(new Color(.86f, .87f, 1), Color.white, Mathf.Max(awake, near)).A(a);
                m.Drop(s[face], p + Y * (high + hop * .10f), new Vector2(unit * size * pop * Mathf.Lerp(1, x, .5f), 0), Y * size * pop, c);
            }
            bool tab = owned > 0 && k > 0;
            if (count.gameObject.activeSelf != tab)
                count.gameObject.SetActive(tab);
            if (tab)
            {
                bool wide = countW > .56f;
                float t = 1 + hop * .22f;
                var q = p + new Vector2(X.x * 1.34f, 0) + Y * 1.60f;
                m.Drop(s[wide ? "count_wide" : "count"], q, t, -.08f, (done ? cool : Color.white).A(w));
                count.transform.localPosition = q - at;
                count.transform.localRotation = Quaternion.Euler(0, 0, -4.6f);
                count.transform.localScale = Vector3.one * t;
                count.color = Look.Ink.A(w);
            }
            if (gold > .02f)
            {
                float t = 1 - gold,
                    q = Mathf.Sin(Mathf.Clamp01(t * 1.25f) * Mathf.PI);
                if (q > 0)
                    m.Drop(s["tingle"], at + new Vector2(0, tall * (1.28f + t * .42f)), .95f * q, t * 2.4f, Color.white.A(a));
            }

            // the price hangs from it on a string, and gold soaks into the card from the left while you save
            if (k <= 0 || shown.Length == 0)
            {
                price.color = Color.clear;
                return;
            }
            float turn = swing * Mathf.Deg2Rad,
                sc = 1 + gold * .12f + near * .08f;
            Vector2 right = new Vector2(Mathf.Cos(turn), Mathf.Sin(turn)) * sc,
                up = new Vector2(-right.y, right.x),
                mid = p + new Vector2(0, .06f) - up * 1.10f;
            string card = shown.Length > 5 ? "price_wide" : "price";
            var plain = Color.Lerp(new Color(.80f, .82f, .97f), Color.white, Mathf.Max(awake, near, soak * .7f)).A(w);
            var cut = s[card];
            if (soak < 1)
            {
                m.Drop(cut, mid, right, up, plain);
                if (wrong > 0)
                    m.Put(s[card + "_pink"], mid, right, up, plain.A(w * Mathf.Clamp01(wrong * 3)));
                Fill(m, s[card + "_gold"], mid, right, up, clock, plain);
            }
            else
                m.Drop(s[card + "_gold"], mid, right, up, plain);
            price.transform.localPosition = mid - at - up * .07f;
            price.transform.localRotation = Quaternion.Euler(0, 0, swing);
            price.transform.localScale = Vector3.one * sc;
            price.color = Look.Ink.A(w);
        }

        /// <summary>Gold creeps into the card like tea into a napkin: with an uneven edge.</summary>
        void Fill(Cutouts m, Sheet.Cut c, Vector2 p, Vector2 X, Vector2 Y, float clock, Color t)
        {
            if (soak <= .005f)
                return;
            var b = c.box;
            const int N = 7;
            const float edge = .19f; // the dark rim round the card
            float l = b.x,
                r = Mathf.Lerp(b.x + edge, b.z - edge, soak);
            float At(float v) =>
                Mathf.Min(
                    b.z,
                    r + (Mathf.Sin(v * 9 + at.x + clock * .8f) * .035f + Mathf.Sin(v * 21 - at.x) * .02f) * Mathf.Sin(soak * Mathf.PI)
                );
            for (int i = 0; i < N; i++)
            {
                float y0 = Mathf.Lerp(b.y, b.w, i / (float)N),
                    y1 = Mathf.Lerp(b.y, b.w, (i + 1f) / N);
                m.Piece(c, p, X, Y, new Vector2(l, y0), new Vector2(l, y1), new Vector2(At(y1), y1), new Vector2(At(y0), y0), t, t);
            }
        }
    }

    /// <summary>The cloth on a needle that comes up behind a stool while somebody stands on it: what it is, what it does, whether it is worth it.</summary>
    public sealed class Board
    {
        readonly Transform t;
        readonly TextMeshPro name,
            what,
            pays;
        float up,
            upV,
            refresh,
            more;
        ShopButton on;
        Vector2 at;
        string cloth = "name_s";
        float half = 2.6f;
        const float Wide = 6.5f,
            Cut = -1.05f,
            Low = -1.55f; // where the cloth may be stretched, in tiles below the needle
        static readonly (string name, float wide)[] sizes = { ("name_s", 4.7f), ("name_m", 6.3f), ("name_l", 8.5f) };

        public Board(Transform parent)
        {
            t = new GameObject("board").transform;
            t.SetParent(parent, false);
            name = Line(Type.Round, .86f, Look.Cream);
            what = Line(Type.Black, .50f, Look.Cream);
            pays = Line(Type.Black, .45f, Look.Hex("FFCB52"));
            what.textWrappingMode = TextWrappingModes.Normal;
            what.alignment = TextAlignmentOptions.Center;
            what.lineSpacing = -18;
        }

        TextMeshPro Line(TMP_FontAsset f, float size, Color c)
        {
            var q = Type.World(t, "text", f, size, Look.Label + 5);
            q.alignment = TextAlignmentOptions.Capline;
            q.color = c;
            q.rectTransform.sizeDelta = new Vector2(Wide, 1.4f);
            return q;
        }

        public void Tick(float dt, ShopButton b)
        {
            if (b != null && (b.stand > .06f || b.aim > .06f) && on != b)
            {
                on = b;
                at = b.at;
                refresh = 0;
                up = Mathf.Min(up, .3f);
            }
            bool show = b != null && b == on;
            for (int i = 0; i < 2; i++)
            {
                upV += (((show ? 1 : 0) - up) * 330 - upV * (show ? 21 : 34)) * dt * .5f;
                up += upV * dt * .5f;
            }
            if (!show && up < .02f)
            {
                up = 0;
                upV = 0;
                on = null;
            }
            bool live = up > .02f && on != null;
            if (t.gameObject.activeSelf != live)
                t.gameObject.SetActive(live);
            if (!live)
                return;
            refresh -= dt;
            if (refresh > 0)
                return;
            refresh = .1f;
            name.text = on.item.name;
            what.text = on.Effect();
            pays.text = on.Pays();
            what.fontSize = .50f * Type.K;
            float wide = what.GetPreferredValues(what.text, 99, 9).x;
            int n = 1;
            if (wide > Wide * 1.14f)
            {
                what.ForceMeshUpdate();
                n = Mathf.Max(2, what.textInfo.lineCount);
                wide = Wide;
            }
            else if (wide > Wide)
            {
                what.fontSize *= Wide / wide * .995f;
                wide = Wide;
            }
            more = .55f * (n - 1 + (pays.text.Length > 0 ? 1 : 0)) + (n > 1 ? .06f : 0);
            name.transform.localPosition = new Vector3(0, -.70f);
            what.transform.localPosition = new Vector3(0, -1.47f - .28f * (n - 1));
            pays.transform.localPosition = new Vector3(0, -2.03f - .55f * (n - 1));
            float need = Mathf.Max(wide, name.preferredWidth, pays.preferredWidth) + .62f;
            var pick = sizes[sizes.Length - 1];
            foreach (var q in sizes)
                if (q.wide >= need)
                {
                    pick = q;
                    break;
                }
            cloth = pick.name;
            half = pick.wide * .5f + .5f;
        }

        /// <summary>Whether something this wide would be hidden behind the cloth.</summary>
        public bool Over(Vector2 p, float wide) =>
            up > .05f && on != null && Mathf.Abs(p.x - mid.x) < half + wide && Mathf.Abs(p.y - mid.y + 1.3f) < 2.6f + more;

        Vector2 mid;

        public void Draw(Cutouts m, Cam cam)
        {
            if (up <= .02f || on == null)
                return;
            float k = Mathf.Clamp(up, 0, 1.2f);
            var p = at + new Vector2(0, Mathf.Lerp(2.4f, 5.75f + more, k));
            p.x = Mathf.Clamp(p.x, cam.at.x - cam.Hw + half + .2f, cam.at.x + cam.Hw - half - .2f);
            mid = p;
            float turn = (1 - Mathf.Clamp01(up)) * .14f + upV * .006f,
                a = Mathf.Clamp01(up * 4 - .4f),
                z = Mathf.Lerp(.55f, 1, k);
            var X = new Vector2(Mathf.Cos(turn), Mathf.Sin(turn)) * z;
            var Y = new Vector2(-X.y, X.x);
            var c = ShopButton.Sheet[cloth];
            var white = new Color(1, 1, 1, a);
            if (c.shade != null)
                Cloth(m, c.shade, p, X, Y, white);
            Cloth(m, c, p, X, Y, white);
            t.localPosition = p;
            t.localRotation = Quaternion.Euler(0, 0, turn * Mathf.Rad2Deg);
            t.localScale = new Vector3(z, z, 1);
            name.alpha = what.alpha = pays.alpha = a;
        }

        void Cloth(Cutouts m, Sheet.Cut c, Vector2 p, Vector2 X, Vector2 Y, Color w)
        {
            var b = c.box;
            void Strip(float y0, float y1, float drop0, float drop1) =>
                m.Part(c, p, X, Y, new Vector4(b.x, y0, b.z, y1), -drop0, -drop1, w);
            Strip(Cut, b.w, 0, 0);
            Strip(Low, Cut, more, 0);
            Strip(b.y, Low, more, more);
        }
    }
}

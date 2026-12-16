using System.Collections.Generic;
using Hills.Core;
using TMPro;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>One thing on strings: it comes down from the upper edge of the screen, is pulled up again, and swings when something pushes it.</summary>
    public sealed class Hanger
    {
        public readonly RectTransform t;
        public readonly Cloth cloth;
        readonly float far;
        float v,
            sv,
            low;
        public float lift,
            sway;
        public bool Away => lift > far - 2;

        /// <summary>anchor: the corner of the screen it belongs to, box: its size, far: how far up it has to go to be out of sight.</summary>
        public Hanger(Transform parent, string name, Vector2 anchor, Vector2 box, float far)
        {
            this.far = far;
            lift = far;
            t = Ui.Box(parent, name, anchor, Vector2.zero, box, anchor);
            cloth = Ui.Cloth(t, "cloth", Sheet.Kit);
            t.gameObject.SetActive(false);
        }

        public void Push(float k) => sv += k;

        /// <summary>at: where it hangs, in pixels from its corner to the right and down.</summary>
        public void Tick(float dt, bool down, Vector2 at, float size = 1)
        {
            int n = Mathf.Clamp(Mathf.CeilToInt(dt * 240), 1, 40);
            float h = dt / n,
                to = down ? 0 : far; // small steps, so that the springs are the same at any frame rate
            for (int i = 0; i < n; i++)
            {
                v += ((to - lift) * (down ? 130 : 190) - v * (down ? 15 : 24)) * h;
                lift += v * h;
                sv += (-sway * 70 - sv * 3.2f) * h;
                sway += sv * h;
            }
            lift = Mathf.Min(lift, far + 40);
            bool on = down || !Away;
            if (t.gameObject.activeSelf != on)
                t.gameObject.SetActive(on);
            low = at.y / size;
            t.anchoredPosition = new Vector2(at.x + sway, lift * size - at.y);
            t.localScale = new Vector3(size, size, 1);
        }

        /// <summary>A string from the upper edge of the screen down to a point of the thing.</summary>
        public void Rope(float x, float y, float alpha = 1)
        {
            float top = Mathf.Min(lift - low, y - 4) - 10;
            cloth.Rope(
                "string",
                new Vector2(x - sway * (y - top) / Mathf.Max(60, y + 60), top),
                new Vector2(x, y),
                78,
                Color.white.A(alpha)
            );
        }
    }

    /// <summary>
    /// What is written on the glass. There is one place to look at, the upper left corner: one large figure, a word beside it, and one strip of cloth under it. In the hall that is
    /// what you have and a zip that opens as far as you have saved; while you run it is the clock and the way to the finish. What you have learned hangs on the right, hints are a
    /// care label at the lower edge, and headlines are stuffed.
    /// </summary>
    public sealed class Hud
    {
        const float K = 54,
            Big = 180,
            Edge = 56,
            Cap = 40,
            Base = Cap + .70f * Big; // pixels per tile, size of the numerals, distance from the edge, head and foot of the numerals

        sealed class Skill
        {
            public string badge;
            public Hanger h;
            public Prompt keys;
            public bool ready = true,
                had;
            public float spent,
                hop,
                hopV,
                uses,
                told = 1,
                x,
                wide;
        }

        struct Line
        {
            public string big,
                small,
                pic;
            public float life;
            public Color c;
            public bool grand;
        }

        struct Mote
        {
            public Vector2 from,
                bow;
            public float t,
                life,
                size,
                turn;
        }

        public readonly Canvas canvas;
        readonly Camera cam;
        readonly RectTransform root;
        readonly Econ econ;
        readonly Sheet kit;
        readonly Hanger bank,
            clock,
            sign;
        readonly Puffs number,
            time;
        readonly Zip zip = new Zip();
        readonly Skill[] skills = new Skill[5];
        readonly TextMeshProUGUI rate,
            goalName,
            goalPrice,
            pace,
            record,
            course,
            wink,
            notion;
        readonly CanvasGroup bannerG,
            hintG,
            mumbleG;
        readonly RectTransform bannerT,
            hintT,
            mumbleT;
        readonly Cloth bannerC,
            sash,
            hintC,
            mumbleC,
            motesC;
        readonly Puffs banner;
        readonly Prompt banner2,
            hint;
        readonly TextMeshProUGUI mumble;
        readonly Cloth restC;
        int turns,
            recordAt; // the best time stands at the right end of the strip, or at the left one (1) when somebody is running where it was
        readonly Queue<Line> queue = new Queue<Line>();
        readonly List<Mote> motes = new List<Mote>();
        Line now;

        double shown;
        string titleNow = "",
            goalNow = "";
        float bump,
            bumpV,
            pillowLow,
            purses,
            bannerAt,
            bannerLife,
            hintLeft,
            hintK,
            hintV,
            mumbleAt = 99,
            goalK,
            goalHop,
            numberW = 200,
            timeW = 300,
            rateW,
            paceW,
            winkW,
            recordK = 1,
            purseX = 520,
            winkK,
            notionK,
            signAt = 99,
            clockT,
            paceShown,
            leftEnd,
            rightEnd,
            signX,
            signY;

        public float visible = 1;
        public bool touch,
            plain; // only the number, for scenes
        public bool Busy => bannerAt < bannerLife || queue.Count > 0;

        /// <summary>The next big thing to save for: what it is called, what it costs, its picture, and how much of it there is already (0..1).</summary>
        public string goal = "",
            goalCost = "",
            goalPic = "";
        public float goalPart;

        /// <summary>Story scenes can hold back the number, change what stands under it, or hang up a countdown.</summary>
        public double? force;
        public string rateText,
            call,
            callNote;
        public bool callLow;

        /// <summary>In the dream everything is paid for in winks: there they are the large figure, and forty closed eyes fill up under it.</summary>
        public bool dreaming;
        bool dreamt;
        const int Row = 20;

        /// <summary>How far Oi and the best run have come, from 0 to 1, and how many seconds Oi is ahead. Set by the game while the clock runs.</summary>
        public float meAt,
            bestAt,
            ahead;

        public Hud(Transform parent, Camera cam, Econ econ)
        {
            this.econ = econ;
            this.cam = cam;
            kit = Sheet.Kit;
            canvas = Ui.Canvas(parent, "hud", cam, 100);
            root = (RectTransform)canvas.transform;
            Vector2 tl = new Vector2(0, 1),
                top = new Vector2(.5f, 1),
                mid = new Vector2(.5f, .5f),
                low = new Vector2(.5f, 0);
            var nums = Sheet.Get("num");

            sign = new Hanger(root, "course", top, new Vector2(1400, 260), 440); // it hangs 190 lower where the numbers leave no room for it, and has to get out of sight from there, too
            course = Ui.Line(sign.t, Type.Round, 46, Look.Cream);

            bank = new Hanger(root, "tingles", tl, new Vector2(1200, 420), 380);
            number = Ui.Puffs(bank.t, nums, "num_gold_", "num_back_", Big);
            number.unit = .56f;
            rate = Ui.Line(bank.t, Type.Black, 30, Look.Cream, 0);
            goalName = Ui.Line(bank.t, Type.Round, 33, Look.Cream, 0);
            goalPrice = Ui.Line(bank.t, Type.Round, 34, Look.Gold, 1);
            wink = Ui.Line(bank.t, Type.Black, 28, Look.Cream, 0);
            notion = Ui.Line(bank.t, Type.Black, 28, Look.Cream, 0);

            clock = new Hanger(root, "clock", tl, new Vector2(1200, 420), 380);
            time = Ui.Puffs(clock.t, nums, "num_cream_", "num_back_", Big);
            pace = Ui.Line(clock.t, Type.Black, 30, Look.Cream, 0);
            record = Ui.Line(clock.t, Type.Black, 26, Look.Cream, 1);

            string[] badge = { "badge_line", "badge_lean", "badge_bold", "badge_back", "badge_turn" };
            for (int i = 0; i < 5; i++)
            {
                var h = new Hanger(root, badge[i], Vector2.one, new Vector2(320, 260), 280);
                skills[i] = new Skill
                {
                    badge = badge[i],
                    h = h,
                    keys = new Prompt(h.t, Type.Black, 33.75f, Look.Cream),
                };
                skills[i]
                    .keys.Set(
                        i == 1 ? "{lean}"
                        : i == 2 ? "{bold}"
                        : i == 3 ? "{rewind}"
                        : "{jump}{jump}"
                    );
            }

            mumbleT = Ui.Box(root, "mumble", Vector2.one, Vector2.zero, new Vector2(800, 300), mid);
            mumbleG = mumbleT.gameObject.AddComponent<CanvasGroup>();
            mumbleC = Ui.Cloth(mumbleT, "pillow", kit);
            mumble = Ui.Line(mumbleT, Type.Round, 36, Look.Ink);
            mumbleG.alpha = 0;
            hintT = Ui.Box(root, "hint", low, Vector2.zero, new Vector2(1800, 160), low);
            hintG = hintT.gameObject.AddComponent<CanvasGroup>();
            hintC = Ui.Cloth(hintT, "label", kit);
            hint = new Prompt(hintT, Type.Black, 29, Look.Ink);
            hintG.alpha = 0;
            bannerT = Ui.Box(root, "headline", mid, new Vector2(0, 226), new Vector2(1900, 420));
            bannerG = bannerT.gameObject.AddComponent<CanvasGroup>();
            sash = Ui.Cloth(bannerT, "sash", Sheet.Get("menu"));
            bannerC = Ui.Cloth(bannerT, "ribbon", kit);
            banner = Ui.Puffs(bannerT, Sheet.Get("letters"), "let_", "letb_", 150, 2.0f, .76f, .5f);
            banner2 = new Prompt(bannerT, Type.Black, 36, Look.Cream);
            bannerG.alpha = 0;
            motesC = Ui.Cloth(root, "tingles on their way", kit);
            restC = Ui.Cloth(root, "rest", Sheet.Get("menu"));
            restC.enabled = false;
            shown = econ.p.bank;
        }

        /// <summary>The word beside a large figure. Behind it may be the moon, the sky or any cloth, so it stands on a ribbon of its own.</summary>
        static void Beside(Cloth m, TextMeshProUGUI t, ref float w, float x, float y, float dt)
        {
            bool on = t.text.Length > 0;
            if (t.enabled != on)
                t.enabled = on;
            if (!on)
            {
                w = 0;
                return;
            }
            float want = t.preferredWidth + 54;
            w = w <= 0 ? want : Mathf.Max(want, Mathf.Lerp(w, want, 1 - Mathf.Exp(-dt * 12))); // makes room at once and gives it back slowly
            m.Slice("ribbon", new Vector2(x + w * .5f, y), w, K);
            Ui.At(t.rectTransform, x + 27, y);
        }

        // ---------------------------------------------------------------- what others ask for

        /// <summary>Shows a headline at once. pic: something that is pinned on beside it.</summary>
        public void Say(string big, string small, float life = 2.2f, Color? c = null, string pic = null)
        {
            queue.Clear();
            Show(
                new Line
                {
                    big = big,
                    small = small,
                    life = life,
                    c = c ?? Look.Cream,
                    pic = pic,
                }
            );
        }

        /// <summary>Something has changed for good: a ribbon right across the screen, and the word on it as large as it will go.</summary>
        public void Grand(string big, string small, float life = 3.4f, Color? c = null, string pic = null)
        {
            queue.Clear();
            Show(
                new Line
                {
                    big = big,
                    small = small,
                    life = life,
                    c = c ?? Look.Cream,
                    pic = pic,
                    grand = true,
                }
            );
        }

        /// <summary>Shows a headline when the ones before it have had their time.</summary>
        public void Then(string big, string small, float life = 2.2f, Color? c = null, bool grand = false)
        {
            var l = new Line
            {
                big = big,
                small = small,
                life = life,
                c = c ?? Look.Cream,
                grand = grand,
            };
            if (Busy)
                queue.Enqueue(l);
            else
                Show(l);
        }

        void Show(Line l)
        {
            now = l;
            bannerAt = 0;
            bannerLife = l.life;
            float most = l.grand ? 214 : 150,
                room = Mathf.Min(
                    1500,
                    1080 * cam.aspect
                        - (
                            l.grand
                                ? string.IsNullOrEmpty(l.pic)
                                    ? 300
                                    : 460
                                : 140
                        )
                );
            banner.Text(l.big);
            banner.Size = most;
            if (banner.Width > room)
                banner.Size = most * room / banner.Width;
            banner.color = l.c == Look.Cream ? Color.white : Color.Lerp(Color.white, l.c, .85f);
            banner.age = 0;
            banner2.Set(l.small);
            banner2.Size = 36;
        }

        public void Hush()
        {
            queue.Clear();
            bannerLife = Mathf.Min(bannerLife, bannerAt + .3f);
            hintLeft = Mathf.Min(hintLeft, .05f);
        }

        /// <summary>A care label at the lower edge. Whoever has switched off the tips only sees what they have to know.</summary>
        public void Hint(string s, float life = 6, bool must = false)
        {
            if (string.IsNullOrEmpty(s))
            {
                hintLeft = Mathf.Min(hintLeft, .05f);
                return;
            }
            if (!must && !Prefs.Tips)
                return;
            if (hint.Set(s))
                hintK = Mathf.Min(hintK, .2f);
            hintLeft = life;
        }

        public bool Hinting => hintLeft > 0;

        /// <summary>The giant says something into its pillow.</summary>
        public void Mumble(string s)
        {
            mumble.text = s;
            mumbleAt = 0;
        }

        public void Bump(float k = 1)
        {
            bumpV += k * 2.6f;
            bank.Push(k * 26);
        }

        public void Snap() => shown = econ.p.bank;

        public void Snap(double v) => shown = v;

        /// <summary>The clock starts.</summary>
        public void Started()
        {
            paceShown = ahead = meAt = bestAt = 0;
            recordAt = 0;
            recordK = 1;
            clock.Push(90);
        }

        /// <summary>Tingles fly from a place in the world to the number.</summary>
        public void Fly(Vector2 world, int n)
        {
            float h = 1080,
                w = h * cam.aspect;
            var q = cam.WorldToViewportPoint(world);
            var from = new Vector2(q.x * w, (1 - q.y) * h);
            for (int i = 0; i < n && motes.Count < 60; i++)
                motes.Add(
                    new Mote
                    {
                        from = from + Random.insideUnitCircle * 46,
                        bow = Random.insideUnitCircle * 260 + new Vector2(60, 120),
                        t = -.12f - i * .028f,
                        life = Random.Range(.55f, .8f),
                        size = Random.Range(.30f, .46f),
                        turn = Random.Range(-4f, 4f),
                    }
                );
        }

        // ---------------------------------------------------------------- every frame

        static void Write(TMP_Text t, string s)
        {
            if (t.text != s)
                t.text = s;
        }

        public void Tick(float dt, bool running, float runTime, double best, string title, in MotorState oi, in Kit can)
        {
            bool seen = visible > .5f,
                timing = running || call != null;
            float wide = 1080 * cam.aspect,
                s =
                    (
                        touch ? 1.30f
                        : Prefs.Large ? 1.25f
                        : 1
                    ) * Mathf.Min(1, wide / (touch ? 1700 : 1440));
            var safe = Ui.Safe();
            Vector2 left = new Vector2(Edge * (touch ? .9f : 1) + safe.x, 0),
                right = new Vector2(-Edge - safe.y, 0);
            Number(dt, seen && !timing, left, s, running);
            Clock(dt, seen && timing, left, s, running, runTime, best);
            Skills(dt, seen && !touch && !plain, right, s, oi, can);
            Sign(dt, seen && !plain, title, s);
            Rest(dt, seen && !touch);
            Headline(dt);
            Hints(dt, s);
            Pillow(dt, s);
            Motes(dt, left + new Vector2(80, 80) * s, seen && !timing);
        }

        void Number(float dt, bool down, Vector2 at, float s, bool running)
        {
            double to = dreaming ? System.Math.Floor(econ.p.winks + .0001) : force ?? econ.p.bank;
            if (dreaming != dreamt)
            {
                dreamt = dreaming;
                shown = to;
            }
            if (!running || force.HasValue)
            {
                double d = to - shown;
                shown =
                    System.Math.Abs(d) < System.Math.Max(.5, System.Math.Abs(to) * .0005)
                        ? to
                        : shown + d * (1 - System.Math.Exp(-dt * 11));
            }
            bank.Tick(dt, down, at, s);
            Ui.Spring(ref bump, ref bumpV, dt, 0, 340, 13);
            if (bank.Away && !down)
            {
                leftEnd = 0;
                return;
            }

            bool red = shown < 0;
            number.Use(number.Of, red ? "num_cream_" : "num_gold_", "num_back_");
            number.color = red ? new Color(1, .42f, .62f) : Color.white;
            number.Text(Num.Text(System.Math.Floor(shown + 1e-6), true));
            number.Size = Big;
            if (number.Width > 620)
                number.Size = Big * 620 / number.Width;
            number.transform.localScale = Vector3.one * (1 + bump * .16f);
            Ui.At(number.rectTransform, 0, Base - .35f * Big);
            numberW = Mathf.Max(number.Width, Mathf.Lerp(numberW, number.Width, 1 - Mathf.Exp(-dt * 14))); // the words beside it make room at once and come back slowly

            var m = bank.cloth;
            m.Begin();
            bool aim = goal.Length > 0 && !plain && !dreaming;
            goalK = Mathf.MoveTowards(goalK, aim ? 1 : 0, dt * 3.5f);
            float g = goalK * goalK * (3 - 2 * goalK),
                zx = -2,
                zy = Base + 84 - (1 - g) * 26;
            double r = econ.Rate();
            Write(
                rate,
                dreaming
                    ? "of 40 winks"
                    : rateText
                        ?? (
                            r > 0 ? "+" + Num.Text(r) + " a second"
                            : red ? "you owe it sleep"
                            : "tingles"
                        )
            );
            // the small ribbons hang beside the number; in a narrow window, where the badges begin right there, they hang under the strip
            float more = Mathf.Max(winkK, notionK),
                wide = 1080 * cam.aspect,
                room = wide - rightEnd - 8;
            bool under = at.x + s * (numberW + 20 + Mathf.Max(rate.preferredWidth + 54, winkW)) > room;
            purseX = under ? -2 : numberW + 20;
            float rateY = under ? Base + 150 : Mathf.Lerp(Cap + .35f * Big, Cap + 18, more),
                purseY = under ? rateY + 58 : Cap + 76;
            Beside(m, rate, ref rateW, purseX, rateY, dt);

            goalName.alpha = goalPrice.alpha = g;
            if (g > 0)
            {
                if (aim && goalNow != goal + goalCost)
                {
                    if (goalName.text != goal)
                    {
                        goalHop = 1;
                        zip.Tick(0, 0, true);
                    }
                    goalNow = goal + goalCost;
                    goalName.text = goal;
                    goalPrice.text = goalCost;
                    float left = 6.26f * K - goalPrice.preferredWidth - 18;
                    goalName.fontSize = 33;
                    float nw = goalName.preferredWidth;
                    if (nw > left)
                        goalName.fontSize = 33 * left / nw;
                }
                zip.Tick(dt, goalPart);
                bool full = goalPart >= 1;
                var fade = Color.white.A(g);
                zip.Draw(m, new Vector2(zx, zy), K, Look.Hex("FFC545"), tint: fade);
                Ui.At(goalName.rectTransform, zx + .26f * K, zy - 30);
                Ui.At(goalPrice.rectTransform, zx + 6.66f * K, zy - 30);
                goalHop = Mathf.MoveTowards(goalHop, 0, dt * 2);
                float beat = full ? Mathf.Abs(Mathf.Sin(Time.unscaledTime * 4.2f)) : 0,
                    q = (goalPic.StartsWith("badge") ? .94f : .80f) * (1 + beat * .10f + Mathf.Sin(goalHop * Mathf.PI) * .3f);
                if (goalPic.Length > 0)
                {
                    var b = Sheet.Kit[goalPic].box;
                    m.Drop(
                        goalPic,
                        new Vector2(zx + (7.66f + Mathf.Max(0, (b.z - b.x) * .40f - .80f)) * K, zy - .30f * K - beat * 5),
                        K * q,
                        -.10f + beat * .07f,
                        fade
                    );
                }
            }

            double n = System.Math.Floor(econ.p.notions);
            bool slept = econ.p.winks >= Econ.MaxWinks;
            winkW = Purse(
                m,
                wink,
                ref winkK,
                econ.p.naps > 0,
                purseX,
                purseY,
                "pic_wink",
                .46f,
                !dreaming ? Mathf.FloorToInt((float)econ.p.winks + .0001f) + " of 40 winks"
                    : slept ? "a full night"
                    : "another in " + Num.Seconds((1 - econ.p.winks % 1) / econ.WinkRate),
                slept,
                dt
            );
            if (dreaming)
                m.Slice("ribbon", new Vector2(211, Base + 62), 452, K, null, 0, .62f, 1.34f);
            if (dreaming)
                for (int i = 0; i < Econ.MaxWinks; i++)
                {
                    float has = Mathf.Clamp01((float)econ.p.winks - i);
                    m.Put(
                        "pic_wink",
                        new Vector2(12 + i % Row * 21, Base + 52 + i / Row * 24),
                        K * .21f,
                        0,
                        Color.Lerp(new Color(.62f, .58f, .95f, .42f), new Color(1.1f, 1.02f, .80f), has >= 1 ? 1 : has * .6f)
                    );
                }
            Write(notion, Num.Text(n) + (n == 1 ? " notion" : " notions"));
            bool below = winkW > 0 && at.x + s * (purseX + winkW + notion.preferredWidth + 88) > (under ? wide - 24 : room);
            float notionW = Purse(
                m,
                notion,
                ref notionK,
                econ.p.notions > 0 || econ.Lv("daydream") > 0,
                purseX + (below ? 0 : winkW),
                purseY + (below ? 58 : 0),
                "pic_notion",
                .42f,
                notion.text,
                false,
                dt
            );
            purses = below ? Mathf.Max(winkW, notionW) : winkW + notionW;
            leftEnd = at.x + s * (under ? Mathf.Max(numberW, 8.4f * K) : numberW + 20 + Mathf.Max(rateW, purses));
            m.End();
        }

        /// <summary>The other two purses: a ribbon with a picture at its beginning. Returns how much room it needs.</summary>
        float Purse(
            Cloth m,
            TextMeshProUGUI t,
            ref float k,
            bool on,
            float x,
            float y,
            string pic,
            float size,
            string s,
            bool full,
            float dt
        )
        {
            k = Mathf.MoveTowards(k, on ? 1 : 0, dt * 3);
            t.alpha = k;
            if (k <= 0)
                return 0;
            Write(t, s);
            float w = t.preferredWidth + 88,
                b = full ? 1 + Mathf.Abs(Mathf.Sin(Time.unscaledTime * 3)) * .14f : 1;
            x -= (1 - k) * 40;
            var c = Color.white.A(k);
            m.Slice("ribbon", new Vector2(x + w * .5f, y), w, K, c);
            if (kit.Has(pic))
                m.Drop(pic, new Vector2(x + 38, y), K * size * b, 0, c);
            Ui.At(t.rectTransform, x + 70, y);
            return (w + 16) * k;
        }

        void Clock(float dt, bool down, Vector2 at, float s, bool running, float runTime, double best)
        {
            clock.Tick(dt, down, at, s);
            if (clock.Away && !down)
                return;
            clockT += dt;
            bool late = call != null && callLow,
                strip = call == null;
            float beat = late ? Mathf.Abs(Mathf.Sin(Time.unscaledTime * 6.3f)) : 0;
            time.Text(call ?? Num.Clock(runTime));
            time.color = late ? new Color(1, .46f, .62f) : Color.white;
            time.transform.localScale = Vector3.one * (1 + beat * .06f);
            Ui.At(time.rectTransform, 0, Base - .35f * Big);
            timeW = Mathf.Lerp(timeW, time.Room * (late ? 1.06f : 1), 1 - Mathf.Exp(-dt * 20));

            string note;
            int lead = 0;
            if (call != null)
                note = callNote ?? "";
            else if (best <= 0)
                note = "no best yet";
            else if (runTime < .35f)
                note = "best " + Num.Clock(best);
            else
            { // said calmly: it only changes when the lead has really changed
                if (running && Mathf.Abs(ahead - paceShown) > .045f)
                    paceShown = ahead;
                float v = Mathf.Min(paceShown, runTime > best ? (float)best - runTime : 99);
                lead =
                    Mathf.Abs(v) < .03f ? 0
                    : v > 0 ? 1
                    : -1;
                note = lead == 0 ? "level" : Num.Clock(Mathf.Abs(v)) + (v > 0 ? " ahead" : " behind");
            }
            Write(pace, note);
            pace.color =
                lead > 0 ? Look.Hex("7CF0C2")
                : lead < 0 ? Look.Hex("FF9DBD")
                : Look.Cream;
            var m = clock.cloth;
            m.Begin();
            bool under = strip && at.x + s * (timeW + 20 + pace.preferredWidth + 54) > 1080 * cam.aspect - rightEnd - 8;
            Beside(m, pace, ref paceW, under ? 0 : timeW + 20, under ? Base + 128 : Cap + .35f * Big, dt);

            // the way to the finish: running stitches, and a thread that Oi pulls through them
            record.enabled = strip;
            if (strip)
            {
                const float L = 8 * K,
                    From = .30f * K,
                    Way = L - .62f * K;
                float y = Base + 66,
                    step = clockT * 13,
                    me = From + Mathf.Clamp01(meAt) * Way,
                    him = From + Mathf.Clamp01(bestAt) * Way;
                m.Drop("race_band", new Vector2(0, y), K);
                m.Put("race_dashes", new Vector2(0, y), K);
                string thread =
                    best <= 0 ? "race_line_gold"
                    : lead < 0 ? "race_line_late"
                    : "race_line";
                var c = kit[thread];
                float x1 = Mathf.Clamp(me / K, c.box.x, c.box.z);
                if (x1 > c.box.x)
                    m.Piece(
                        c,
                        new Vector4(c.box.x, c.box.y, x1, c.box.w),
                        new Vector2(c.box.x * K, y - c.box.y * K),
                        new Vector2(c.box.x * K, y - c.box.w * K),
                        new Vector2(x1 * K, y - c.box.w * K),
                        new Vector2(x1 * K, y - c.box.y * K),
                        Color.white,
                        Color.white
                    );
                Write(record, best > 0 ? "best " + Num.Clock(best) : "");
                bool leftFree = meAt > .42f && (best <= 0 || bestAt > .42f),
                    rightFree = meAt < .58f && (best <= 0 || bestAt < .58f),
                    stay = recordAt == 0 ? rightFree : leftFree;
                recordK = Mathf.MoveTowards(recordK, stay ? 1 : 0, dt * 7);
                if (recordK <= 0 && (leftFree || rightFree))
                    recordAt = rightFree ? 0 : 1;
                record.alpha = recordK;
                Ui.At(record.rectTransform, recordAt == 0 ? L - .28f * K : .28f * K + record.preferredWidth, y - 21);
                if (best > 0)
                    m.Drop(
                        "reflex",
                        new Vector2(him, y + 4 - Mathf.Abs(Mathf.Sin(step * .9f)) * 3),
                        K * .54f,
                        Mathf.Sin(step * .9f) * .10f
                    );
                m.Drop("oi_right", new Vector2(me, y + 5 - Mathf.Abs(Mathf.Sin(step)) * 4), K * .70f, Mathf.Sin(step) * .12f);
            }
            m.End();
        }

        void Skills(float dt, bool seen, Vector2 at, float s, in MotorState oi, in Kit can)
        {
            if (turns != Inp.turns)
            {
                turns = Inp.turns;
                foreach (var k in skills)
                    k.uses = 0;
            } // who takes up something else in the middle of the game sees the buttons again
            float x = 0;
            rightEnd = touch ? 470 : 0;
            for (int i = 0; i < 5; i++)
            {
                var k = skills[i];
                bool has = i == 0 ? can.line && !can.turn
                    : i == 1 ? can.lean
                    : i == 2 ? can.bold
                    : i == 3 ? can.rewind
                    : can.turn,
                    ready = i == 0 || i == 4 ? oi.lineReady
                    : i == 1 ? oi.leanReady
                    : i == 2 ? oi.boldReady
                    : oi.rewindReady;
                if (has && !k.had)
                    k.uses = 0;
                k.had = has;
                if (has && k.ready && !ready)
                {
                    k.uses++;
                    k.h.Push(((int)k.uses & 1) == 0 ? 130 : -130);
                    k.hopV = -9;
                }
                if (has && !k.ready && ready)
                    k.hopV = 5;
                k.ready = ready;
                k.told = Mathf.MoveTowards(k.told, k.uses < 6 ? 1 : 0, dt * 1.5f);
                Ui.Spring(ref k.hop, ref k.hopV, dt, 0, 420, 15);
                k.spent = Mathf.MoveTowards(k.spent, ready ? 0 : 1, dt * 14);

                if (has && seen && !k.h.t.gameObject.activeSelf)
                    k.h.t.gameObject.SetActive(true);
                if (has)
                {
                    k.wide = Mathf.Lerp(1.75f * K, Mathf.Max(1.75f * K, k.keys.Width), k.told) + 22;
                    k.x = k.h.Away ? x : Mathf.Lerp(k.x, x, 1 - Mathf.Exp(-dt * 12));
                    x += k.wide;
                    if (seen)
                        rightEnd = Mathf.Max(rightEnd, s * x - at.x);
                }
                k.h.Tick(dt, has && seen, new Vector2(at.x + s * ((320 - k.wide) * .5f + 11 - k.x), 0), s);
                if (k.h.Away)
                    continue;

                var m = k.h.cloth;
                m.Begin();
                const float mid = 160,
                    y = 88;
                k.h.Rope(mid, y - .70f * K);
                k.keys.Show(k.told > 0);
                if (k.told > 0)
                {
                    k.keys.alpha = k.told;
                    k.keys.down = !ready;
                    k.keys.Draw(mid, y + 1.40f * K);
                }
                var p = new Vector2(mid, y);
                float turn = k.h.sway * .004f;
                m.Drop(k.badge, p, K * 1.02f, turn, null, 1 - k.hop * .5f, 1 + k.hop);
                if (k.spent > 0 && kit.Has(k.badge + "_spent"))
                    m.Put(k.badge + "_spent", p, K * 1.02f, turn, Color.white.A(k.spent), 1 - k.hop * .5f, 1 + k.hop);
                m.End();
            }
        }

        /// <summary>The name of the course comes down for a moment when Oi walks in.</summary>
        void Sign(float dt, bool seen, string title, float s)
        {
            if (title != titleNow)
            {
                titleNow = title;
                signAt = title.Length > 0 ? 0 : 99;
                course.text = title;
            }
            if (seen)
                signAt += dt;
            bool down = seen && signAt < 2.6f && !Busy;
            bool skin = econ.p.act == 2 && !dreaming && kit.Has("plaster");
            course.color = skin ? Look.Ink : Look.Cream;
            if (skin && course.text.Contains("#FFCB52"))
                course.text = course.text.Replace("#FFCB52", "#C4432C");
            float w = course.preferredWidth + (skin ? 220 : 120),
                half = 540 * cam.aspect,
                a = leftEnd + 36 + w * .5f * s,
                b = half * 2 - rightEnd - 36 - w * .5f * s;
            bool fits = a <= b;
            float ease = sign.Away ? 1 : 1 - Mathf.Exp(-dt * 9);
            signX = Mathf.Lerp(signX, fits ? Mathf.Clamp(half, a, b) - half : 0, ease);
            signY = Mathf.Lerp(signY, fits ? 0 : 190, ease);
            sign.Tick(dt, down, new Vector2(signX, signY), s);
            if (sign.Away && !down)
                return;
            var m = sign.cloth;
            m.Begin();
            const float mid = 700,
                y = 92;
            sign.Rope(mid - w * .5f + 50, y - 30);
            sign.Rope(mid + w * .5f - 50, y - 30);
            if (skin)
                m.Slice("plaster", new Vector2(mid, y), w, K * 1.28f, null, 0, 1.5f);
            else
                m.Slice("ribbon", new Vector2(mid, y), w, K * 1.5f);
            Ui.At(course.rectTransform, mid, y);
            m.End();
        }

        void Headline(float dt)
        {
            bannerAt += dt;
            if (bannerAt >= bannerLife && queue.Count > 0)
                Show(queue.Dequeue());
            float left = bannerLife - bannerAt,
                b = bannerLife <= 0 ? 0 : Mathf.Clamp01(left * (now.grand ? 7 : 4.5f)) * Mathf.Clamp01(bannerAt * 12);
            bannerG.alpha = b;
            if (bannerT.gameObject.activeSelf != b > 0)
                bannerT.gameObject.SetActive(b > 0);
            if (b <= 0)
                return;
            banner.Tick(dt);
            const float mx = 950;
            float outro = Mathf.Clamp01(1 - left / .22f),
                my = 150,
                ry;
            bannerT.localScale = Vector3.one * (now.grand ? 1 : 1 - outro * outro * .25f);
            bool line = !banner2.Empty;
            banner2.Show(line);
            if (line)
            {
                float room = Mathf.Min(1500, 1080 * cam.aspect - 190),
                    w = banner2.Width;
                if (w > room + 2)
                    banner2.Size *= room / w;
            }
            var m = bannerC;
            m.Begin();
            sash.Begin();
            if (now.grand)
            { // the ribbon is pulled right across the screen, and at the end it is pulled out again
                float mid = 366,
                    half = 540 * cam.aspect + 12,
                    to = 1 - Mathf.Pow(1 - Mathf.Clamp01(bannerAt / .34f), 3),
                    from = Mathf.Pow(Mathf.Clamp01(1 - left / .30f), 2),
                    t = Time.unscaledTime;
                var box = sash.sheet["event_ribbon"].box;
                float sx = half * 2 / ((box.z - box.x) * K);
                sash.Bend(
                    "event_ribbon",
                    new Vector2(mx, mid),
                    K,
                    u => new Vector2(Mathf.Sin(u * 9 - t * 1.7f) * .05f, 1),
                    40,
                    null,
                    from,
                    to,
                    sx
                );
                my = mid + 14 - .38f * banner.Size;
                ry = mid + 55;
                banner2.alpha = Mathf.Clamp01((bannerAt - .30f) * 6) * Mathf.Clamp01(left * 6);
            }
            else
            {
                float roll = 1 - Mathf.Exp(-Mathf.Max(0, bannerAt - .16f) * 13);
                ry = my + banner.Size * .5f + 44;
                if (line)
                    m.Slice(
                        "ribbon",
                        new Vector2(mx, ry),
                        Mathf.Max(120, (banner2.Width + 96) * roll),
                        K * 1.28f,
                        Color.white.A(Mathf.Clamp01(roll * 3))
                    );
                banner2.alpha = Mathf.Clamp01((bannerAt - .26f) * 7);
            }
            bool pic = !string.IsNullOrEmpty(now.pic) && kit.Has(now.pic);
            float bx = mx + (pic && now.grand ? 78 : 0);
            Ui.At(banner.rectTransform, bx, my);
            if (line)
                banner2.Draw(mx, ry);
            if (pic)
            {
                float t = Mathf.Max(0, bannerAt - .2f),
                    z = 1 - Mathf.Exp(-t * 9) * Mathf.Cos(t * 15),
                    k = now.pic == "rosette" ? 1.05f
                    : now.pic == "reflex" ? 1.5f
                    : 1.9f;
                m.Drop(
                    now.pic,
                    new Vector2(bx - banner.Width * .5f - (now.grand ? 108 : 120), my + (now.pic == "reflex" ? 74 : -6)),
                    K * k * z,
                    Mathf.Exp(-t * 2.4f) * Mathf.Sin(t * 9) * .4f + .08f
                );
            }
            m.End();
            sash.End();
        }

        void Hints(float dt, float s)
        {
            hintLeft -= dt;
            bool on = hintLeft > 0 && visible > .5f;
            Ui.Spring(ref hintK, ref hintV, dt, on ? 1 : 0, 170, 17);
            hintG.alpha = Mathf.Clamp01(hintK * 2.2f);
            bool live = hintK > .01f || on;
            if (hintT.gameObject.activeSelf != live)
                hintT.gameObject.SetActive(live);
            if (!live)
                return;
            float w = hint.Width + 76;
            const float mx = 900,
                my = 112;
            s = Mathf.Min(s, (1080 * cam.aspect - 50) / (w + 30));
            float low = touch
                ? 22 * s - 5 - Ui.Sill() // under the thumbs' buttons, not between them
                : 8; // under the price tags
            hintT.anchoredPosition = new Vector2(0, (hintK - 1) * 130 - low);
            hintT.localScale = new Vector3(s, s, 1);
            hintC.Begin();
            hintC.Slice("label", new Vector2(mx, my), w, K, null, Mathf.Sin(Time.unscaledTime * 1.3f) * .006f, .9f);
            hintC.End();
            hint.Draw(mx, my);
        }

        float restK;
        Vector2 restAt;
        bool restOver;

        /// <summary>For the mouse: a button to pause in the lower right corner. It only comes when the mouse moves.</summary>
        void Rest(float dt, bool on)
        {
            on &= Inp.mouseIdle < 2.2f && Window.Phone == false;
            restK = Mathf.MoveTowards(restK, on ? 1 : 0, dt * (on ? 6 : 2.5f));
            bool live = restK > 0;
            if (restC.enabled != live)
                restC.enabled = live;
            if (!live)
                return;
            restAt = new Vector2(1080 * cam.aspect - 74, 1080 - 74);
            Inp.Pointer(out var m, out _);
            restOver = OnRest(m);
            restC.Begin();
            restC.Drop("thumb_pause", restAt, 46 * (restOver ? 1.1f : 1), 0, Color.white.A(restK * (restOver ? 1 : .82f)));
            restC.End();
        }

        public bool OnRest(Vector2 screen) => restK > .2f && (Ui.Local(root, screen) - restAt).magnitude < 50;

        void Pillow(float dt, float s)
        {
            mumbleAt += dt;
            float a = Mathf.Clamp01(mumbleAt * 3) * Mathf.Clamp01((3.6f - mumbleAt) * 1.6f);
            mumbleG.alpha = a;
            if (mumbleT.gameObject.activeSelf != a > 0)
                mumbleT.gameObject.SetActive(a > 0);
            if (a <= 0)
                return;
            float t = mumbleAt,
                pop = 1 - Mathf.Exp(-t * 8) * Mathf.Cos(t * 12);
            pillowLow =
                t <= dt
                    ? (now.grand && bannerG.alpha > 0 || queue.Count > 0 && queue.Peek().grand ? 1 : 0)
                    : Mathf.MoveTowards(pillowLow, now.grand && bannerG.alpha > 0 ? 1 : 0, now.grand && bannerG.alpha > 0 ? dt * 4 : 0);
            mumbleT.anchoredPosition = new Vector2(-400 + t * 9, -330 - pillowLow * 360 + t * 10 + Mathf.Sin(t * 2) * 8); // a ribbon across the screen goes first
            mumbleT.localScale = Vector3.one * pop * s;
            mumbleT.localRotation = Quaternion.Euler(0, 0, 4 + Mathf.Sin(t * 1.4f) * 2);
            mumbleC.Begin();
            mumbleC.Slice("pillow", new Vector2(400, 150), Mathf.Max(6.2f * K, mumble.preferredWidth + 110), K, null, 0, 1.5f);
            mumbleC.End();
            Ui.At(mumble.rectTransform, 400, 150);
        }

        void Motes(float dt, Vector2 to, bool home)
        {
            if (motes.Count == 0)
            {
                if (motesC.enabled)
                {
                    motesC.Begin();
                    motesC.End();
                    motesC.enabled = false;
                }
                return;
            }
            motesC.enabled = true;
            motesC.Begin();
            string pic = kit.Has("tingle") ? "tingle" : "tab_gold";
            for (int i = motes.Count - 1; i >= 0; i--)
            {
                var q = motes[i];
                q.t += dt;
                motes[i] = q;
                float k = q.t / q.life;
                if (k >= 1)
                {
                    motes.RemoveAt(i);
                    if (home)
                    {
                        bumpV += .35f;
                        Sfx.Play("count", 1.1f + Random.value * .3f, .12f);
                    }
                    continue;
                }
                if (k < 0)
                    continue;
                float e = k * k * (1.6f - .6f * k),
                    o = Mathf.Sin(k * Mathf.PI);
                var p = Vector2.Lerp(q.from, to, e) + q.bow * o;
                motesC.Put(pic, p, K * q.size * Mathf.Min(1, k * 8) * (1 + o * .3f), q.turn * q.t * 2);
            }
            motesC.End();
        }
    }
}

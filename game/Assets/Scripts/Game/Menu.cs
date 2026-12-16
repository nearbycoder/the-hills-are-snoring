using System;
using System.Collections.Generic;
using Hills.Core;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Hills.Game
{
    /// <summary>The name of the game. SNORING is a range of hills that breathes with the giant, the small line lies on it like a blanket.</summary>
    public static class Sign
    {
        /// <summary>at: left end and foot of the large word, w: its width. Sheet "menu".</summary>
        public static void Draw(Cloth m, Vector2 at, float w, float time, Color? tint = null)
        {
            float k = w / 24.006f,
                kl = .80f * w / 14.487f,
                beat = (Audio.Pulse - .8f) * Mathf.PI / 1.6f,
                foot = Top(.8f) + .42f * k;
            float Breath(float u) => 1 + .042f * Mathf.Sin(beat - u * 1.7f);
            float Top(float q) => (2.65f + 1.5f * Mathf.Pow(Mathf.Cos(Mathf.Min(1, Mathf.Abs(q)) * Mathf.PI * .5f), 1.25f)) * k;
            m.Bend("logo_snoring", at, k, u => new Vector2(0, Breath(u)), 56, tint);
            m.Bend(
                "logo_line",
                at + new Vector2(.10f * w, -foot),
                kl,
                u => new Vector2((Top((u * 2 - 1) * .8f) * Breath(.1f + u * .8f) - Top(.8f)) / kl, 1),
                56,
                tint
            );
        }
    }

    /// <summary>
    /// Title, pause and settings. On the title the choices are ribbons sewn into the left edge of the screen, everything else hangs on two strings in front of the sleeping world.
    /// Whatever is chosen plumps up into a cushion and Oi hops behind its last word, because that is what it is: an exclamation mark.
    /// Works with keys, controller, mouse and fingers without any help from Unity's event system.
    /// </summary>
    public sealed partial class Menu
    {
        public enum Page
        {
            None,
            Title,
            Pause,
            Settings,
            Keys,
            Pad,
            Help,
            Wipe,
            Map,
        }

        /// <summary>One thing to choose. It can simply happen (ok), be buttoned up (on), be pulled open like a zip (get, set), go through a list (say, step), wait for a key (act), or be a place on the body.</summary>
        sealed class Row
        {
            public string label,
                about = "",
                keys;
            public Action ok;
            public Func<float> get;
            public Action<float> set;
            public Func<bool> on;
            public Func<string> say;
            public Action<int> step;
            public Act? act;
            public bool tabs,
                more; // leads to another page
            public Color ink = Look.Cream;
            public int place = -1;

            /// <summary>Its words stand at the left, and at the right there is something to do.</summary>
            public bool Wide => get != null || on != null || say != null || act != null || more;
        }

        sealed class View
        {
            public TextMeshProUGUI label,
                value;
            public Prompt keys;
            public readonly Zip zip = new Zip();
            public float hot,
                hotV,
                pop,
                popV;
            public Vector2 mid,
                size,
                end;
        }

        /// <summary>Rows on a common ground, and Oi among them.</summary>
        sealed class Group
        {
            public RectTransform t,
                words;
            public Cloth low,
                high;
            public readonly List<Row> rows = new List<Row>();
            public readonly List<View> views = new List<View>();
            public int at,
                was = -1;
            public Vector2 from,
                oi;
            public float hop = 1,
                squash,
                squashV;
            public int way = 1;

            public Group Fill(RectTransform t, Cloth low, Cloth high)
            {
                this.t = t;
                this.low = low;
                this.high = high;
                words = Ui.Box(t, "words", Vector2.zero, Vector2.zero, Vector2.zero);
                Ui.Fill(words);
                return this;
            }

            public View this[int i]
            {
                get
                {
                    while (views.Count <= i)
                        views.Add(
                            new View
                            {
                                label = Ui.Line(words, Type.Round, 40, Look.Cream, 0),
                                value = Ui.Line(words, Type.Round, 36, Look.Gold, 1),
                            }
                        );
                    return views[i];
                }
            }
        }

        struct Step
        {
            public Page page;
            public int at;
        }

        const float K = 54,
            Mid = 960,
            Head = 212; // pixels per tile, middle of the hanging cloth, from its needle to the first row
        static readonly Color Pale = Look.Hex("E9DFF8"),
            Rose = Look.Hex("FF9DBB"),
            Wine = Look.Hex("B01E52"),
            Dim = Look.Hex("B9AEDC");
        readonly Canvas canvas;
        readonly Camera cam;
        readonly Main game;
        readonly Group side = new Group(),
            hang = new Group();
        Group now;
        readonly Hanger hanger;
        readonly RawImage still;
        RenderTexture one,
            two;
        Material sleep;
        float stillK;
        readonly RectTransform logoT;
        readonly Cloth logo,
            under;
        readonly TextMeshProUGUI line,
            note;
        readonly Puffs head;

        sealed class Tip
        {
            public TextMeshProUGUI name,
                text;
            public Prompt keys;
            public Lesson what;
        }

        readonly List<Tip> tips = new List<Tip>();
        int tipN;

        /// <summary>The way here: the first page, and every page that was opened from the one before it.</summary>
        readonly List<Step> way = new List<Step>();
        public Page page => way.Count > 0 ? way[way.Count - 1].page : Page.None;
        Page drawn;
        float t,
            life,
            titleK,
            titleV,
            aspect = 16 / 9f;
        int drag = -1;
        public bool Open => way.Count > 0;
        public bool Pauses => Open && way[0].page != Page.Title;
        bool Hanging => Open && page != Page.Title;

        /// <summary>The picture of the sleeping world hides everything behind it, so that there is no need to draw that.</summary>
        public bool Covered => Pauses && stillK >= 1;

        public Menu(Main game, Transform parent, Camera cam)
        {
            this.game = game;
            this.cam = cam;
            canvas = Ui.Canvas(parent, "menu", cam, 120);
            var root = canvas.transform;
            var sheet = Sheet.Get("menu");
            var corner = new Vector2(0, 1);
            var s = Ui.Box(root, "asleep", corner, Vector2.zero, Vector2.zero);
            Ui.Fill(s);
            still = s.gameObject.AddComponent<RawImage>();
            still.raycastTarget = false;
            still.enabled = false;

            var l = Ui.Box(root, "title", corner, Vector2.zero, new Vector2(1920, 1080), corner);
            logoT = Ui.Box(l, "logo", corner, Vector2.zero, new Vector2(1920, 1080), corner);
            logo = Ui.Cloth(logoT, "letters", sheet);
            under = Ui.Cloth(logoT, "ribbon", Sheet.Kit);
            line = Ui.Line(logoT, Type.Black, 27, Look.Cream);
            line.text = "a platformer about not getting up";
            side.Fill(l, Ui.Cloth(l, "ribbons", sheet), Ui.Cloth(l, "oi", Sheet.Kit));

            hanger = new Hanger(root, "hanging", new Vector2(.5f, 1), new Vector2(Mid * 2, 1500), 1260);
            var low = Ui.Cloth(hanger.t, "cloth", sheet);
            low.transform.SetAsFirstSibling();
            Toy(hanger.t);
            head = Ui.Puffs(hanger.t, Sheet.Get("letters"), "let_", "letb_", 120, 2, .76f, .5f);
            hang.Fill(hanger.t, low, hanger.cloth);
            note = Ui.Line(hang.words, Type.Round, 36, Look.Cream);
            now = side;
            Extras(root);
        }

        // ---------------------------------------------------------------- pages

        public void Show(Page p)
        {
            bool first = !Hanging,
                same = page == p;
            if (way.Count > 0)
            {
                var s = way[way.Count - 1];
                s.at = now.at;
                way[way.Count - 1] = s;
            }
            int at = -1,
                known = way.FindIndex(q => q.page == p);
            if (known >= 0)
            {
                at = way[known].at;
                way.RemoveRange(known, way.Count - known);
            }
            else if (p == Page.Title || p == Page.Pause)
                way.Clear();
            way.Add(new Step { page = p });
            t = 0;
            drag = -1;
            now = p == Page.Title ? side : hang;
            now.rows.Clear();
            now.at = 0;
            if (!same)
                now.was = -1;
            Inp.Deaf();
            if (p != Page.Title)
            {
                drawn = p;
                if (first)
                {
                    if (stillK <= 0)
                        Doze();
                }
                else if (!same)
                    hanger.lift = Mathf.Max(hanger.lift, 46);
                if (!same)
                    hanger.Push(first ? 60 : -90);
            }
            Write(p, same);
            if (at >= 0 && at < now.rows.Count)
                now.at = at;
            for (int i = 0; i < Mathf.Max(now.rows.Count, now.views.Count); i++)
            {
                var v = now[i];
                bool on = i < now.rows.Count;
                v.label.gameObject.SetActive(on && !now.rows[i].tabs);
                var r = on ? now.rows[i] : null;
                v.value.gameObject.SetActive(on && (r.get != null || r.on != null || r.say != null));
                bool caps = on && (r.act != null || r.keys != null);
                if (caps && v.keys == null)
                    v.keys = new Prompt(now.words, Type.Round, 28, Look.Cream);
                v.keys?.Show(caps);
                if (!on)
                    continue;
                v.hot = v.hotV = v.pop = v.popV = 0;
                if (r.get != null)
                    v.zip.Tick(0, r.get(), true);
                v.label.text =
                    r.place >= 0
                        ? r.place == 0
                            ? ""
                            : Econ.Roman[r.place]
                        : r.label;
                v.label.font = r.Wide ? Type.Black : Type.Round;
                v.label.fontSize =
                    r.Wide ? 33
                    : r.place >= 0 ? 40
                    : p == Page.Title ? 42
                    : 39;
                float a = r.Wide || p == Page.Title ? 0 : .5f;
                v.label.alignment = a == 0 ? TextAlignmentOptions.CaplineLeft : TextAlignmentOptions.Capline;
                v.label.rectTransform.pivot = new Vector2(a, .5f);
                v.value.alignment = r.say != null ? TextAlignmentOptions.Capline : TextAlignmentOptions.CaplineRight;
                v.value.rectTransform.pivot = new Vector2(r.say != null ? .5f : 1, .5f);
            }
            for (int i = 0; i < tips.Count; i++)
            {
                bool on = p == Page.Help && i < tipN;
                tips[i].name.gameObject.SetActive(on);
                tips[i].text.gameObject.SetActive(on);
                tips[i].keys.Show(on);
            }
            if (p != Page.Title)
                note.gameObject.SetActive(p == Page.Map);
            Dress(p);
        }

        void Write(Page p, bool same)
        {
            bool desktop = Window.Desktop;
            switch (p)
            {
                case Page.Title:
                    Add(Saved ? "Get up again" : "Get up", () => game.Begin());
                    Add("Settings", () => Show(Page.Settings));
                    if (desktop)
                        Add("Quit", Application.Quit);
                    break;
                case Page.Pause:
                    Title("PAUSE");
                    Add("Carry on", Close);
                    if (game.calling)
                        Add("Hang up on the Wake-Up Call", () =>
                        {
                            Close();
                            game.HangUp();
                        });
                    if (game.CanAsk)
                        Add("Show me the way", () =>
                        {
                            Close();
                            game.Ask(true);
                        });
                    else if (game.Guided)
                        Add("I know the way now", () =>
                        {
                            Close();
                            game.Ask(false);
                        });
                    if (game.CanTravel)
                        Add("Go somewhere else", () => Show(Page.Map));
                    Add("How things work", () => Show(Page.Help));
                    Add("Settings", () => Show(Page.Settings));
                    Add("Back to the title", () =>
                    {
                        game.Store();
                        game.ToTitle();
                    });
                    if (desktop)
                        Add("Quit", () =>
                        {
                            game.Store();
                            Application.Quit();
                        });
                    break;
                case Page.Settings:
                    if (!same)
                        Title("SETTINGS", 92);
                    Setup();
                    break;
                case Page.Keys:
                    if (!same)
                        Title("KEYBOARD", 92);
                    Keyboard();
                    break;
                case Page.Pad:
                    if (!same)
                        Title("CONTROLLER", 92);
                    Controller();
                    break;
                case Page.Map:
                    Title("WHERE TO?");
                    foreach (int z in game.Places())
                    {
                        int to = z;
                        now.rows.Add(
                            new Row
                            {
                                label = game.world.runs[z].title,
                                place = z,
                                ok = () =>
                                {
                                    Close();
                                    game.Travel(to);
                                },
                            }
                        );
                        if (z == game.zone)
                            now.at = now.rows.Count - 1;
                    }
                    if (game.CanDream)
                        now.rows.Add(
                            new Row
                            {
                                label = "The dream",
                                place = 0,
                                ok = () =>
                                {
                                    Close();
                                    game.Travel(0);
                                },
                            }
                        );
                    Add("Stay here", Back);
                    break;
                case Page.Help:
                    Title("HOW THINGS WORK");
                    tipN = 0;
                    foreach (var q in game.Lessons())
                        Explain(q);
                    Add("Done", Back);
                    break;
                case Page.Wipe:
                    Title("FORGET IT ALL?");
                    Add("No, let it sleep", Back);
                    Add(
                        "Yes, start from the toe",
                        () =>
                        {
                            way.Clear();
                            game.Forget();
                        },
                        Rose
                    );
                    break;
            }
        }

        void Title(string s, float size = 112)
        {
            head.Text(s);
            head.Size = size;
            float room = Width(drawn) - 190;
            if (head.Width > room)
                head.Size = size * room / head.Width;
            head.age = 0;
        }

        Row Add(Row r)
        {
            now.rows.Add(r);
            return r;
        }

        Row Add(string s, Action ok, Color? ink = null) =>
            Add(
                new Row
                {
                    label = s,
                    ok = ok,
                    ink = ink ?? Look.Cream,
                }
            );

        bool Saved => game.p != null && game.p.played > 5;

        void Explain(Lesson q)
        {
            if (tipN >= tips.Count)
            {
                var u = Ui.Line(hang.words, Type.Black, 24, Pale, 0);
                u.textWrappingMode = TextWrappingModes.Normal;
                u.alignment = TextAlignmentOptions.TopLeft;
                u.lineSpacing = -8;
                u.rectTransform.pivot = new Vector2(0, 1);
                u.rectTransform.sizeDelta = new Vector2(440, 80);
                tips.Add(
                    new Tip
                    {
                        name = Ui.Line(hang.words, Type.Round, 32, Look.Gold, 0),
                        text = u,
                        keys = new Prompt(hang.words, Type.Black, 22, Look.Cream),
                    }
                );
            }
            var v = tips[tipN++];
            v.what = q;
            v.name.text = q.name;
            v.text.text = q.text;
            v.keys.Set(q.keys);
        }

        public void Close()
        {
            if (Pauses)
                Inp.locked = false;
            way.Clear();
            Inp.Deaf();
            Inp.Hush();
            PlayerPrefs.Save();
            Sfx.Play("close");
        }

        void Back()
        {
            PlayerPrefs.Save();
            if (way.Count < 2)
                Close();
            else
                Show(way[way.Count - 2].page);
        }

        /// <summary>Takes one last picture of the world and puts it to sleep.</summary>
        void Doze()
        {
            int h = 540,
                w = Mathf.Max(1, Mathf.RoundToInt(h * cam.aspect));
            if (sleep == null)
                sleep = Look.Mat("Sleep");
            if (one == null || one.width != w)
            {
                if (one != null)
                {
                    one.Release();
                    two.Release();
                }
                one = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { name = "asleep" };
                two = new RenderTexture(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { name = "asleep, too" };
            }
            float a = cam.aspect;
            var to = cam.targetTexture;
            game.Away(true);
            cam.targetTexture = one;
            cam.aspect = a;
            cam.Render();
            cam.targetTexture = to;
            if (to == null)
                cam.ResetAspect();
            else
                cam.aspect = a;
            game.Away(false);
            Graphics.Blit(one, two, sleep, 0);
            Graphics.Blit(two, one, sleep, 1);
            Graphics.Blit(one, two, sleep, 2);
            still.texture = two;
        }

        // ---------------------------------------------------------------- every frame

        public void Tick(float dt, float clock)
        {
            t += dt;
            life += dt;
            aspect = Ui.Eye != null || Qa.Manual ? cam.aspect : (float)Screen.width / Mathf.Max(1, Screen.height); // a camera that is switched off does not notice when the window changes
            stillK = Mathf.MoveTowards(stillK, Hanging ? 1 : 0, dt * (Hanging ? 6 : 5));
            still.enabled = stillK > 0;
            if (stillK > 0)
            {
                still.color = new Color(1, 1, 1, stillK * stillK * (3 - 2 * stillK));
                if (one != null)
                {
                    float r = aspect * one.height / one.width;
                    still.uvRect = r < 1 ? new Rect((1 - r) / 2, 0, r, 1) : new Rect(0, (1 - 1 / r) / 2, 1, 1 / r);
                }
            }
            bool eye = !Covered || Ui.Eye != null;
            if (cam.enabled != eye)
                cam.enabled = eye;
            if (Open && t >= .12f)
                Choose();
            Side(dt);
            Hang(dt);
            Legend(dt);
            bool on = Open || stillK > 0 || side.t.gameObject.activeSelf || !hanger.Away;
            if (canvas.enabled != on)
                canvas.enabled = on;
        }

        void Choose()
        {
            var g = now;
            var rows = g.rows;
            if (Inp.Listening != null)
            {
                if (Inp.Click(out _) || t > 9)
                {
                    Inp.Deaf();
                    Sfx.Play("close");
                }
                return;
            }
            if (Inp.pause && !Inp.back && Pauses)
            {
                Close();
                return;
            }
            if (Inp.back && page != Page.Title)
            {
                if (page != Page.Pause)
                    Sfx.Play("close");
                Back();
                return;
            }
            if (rows.Count == 0)
                return;
            if (page == Page.Settings && Inp.page != 0)
            {
                Turn(Inp.page);
                return;
            }
            int nx = Inp.navX,
                ny = -Inp.navY;
            if (page == Page.Map || page == Page.Pad)
            {
                if (nx != 0 || ny != 0)
                {
                    int to = Toward(nx, ny);
                    if (to >= 0)
                        Go(to);
                }
            }
            else if (ny != 0)
                Go((g.at + ny + rows.Count) % rows.Count);
            else if (nx != 0 && Change(g.at, nx))
                return;
            if (Inp.Pointer(out var m, out bool moved) && moved && drag < 0)
            {
                var q = Ui.Local(g.t, m);
                for (int i = 0; i < rows.Count; i++)
                    if (!rows[i].tabs && In(g[i], q, 0))
                        Go(i);
            }
            if (Inp.Click(out var c))
            {
                var q = Ui.Local(g.t, c);
                drag = -1;
                int hit = -1;
                for (int i = 0; i < rows.Count; i++)
                    if (In(g[i], q, 5))
                        hit = i;
                if (hit >= 0)
                {
                    var r = rows[hit];
                    Go(hit);
                    if (r.tabs)
                    {
                        int to = Mathf.Clamp(Mathf.FloorToInt((q.x - tabX) / tabStep), 0, Tabs.Length - 1);
                        if (to != tab)
                            Turn(to - tab);
                        return;
                    }
                    if (r.get != null && q.x > ZipX - 30 && q.x < ZipX + Zip.Length * K + 30)
                        drag = hit;
                    else if (r.step != null)
                    {
                        Change(hit, q.x < StepX ? -1 : 1);
                        return;
                    }
                    else
                    {
                        Do(hit);
                        return;
                    }
                }
                else if (page == Page.Title && !Saved)
                {
                    game.Begin();
                    return;
                }
            }
            if (drag >= 0 && drag < rows.Count && Inp.Held(out var h))
            {
                float x = Ui.Local(g.t, h).x - ZipX,
                    v = Mathf.Round(Mathf.Clamp01((x / K - Zip.From) / (Zip.To - Zip.From)) * 20) / 20;
                if (Mathf.Abs(rows[drag].get() - v) > .001f)
                {
                    rows[drag].set(v);
                    Sfx.Play("click", .8f + v * .5f);
                }
            }
            else
                drag = -1;
            if (Inp.ok)
            {
                if (rows[g.at].step != null)
                    Change(g.at, 1);
                else
                    Do(g.at);
                return;
            }
            if (page == Page.Title && !Saved && Inp.any && !Inp.pause && Inp.navX == 0 && Inp.navY == 0 && t > .6f && g.at == 0)
                game.Begin();
            void Go(int i)
            {
                if (i == g.at)
                    return;
                g.way = i > g.at ? 1 : -1;
                g.at = i;
                Sfx.Play("click");
            }
        }

        static bool In(View v, Vector2 p, float grow) =>
            Mathf.Abs(p.x - v.mid.x) < v.size.x * .5f + grow && Mathf.Abs(p.y - v.mid.y) < v.size.y * .5f + grow;

        void Do(int i)
        {
            var r = now.rows[i];
            now[i].popV = 6;
            if (r.ok == null)
                return;
            Sfx.Play("open");
            r.ok();
        }

        /// <summary>Left and right: pulls a zip, buttons something up, goes through a list. Says whether the page has been written anew.</summary>
        bool Change(int i, int by)
        {
            var r = now.rows[i];
            if (r.tabs)
            {
                Turn(by);
                return true;
            }
            if (r.step != null)
            {
                now[i].popV = 5;
                Sfx.Play("click");
                r.step(by);
            }
            else if (r.get != null)
            {
                now[i].popV = 5;
                if (r.on != null && !r.on())
                {
                    if (by > 0)
                        r.ok();
                }
                else
                    r.set(Mathf.Round((r.get() + by * .1f) * 20) / 20);
                Sfx.Play("click");
            }
            else if (r.on != null && r.on() != by > 0)
                Do(i);
            return false;
        }

        /// <summary>The nearest thing in a direction: what lies straight ahead counts more than what lies beside it.</summary>
        int Toward(int dx, int dy)
        {
            var g = now;
            var from = g[g.at].mid;
            int best = -1;
            float least = float.MaxValue;
            for (int i = 0; i < g.rows.Count; i++)
            {
                if (i == g.at)
                    continue;
                var d = g[i].mid - from;
                float ahead = d.x * dx + d.y * dy,
                    beside = Mathf.Abs(d.x * dy) + Mathf.Abs(d.y * dx),
                    q = ahead + beside * 2.5f;
                if (ahead > 12 && q < least)
                {
                    least = q;
                    best = i;
                }
            }
            return best;
        }

        /// <summary>How plump every row is, and where Oi stands. Returns how far the row is on its way from a ribbon (0) to a cushion (1).</summary>
        static float Plump(Group g, int i, bool live, float dt)
        {
            var v = g[i];
            Ui.Spring(ref v.hot, ref v.hotV, dt, live && i == g.at ? 1 : 0, 300, 19);
            Ui.Spring(ref v.pop, ref v.popV, dt, 0, 380, 14);
            return v.hot;
        }

        void Oi(Group g, float dt, float k)
        {
            if (g.rows.Count == 0)
                return;
            var to = g[g.at].end;
            if (g.was < 0)
            {
                g.was = g.at;
                g.hop = 1;
                g.from = to;
                g.squashV = 5;
            }
            else if (g.was != g.at)
            {
                g.was = g.at;
                g.from = g.oi;
                g.hop = 0;
            }
            if (g.hop < 1)
            {
                g.hop = Mathf.Min(1, g.hop + dt * 5.2f);
                if (g.hop >= 1)
                    g.squashV = -8;
            }
            float u = g.hop,
                e = u * u * (3 - 2 * u),
                air = Mathf.Sin(u * Mathf.PI),
                far = (g.from - to).magnitude;
            Ui.Spring(ref g.squash, ref g.squashV, dt, 0, 460, 15);
            g.oi = Vector2.Lerp(g.from, to, e) - new Vector2(0, air * Mathf.Min(54, 20 + far * .3f));
            float sy = 1 + g.squash + air * .14f + Mathf.Sin(life * 3.1f) * .018f;
            g.high.Drop("oi_right", g.oi, k, u < 1 ? (to.x - g.from.x) * -.0006f * air : Mathf.Sin(life * 1.55f) * .03f, null, 2 - sy, sy);
        }

        // ---------------------------------------------------------------- the title

        void Side(float dt)
        {
            bool on = page == Page.Title;
            Ui.Spring(ref titleK, ref titleV, dt, on ? 1 : 0, on ? 46 : 120, on ? 10 : 22);
            bool live = on || titleK > .01f;
            if (side.t.gameObject.activeSelf != live)
                side.t.gameObject.SetActive(live);
            if (!live)
            {
                titleK = titleV = 0;
                return;
            }
            float wide = 1080 * aspect,
                s = Mathf.Min(Inp.touchUsed ? 1.14f : 1, (wide - 24) / 940);
            var safe = Ui.Safe();
            side.t.localScale = new Vector3(s, s, 1);
            float x0 = 92 + safe.x / s;
            Logo((1 - titleK) * -470, x0 - 92);
            var m = side.low;
            m.Begin();
            side.high.Begin();
            for (int i = 0; i < side.rows.Count; i++)
            {
                var v = side[i];
                float h = Plump(side, i, on, dt),
                    y = 514 + i * 84,
                    tw = v.label.preferredWidth,
                    inn = Mathf.Clamp01(titleK * 1.5f - .25f - i * .13f);
                inn = 1 - Mathf.Pow(1 - inn, 3);
                float w = x0 + tw + Mathf.LerpUnclamped(54, 96, h),
                    off = (inn - 1) * (w + 90);
                bool puff = h > .30f;
                m.Slice(
                    puff ? "row_on" : "row_off",
                    new Vector2(off + (w - K * 1.5f) * .5f, y),
                    w + K * 1.5f + K * .4f,
                    K,
                    null,
                    0,
                    1.2f,
                    (puff ? Mathf.LerpUnclamped(.72f, 1, h) : 1 + h * .5f) + v.pop
                );
                float b = 1 + h * .05f;
                v.label.color = puff ? Look.Ink : side.rows[i].ink;
                v.label.rectTransform.localScale = new Vector3(b, b, 1);
                Ui.At(v.label.rectTransform, off + x0, y);
                v.mid = new Vector2(w * .5f, y);
                v.size = new Vector2(w, 84);
                v.end = new Vector2(off + x0 + tw * b + 31, y + 18);
            }
            m.End();
            if (on)
                Oi(side, dt, K * .50f);
            side.high.End();
        }

        void Logo(float lift, float dx)
        {
            Ui.At(logoT, dx, lift);
            logo.Begin();
            Sign.Draw(logo, new Vector2(62, 352), 840, life);
            logo.End();
            under.Begin();
            under.Slice("ribbon", new Vector2(482, 402), line.preferredWidth + 56, K);
            under.End();
            Ui.At(line.rectTransform, 482, 402);
        }

        // ---------------------------------------------------------------- the cloth

        static float Width(Page p) =>
            p == Page.Settings ? 1120
            : p == Page.Keys ? 1000
            : p == Page.Pad ? 1500
            : p == Page.Help ? 1260
            : p == Page.Map ? 1500
            : 780;

        float top,
            high,
            ZipX,
            StepX;
        int Cols => Mathf.Max(1, Mathf.Min(hang.rows.Count - 1, Inp.touchUsed ? 8 : 10));

        void Hang(float dt)
        {
            bool down = Hanging;
            float wide = 1080 * aspect,
                w = Width(drawn),
                s = Mathf.Min(Inp.touchUsed ? 1.14f : 1, (wide - 40) / (w + 110));
            hanger.Tick(dt, down, Vector2.zero, s);
            if (hanger.Away && !down)
                return;
            float room = 1080 / s,
                cx = Mid;
            var m = hang.low;
            var q = hang.high;
            m.Begin();
            q.Begin();
            int n = hang.rows.Count;
            head.Tick(dt);
            if (drawn == Page.Map)
                Places(dt, down, room, cx);
            else if (drawn == Page.Settings)
                Cards(dt, down, room, w);
            else if (drawn == Page.Keys)
                Caps(dt, down, room, w);
            else if (drawn == Page.Pad)
                Plush(dt, down, room, w);
            else
            {
                float rows = drawn == Page.Help ? Mathf.Ceil(tipN * .5f) * 116 + 22 : 0,
                    pitch = n < 2 ? 90 : Mathf.Min(90, (room - 70 - Head - 70 - rows) / (n - 1));
                Panel(w, Head + rows + (n - 1) * pitch + 70, room, 82);
                float l = cx - w * .5f,
                    r = cx + w * .5f;
                if (drawn == Page.Help)
                    for (int i = 0; i < tipN; i++)
                    {
                        var v = tips[i];
                        float x = l + 64 + (i & 1) * (w * .5f - 22),
                            y = top + Head + 4 + (i >> 1) * 116;
                        string pic = v.what.pic;
                        float z =
                            pic.StartsWith("badge") ? 1.0f
                            : pic == "hoop" ? .40f
                            : pic.StartsWith("seat") ? .44f
                            : pic.StartsWith("arrow") ? .84f
                            : .90f;
                        q.Drop(
                            pic == "arrow_left" ? "arrow" : pic,
                            new Vector2(
                                x + 44,
                                y
                                    + (
                                        pic.StartsWith("seat") ? 26
                                        : pic == "reflex" ? 36
                                        : 4
                                    )
                            ),
                            K * z,
                            Mathf.Sin(life * 1.3f + i) * .03f + (pic == "arrow_left" ? Mathf.PI : 0)
                        );
                        Ui.At(v.name.rectTransform, x + 112, y - 24);
                        v.keys.Draw(x + 112 + v.name.preferredWidth + 16, y - 25, 0);
                        Ui.At(v.text.rectTransform, x + 112, y - 2);
                    }
                for (int i = 0; i < n; i++)
                    Draw(i, top + Head + rows + i * pitch, l, r, pitch, down, dt);
            }
            if (drawn != Page.Map && (down || hanger.lift < 600))
                Oi(hang, dt, K * .52f);
            m.End();
            q.End();
        }

        /// <summary>The cloth itself, on two strings, with its headline.</summary>
        void Panel(float w, float tall, float room, float title)
        {
            high = tall;
            top = Mathf.Max(drawn == Page.Help || drawn == Page.Pause ? 64 : 44, (room - high) * .5f - 14);
            float l = Mid - w * .5f,
                r = Mid + w * .5f;
            hanger.Rope(l - .42f * K, top + 4);
            hanger.Rope(r + .36f * K, top + 4);
            hang.low.Slab("panel", new Vector4(l, top, r, top + high), new Vector4(-8.2f, -13.4f, 8.2f, 0), K, new Vector4(1, 1.4f, 1, 1));
            Ui.At(head.rectTransform, Mid, top + title);
        }

        /// <summary>One row: the cushion behind it while it is chosen, its words, and whatever there is to pull, to button up or to press.</summary>
        void Draw(int i, float y, float l, float r, float pitch, bool down, float dt)
        {
            var v = hang[i];
            var row = hang.rows[i];
            var m = hang.low;
            var q = hang.high;
            float h = Plump(hang, i, down, dt),
                tw = v.label.preferredWidth,
                b = 1 + h * .04f,
                cx = (l + r) * .5f,
                w = r - l;
            bool puff = h > .3f;
            float half = row.Wide ? w * .5f - 18 : Mathf.Max(230, tw * .5f + 100),
                tall = Mathf.LerpUnclamped(.72f, 1, h) + v.pop;
            if (puff)
                m.Slice(
                    "row_band",
                    new Vector2(cx, y),
                    (half * 2 + K * .4f) * Mathf.LerpUnclamped(.94f, 1, h),
                    K,
                    null,
                    0,
                    1.2f,
                    tall * Mathf.Min(1, pitch / 91)
                );
            v.label.color = puff
                ? row.ink == Look.Cream
                    ? Look.Ink
                    : Wine
                : row.ink;
            v.label.rectTransform.localScale = new Vector3(b, b, 1);
            v.mid = new Vector2(cx, y);
            v.size = new Vector2(half * 2, pitch - 2);
            float x = row.Wide ? l + 62 : cx - 20 * h;
            Ui.At(v.label.rectTransform, x, y);
            v.end = new Vector2(row.Wide ? x + tw * b + 30 : x + tw * b * .5f + 31, y + 18);
            var print = puff ? Look.Ink : Look.Gold;
            float edge = r - 62;
            if (!row.Wide)
                return;
            if (row.on != null)
            {
                float z = K * (1 + v.pop * .8f);
                q.Drop(row.on() ? "toggle_on" : "toggle_off", new Vector2(edge - 1.36f * K, y), z);
                edge -= 2.72f * K + 24;
            }
            if (row.get != null)
            {
                ZipX = r - 715;
                v.zip.Tick(dt, row.get());
                v.zip.Draw(q, new Vector2(ZipX, y - 2), K, Look.Hex("FFE9C4"), true, .46f, "zip_pull_cream");
            }
            if (row.get != null || row.on != null)
            {
                int part = row.get != null ? Mathf.RoundToInt(row.get() * 20) : 0;
                string say =
                    row.get == null
                        ? row.on()
                            ? "on"
                            : "off"
                        : part == 0 && row.on != null
                            ? "off"
                            : (part * .5f).ToString("0.#", System.Globalization.CultureInfo.InvariantCulture);
                if (v.value.text != say)
                    v.value.text = say;
                v.value.color =
                    puff ? Look.Ink
                    : say == "off" ? Dim
                    : Look.Gold;
                Ui.At(v.value.rectTransform, edge, y);
            }
            if (row.say != null)
            {
                const float Room = 206;
                StepX = edge - 29 - Room;
                float z = 22 * (1 + h * .12f + v.pop);
                m.Drop("thumb_right", new Vector2(edge - 29, y), z);
                m.Drop("thumb_left", new Vector2(edge - 29 - Room * 2, y), z);
                string say = row.say();
                if (v.value.text != say)
                {
                    v.value.text = say;
                    v.value.fontSize = 36;
                    float much = v.value.preferredWidth;
                    if (much > Room * 2 - 76)
                        v.value.fontSize = 36 * (Room * 2 - 76) / much;
                }
                v.value.color = print;
                Ui.At(v.value.rectTransform, StepX, y);
            }
            if (row.more)
            {
                m.Drop("thumb_right", new Vector2(edge - 29, y), 22 * (1 + h * .12f + v.pop));
                edge -= 82;
            }
            if (v.keys != null && (row.keys != null || row.act != null))
            {
                bool wait = row.act != null && Inp.Listening == row.act && down;
                v.keys.Set(wait ? "press a key" : row.keys);
                v.keys.Ink = print;
                v.keys.alpha = wait ? .72f + .28f * Mathf.Sin(life * 7) : 1;
                v.keys.Draw(edge, y, 1);
            }
        }

        /// <summary>All the places one can go to: covered buttons with numbers, sewn onto ribbons.</summary>
        void Places(float dt, bool down, float room, float cx)
        {
            int n = hang.rows.Count - 1,
                cols = Cols,
                lines = Mathf.CeilToInt(n / (float)cols);
            float step = Mathf.Min(150, 1400f / cols),
                all = 190 + lines * 170 + 150;
            top = Mathf.Max(60, (room - all) * .42f);
            Ui.At(head.rectTransform, cx, top + 70);
            float left = cx - head.Width * .42f,
                right = cx + head.Width * .42f;
            hanger.Rope(left, top + 24);
            hanger.Rope(right, top + 24);
            var q = hang.high;
            for (int j = 0; j < lines; j++)
            {
                int count = Mathf.Min(cols, n - j * cols);
                float y = top + 230 + j * 170,
                    w = count * step + 70;
                hanger.Rope(cx - w * .5f + 40, y - 20);
                hanger.Rope(cx + w * .5f - 40, y - 20);
                q.Slice("ribbon", new Vector2(cx, y), w, K * 1.3f);
            }
            for (int i = 0; i <= n; i++)
            {
                var v = hang[i];
                var row = hang.rows[i];
                float h = Plump(hang, i, down, dt);
                if (i == n)
                {
                    float yy = top + 230 + lines * 170 + 96,
                        tw = v.label.preferredWidth,
                        half = Mathf.Max(210, tw * .5f + 100);
                    if (h > .3f)
                        hang.low.Slice(
                            "row_band",
                            new Vector2(cx, yy),
                            half * 2 + K * .4f,
                            K,
                            null,
                            0,
                            1.2f,
                            Mathf.LerpUnclamped(.72f, 1, h) + v.pop
                        );
                    v.label.color = h > .3f ? Look.Ink : Look.Cream;
                    Ui.At(v.label.rectTransform, cx - 20 * h, yy);
                    v.mid = new Vector2(cx, yy);
                    v.size = new Vector2(half * 2, 88);
                    v.end = new Vector2(cx - 20 * h + tw * .5f + 31, yy + 18);
                    continue;
                }
                int line = i / cols,
                    count = Mathf.Min(cols, n - line * cols);
                var p = new Vector2(cx + (i % cols - (count - 1) * .5f) * step, top + 230 + line * 170);
                float k = K * (1.34f + .34f * h + v.pop * .5f);
                q.Drop("disc_no", p, k);
                if (row.place == 0)
                    q.Drop("pic_snooze", p, k * .62f);
                Ui.At(v.label.rectTransform, p.x, p.y);
                v.label.rectTransform.localScale = Vector3.one * (1 + .25f * h);
                v.label.color = row.place == game.zone ? Look.Gold : Look.Cream;
                v.mid = p;
                v.size = new Vector2(step, 150);
                v.end = p - new Vector2(0, k * .60f);
            }
            var sel = hang.rows[hang.at];
            bool place = sel.place >= 0;
            note.alpha = place ? 1 : 0;
            if (place)
            {
                double best = game.p.best[Mathf.Max(0, sel.place)];
                string s = sel.label + (sel.place > 0 && best > 0 ? "   <color=#FFC94A>" + Num.Clock(best) + "</color>" : "");
                if (note.text != s)
                    note.text = s;
                float y = top + 230 + lines * 170 - 8;
                q.Slice("ribbon", new Vector2(cx, y), note.preferredWidth + 90, K * 1.2f);
                Ui.At(note.rectTransform, cx, y);
            }
            Oi(hang, dt, K * .62f);
        }
    }
}

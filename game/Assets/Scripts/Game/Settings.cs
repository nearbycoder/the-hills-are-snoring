using System;
using System.Collections.Generic;
using Hills.Core;
using TMPro;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>The part of the menu in which things are set up: four cards with tabs, the keys, and a controller made of plush on which every button can be given away.</summary>
    public sealed partial class Menu
    {
        static readonly string[] Tabs = { "General", "Sound", "Picture", "Controls" };
        int tab;
        readonly TextMeshProUGUI[] tabT = new TextMeshProUGUI[4];
        float tabX,
            tabStep = 1;
        Prompt about,
            legend;
        RectTransform legendT;
        string news = "";
        float newsT;

        void Extras(Transform root)
        {
            for (int i = 0; i < 4; i++)
            {
                tabT[i] = Ui.Line(hang.words, Type.Round, 35, Look.Cream);
                tabT[i].text = Tabs[i];
            }
            about = new Prompt(hang.words, Type.Black, 25, Pale);
            legendT = Ui.Box(root, "legend", new Vector2(.5f, 0), Vector2.zero, new Vector2(1800, 120), new Vector2(.5f, 0));
            legend = new Prompt(legendT, Type.Black, 27, Look.Cream, Type.Outlined(Type.Black, .30f, Look.Hex("2A2258")));
        }

        void Dress(Page p)
        {
            foreach (var q in tabT)
                q.gameObject.SetActive(p == Page.Settings);
            about.Show(p == Page.Settings || p == Page.Keys || p == Page.Pad);
            if (p != Page.Title)
                toyT.gameObject.SetActive(p == Page.Pad);
        }

        /// <summary>Something has happened that has to be said even while the menu is open.</summary>
        public void Tell(string s)
        {
            news = s;
            newsT = 3.2f;
        }

        // ---------------------------------------------------------------- the four cards

        void Turn(int by)
        {
            tab = (tab + by + Tabs.Length) % Tabs.Length;
            bool up = now.at == 0;
            Show(Page.Settings);
            now.at = up ? 0 : 1;
            now.was = -1;
            hanger.Push(by > 0 ? -70 : 70);
            Sfx.Play("open");
        }

        void Setup()
        {
            Add(new Row { label = "", tabs = true });
            now.at = 1;
            switch (tab)
            {
                case 0:
                    Strong("Kinder jumps", Prefs.kind, "more time to jump after an edge and before the ground");
                    Strong("Shaking", Prefs.shake, "how much the picture shakes when the giant stirs");
                    Strong("Flashes", Prefs.flash, "how bright it gets when something big happens");
                    Switch("Tips", () => Prefs.Tips, v => Prefs.Tips = v, "a word of advice when something is new");
                    if (!Inp.touchUsed)
                        Switch("Larger writing", () => Prefs.Large, v => Prefs.Large = v, "for televisions far away and for small screens");
                    if (Saved)
                        Add(
                            new Row
                            {
                                label = "Forget everything",
                                more = true,
                                ok = () => Show(Page.Wipe),
                                ink = Rose,
                                about = "lets the whole night begin again",
                            }
                        );
                    break;
                case 1:
                    Strong("Music", Prefs.music, "the giant, and the band that plays along with it");
                    Strong("Sound effects", Prefs.sound, "steps, stools, and everybody who says oi", () => Sfx.Play("buy"));
                    if (!Window.Phone)
                        Switch(
                            "Play on in the background",
                            () => Prefs.Behind,
                            v => Prefs.Behind = v,
                            "snores on while you look at something else"
                        );
                    break;
                case 2:
                    if (!Window.Phone)
                        Switch("Full screen", () => Screen.fullScreen, Window.Fill, "fits every screen, from square to very wide");
                    if (Window.Desktop)
                        Pick("Resolution", () => Window.SizeName, Window.Resize, "how large the window is, or how fine the whole screen");
                    Pick(
                        "Sharpness",
                        () => Window.SharpName,
                        Window.Sharpen,
                        "automatic gives way a little when the machine cannot keep up"
                    );
                    if (!Window.Web)
                        Pick("Frame rate", () => Window.RateName, Window.Quicken, "fewer pictures save the battery");
                    Switch("Glow", () => Prefs.Fine, v => Prefs.Fine = v, "soft light. switch it off if the game stutters");
                    break;
                case 3:
                    if (!Window.Phone)
                        Add(
                            new Row
                            {
                                label = "Keyboard and mouse",
                                more = true,
                                keys = "{key:jump}{key:lean}",
                                ok = () => Show(Page.Keys),
                                about = "which key does what",
                            }
                        );
                    Add(
                        new Row
                        {
                            label = "Controller",
                            more = true,
                            keys = "{pad:jump}{pad:bold}{pad:lean}{pad:rewind}",
                            ok = () => Show(Page.Pad),
                            about = "which button does what",
                        }
                    );
                    Strong("Vibration", Prefs.buzz, "what your hands feel when the ground shakes", () => Buzz.Go(.8f, .6f, .3f));
                    if (Touchy)
                    {
                        Add(
                            new Row
                            {
                                label = "Button size",
                                get = () => Prefs.Pads,
                                set = v => Prefs.Pads = v,
                                about = "the buttons for your thumbs",
                            }
                        );
                        Switch("Left-handed", () => Prefs.Lefty, v => Prefs.Lefty = v, "the right thumb runs, the left thumb jumps");
                    }
                    break;
            }
            Add("Done", Back);
            void Strong(string s, Knob k, string about, Action ring = null) =>
                Add(
                    new Row
                    {
                        label = s,
                        about = about,
                        on = () => k.On,
                        ok = () =>
                        {
                            k.Flip();
                            ring?.Invoke();
                        },
                        get = () => k.Now,
                        set = v =>
                        {
                            k.At = v;
                            ring?.Invoke();
                        },
                    }
                );
            void Switch(string s, Func<bool> get, Action<bool> set, string about) =>
                Add(
                    new Row
                    {
                        label = s,
                        about = about,
                        on = get,
                        ok = () => set(!get()),
                    }
                );
            void Pick(string s, Func<string> say, Action<int> step, string about) =>
                Add(
                    new Row
                    {
                        label = s,
                        about = about,
                        say = say,
                        step = step,
                    }
                );
        }

        static bool Touchy => Window.Phone || Inp.touchUsed || UnityEngine.InputSystem.Touchscreen.current != null;

        void Cards(float dt, bool down, float room, float w)
        {
            const float From = 286,
                Pitch = 84;
            const int most = 5;
            int n = hang.rows.Count;
            float pitch = Pitch * Mathf.Min(1, most / Mathf.Max(1f, n - 2)); // the cards are all the same size: six rows move closer together
            Panel(w, From + most * Pitch + 132, room, 80);
            float l = Mid - w * .5f,
                r = Mid + w * .5f,
                y0 = top + 186,
                foot = y0 + .67f * 50;
            var m = hang.low;
            var q = hang.high;
            // the cards stand on a cord, the one on top is made of something better
            float h0 = Plump(hang, 0, down, dt);
            tabStep = (w - 52) / Tabs.Length;
            tabX = l + 26;
            hang[0].mid = new Vector2(Mid, y0);
            hang[0].size = new Vector2(w - 52, 76);
            for (int pass = 0; pass < 2; pass++)
            for (int i = 0; i < Tabs.Length; i++)
            {
                bool on = i == tab;
                if (on != (pass == 1))
                    continue;
                float x = tabX + tabStep * (i + .5f),
                    k = 50 * (on ? 1.04f + h0 * .06f + hang[0].pop * .5f : .96f),
                    tw = tabT[i].preferredWidth,
                    y = foot - .67f * k;
                m.Drop(on ? "tab_on" : "tab_off", new Vector2(x, y), k);
                tabT[i].color = on ? Look.Ink : Pale;
                float b = on ? 1.05f + h0 * .04f : .94f;
                tabT[i].rectTransform.localScale = new Vector3(b, b, 1);
                Ui.At(tabT[i].rectTransform, x - (on ? 12 * h0 : 0), y + 4);
                if (on)
                    hang[0].end = new Vector2(x - 12 + tw * b * .5f + 30, y + 22);
            }
            q.Rope("string", new Vector2(r - 24, foot + 6), new Vector2(l + 24, foot + 6), 62);
            for (int i = 1; i < n - 1; i++)
                Draw(i, top + From - (Pitch - pitch) * .5f + (i - 1) * pitch, l, r, pitch, down, dt);
            Draw(n - 1, top + From + most * Pitch + 62, l, r, Pitch, down, dt);
            about.Set(hang.rows[hang.at].about);
            about.Ink = Pale;
            about.Draw(Mid, top + From + most * Pitch - 12);
        }

        // ---------------------------------------------------------------- the keys

        static string Name(Act a)
        {
            switch (a)
            {
                case Act.Left:
                    return "Run to the left";
                case Act.Right:
                    return "Run to the right";
                case Act.Down:
                    return "Duck";
                case Act.Jump:
                    return "Jump";
                case Act.Lean:
                    return "Italic";
                case Act.Bold:
                    return "Bold";
                case Act.Rewind:
                    return "Second Thought";
                case Act.Restart:
                    return "Back to the start";
                case Act.Spend:
                    return "Buy the best";
                case Act.Map:
                    return "Go somewhere else";
                case Act.Swap:
                    return "Change over";
                default:
                    return "Pause";
            }
        }

        bool Known(Act a)
        {
            var k = game.kit;
            var e = game.econ;
            switch (a)
            {
                case Act.Lean:
                    return k.lean || e.Has("lean");
                case Act.Bold:
                    return k.bold || e.Has("bold");
                case Act.Rewind:
                    return k.rewind || e.Has("rewind");
                case Act.Map:
                    return game.CanTravel;
                case Act.Swap:
                    return game.CanSwap;
                default:
                    return true;
            }
        }

        static readonly Act[] keyed =
        {
            Act.Left,
            Act.Right,
            Act.Jump,
            Act.Lean,
            Act.Bold,
            Act.Rewind,
            Act.Restart,
            Act.Spend,
            Act.Map,
            Act.Swap,
        };

        void Keyboard()
        {
            foreach (var a in keyed)
                if (Known(a))
                {
                    var what = a;
                    Add(
                        new Row
                        {
                            label = Name(a),
                            act = a,
                            keys = "{key:" + a + "*}",
                            ok = () =>
                            {
                                t = 0;
                                Inp.Listen(what, false);
                            },
                        }
                    );
                }
            Add("The usual keys", () => Binds.Usual(false));
            Add("Done", Back);
        }

        void Caps(float dt, bool down, float room, float w)
        {
            int n = hang.rows.Count;
            const float From = 196;
            float pitch = Mathf.Min(66, (room - 88 - From - 142) / n),
                all = From + (n - 2) * pitch + 74 + pitch + 52;
            Panel(w, all, room, 80);
            float l = Mid - w * .5f,
                r = Mid + w * .5f;
            for (int i = 0; i < n; i++)
                Draw(i, top + From + i * pitch + (i >= n - 2 ? 74 : 0), l, r, pitch, down, dt);
            about.Set(Inp.Listening != null ? "{key:pause} leaves everything as it is" : "{click} a click on a stool buys it, too");
            about.Ink = Pale;
            about.Draw(Mid, top + From + (n - 2) * pitch + 12);
        }

        // ---------------------------------------------------------------- the controller

        /// <summary>Where everything sits on the plush controller: in tiles from its middle, to the right and up, and how large.</summary>
        static Vector3 Seat(Btn b)
        {
            switch (b)
            {
                case Btn.A:
                    return new Vector3(3.05f, -.08f, .60f);
                case Btn.B:
                    return new Vector3(3.85f, .72f, .60f);
                case Btn.X:
                    return new Vector3(2.25f, .72f, .60f);
                case Btn.Y:
                    return new Vector3(3.05f, 1.52f, .60f);
                case Btn.LB:
                    return new Vector3(-3.0f, 2.86f, 1.16f);
                case Btn.RB:
                    return new Vector3(3.0f, 2.86f, 1.16f);
                case Btn.LT:
                    return new Vector3(-3.2f, 3.94f, .96f);
                case Btn.RT:
                    return new Vector3(3.2f, 3.94f, .96f);
                case Btn.LS:
                    return new Vector3(-3.05f, .72f, .92f);
                case Btn.RS:
                    return new Vector3(1.62f, -1.16f, .92f);
                case Btn.View:
                    return new Vector3(-.62f, 1.12f, .48f);
                case Btn.Menu:
                    return new Vector3(.62f, 1.12f, .48f);
                default:
                    return new Vector3(-1.62f, -1.16f, .90f);
            }
        }

        static readonly Btn[] shoulders =  { Btn.LT, Btn.RT, Btn.LB, Btn.RB },
            faces =  { Btn.LS, Btn.RS, Btn.View, Btn.Menu, Btn.A, Btn.B, Btn.X, Btn.Y };
        static readonly Act[] lefts =  { Act.Restart, Act.Spend, Act.Map, Act.Swap },
            rights =  { Act.Jump, Act.Lean, Act.Bold, Act.Rewind };
        RectTransform toyT;
        Cloth toyBack,
            toyBody,
            toyTop;
        float blink = 3,
            look;
        readonly float[] seat = new float[16];

        void Toy(RectTransform parent)
        {
            toyT = Ui.Box(parent, "controller", new Vector2(0, 1), Vector2.zero, Vector2.zero);
            Ui.Fill(toyT);
            toyT.SetSiblingIndex(1);
            toyBack = Ui.Cloth(toyT, "shoulders", Sheet.Get("keys"));
            toyBody = Ui.Cloth(toyT, "body", Sheet.Get("menu"));
            toyTop = Ui.Cloth(toyT, "buttons", Sheet.Get("keys"));
            toyT.gameObject.SetActive(false);
        }

        void Controller()
        {
            foreach (var a in lefts)
                Give(a);
            foreach (var a in rights)
                Give(a);
            now.at = 4;
            Add("The usual buttons", () => Binds.Usual(true));
            Add("Done", Back);
            void Give(Act a) =>
                Add(
                    new Row
                    {
                        label = Known(a) ? Name(a) : "not yet",
                        act = a,
                        keys = "{pad:" + a + "*}",
                        ink = Known(a) ? Look.Cream : Dim,
                        ok = () =>
                        {
                            if (!Inp.HasPad)
                                return;
                            t = 0;
                            Inp.Listen(a, true);
                        },
                    }
                );
        }

        void Plush(float dt, bool down, float room, float w)
        {
            const float B = K * .98f;
            Panel(w, 858, room, 80);
            float l = Mid - w * .5f,
                r = Mid + w * .5f,
                my = top + 448 + Mathf.Sin(life * 1.4f) * 4;
            var mid = new Vector2(Mid, my);
            bool awake = Inp.HasPad;
            var sel = hang.rows[hang.at];
            var mine = sel.act != null ? Binds.Buttons(sel.act.Value) : null;
            // the shoulders look out from behind it
            toyBack.Begin();
            foreach (var b in shoulders)
                Piece(toyBack, b, new Vector2(0, 1));
            toyBack.End();
            toyBody.Begin();
            toyBody.Drop("pad_body", mid, B);
            blink -= dt;
            if (blink < 0)
                blink = 2.4f + Mathf.Repeat(life * 7.3f, 3);
            look = Mathf.Lerp(look, awake ? Inp.Stick(false).x + Inp.Stick(true).x : 0, 1 - Mathf.Exp(-dt * 12));
            toyBody.Put(awake && blink > .13f ? "pad_awake" : "pad_asleep", mid + new Vector2(look * 5, -.06f * B), B * 1.12f);
            toyBody.End();
            toyTop.Begin();
            string cross =
                Inp.Pressed(Btn.Up) > .5f ? "pad_up"
                : Inp.Pressed(Btn.Down) > .5f ? "pad_down"
                : "pad_cross";
            bool ringCross = mine != null && mine.Contains(Btn.Down);
            Piece(toyTop, Btn.Down, Vector2.zero, ringCross && cross == "pad_cross" ? "pad_down" : cross);
            foreach (var b in faces)
                Piece(
                    toyTop,
                    b,
                    b == Btn.LS ? Inp.Stick(false)
                        : b == Btn.RS ? Inp.Stick(true)
                        : Vector2.zero
                );
            toyTop.End();
            void Piece(Cloth m, Btn b, Vector2 lean, string pic = null)
            {
                var s = Seat(b);
                float down_ = Inp.Pressed(b),
                    hot = mine != null && mine.Contains(b) ? 1 : 0;
                ref float q = ref seat[(int)b];
                q = Mathf.Lerp(q, hot, 1 - Mathf.Exp(-dt * 14));
                float beat = q * (.10f + .05f * Mathf.Sin(life * 6));
                bool back = m == toyBack;
                var at =
                    mid
                    + new Vector2(s.x, -s.y) * B
                    + (back ? new Vector2(0, down_ * 9 - q * 9) : new Vector2(lean.x, -lean.y) * 11 + new Vector2(0, down_ * 4));
                var tint = Color.Lerp(Color.white, new Color(.66f, .62f, .82f), Mathf.Max(down_ * .8f, mine != null ? (1 - q) * .42f : 0));
                m.Drop(pic ?? Binds.Picture(b), at, B * s.z * (1 + beat - down_ * .06f), 0, tint);
            }
            // what it does, left and right of it
            for (int i = 0; i < 8; i++)
            {
                bool left = i < 4;
                var v = hang[i];
                var row = hang.rows[i];
                float h = Plump(hang, i, down, dt),
                    y = top + 236 + (i & 3) * 124,
                    tw = v.label.preferredWidth,
                    b = 1 + h * .04f,
                    x0 = left ? l + 46 : r - 46 - 372,
                    cw = 372;
                bool puff = h > .3f,
                    wait = Inp.Listening == row.act && down;
                if (puff)
                    hang.low.Slice(
                        "row_band",
                        new Vector2(x0 + cw * .5f, y),
                        cw + K * .3f,
                        K,
                        null,
                        0,
                        1.2f,
                        Mathf.LerpUnclamped(1, 1.36f, h) + v.pop
                    );
                v.keys.Size = 33;
                v.keys.Set(wait ? "press one" : row.keys);
                v.keys.Ink = puff ? Look.Ink : Look.Gold;
                v.keys.alpha = wait ? .72f + .28f * Mathf.Sin(life * 7) : 1;
                v.label.fontSize = 30;
                v.label.color = puff ? Look.Ink : row.ink;
                v.label.rectTransform.localScale = new Vector3(b, b, 1);
                Ui.At(v.label.rectTransform, x0 + 32, y - 25);
                v.keys.Draw(x0 + 28, y + 21, 0, 1);
                v.mid = new Vector2(x0 + cw * .5f, y);
                v.size = new Vector2(cw, 122);
                v.end = new Vector2(x0 + 32 + tw * b + 26, y - 9);
            }
            int n = hang.rows.Count;
            for (int i = 8; i < n; i++)
                Draw(i, top + 734 + (i - 8) * 74, l + 300, r - 300, 80, down, dt);
            about.Set(
                !awake ? "no controller yet. plug one in and press a button"
                : Inp.Listening != null ? "press a button for it. {pad:pause} leaves everything as it is"
                : ""
            );
            about.Ink = Pale;
            about.Draw(Mid, top + 676);
        }

        // ---------------------------------------------------------------- what to press

        /// <summary>At the lower edge of the screen: what the keys do here. Fingers do not need it.</summary>
        void Legend(float dt)
        {
            newsT -= dt;
            bool say = newsT > 0,
                on = Hanging && (say || Inp.device != Device.Touch) && stillK > .5f;
            if (legendT.gameObject.activeSelf != on)
                legendT.gameObject.SetActive(on);
            if (!on)
                return;
            string s;
            var row = now.rows.Count > 0 ? now.rows[Mathf.Min(now.at, now.rows.Count - 1)] : null;
            if (say)
                s = news;
            else if (Inp.Listening != null)
                s = "";
            else
            {
                s =
                    row == null ? ""
                    : row.tabs ? "{turn} turn over"
                    : row.step != null ? "{turn} change"
                    : row.get != null ? (row.on != null ? "{ok} on or off     " : "") + "{turn} how much"
                    : row.on != null ? "{ok} on or off"
                    : row.act != null ? "{ok} give it another " + (page == Page.Pad ? "button" : "key")
                    : "{ok} choose";
                if (page == Page.Settings && !row.tabs)
                    s += "     {page} turn over";
                s += "     {back} back";
            }
            legend.Set(s);
            float wide = 1080 * aspect,
                w = legend.Width,
                k = Mathf.Min(1, (wide - 40) / Mathf.Max(1, w));
            legend.alpha = Mathf.Clamp01((stillK - .5f) * 2);
            legend.Draw(900, 120 - 42, .5f, k);
        }
    }
}

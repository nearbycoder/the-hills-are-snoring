using System.Collections.Generic;
using TMPro;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>
    /// One line of print with keys and buttons in it: "{run} to run, {jump} to jump". What stands for {jump} depends on what the player has in hand right now: the key on the keyboard or the
    /// button of the controller, and on whatever has been set up for it.
    /// </summary>
    public sealed class Prompt
    {
        struct Bit
        {
            public string pic;
            public TextMeshProUGUI t;
            public float x,
                w,
                turn;
            public bool key;
            public float gap;
        }

        readonly RectTransform root;
        readonly Cloth cloth;
        readonly TMP_FontAsset font;
        readonly List<TextMeshProUGUI> pool = new List<TextMeshProUGUI>();
        readonly List<Bit> bits = new List<Bit>();
        string said = "";
        int seen = -1,
            used;
        float size,
            wide;
        Color ink;
        Material edge;

        /// <summary>Not to be pressed at the moment: the keys stay down, the buttons go dark.</summary>
        public bool down;
        public float alpha = 1;
        public float Width
        {
            get
            {
                Build();
                return wide;
            }
        }
        public bool Empty => said.Length == 0;
        public float Size
        {
            get => size;
            set
            {
                if (Mathf.Abs(size - value) < .01f)
                    return;
                size = value;
                seen = -1;
            }
        }
        public Color Ink
        {
            get => ink;
            set
            {
                if (ink == value)
                    return;
                ink = value;
                foreach (var t in pool)
                    if (t.name == "print")
                        t.color = value;
            }
        }

        public Prompt(Transform parent, TMP_FontAsset font, float size, Color ink, Material edge = null)
        {
            root = Ui.Box(parent, "prompt", new Vector2(0, 1), Vector2.zero, Vector2.zero);
            Ui.Fill(root);
            cloth = Ui.Cloth(root, "keys", Sheet.Get("keys"));
            this.font = font;
            this.size = size;
            this.ink = ink;
            this.edge = edge;
        }

        /// <summary>Says whether that is something new.</summary>
        public bool Set(string s)
        {
            s = s ?? "";
            if (said == s)
                return false;
            said = s;
            seen = -1;
            return true;
        }

        public void Show(bool on)
        {
            if (root.gameObject.activeSelf != on)
                root.gameObject.SetActive(on);
        }

        TextMeshProUGUI Word(string s, bool cap, float k)
        {
            if (used >= pool.Count)
                pool.Add(Ui.Line(root, font, size, ink));
            var t = pool[used++];
            t.gameObject.SetActive(true);
            t.name = cap ? "cap" : "print";
            t.font = cap ? Type.Black : font;
            if (!cap && edge != null)
                t.fontSharedMaterial = edge;
            t.fontSize = k;
            t.color = cap ? Look.Ink : ink;
            if (t.text != s)
                t.text = s;
            return t;
        }

        void Key(string name)
        {
            float k = size * 1.62f;
            if (name == "←" || name == "→" || name == "↑" || name == "↓")
            {
                bits.Add(
                    new Bit
                    {
                        pic = "key_arrow",
                        key = true,
                        w = .92f * k,
                        turn =
                            name == "←" ? Mathf.PI
                            : name == "→" ? 0
                            : name == "↑" ? Mathf.PI * .5f
                            : -Mathf.PI * .5f,
                    }
                );
                return;
            }
            var t = Word(name, true, size * .70f);
            float room = (name.Length > 3 ? 1.46f : .72f) * k,
                w = t.preferredWidth;
            if (w > room)
                t.fontSize *= room / w;
            bits.Add(
                new Bit
                {
                    t = t,
                    key = true,
                    w = (name.Length > 3 ? 1.86f : .92f) * k,
                }
            );
        }

        void Pad(string pic)
        {
            var b = Sheet.Get("keys")[pic].box;
            bits.Add(new Bit { pic = pic, w = (b.z - b.x) * size * 1.02f });
        }

        void Token(string s)
        {
            bool pad = Inp.device == Device.Pad,
                all = s.EndsWith("*");
            if (Inp.device == Device.Touch && s.IndexOf(':') < 0)
                return;
            if (all)
                s = s.Substring(0, s.Length - 1);
            switch (s) // there is nothing to press but the glass itself
            {
                case "run":
                    if (pad)
                        Pad("pad_run");
                    else
                    {
                        Key(Binds.Name(Binds.Keys(Act.Left)[0]));
                        Key(Binds.Name(Binds.Keys(Act.Right)[0]));
                    }
                    return;
                case "ok":
                    if (pad)
                        Pad("pad_a");
                    else
                        Key("ENTER");
                    return;
                case "back":
                    if (pad)
                        Pad("pad_b");
                    else
                        Key("ESC");
                    return;
                case "page":
                    if (pad)
                    {
                        Pad("pad_lb");
                        Pad("pad_rb");
                    }
                    else
                    {
                        Key("Q");
                        Key("E");
                    }
                    return;
                case "turn":
                    if (pad)
                        Pad("pad_side");
                    else
                    {
                        Key("←");
                        Key("→");
                    }
                    return;
                case "click":
                    Pad("mouse_click");
                    return;
            }
            bool forPad = pad;
            if (s.StartsWith("pad:"))
            {
                forPad = true;
                s = s.Substring(4);
            }
            else if (s.StartsWith("key:"))
            {
                forPad = false;
                s = s.Substring(4);
            }
            if (!System.Enum.TryParse(s, true, out Act a))
            {
                Debug.LogError("no such prompt: " + s);
                return;
            }
            if (forPad)
            {
                var l = Binds.Buttons(a);
                for (int i = 0; i < (all ? l.Count : 1); i++)
                    Pad(Binds.Picture(l[i]));
            }
            else
            {
                var l = Binds.Keys(a);
                int n = 0;
                string was = "";
                for (int i = 0; i < l.Count && n < (all ? 3 : 1); i++)
                {
                    string name = Binds.Name(l[i]);
                    if (name == was)
                        continue;
                    was = name;
                    Key(name);
                    n++;
                }
            }
        }

        void Build()
        {
            if (seen == Inp.turns)
                return;
            seen = root.gameObject.activeInHierarchy ? Inp.turns : -1; // what is not on the screen cannot be measured
            bits.Clear();
            used = 0;
            int at = 0;
            while (at < said.Length)
            {
                int a = said.IndexOf('{', at);
                if (a < 0)
                    a = said.Length;
                if (a > at)
                {
                    string s = said.Substring(at, a - at),
                        q = s.Trim();
                    int lead = s.Length - s.TrimStart().Length,
                        tail = s.Length - s.TrimEnd().Length;
                    float before = bits.Count > 0 ? lead * size * .26f : 0,
                        after = a < said.Length ? tail * size * .26f : 0;
                    if (q.Length > 0)
                    {
                        var t = Word(q, false, size);
                        bits.Add(
                            new Bit
                            {
                                t = t,
                                w = t.preferredWidth,
                                x = before,
                                gap = after,
                            }
                        );
                    }
                    else if (bits.Count > 0)
                    {
                        var b = bits[bits.Count - 1];
                        b.gap += size * .30f * s.Length;
                        bits[bits.Count - 1] = b;
                    }
                }
                if (a >= said.Length)
                    break;
                int e = said.IndexOf('}', a);
                if (e < 0)
                    break;
                Token(said.Substring(a + 1, e - a - 1));
                at = e + 1;
            }
            for (int i = used; i < pool.Count; i++)
                if (pool[i].gameObject.activeSelf)
                    pool[i].gameObject.SetActive(false);
            float x = 0;
            for (int i = 0; i < bits.Count; i++)
            {
                var b = bits[i];
                bool word = b.t != null && !b.key;
                x += b.x;
                b.x = x;
                x += b.w + b.gap + (word || i == bits.Count - 1 ? 0 : size * .10f);
                bits[i] = b;
            }
            wide = x;
        }

        /// <summary>at: the middle of its capitals, in pixels from the upper left corner of the parent. align 0: it starts there, .5: it is centred, 1: it ends there.</summary>
        public void Draw(float x, float y, float align = .5f, float k = 1, float hop = 0)
        {
            Build();
            cloth.Begin();
            x -= wide * align * k;
            var c = Color.white.A(alpha);
            foreach (var b in bits)
            {
                float mid = x + (b.x + b.w * .5f) * k;
                if (b.t != null)
                {
                    b.t.rectTransform.localScale = new Vector3(k, k, 1);
                    b.t.alpha = alpha;
                }
                if (!b.key)
                {
                    if (b.t != null)
                        Ui.At(b.t.rectTransform, mid, y);
                    else
                        cloth.Drop(
                            b.pic,
                            new Vector2(mid, y - hop),
                            size * 1.02f * k * (down ? .94f : 1),
                            0,
                            down ? new Color(.55f, .52f, .72f, alpha) : c
                        );
                    continue;
                }
                float q = size * 1.62f * k;
                string cap = b.w > size * 2 ? "key_wide" : "key";
                cloth.Drop(down ? cap + "_down" : cap, new Vector2(mid, y - hop), q, 0, c);
                float low = (down ? .075f : .005f) * q - hop;
                if (b.t != null)
                    Ui.At(b.t.rectTransform, mid, y + low);
                else
                    cloth.Put("key_arrow", new Vector2(mid, y + low), q * .82f, b.turn, c);
            }
            cloth.End();
        }
    }
}

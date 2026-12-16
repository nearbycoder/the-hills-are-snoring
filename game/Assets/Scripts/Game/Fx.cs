using System.Collections.Generic;
using TMPro;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>Dust, sparks, rings, threads and numbers that jump out of things.</summary>
    public sealed class Fx
    {
        struct P
        {
            public Shape s;
            public Vector2 p,
                v;
            public float g,
                drag,
                r0,
                r1,
                rot,
                rv,
                age,
                life,
                k,
                stretch;
            public Color c;
            public bool add;
        }

        P[] a = new P[256];
        int n;
        readonly InkMesh dust,
            light;
        readonly Transform root;
        readonly List<Pop> pops = new List<Pop>();
        readonly Stack<TextMeshPro> spare = new Stack<TextMeshPro>();

        /// <summary>A number or a word that jumps out of something. Numbers are stuffed like the one on the glass, words are printed.</summary>
        sealed class Pop
        {
            public TextMeshPro t;
            public string s;
            public Vector2 p,
                v;
            public float age,
                life,
                size,
                lean;
            public Color c;
        }

        readonly Cutouts numbers;
        const string Gold = "num_gold_",
            Cream = "num_cream_",
            Back = "num_back_";
        uint seed = 12345;

        public float R(float a, float b)
        {
            seed = seed * 1664525 + 1013904223;
            return a + (b - a) * ((seed >> 8) / 16777216f);
        }

        public Vector2 Dir(float a0, float a1, float v0, float v1)
        {
            float t = R(a0, a1) * Mathf.Deg2Rad,
                v = R(v0, v1);
            return new Vector2(Mathf.Cos(t) * v, Mathf.Sin(t) * v);
        }

        public Fx(Transform root, Material ink)
        {
            this.root = root;
            dust = new InkMesh(root, "dust", Look.Hero - 1, ink);
            light = new InkMesh(root, "sparks", Look.Fx, ink);
            numbers = new Cutouts(root, "numbers", Look.Words, Sheet.Get("num"));
        }

        public void Add(
            Shape s,
            Vector2 p,
            Vector2 v,
            float r0,
            float r1,
            float life,
            Color c,
            float g = 0,
            float drag = 0,
            float k = 0,
            float stretch = 0,
            bool front = true,
            float rot = 0,
            float rv = 0
        )
        {
            if (n == a.Length)
            {
                if (n >= 4096)
                    return;
                System.Array.Resize(ref a, n * 2);
            }
            a[n++] = new P
            {
                s = s,
                p = p,
                v = v,
                g = g,
                drag = drag,
                r0 = r0,
                r1 = r1,
                life = life,
                c = c,
                k = k,
                stretch = stretch,
                add = front,
                rot = rot,
                rv = rv,
            };
        }

        static readonly Color lint = new Color(.93f, .88f, .96f, .75f);

        public void Dust(Vector2 feet, int count, float power, float up = 1)
        {
            for (int i = 0; i < count; i++)
                Add(
                    Shape.Lint,
                    feet + new Vector2(R(-.3f, .3f), R(0, .1f)),
                    new Vector2(R(-1, 1) * power, R(.2f, 1f) * power * .5f * up),
                    R(.1f, .2f),
                    R(.25f, .45f),
                    R(.35f, .7f),
                    lint,
                    up * -.6f,
                    4,
                    R(0, 1),
                    0,
                    false,
                    R(0, 6),
                    R(-2, 2)
                );
        }

        public void Threads(Vector2 p, int count, float power, Color c)
        {
            for (int i = 0; i < count; i++)
                Add(
                    Shape.Thread,
                    p,
                    Dir(20, 160, power * .4f, power),
                    .12f,
                    .16f,
                    R(.5f, 1f),
                    c,
                    18 * R(.6f, 1),
                    1.2f,
                    R(-.8f, .8f),
                    0,
                    true,
                    R(0, 6),
                    R(-12, 12)
                );
        }

        public void Sparks(Vector2 p, int count, float power, Color c, float g = 0, float life = .5f)
        {
            for (int i = 0; i < count; i++)
                Add(
                    Shape.Spark,
                    p,
                    Dir(0, 360, power * .3f, power),
                    R(.12f, .24f),
                    0,
                    R(life * .6f, life * 1.3f),
                    c.Bright(1.8f),
                    g,
                    3,
                    0,
                    0,
                    true,
                    R(0, 6),
                    R(-4, 4)
                );
        }

        public void Ring(Vector2 p, float r0, float r1, float life, Color c, float thick = .12f) =>
            Add(Shape.Ring, p, Vector2.zero, r0, r1, life, c, 0, 0, thick);

        /// <summary>A burst of light, as bright as the settings allow.</summary>
        public void Flash(Vector2 p, float r, float life, Color c, float k = 1) =>
            Add(Shape.Glow, p, Vector2.zero, r, r * .6f, life, c, 0, 0, k * Prefs.Flash);

        /// <summary>size: height of the letters' em in tiles.</summary>
        public void Say(Vector2 p, string s, Color c, float size = .62f, float life = .9f, float vy = 3.2f)
        {
            var q = new Pop
            {
                p = p,
                v = new Vector2(0, vy),
                life = life,
                c = c,
                size = size,
                lean = R(-.09f, .09f),
            };
            bool digits = true;
            foreach (char k in s)
                digits &= k == ' ' || numbers.sheet.Has(Gold + Puffs.Key(k));
            if (digits)
                q.s = s;
            else
            {
                var t = q.t = spare.Count > 0 ? spare.Pop() : Type.World(root, "pop", Type.Round, size, Look.Words, true);
                t.gameObject.SetActive(true);
                Type.Outline(t, .22f, Look.Ink);
                t.text = s;
                t.fontSize = size * Type.K;
                t.transform.position = p;
                t.color = c;
            }
            pops.Add(q);
        }

        void Number(Pop q)
        {
            var s = numbers.sheet;
            float k = q.age / q.life,
                pop = 1 - Mathf.Exp(-q.age * 16) * Mathf.Cos(q.age * 22),
                z = q.size / 2.44f * pop * (1 - Mathf.Clamp01((k - .8f) * 5) * .4f),
                a = Mathf.Clamp01((1 - k) * 4),
                turn = q.lean * (1 + Mathf.Exp(-q.age * 5) * Mathf.Sin(q.age * 18) * 2);
            string face =
                q.c == Look.Gold ? Gold
                : q.c == Look.Cream ? Cream
                : Gold;
            float w = 0;
            foreach (char c in q.s)
                w += c == ' ' ? .66f : s[face + Puffs.Key(c)].adv;
            var X = new Vector2(Mathf.Cos(turn), Mathf.Sin(turn)) * z;
            var Y = new Vector2(-X.y, X.x);
            var tint = (q.c == Look.Gold || q.c == Look.Cream ? Color.white : Color.Lerp(Color.white, q.c, .7f)).A(a);
            var dark = Color.white.A(a);
            for (int pass = 0; pass < 3; pass++)
            {
                float x = -w * .5f;
                foreach (char c in q.s)
                {
                    if (c == ' ')
                    {
                        x += .66f;
                        continue;
                    }
                    string n = Puffs.Key(c);
                    var f = s[face + n];
                    var g =
                        pass == 2 ? f
                        : s.Has(Back + n) ? s[Back + n]
                        : null;
                    if (pass == 0)
                        g = g?.shade;
                    if (g != null)
                        numbers.Put(g, q.p + X * x - Y * .85f, X, Y, pass == 2 ? tint : dark);
                    x += f.adv;
                }
            }
        }

        public void Tick(float dt)
        {
            for (int i = 0; i < n; i++)
            {
                ref P q = ref a[i];
                q.age += dt;
                if (q.age >= q.life)
                {
                    a[i] = a[--n];
                    i--;
                    continue;
                }
                q.v.y -= q.g * dt;
                if (q.drag > 0)
                    q.v *= Mathf.Exp(-q.drag * dt);
                q.p += q.v * dt;
                q.rot += q.rv * dt;
            }
            for (int i = pops.Count - 1; i >= 0; i--)
            {
                var q = pops[i];
                q.age += dt;
                if (q.age >= q.life)
                {
                    if (q.t != null)
                    {
                        q.t.gameObject.SetActive(false);
                        spare.Push(q.t);
                    }
                    pops.RemoveAt(i);
                    continue;
                }
                q.v.y *= Mathf.Exp(-3.2f * dt);
                q.p += q.v * dt;
                if (q.t == null)
                    continue;
                float k = q.age / q.life,
                    pop = q.age < .12f ? Mathf.Lerp(.3f, 1.2f, q.age / .12f) : Mathf.Lerp(1.2f, 1, Mathf.Clamp01((q.age - .12f) / .12f));
                q.t.transform.position = q.p;
                q.t.transform.localScale = Vector3.one * pop;
                q.t.alpha = Mathf.Clamp01((1 - k) * 3);
            }
        }

        public void Draw()
        {
            dust.Begin();
            light.Begin();
            for (int i = 0; i < n; i++)
            {
                P q = a[i];
                float t = q.age / q.life,
                    r = q.s == Shape.Ring ? Mathf.Lerp(q.r0, q.r1, 1 - (1 - t) * (1 - t)) : Mathf.Lerp(q.r0, q.r1, t);
                var c = q.c;
                float fade =
                    q.s == Shape.Ring || q.s == Shape.Lint ? 1 - t
                    : q.s == Shape.Glow ? (1 - t) * (1 - t)
                    : Mathf.Clamp01((1 - t) * 2.5f);
                float kk = q.s == Shape.Ring ? q.k * (1 - t) : q.k;
                if (q.s == Shape.Glow)
                    c.a = q.k * fade;
                else
                    c.a *= fade;
                float rot = q.rot,
                    rx = r,
                    ry = r;
                if (q.stretch > 0)
                {
                    float sp = q.v.magnitude;
                    rot = Mathf.Atan2(q.v.y, q.v.x);
                    rx = r + sp * q.stretch;
                }
                (q.add ? light : dust).Put(q.s, q.p, rx, ry, rot, c, kk);
            }
            dust.End();
            light.End();
            numbers.Begin();
            foreach (var q in pops)
                if (q.t == null)
                    Number(q);
            numbers.End();
        }

        public void Clear()
        {
            n = 0;
            foreach (var q in pops)
                if (q.t != null)
                {
                    q.t.gameObject.SetActive(false);
                    spare.Push(q.t);
                }
            pops.Clear();
        }
    }

    /// <summary>Lettering in the world.</summary>
    public static class Type
    {
        public const float K = 10f; // TextMeshPro font size for letters one tile high (em)
        static TMP_FontAsset round,
            black;
        static readonly Dictionary<string, Material> mats = new Dictionary<string, Material>();

        static TMP_FontAsset L(ref TMP_FontAsset f, string n) => f != null ? f : f = Resources.Load<TMP_FontAsset>("Fonts/" + n);

        /// <summary>Baloo, for whatever has a name or counts. Open, round letters that can be read from far away.</summary>
        public static TMP_FontAsset Round => L(ref round, "Baloo");

        /// <summary>Nunito, for whatever is explained.</summary>
        public static TMP_FontAsset Black => L(ref black, "NunitoBlack");

        public static TextMeshPro World(Transform parent, string name, TMP_FontAsset font, float size, int order, bool centre = true)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var t = go.AddComponent<TextMeshPro>();
            t.font = font;
            t.fontSize = size * K;
            t.alignment = centre ? TextAlignmentOptions.Center : TextAlignmentOptions.Left;
            t.textWrappingMode = TextWrappingModes.NoWrap;
            t.overflowMode = TextOverflowModes.Overflow;
            t.rectTransform.sizeDelta = new Vector2(8, 2);
            t.sortingOrder = order;
            t.richText = true;
            RoomView.Plain(t.renderer);
            return t;
        }

        /// <summary>A shared outlined version of a font's material. width 0..0.5</summary>
        public static Material Outlined(TMP_FontAsset f, float width, Color c, float face = 0)
        {
            string key = f.name + width + c + face;
            if (mats.TryGetValue(key, out var m) && m != null)
                return m;
            m = new Material(f.material) { name = key };
            m.EnableKeyword("OUTLINE_ON");
            m.SetFloat(ShaderUtilities.ID_OutlineWidth, width);
            m.SetColor(ShaderUtilities.ID_OutlineColor, c);
            m.SetFloat(ShaderUtilities.ID_FaceDilate, face == 0 ? width * .9f : face);
            return mats[key] = m;
        }

        public static void Outline(TMP_Text t, float width, Color c) => t.fontSharedMaterial = Outlined(t.font, width, c);
    }
}

using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.UI;

namespace Hills.Game
{
    /// <summary>Many small photographs on one picture, packed by tools/art/pack/sheet.py. In the world 128 pixels are one tile.</summary>
    public sealed class Sheet
    {
        [Serializable]
        sealed class File
        {
            public int w,
                h;
            public Cut[] cuts;
        }

        /// <summary>One photograph. x, y, w, h in pixels from the lower left corner of the sheet, ox, oy: its origin inside of it. adv: how far the next letter stands, in tiles. l b r t: borders that must not stretch.</summary>
        [Serializable]
        public sealed class Cut
        {
            public string name;
            public float x,
                y,
                w,
                h,
                ox,
                oy,
                adv,
                l,
                b,
                r,
                t,
                ppt = 128,
                cw,
                ch; // the whole canvas before it was trimmed, in tiles

            [NonSerialized]
            public Vector4 uv; // x0 y0 x1 y1

            [NonSerialized]
            public Vector4 box; // the same corners in tiles, seen from the origin

            [NonSerialized]
            public Cut shade; // the soft shadow it throws on what is behind it, if it has one

            [NonSerialized]
            internal Sprite sprite;
        }

        public readonly Texture2D tex;
        readonly Dictionary<string, Cut> cuts = new Dictionary<string, Cut>();
        readonly string name;
        readonly float real = 1; // real: pixels of the texture per pixel of the file, below one where textures are made smaller
        static readonly Dictionary<string, Sheet> all = new Dictionary<string, Sheet>();

        public static void Forget() => all.Clear();

        public static Sheet Get(string name)
        {
            if (!all.TryGetValue(name, out var s) || s.tex == null)
                all[name] = s = new Sheet(name);
            return s;
        }

        public static Sheet Kit => Get("kit");

        Sheet(string name)
        {
            this.name = name;
            string path = name.IndexOf('/') < 0 ? "ui/" + name : name;
            tex = Art.Tex(path);
            var j = Resources.Load<TextAsset>("Art/" + path);
            if (tex == null || j == null)
            {
                Debug.LogError("no sheet " + name);
                tex = Texture2D.whiteTexture;
                return;
            }
            var f = JsonUtility.FromJson<File>(j.text);
            float w = f.w,
                h = f.h;
            real = tex.width / w;
            foreach (var c in f.cuts)
            {
                c.uv = new Vector4(c.x / w, c.y / h, (c.x + c.w) / w, (c.y + c.h) / h);
                c.box = new Vector4(-c.ox, -c.oy, c.w - c.ox, c.h - c.oy) / c.ppt;
                cuts[c.name] = c;
            }
            foreach (var c in f.cuts)
                if (cuts.TryGetValue(c.name + "~", out var q))
                    c.shade = q;
        }

        static readonly Cut nothing = new Cut
        {
            name = "",
            w = 1,
            h = 1,
            box = Vector4.zero,
        };

        public bool Has(string n) => cuts.ContainsKey(n);

        public Cut this[string n]
        {
            get
            {
                if (cuts.TryGetValue(n, out var c))
                    return c;
                Debug.LogError("nothing called " + n + " on sheet " + name);
                cuts[n] = nothing;
                return nothing;
            }
        }

        /// <summary>The same as a sprite, for SpriteRenderers and canvas pictures.</summary>
        public Sprite Sprite(string n)
        {
            var c = this[n];
            if (c.sprite != null)
                return c.sprite;
            float k = real;
            return c.sprite = UnityEngine.Sprite.Create(
                tex,
                new UnityEngine.Rect(c.x * k, c.y * k, c.w * k, c.h * k),
                new Vector2(c.ox / c.w, c.oy / c.h),
                c.ppt * k,
                0,
                SpriteMeshType.FullRect,
                new Vector4(c.l, c.b, c.r, c.t) * k
            );
        }
    }

    /// <summary>One mesh of photographs from a sheet, filled anew every frame: Oi, the crowd and everything that has to bend.</summary>
    public sealed class Cutouts
    {
        struct Vx
        {
            public Vector3 p;
            public Color c;
            public Vector2 uv;
        }

        static readonly VertexAttributeDescriptor[] layout =
        {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.Float32, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 2),
        };
        Vx[] v = new Vx[4 * 64];
        int n,
            capacity;
        readonly Mesh mesh;
        public readonly MeshRenderer view;
        public readonly Sheet sheet;

        public Cutouts(Transform parent, string name, int order, Sheet sheet)
        {
            this.sheet = sheet;
            mesh = new Mesh { name = name };
            mesh.MarkDynamic();
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            view = go.AddComponent<MeshRenderer>();
            var m = Look.Mat("Cutout");
            m.mainTexture = sheet.tex;
            view.sharedMaterial = m;
            view.sortingOrder = order;
            RoomView.Plain(view);
        }

        public void Begin() => n = 0;

        /// <summary>Draws a picture with its origin at p. right and up say where one tile to the right and one tile up in the picture end up.</summary>
        public void Put(Sheet.Cut c, Vector2 p, Vector2 right, Vector2 up, Color tint)
        {
            if (n + 4 > v.Length)
                Array.Resize(ref v, v.Length * 2);
            var b = c.box;
            var u = c.uv;
            void P(float x, float y, float s, float t)
            {
                v[n].p = new Vector3(p.x + right.x * x + up.x * y, p.y + right.y * x + up.y * y, 0);
                v[n].uv = new Vector2(s, t);
                v[n].c = tint;
                n++;
            }
            P(b.x, b.y, u.x, u.y);
            P(b.x, b.w, u.x, u.w);
            P(b.z, b.w, u.z, u.w);
            P(b.z, b.y, u.z, u.y);
        }

        /// <summary>Any four-cornered piece of a picture. Corners in tiles from its origin: lower left, upper left, upper right, lower right, each with its own tint.</summary>
        public void Piece(
            Sheet.Cut c,
            Vector2 p,
            Vector2 right,
            Vector2 up,
            Vector2 a,
            Vector2 b,
            Vector2 d,
            Vector2 e,
            Color low,
            Color high
        )
        {
            if (n + 4 > v.Length)
                Array.Resize(ref v, v.Length * 2);
            var x = c.box;
            var u = c.uv;
            float kx = (u.z - u.x) / (x.z - x.x),
                ky = (u.w - u.y) / (x.w - x.y);
            void P(Vector2 q, Color t)
            {
                v[n].p = new Vector3(p.x + right.x * q.x + up.x * q.y, p.y + right.y * q.x + up.y * q.y, 0);
                v[n].uv = new Vector2(u.x + (q.x - x.x) * kx, u.y + (q.y - x.y) * ky);
                v[n].c = t;
                n++;
            }
            P(a, low);
            P(b, high);
            P(d, high);
            P(e, low);
        }

        /// <summary>A horizontal strip of a picture (x0 y0 x1 y1 in tiles from its origin) whose lower and upper edge are moved up by low and high.</summary>
        public void Part(Sheet.Cut c, Vector2 p, Vector2 right, Vector2 up, Vector4 q, float low, float high, Color t)
        {
            if (n + 4 > v.Length)
                Array.Resize(ref v, v.Length * 2);
            var x = c.box;
            var u = c.uv;
            float kx = (u.z - u.x) / (x.z - x.x),
                ky = (u.w - u.y) / (x.w - x.y);
            void P(float a, float b, float off)
            {
                v[n].p = new Vector3(p.x + right.x * a + up.x * (b + off), p.y + right.y * a + up.y * (b + off), 0);
                v[n].uv = new Vector2(u.x + (a - x.x) * kx, u.y + (b - x.y) * ky);
                v[n].c = t;
                n++;
            }
            P(q.x, q.y, low);
            P(q.x, q.w, high);
            P(q.z, q.w, high);
            P(q.z, q.y, low);
        }

        /// <summary>Something that hangs from p and can swing: bend says how far the lower end is off, in tiles. tall scales it lengthwise.</summary>
        public void Hang(Sheet.Cut c, Vector2 p, float tall, float bend, Color tint, int parts = 7)
        {
            var b = c.box;
            float h = b.w - b.y;
            Vector2 At(float x, float k)
            {
                float w = Mathf.Pow(k, 1.6f),
                    lean = bend * 1.6f * Mathf.Pow(Mathf.Max(k, .001f), .6f) / h;
                return new Vector2(p.x + x - bend * w, p.y - k * h * tall * (1 - bend * bend * .012f) - x * lean);
            }
            if (n + parts * 4 > v.Length)
                Array.Resize(ref v, Mathf.Max(v.Length * 2, n + parts * 4));
            var u = c.uv;
            void P(Vector2 q, float s, float t)
            {
                v[n].p = new Vector3(q.x, q.y, 0);
                v[n].uv = new Vector2(s, t);
                v[n].c = tint;
                n++;
            }
            for (int i = 0; i < parts; i++)
            {
                float k0 = (i + 1f) / parts,
                    k1 = i / (float)parts,
                    t0 = Mathf.Lerp(u.w, u.y, k0),
                    t1 = Mathf.Lerp(u.w, u.y, k1);
                P(At(b.x, k0), u.x, t0);
                P(At(b.x, k1), u.x, t1);
                P(At(b.z, k1), u.z, t1);
                P(At(b.z, k0), u.z, t0);
            }
        }

        /// <summary>The soft shadow first, then the thing.</summary>
        public void Drop(Sheet.Cut c, Vector2 p, Vector2 right, Vector2 up, Color tint)
        {
            if (c.shade != null)
                Put(c.shade, p, right, up, new Color(1, 1, 1, tint.a));
            Put(c, p, right, up, tint);
        }

        public void Drop(Sheet.Cut c, Vector2 p, float size, float turn, Color tint)
        {
            if (c.shade != null)
                Put(c.shade, p, size, turn, new Color(1, 1, 1, tint.a));
            Put(c, p, size, turn, tint);
        }

        public void Put(Sheet.Cut c, Vector2 p, float size, float turn, Color tint)
        {
            float q = Mathf.Cos(turn) * size,
                r = Mathf.Sin(turn) * size;
            Put(c, p, new Vector2(q, r), new Vector2(-r, q), tint);
        }

        public void End()
        {
            const MeshUpdateFlags quiet = MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices;
            int q = n / 4;
            if (q > capacity || capacity == 0)
            {
                capacity = Mathf.Max(64, Mathf.NextPowerOfTwo(Mathf.Max(q, 1)));
                mesh.Clear();
                mesh.SetVertexBufferParams(capacity * 4, layout);
                var idx = new int[capacity * 6];
                for (int i = 0; i < capacity; i++)
                {
                    int a = i * 4,
                        b = i * 6;
                    idx[b] = a;
                    idx[b + 1] = a + 1;
                    idx[b + 2] = a + 2;
                    idx[b + 3] = a;
                    idx[b + 4] = a + 2;
                    idx[b + 5] = a + 3;
                }
                mesh.SetIndexBufferParams(idx.Length, IndexFormat.UInt32);
                mesh.SetIndexBufferData(idx, 0, 0, idx.Length, quiet);
            }
            if (n > 0)
                mesh.SetVertexBufferData(v, 0, 0, n, 0, quiet | MeshUpdateFlags.DontNotifyMeshUsers);
            mesh.subMeshCount = 1;
            mesh.SetSubMesh(0, new SubMeshDescriptor(0, q * 6), quiet);
            mesh.bounds = new Bounds(Vector3.zero, new Vector3(1e5f, 1e5f, 10));
            view.enabled = q > 0;
        }
    }

    /// <summary>
    /// Stuffed lettering on the glass: numbers and headlines. Every letter is a photograph with a piece of dark felt behind it, so that it can be read on anything.
    /// Digits are nearly equally wide, so that little jitters while it counts. Headlines can hop in letter by letter.
    /// </summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public sealed class Puffs : MaskableGraphic
    {
        Sheet sheet;
        public Sheet Of => sheet;
        string face = "",
            back = "";
        string shown = "";
        float size = 100,
            em = 2.44f,
            mid = .85f;
        public float align = .5f,
            track;
        public float Width { get; private set; }

        /// <summary>The room it takes at most while its digits change.</summary>
        public float Room => room * size;

        struct Glyph
        {
            public Sheet.Cut face,
                back;
            public float x,
                adv,
                k;
        }

        readonly List<Glyph> line = new List<Glyph>();

        /// <summary>Seconds since the word has arrived, or a large number when it is simply there.</summary>
        public float age = 99,
            wave,
            clock;
        public override Texture mainTexture => sheet != null ? sheet.tex : s_WhiteTexture;

        /// <summary>em: height of the em in tiles in the photographs, cap: height of a capital as a part of that.</summary>
        public Puffs Use(Sheet s, string face, string back, float em = 2.44f, float cap = .70f)
        {
            if (sheet == s && this.face == face && this.back == back)
                return this;
            sheet = s;
            this.face = face;
            this.back = back;
            this.em = em;
            mid = cap * em * .5f;
            string t = shown;
            shown = null;
            Text(t);
            SetMaterialDirty();
            return this;
        }

        /// <summary>How large everything after the first blank is: what counts are the digits, K or Dc only says how many there are.</summary>
        public float unit = 1;

        /// <summary>Height of the em in pixels. Digits are seven tenths of that.</summary>
        public float Size
        {
            get => size;
            set
            {
                if (Mathf.Abs(size - value) < .01f)
                    return;
                size = value;
                SetVerticesDirty();
                Width = total * size;
            }
        }
        float total,
            room;

        /// <summary>The name of a character on a sheet. Small letters have an l in front, because some file systems cannot tell them from capitals.</summary>
        public static string Key(char c)
        {
            switch (c)
            {
                case '.':
                    return "dot";
                case ',':
                    return "comma";
                case '+':
                    return "plus";
                case '-':
                case '–':
                case '−':
                    return "minus";
                case ':':
                    return "colon";
                case '×':
                    return "times";
                case '/':
                    return "slash";
                case '!':
                    return "oi";
                case '¡':
                    return "io";
                case '?':
                    return "query";
                case '∞':
                    return "ages";
                case '’':
                case '\'':
                    return "tick";
            }
            return c >= 'a' && c <= 'z' ? "l" + c : c.ToString();
        }

        public bool Knows(string s)
        {
            if (sheet == null)
                return false;
            foreach (char c in s)
                if (c != ' ' && !sheet.Has(face + Key(c)))
                    return false;
            return true;
        }

        public void Text(string s)
        {
            s = s ?? "";
            if (s == shown)
                return;
            shown = s;
            if (sheet == null)
                return;
            line.Clear();
            float x = 0,
                wide = 0,
                q = 1,
                loose = 0;
            for (int d = 0; d < 10; d++)
            {
                string k = face + (char)('0' + d);
                if (sheet.Has(k))
                    wide = Mathf.Max(wide, sheet[k].adv);
            }
            foreach (char c in s)
            {
                if (c == ' ')
                {
                    x += (unit < 1 ? .13f : .27f) * em;
                    q = unit;
                    continue;
                }
                string k = Key(c);
                if (!sheet.Has(face + k))
                    continue;
                var f = sheet[face + k];
                bool digit = c >= '0' && c <= '9';
                float w = (digit ? Mathf.Lerp(f.adv, wide, .5f) : f.adv) * q;
                line.Add(
                    new Glyph
                    {
                        face = f,
                        back = back.Length > 0 && sheet.Has(back + k) ? sheet[back + k] : null,
                        x = x + w * .5f,
                        adv = f.adv,
                        k = q,
                    }
                );
                x += w + track;
                loose += (digit ? wide : f.adv) * q - w;
            }
            total = x * Em;
            room = (x + loose) * Em;
            Width = total * size;
            SetVerticesDirty();
        }

        float Em => 1 / em;

        protected override void OnPopulateMesh(VertexHelper v)
        {
            v.Clear();
            if (sheet == null)
                return;
            var r = rectTransform.rect;
            float k = size * Em,
                x0 = r.x + (r.width - Width) * align,
                y0 = r.center.y;
            var dark = new Color(1, 1, 1, color.a);
            for (int pass = 0; pass < 3; pass++)
            for (int i = 0; i < line.Count; i++)
            {
                var g = line[i];
                var c =
                    pass == 0 ? g.back?.shade
                    : pass == 1 ? g.back
                    : g.face;
                if (c == null)
                    continue;
                float s = 1,
                    dy = 0,
                    turn = 0;
                if (age < 3)
                {
                    float t = age - i * .035f;
                    if (t <= 0)
                        continue;
                    s = 1 - Mathf.Exp(-t * 11) * Mathf.Cos(t * 17);
                    turn = Mathf.Exp(-t * 6) * Mathf.Sin(t * 15 + i * 2) * .22f;
                }
                if (wave > 0)
                {
                    dy = Mathf.Sin(clock * 2.1f - i * .55f) * wave;
                    turn += Mathf.Sin(clock * 1.6f + i * 1.9f) * wave * .006f;
                }
                Quad(
                    v,
                    c,
                    new Vector2(x0 + g.x * k, y0 + dy - (1 - g.k) * mid * k),
                    g.adv * .5f,
                    k * g.k,
                    s,
                    turn,
                    pass < 2 ? dark : color
                );
            }
        }

        /// <summary>One letter, turned and scaled around its own middle.</summary>
        void Quad(VertexHelper v, Sheet.Cut c, Vector2 at, float half, float k, float s, float turn, Color32 col)
        {
            int a = v.currentVertCount;
            var b = c.box;
            var u = c.uv;
            float q = Mathf.Cos(turn) * s,
                p = Mathf.Sin(turn) * s;
            void P(float x, float y, float tx, float ty)
            {
                x -= half;
                y -= mid;
                v.AddVert(new Vector3(at.x + (x * q - y * p) * k, at.y + (x * p + y * q) * k), col, new Vector4(tx, ty));
            }
            P(b.x, b.y, u.x, u.y);
            P(b.x, b.w, u.x, u.w);
            P(b.z, b.w, u.z, u.w);
            P(b.z, b.y, u.z, u.y);
            v.AddTriangle(a, a + 1, a + 2);
            v.AddTriangle(a, a + 2, a + 3);
        }

        /// <summary>Call it once per frame while something moves.</summary>
        public void Tick(float dt)
        {
            clock += dt;
            if (age < 3)
            {
                age += dt;
                SetVerticesDirty();
            }
            else if (wave > 0)
                SetVerticesDirty();
        }
    }

    /// <summary>
    /// The same as Cutouts, for the glass: any number of pictures from one sheet as one canvas element, drawn anew whenever something moves. Positions in pixels from the
    /// upper left corner of the rectangle, y down; k is the number of pixels per tile.
    /// </summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public sealed class Cloth : MaskableGraphic
    {
        struct Q
        {
            public Vector2 a,
                b,
                c,
                d;
            public Vector4 uv;
            public Color32 low,
                high;
        }

        readonly List<Q> quads = new List<Q>();
        public Sheet sheet;
        static readonly Color32 white = new Color32(255, 255, 255, 255);
        public override Texture mainTexture => sheet != null ? sheet.tex : s_WhiteTexture;

        public void Begin() => quads.Clear();

        public void End() => SetVerticesDirty();

        static Vector2 Flip(Vector2 v) => new Vector2(v.x, -v.y);

        public void Put(Sheet.Cut c, Vector2 at, float k, float turn = 0, Color? tint = null, float sx = 1, float sy = 1)
        {
            float q = Mathf.Cos(turn) * k,
                r = Mathf.Sin(turn) * k;
            var X = new Vector2(q, r) * sx;
            var Y = new Vector2(-r, q) * sy;
            var b = c.box;
            at = Flip(at);
            Color32 t = tint ?? Color.white;
            quads.Add(
                new Q
                {
                    a = at + X * b.x + Y * b.y,
                    b = at + X * b.x + Y * b.w,
                    c = at + X * b.z + Y * b.w,
                    d = at + X * b.z + Y * b.y,
                    uv = c.uv,
                    low = t,
                    high = t,
                }
            );
        }

        public void Put(string name, Vector2 at, float k, float turn = 0, Color? tint = null, float sx = 1, float sy = 1) =>
            Put(sheet[name], at, k, turn, tint, sx, sy);

        /// <summary>The shadow first, then the thing.</summary>
        public void Drop(string name, Vector2 at, float k, float turn = 0, Color? tint = null, float sx = 1, float sy = 1)
        {
            var c = sheet[name];
            if (c.shade != null)
                Put(c.shade, at, k, turn, tint, sx, sy);
            Put(c, at, k, turn, tint, sx, sy);
        }

        /// <summary>Any piece of a picture, its corners given in tiles of the picture and in pixels on the glass: lower left, upper left, upper right, lower right.</summary>
        public void Piece(Sheet.Cut c, Vector4 part, Vector2 a, Vector2 b, Vector2 d, Vector2 e, Color low, Color high)
        {
            var x = c.box;
            var u = c.uv;
            float kx = (u.z - u.x) / (x.z - x.x),
                ky = (u.w - u.y) / (x.w - x.y);
            quads.Add(
                new Q
                {
                    a = Flip(a),
                    b = Flip(b),
                    c = Flip(d),
                    d = Flip(e),
                    uv = new Vector4(
                        u.x + (part.x - x.x) * kx,
                        u.y + (part.y - x.y) * ky,
                        u.x + (part.z - x.x) * kx,
                        u.y + (part.w - x.y) * ky
                    ),
                    low = low,
                    high = high,
                }
            );
        }

        /// <summary>A ribbon or a label of any length: the ends stay as they are, the middle is stretched. mid: its middle, width: from the left to the right origin border, in pixels.</summary>
        public void Slice(
            string name,
            Vector2 mid,
            float width,
            float k,
            Color? tint = null,
            float turn = 0,
            float end = .62f,
            float tall = 1
        )
        {
            var c = sheet[name];
            if (c.shade != null)
                Strip(c.shade, mid, width, k, tint ?? Color.white, turn, end + .4f, tall, c.box);
            Strip(c, mid, width, k, tint ?? Color.white, turn, end, tall, c.box);
        }

        void Strip(Sheet.Cut c, Vector2 mid, float width, float k, Color t, float turn, float end, float tall, Vector4 of)
        {
            var b = c.box;
            float half = width * .5f / k,
                grow = half - (of.z - of.x) * .5f,
                l = b.x - grow,
                r = b.z + grow;
            end = Mathf.Min(end, (r - l) * .5f);
            float q = Mathf.Cos(turn) * k,
                p = Mathf.Sin(turn) * k;
            Vector2 At(float x, float y) => new Vector2(mid.x + x * q - y * tall * p, mid.y - (x * p + y * tall * q));
            void Part(float x0, float x1, float u0, float u1) =>
                Piece(c, new Vector4(u0, b.y, u1, b.w), At(x0, b.y), At(x0, b.w), At(x1, b.w), At(x1, b.y), t, t);
            Part(l, l + end, b.x, b.x + end);
            if (r - l > end * 2)
                Part(l + end, r - end, b.x + end, b.z - end);
            Part(r - end, r, b.z - end, b.z);
        }

        /// <summary>
        /// A cloth of any size. The part "of" of the picture (x0 y0 x1 y1 in tiles from its origin) lands on "px" (left, upper, right, lower border on the glass), whatever sticks out of it
        /// sticks out here, too. Its edges (left, lower, right, upper; in tiles) stay as they are; between them it is stretched, but if it is too long a piece is left out.
        /// </summary>
        public void Slab(string name, Vector4 px, Vector4 of, float k, Vector4 edge, Color? tint = null)
        {
            var c = sheet[name];
            var t = tint ?? Color.white;
            if (c.shade != null)
                Slab(c.shade, px, of, k, edge, t);
            Slab(c, px, of, k, edge, t);
        }

        void Slab(Sheet.Cut c, Vector4 px, Vector4 of, float k, Vector4 edge, Color t)
        {
            var b = c.box;
            float[] u =  { b.x, of.x + edge.x, of.z - edge.z, b.z },
                v =  { b.w, of.w - edge.w, of.y + edge.y, b.y };
            float[] x =  { px.x + (b.x - of.x) * k, px.x + edge.x * k, px.z - edge.z * k, px.z + (b.z - of.z) * k },
                y =  { px.y - (b.w - of.w) * k, px.y + edge.w * k, px.w - edge.y * k, px.w + (of.y - b.y) * k };
            float mv = Mathf.Max(v[2], v[1] - (y[2] - y[1]) / k); // across it is stretched, so that the hem stays whole
            for (int j = 0; j < 3; j++)
            for (int i = 0; i < 3; i++)
                if (x[i + 1] > x[i] && y[j + 1] > y[j])
                    Piece(
                        c,
                        new Vector4(u[i], j == 1 ? mv : v[j + 1], u[i + 1], v[j]),
                        new Vector2(x[i], y[j + 1]),
                        new Vector2(x[i], y[j]),
                        new Vector2(x[i + 1], y[j]),
                        new Vector2(x[i + 1], y[j + 1]),
                        t,
                        t
                    );
        }

        /// <summary>A wide picture that is bent in many small steps. bend says for every place along it (0 to 1) how far it is lifted, in tiles, and how tall it is there. from and to: only this part of it.</summary>
        public void Bend(
            string name,
            Vector2 at,
            float k,
            System.Func<float, Vector2> bend,
            int parts = 48,
            Color? tint = null,
            float from = 0,
            float to = 1,
            float sx = 1
        )
        {
            var c = sheet[name];
            var t = tint ?? Color.white;
            if (to <= from)
                return;
            if (c.shade != null)
                Bend(c.shade, c.box, at, k, bend, parts, t, from, to, sx);
            Bend(c, c.box, at, k, bend, parts, t, from, to, sx);
        }

        void Bend(
            Sheet.Cut c,
            Vector4 of,
            Vector2 at,
            float k,
            System.Func<float, Vector2> bend,
            int parts,
            Color t,
            float from,
            float to,
            float sx
        )
        {
            var b = c.box;
            float l = Mathf.Lerp(b.x, b.z, from),
                r = Mathf.Lerp(b.x, b.z, to),
                x0 = l;
            var p = bend(Mathf.InverseLerp(of.x, of.z, x0));
            for (int i = 1; i <= parts; i++)
            {
                float x1 = Mathf.Lerp(l, r, i / (float)parts);
                var q = bend(Mathf.InverseLerp(of.x, of.z, x1));
                Vector2 At(float x, Vector2 e, float y) => at + new Vector2(x * sx, -(e.x + y * e.y)) * k;
                Piece(c, new Vector4(x0, b.y, x1, b.w), At(x0, p, b.y), At(x0, p, b.w), At(x1, q, b.w), At(x1, q, b.y), t, t);
                x0 = x1;
                p = q;
            }
        }

        /// <summary>A string between two points, the upper one first. The picture of it repeats, counted from the lower end.</summary>
        public void Rope(string name, Vector2 top, Vector2 low, float k, Color? tint = null)
        {
            var c = sheet[name];
            var b = c.box;
            float h = (b.w - b.y) * k,
                all = (top - low).magnitude;
            if (h <= 0 || all < 1)
                return;
            Color t = tint ?? Color.white;
            var up = (top - low) / all;
            var side = new Vector2(-up.y, up.x) * k;
            if (side.x < 0)
                side = -side;
            for (float y = 0; y < all; y += h)
            {
                float end = Mathf.Min(all, y + h),
                    part = (end - y) / h;
                Vector2 p = low + up * y,
                    q = low + up * end;
                Piece(
                    c,
                    new Vector4(b.x, b.y, b.z, b.y + (b.w - b.y) * part),
                    p + side * b.x,
                    q + side * b.x,
                    q + side * b.z,
                    p + side * b.z,
                    t,
                    t
                );
            }
        }

        protected override void OnPopulateMesh(VertexHelper v)
        {
            v.Clear();
            var r = rectTransform.rect;
            var o = new Vector2(r.xMin, r.yMax);
            var own = color;
            foreach (var q in quads)
            {
                int i = v.currentVertCount;
                Color32 l = own == Color.white ? q.low : (Color32)((Color)q.low * own),
                    h = own == Color.white ? q.high : (Color32)((Color)q.high * own);
                v.AddVert(o + q.a, l, new Vector4(q.uv.x, q.uv.y));
                v.AddVert(o + q.b, h, new Vector4(q.uv.x, q.uv.w));
                v.AddVert(o + q.c, h, new Vector4(q.uv.z, q.uv.w));
                v.AddVert(o + q.d, l, new Vector4(q.uv.z, q.uv.y));
                v.AddTriangle(i, i + 1, i + 2);
                v.AddTriangle(i, i + 2, i + 3);
            }
        }
    }

    /// <summary>
    /// A zip that opens as far as you have come. Its upper half carries the writing and never moves, its lower half is bent open, something bright shines through, and the pull dangles from the slider.
    /// </summary>
    public sealed class Zip
    {
        public const float Length = 7.6f,
            From = .22f,
            To = Length - .30f;
        float at = -1,
            last,
            swing,
            swingV;
        public float Part => Mathf.Max(0, at);

        /// <summary>How far it gapes at x while the slider is at s: sewn shut at the left end, closed from the slider on.</summary>
        static float Mouth(float x, float s, float wide)
        {
            if (s <= .02f || x <= 0 || x >= s)
                return 0;
            float w = Mathf.Max(Mathf.Min(1.15f, s * .5f), .001f),
                t = Mathf.Clamp01(Mathf.Min(x, s - x) / w);
            return wide * (1 - Mathf.Exp(-s / 1.15f)) * Mathf.Pow(t * t * (3 - 2 * t), .72f);
        }

        public void Tick(float dt, float part, bool snap = false)
        {
            if (at < 0 || snap)
            {
                at = last = part;
                return;
            }
            at = Mathf.Lerp(at, part, 1 - Mathf.Exp(-dt * 7));
            if (Mathf.Abs(at - part) < .0005f)
                at = part;
            float v = dt > 0 ? (at - last) / dt : 0;
            last = at;
            swingV += (-swing * 90 - swingV * 4.2f - Mathf.Clamp(v, -2, 2) * 46) * dt;
            swing = Mathf.Clamp(swing + swingV * dt, -1.2f, 1.2f);
        }

        /// <summary>at: the left end, on the line of the teeth.</summary>
        public void Draw(
            Cloth m,
            Vector2 p,
            float k,
            Color lining,
            bool slim = false,
            float wide = .66f,
            string pull = "zip_pull",
            Color? tint = null
        )
        {
            var s = m.sheet;
            var t = tint ?? Color.white;
            float xs = From + Mathf.Clamp01(at) * (To - From);
            var top = s[slim ? "zip_slim" : "zip_top"];
            var low = s["zip_low"];
            var lin = s["zip_lin"];
            if (top.shade != null)
                m.Put(top.shade, p, k, 0, t);
            if (low.shade != null)
                m.Put(low.shade, p, k, 0, t);
            const int N = 44;
            lining *= t;
            for (int i = 0; i < N; i++)
            { // what shines through
                float x0 = Mathf.Lerp(From - .12f, xs + .06f, i / (float)N),
                    x1 = Mathf.Lerp(From - .12f, xs + .06f, (i + 1f) / N);
                float f0 = Mouth(x0 - From, xs - From, wide),
                    f1 = Mouth(x1 - From, xs - From, wide);
                if (f0 + f1 <= 0)
                    continue;
                float z0 = -f0 - .12f,
                    z1 = -f1 - .12f;
                m.Piece(
                    lin,
                    new Vector4(x0, Mathf.Min(z0, z1), x1, .12f),
                    p + new Vector2(x0, -Mathf.Min(z0, z1)) * k,
                    p + new Vector2(x0, -.12f) * k,
                    p + new Vector2(x1, -.12f) * k,
                    p + new Vector2(x1, -Mathf.Min(z0, z1)) * k,
                    lining,
                    lining
                );
            }
            var b = low.box;
            const int P = 40;
            for (int i = 0; i < P + 2; i++)
            { // the lower half, bent: many pieces where it gapes, one at each end
                float X(int j) =>
                    j == 0 ? b.x
                    : j == P + 2 ? b.z
                    : Mathf.Lerp(From, xs, (j - 1f) / P);
                float x0 = X(i),
                    x1 = X(i + 1);
                if (x1 - x0 < .0001f)
                    continue;
                Vector2 At(float x, float z)
                {
                    const float e = .02f;
                    float f = Mouth(x - From, xs - From, wide),
                        d = (Mouth(x + e - From, xs - From, wide) - Mouth(x - e - From, xs - From, wide)) / (2 * e),
                        l = Mathf.Sqrt(1 + d * d);
                    return p + new Vector2(x + z * d / l, f - z / l) * k;
                }
                m.Piece(low, new Vector4(x0, b.y, x1, b.w), At(x0, b.y), At(x0, b.w), At(x1, b.w), At(x1, b.y), t, t);
            }
            m.Put(top, p, k, 0, t);
            var q = p + new Vector2(xs, 0) * k;
            m.Put("zip_slider", q, k, 0, t);
            m.Put(pull, q + new Vector2(.02f, .03f) * k, k, swing, t);
        }
    }
}

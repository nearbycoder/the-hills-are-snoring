using System.Collections.Generic;
using Hills.Core;
using Unity.Collections;
using UnityEngine;
using UnityEngine.Rendering;
using Grid = Hills.Core.Grid;

namespace Hills.Game
{
    /// <summary>One course as a picture: the stuffed ground, everything that stands on it and how awake it is.</summary>
    public sealed class RoomView
    {
        const int Pad = 1;
        public readonly Room room;
        readonly World world;
        readonly Grid g;
        readonly Transform root;
        readonly Material mat;
        public readonly Palette palette;
        Texture2D sdf,
            old,
            state;
        float morph = 1;
        readonly float[] awake;
        readonly Color32[] px;
        public float warmth;
        bool dirty = true;
        Material ribbon;
        Vector2 dipAt;
        float dip,
            dipV;
        readonly List<Pin> pins = new List<Pin>();
        public readonly List<Spring> springs = new List<Spring>();
        readonly List<Cup> cups = new List<Cup>();
        readonly List<Part> loose = new List<Part>(),
            zips = new List<Part>(),
            pulls = new List<Part>();
        readonly List<PillowView> pillows = new List<PillowView>();
        readonly List<NerveView> nerves = new List<NerveView>();

        public struct Draught
        {
            public Vector2 at;
            public Tile kind;
        }

        public readonly List<Draught> draughts = new List<Draught>();

        sealed class Pin
        {
            public SpriteRenderer r;
            public int cell;
            public float y;
            public Vector2 dir;
        }

        public sealed class Spring
        {
            public Transform top,
                coil;
            public Vector2 at;
            public int cell;
            public float x,
                v;
            public Transform root;
        }

        sealed class Cup
        {
            public SpriteRenderer r;
            public int cell,
                arg;
            public Vector2 at;
            public float gone;
        }

        sealed class Part
        {
            public SpriteRenderer r,
                r2;
            public int cell,
                arg;
            public Vector2 at;
            public float open;
        }

        sealed class PillowView
        {
            public Transform t;
            public Pillow p;
            public Vector2 shown;
            public float dip,
                vy;
        }

        public RoomView(World world, Room room, Transform parent, int act)
        {
            this.world = world;
            this.room = room;
            g = world.grid;
            palette = Look.Of(room, act);
            awake = new float[room.w * room.h];
            px = new Color32[room.w * room.h];
            root = new GameObject(room.name).transform;
            root.SetParent(parent, false);
            mat = Look.Mat("Terrain");
            Paint(palette);
            sdf = Field();
            Bind();
            var quad = new GameObject("ground");
            quad.transform.SetParent(root, false);
            float x0 = room.ox,
                x1 = room.ox + room.w;
            bool first = true,
                last = true;
            foreach (var o in world.rooms)
            {
                if (o.ox + o.w == room.ox)
                    first = false;
                if (o.ox == room.ox + room.w)
                    last = false;
            }
            if (first)
                x0 -= 45;
            if (last)
                x1 += 45;
            quad.AddComponent<MeshFilter>().sharedMesh = Quad(x0, room.oy - 16, x1, room.oy + room.h);
            var r = quad.AddComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            r.sortingOrder = Look.Ground;
            Plain(r);
            if (room.oy < Main.Street - 3)
                for (int side = 0; side < 2; side++)
                { // deeper than the street: its neighbours do not reach down there, so it has walls of its own
                    float a = side == 0 ? room.ox - 45 : room.ox + room.w;
                    var s = new GameObject("beside");
                    s.transform.SetParent(root, false);
                    s.AddComponent<MeshFilter>().sharedMesh = Quad(a, room.oy - 16, a + 45, Main.Street - 3);
                    var q = s.AddComponent<MeshRenderer>();
                    q.sharedMaterial = mat;
                    q.sortingOrder = Look.Ground - 1;
                    Plain(q);
                }
            state = new Texture2D(room.w, room.h, TextureFormat.RGBA32, false, true)
            {
                name = room.name + " state",
                filterMode = FilterMode.Bilinear,
                wrapMode = TextureWrapMode.Clamp,
            };
            mat.SetTexture("_State", state);
            mat.SetVector("_StateRect", new Vector4(room.ox, room.oy, 1f / room.w, 1f / room.h));
            Stand(act);
        }

        public void Remove()
        {
            root.gameObject.SetActive(false);
            Object.Destroy(root.gameObject);
            Object.Destroy(sdf);
            if (old != null)
                Object.Destroy(old);
            Object.Destroy(state);
            Object.Destroy(mat);
            foreach (var n in nerves)
                n.Remove();
        }

        public static void Plain(Renderer r)
        {
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.lightProbeUsage = LightProbeUsage.Off;
            r.reflectionProbeUsage = ReflectionProbeUsage.Off;
        }

        public static Mesh Quad(float x0, float y0, float x1, float y1)
        {
            var m = new Mesh
            {
                vertices = new[] { new Vector3(x0, y0), new Vector3(x0, y1), new Vector3(x1, y1), new Vector3(x1, y0) },
                uv = new[] { new Vector2(0, 0), new Vector2(0, 1), new Vector2(1, 1), new Vector2(1, 0) },
                triangles = new[] { 0, 1, 2, 0, 2, 3 },
            };
            m.RecalculateBounds();
            return m;
        }

        void Paint(Palette p)
        {
            mat.SetTexture("_Shape", Art.Tex("fabric/" + p.cloth + "_shape"));
            mat.SetTexture("_Patch", Art.Tex("fabric/" + p.cloth + "_patch"));
            mat.SetFloat("_Scale", p.scale);
            mat.SetFloat("_Soft", p.cloth == "quilt" ? 0 : 1);
            mat.SetVector("_Numb0", p.n0);
            mat.SetVector("_Numb1", p.n1);
            mat.SetVector("_Numb2", p.n2);
            mat.SetVector("_Wake0", p.w0);
            mat.SetVector("_Wake1", p.w1);
            mat.SetVector("_Wake2", p.w2);
            mat.SetVector("_Thread", p.thread);
            mat.SetVector("_CordNumb", p.cordN);
            mat.SetVector("_CordWake", p.cordW);
            mat.SetVector("_Deep", p.deep);
        }

        bool Cloth(int x, int y)
        {
            if (y < 0)
                return true;
            if (x < 0 || x >= g.W)
                return g.At(Mathf.Clamp(x, 0, g.W - 1), y) == Tile.Solid;
            if (y >= g.H)
                return g.At(x, g.H - 1) == Tile.Solid;
            if (g.IsRisen(x, y))
                return true;
            Tile t = g.At(x, y);
            return t == Tile.Solid || t == Tile.Satin;
        }

        Texture2D Field()
        {
            return Print(Sdf.Build(room.w + 2 * Pad, room.h + 2 * Pad, Here));
        }

        bool Here(int x, int y) => Cloth(room.ox + x - Pad, room.oy + y - Pad);

        Texture2D Print(float[] d)
        {
            int w = room.w + 2 * Pad,
                h = room.h + 2 * Pad;
            var t = new Texture2D(w * Sdf.N, h * Sdf.N, TextureFormat.RHalf, false, true)
            {
                name = room.name + " sdf",
                filterMode = FilterMode.Bilinear,
                wrapMode = TextureWrapMode.Clamp,
            };
            var raw = t.GetRawTextureData<ushort>();
            for (int i = 0; i < d.Length; i++)
                raw[i] = Mathf.FloatToHalf(d[i]);
            t.Apply(false, false);
            return t;
        }

        void Bind()
        {
            mat.SetTexture("_Sdf", sdf);
            mat.SetTexture("_Sdf2", old != null ? old : sdf);
            mat.SetFloat("_Morph", morph);
            mat.SetVector("_SdfRect", new Vector4(room.ox - Pad, room.oy - Pad, 1f / (room.w + 2 * Pad), 1f / (room.h + 2 * Pad)));
        }

        /// <summary>The tiles have changed (goosebumps, something served or sewn on): let the new shape swell out of the old one.</summary>
        public void Reshape() => dough = Sdf.Steps(room.w + 2 * Pad, room.h + 2 * Pad, Here, d =>
            {
                if (old != null)
                    Object.Destroy(old);
                old = sdf;
                sdf = Print(d);
                morph = 0;
                Bind();
                dirty = true;
            });

        IEnumerator<int> dough;

        /// <summary>A new shape takes a while to work out. One step in every picture, so that nobody who is just jumping notices.</summary>
        public void Knead()
        {
            if (dough != null && !dough.MoveNext())
                dough = null;
        }

        // ---------------------------------------------------------------- things that stand around

        static float Rnd(int a, int b)
        {
            uint h = (uint)(a * 374761393 + b * 668265263);
            h = (h ^ (h >> 13)) * 1274126177;
            return ((h ^ (h >> 16)) & 0xFFFF) / 65535f;
        }

        void Stand(int act)
        {
            for (int y = 0; y < room.h; y++)
            for (int x = 0; x < room.w; x++)
            {
                int wx = room.ox + x,
                    wy = room.oy + y,
                    k = g.Idx(wx, wy);
                Tile t = g.tile[k];
                var c = new Vector2(wx + .5f, wy + .5f);
                switch (t)
                {
                    case Tile.PinUp:
                    case Tile.PinDown:
                    case Tile.PinLeft:
                    case Tile.PinRight:
                    {
                        var dir =
                            t == Tile.PinUp ? Vector2.up
                            : t == Tile.PinDown ? Vector2.down
                            : t == Tile.PinLeft ? Vector2.left
                            : Vector2.right;
                        var r = Art.Put(root, "pins_" + "abc"[(int)(Rnd(wx, wy) * 2.99f)], c - dir * .5f, Look.Ground - 1);
                        r.transform.localRotation = Quaternion.Euler(0, 0, Mathf.Atan2(-dir.x, dir.y) * Mathf.Rad2Deg);
                        r.flipX = Rnd(wy, wx) > .5f;
                        pins.Add(
                            new Pin
                            {
                                r = r,
                                cell = k,
                                dir = dir,
                            }
                        );
                        break;
                    }
                    case Tile.SpringUp:
                    case Tile.SpringDown:
                    case Tile.SpringLeft:
                    case Tile.SpringRight:
                    {
                        float a =
                            t == Tile.SpringUp ? 0
                            : t == Tile.SpringDown ? 180
                            : t == Tile.SpringLeft ? 90
                            : -90;
                        var h = new GameObject("spring").transform;
                        h.SetParent(root, false);
                        h.localRotation = Quaternion.Euler(0, 0, a);
                        h.localPosition = c + (Vector2)(h.localRotation * Vector3.down) * .5f;
                        var b = Art.Put(h, "spring_base", Vector2.zero, Look.Props);
                        var co = Art.Put(h, "spring_coil", Vector2.zero, Look.Props);
                        var to = Art.Put(h, "spring_top", Vector2.zero, Look.Props + 1);
                        springs.Add(
                            new Spring
                            {
                                top = to.transform,
                                coil = co.transform,
                                at = c,
                                cell = k,
                                root = h,
                            }
                        );
                        break;
                    }
                    case Tile.Coffee:
                        cups.Add(
                            new Cup
                            {
                                r = Art.Put(root, "cup", c + new Vector2(0, -.45f), Look.Props),
                                cell = k,
                                arg = g.arg[k] & 31,
                                at = c,
                            }
                        );
                        break;
                    case Tile.Pull:
                        pulls.Add(
                            new Part
                            {
                                r = Art.Put(root, "pull", c + new Vector2(0, -.55f), Look.Props),
                                cell = k,
                                arg = g.arg[k] & 31,
                                at = c,
                            }
                        );
                        break;
                    case Tile.Loose:
                        loose.Add(
                            new Part
                            {
                                r = Art.Put(root, "loose", c + new Vector2(0, -.3f), Look.Ground - 1),
                                cell = k,
                                arg = g.arg[k] & 15,
                                at = c,
                            }
                        );
                        break;
                    case Tile.Seam:
                        loose.Add(
                            new Part
                            {
                                r = Art.Put(root, "loose", c + new Vector2(0, -.3f), Look.Ground - 1),
                                r2 = Art.Put(root, "xstitch", c + new Vector2(0, -.5f), Look.Ground + 1),
                                cell = k,
                                arg = g.arg[k] & 15,
                                at = c,
                            }
                        );
                        break;
                    case Tile.Zip:
                        zips.Add(
                            new Part
                            {
                                r = Art.Put(root, "zip_closed", c + new Vector2(0, -.5f), Look.Ground - 1),
                                cell = k,
                                at = c,
                            }
                        );
                        break;
                    case Tile.Breath:
                    case Tile.Inhale:
                    case Tile.Snore:
                        if ((x + y * 2) % 3 == 0)
                            draughts.Add(new Draught { at = c, kind = t });
                        break;
                }
            }
            foreach (var p in g.pillows)
                if (p.zone == room.zone && p.a.x >= room.ox && p.a.x < room.ox + room.w && !(p.a.x == p.b.x && p.a.y == p.b.y))
                {
                    int w = Mathf.Clamp(Mathf.RoundToInt(p.width), 2, 5);
                    var r = Art.Put(root, "pillow_" + w, Vector2.zero, Look.Props);
                    pillows.Add(
                        new PillowView
                        {
                            t = r.transform,
                            p = p,
                            shown = p.At(0).U(),
                        }
                    );
                }
            for (int i = 0; i < g.nerves.Count; i++)
            {
                var n = g.nerves[i];
                if (n.zone == room.zone && n.path[0].x >= room.ox && n.path[0].x < room.ox + room.w)
                    nerves.Add(new NerveView(n, i, root, act));
            }
            if (room.Prop("bare") != "1")
                BuildRibbons(act);
        }

        /// <summary>Ribbons are strips of satin that sag a little between the things they are tied to.</summary>
        void BuildRibbons(int act)
        {
            var t = Art.Tex("fabric/ribbon");
            if (t != null)
                t.wrapMode = TextureWrapMode.Repeat;
            var v = new List<Vector3>();
            var u = new List<Vector2>();
            var c = new List<Color>();
            var idx = new List<int>();
            for (int y = 0; y < room.h; y++)
            for (int x = 0; x < room.w; x++)
            {
                if (g.At(room.ox + x, room.oy + y) != Tile.Ribbon || x > 0 && g.At(room.ox + x - 1, room.oy + y) == Tile.Ribbon)
                    continue;
                int n = 1;
                while (x + n < room.w && g.At(room.ox + x + n, room.oy + y) == Tile.Ribbon)
                    n++;
                const float M = .06f; // room for the dark edge
                float top = room.oy + y + 1.02f,
                    x0 = room.ox + x - .06f - M,
                    x1 = room.ox + x + n + .06f + M;
                int q = n * 2,
                    b = v.Count;
                for (int i = 0; i <= q; i++)
                {
                    float k = i / (float)q,
                        px = Mathf.Lerp(x0, x1, k);
                    v.Add(new Vector3(px, top - .52f - M));
                    v.Add(new Vector3(px, top + M));
                    u.Add(new Vector2((px - x0) / 4, -M / .52f));
                    u.Add(new Vector2((px - x0) / 4, 1 + M / .52f));
                    float give = Mathf.Min(1, Mathf.Sin(k * Mathf.PI) * 1.6f);
                    var ends = new Color(Mathf.Min(1, px - x0), Mathf.Min(1, x1 - px), 0, give);
                    c.Add(ends);
                    c.Add(ends);
                }
                for (int i = 0; i < q; i++)
                {
                    int a = b + i * 2;
                    idx.Add(a);
                    idx.Add(a + 1);
                    idx.Add(a + 3);
                    idx.Add(a);
                    idx.Add(a + 3);
                    idx.Add(a + 2);
                }
            }
            if (v.Count == 0)
                return;
            var m = new Mesh { name = "ribbons" };
            m.SetVertices(v);
            m.SetUVs(0, u);
            m.SetColors(c);
            m.SetTriangles(idx, 0);
            m.RecalculateBounds();
            var go = new GameObject("ribbons");
            go.transform.SetParent(root, false);
            go.AddComponent<MeshFilter>().sharedMesh = m;
            var r = go.AddComponent<MeshRenderer>();
            ribbon = Look.Mat("Strip");
            if (t != null)
                ribbon.SetTexture("_MainTex", t);
            ribbon.SetColor(
                "_Grade",
                Look.Hex(
                    act == 3 ? "FFFFFF"
                    : act == 2 ? "FFEFD6"
                    : "FFE9DC"
                )
            );
            r.sharedMaterial = ribbon;
            r.sortingOrder = Look.Ground + 1;
            Plain(r);
        }

        // ---------------------------------------------------------------- every frame

        public bool Near(Vector2 c, float w, float h) =>
            c.x + w > room.ox - 2 && c.x - w < room.ox + room.w + 2 && c.y + h > room.oy - 2 && c.y - h < room.oy + room.h + 2;

        public bool Shown
        {
            set
            {
                if (root.gameObject.activeSelf != value)
                    root.gameObject.SetActive(value);
            }
            get => root.gameObject.activeSelf;
        }

        /// <summary>Feet wake the cloth they land on.</summary>
        public void Wake(Vector2 p, float r, float k)
        {
            float cx = p.x - room.ox,
                cy = p.y - room.oy;
            int x0 = Mathf.Max(0, (int)(cx - r)),
                x1 = Mathf.Min(room.w - 1, (int)(cx + r)),
                y0 = Mathf.Max(0, (int)(cy - r)),
                y1 = Mathf.Min(room.h - 1, (int)(cy + r));
            for (int y = y0; y <= y1; y++)
            for (int x = x0; x <= x1; x++)
            {
                float dx = x + .5f - cx,
                    dy = y + .5f - cy,
                    d = Mathf.Sqrt(dx * dx + dy * dy) / r;
                if (d >= 1)
                    continue;
                float a = k * Mathf.Min(1, (1 - d) * 1.6f);
                int i = y * room.w + x;
                if (awake[i] < a)
                    awake[i] = a;
            }
            dirty = true;
        }

        public void Tick(float dt, in MotorState s, bool mine, float clock)
        {
            if (morph < 1)
            {
                morph = Mathf.Min(1, morph + dt / .9f);
                float e = 1 - Mathf.Pow(1 - morph, 3);
                mat.SetFloat("_Morph", e + Mathf.Sin(morph * 9) * .06f * (1 - morph));
                if (morph >= 1)
                {
                    Object.Destroy(old);
                    old = null;
                    Bind();
                }
            }
            float keep = Mathf.Exp(-dt / 3.6f);
            int n = awake.Length;
            for (int i = 0; i < n; i++)
            {
                float a = awake[i];
                if (a > .004f)
                {
                    awake[i] = a * keep;
                    dirty = true;
                }
                else if (a > 0)
                {
                    awake[i] = 0;
                    dirty = true;
                }
                if (a < warmth)
                    a = warmth;
                int x = i % room.w + room.ox,
                    y = i / room.w + room.oy;
                byte sat = g.At(x, y) == Tile.Satin ? (byte)255 : (byte)0,
                    bump = g.IsRisen(x, y) ? (byte)255 : (byte)0;
                px[i] = new Color32((byte)(Mathf.Clamp01(a) * 255), sat, bump, 255);
            }
            if (dirty)
            {
                state.SetPixels32(px);
                state.Apply(false, false);
                dirty = false;
            }
            foreach (var p in pins)
            {
                bool buried = g.IsRisen(p.cell % g.W, p.cell / g.W);
                p.y = Mathf.MoveTowards(p.y, buried ? 1 : 0, dt * 2.5f);
                p.r.enabled = p.y < .99f;
                if (p.y > 0)
                    p.r.transform.localPosition = (Vector3)(Cell(p.cell) - p.dir * (.5f + p.y * .9f));
            }
            foreach (var q in springs)
            {
                q.v += (-q.x * 420 - q.v * 9) * dt;
                q.x += q.v * dt;
                float l = Mathf.Max(.25f, 1 + q.x);
                q.coil.localScale = new Vector3(1, l, 1);
                q.top.localPosition = new Vector3(0, .62f * (l - 1), 0);
            }
            foreach (var c in cups)
            {
                bool used = mine && (s.coffees >> c.arg & 1) != 0;
                c.gone = Mathf.MoveTowards(c.gone, used ? 1 : 0, dt * (used ? 8 : 4));
                float b = Mathf.Sin(clock * 2.4f + c.at.x) * .07f;
                c.r.transform.localPosition = c.at + new Vector2(0, -.45f + b);
                c.r.transform.localScale = Vector3.one * (1 - c.gone * .45f);
                c.r.color = new Color(1, 1, 1, 1 - c.gone * .8f);
            }
            foreach (var l in loose)
            {
                byte v = mine ? s.Patch(l.arg) : (byte)0;
                bool seam = l.r2 != null;
                float a = 1;
                Vector2 o = Vector2.zero;
                if (v > 0 && v < Motor.LooseGoneAt)
                    o = new Vector2(Mathf.Sin(clock * 70 + l.at.x) * .05f, -v * .012f);
                else if (v >= Motor.LooseGoneAt && v < Motor.LooseBackAt || v >= Motor.RipAt && v < Motor.RipBackAt)
                {
                    float f = (v >= Motor.RipAt ? v - Motor.RipAt : v - Motor.LooseGoneAt) / 30f;
                    a = Mathf.Clamp01(1 - f * 2.4f);
                    o = new Vector2(Mathf.Sin(l.at.x * 7) * f * 1.2f, -f * f * 14 + f * 1.5f);
                    if (f > .8f)
                        a = v > (v >= Motor.RipAt ? Motor.RipBackAt - 16 : Motor.LooseBackAt - 16) ? .35f : 0;
                    if (a == .35f)
                        o = Vector2.zero;
                }
                l.r.transform.localPosition = l.at + new Vector2(0, -.3f) + o;
                l.r.color = new Color(1, 1, 1, a);
                if (seam)
                {
                    l.r2.transform.localPosition = l.at + new Vector2(0, -.5f) + o;
                    l.r2.color = new Color(1, 1, 1, a);
                }
            }
            if (ribbon != null)
            {
                dipV += (-dip * 300 - dipV * 10) * dt;
                dip += dipV * dt;
                ribbon.SetVector("_Dip", new Vector4(dipAt.x, dipAt.y, dip, 0));
            }
            uint m = g.pullMask[room.zone];
            bool all = mine && m != 0 && (s.pulls & m) == m;
            foreach (var z in zips)
            {
                z.open = Mathf.MoveTowards(z.open, all ? 1 : 0, dt * 5);
                z.r.transform.localScale = new Vector3(1 - z.open * .86f, 1, 1);
                z.r.color = new Color(1, 1, 1, 1 - z.open * .6f);
            }
            foreach (var p in pulls)
            {
                bool got = mine && (s.pulls >> p.arg & 1) != 0;
                p.open = Mathf.MoveTowards(p.open, got ? 1 : 0, dt * 6);
                p.r.transform.localRotation = Quaternion.Euler(0, 0, Mathf.Sin(clock * 3 + p.at.x) * (6 + 40 * p.open * (1 - p.open)));
                p.r.color = Color.Lerp(Color.white, new Color(.55f, .6f, .7f, .7f), p.open);
            }
            foreach (var v in nerves)
                v.Tick(dt, s, mine, v.nerve.tag.Length == 0 || g.tagOn.Contains(v.nerve.tag));
            float tt = mine ? s.time : clock;
            foreach (var p in pillows)
            {
                var to = p.p.At(tt).U();
                p.shown = (p.shown - to).sqrMagnitude > 4 || !mine ? Vector2.Lerp(p.shown, to, 1 - Mathf.Exp(-dt * 14)) : to;
                p.vy += (-p.dip * 260 - p.vy * 14) * dt;
                p.dip += p.vy * dt;
                p.t.localPosition = p.shown + new Vector2(0, -.4f + p.dip);
            }
        }

        Vector2 Cell(int k) => new Vector2(k % g.W + .5f, k / g.W + .5f);

        /// <summary>Somebody landed on a ribbon.</summary>
        public void Dip(Vector2 feet, float v)
        {
            dipAt = feet;
            dipV += v;
        }

        public void Boing(Vector2 at)
        {
            foreach (var q in springs)
                if ((q.at - at).sqrMagnitude < 2.4f)
                {
                    q.x = -.55f;
                    q.v = 14;
                }
        }

        public void Press(int pillow, float v)
        {
            var p = g.pillows[pillow];
            foreach (var q in pillows)
                if (q.p == p)
                    q.vy -= v;
        }
    }
}

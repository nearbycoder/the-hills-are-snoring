using Hills.Core;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>
    /// The "!" in felt. Oi comes in pieces, so that the stroke and the dot can move against each other; everybody in the crowd is one picture.
    /// X and Y are where one tile to the right and one tile up in the picture end up in the world.
    /// </summary>
    public static class Figure
    {
        const string Name = "hero";

        static Sheet.Cut C(string n) => Sheet.Get(Name)[n];

        public static Sheet Sheet => Hills.Game.Sheet.Get(Name);

        public static void Oi(
            Cutouts m,
            Vector2 feet,
            float size,
            float sx,
            float sy,
            float skew,
            float weight,
            bool hollow,
            float lift,
            float look,
            float eyes,
            float flip,
            float fade = 1
        )
        {
            var c = new Color(1, 1, 1, fade);
            Vector2 X = new Vector2(size * sx * (1 + weight * .16f), 0),
                Y = new Vector2(size * skew, size * sy * flip),
                dot = feet + Y * lift;
            string d = hollow ? "oi_ring" : "oi_dot";
            m.Put(C(d + "_b"), dot, X, Y, c);
            m.Put(C("oi_top_b"), feet, X, Y, c);
            m.Put(C("oi_top"), feet, X, Y, c);
            m.Put(C(d), dot, X, Y, c);
            float open = Mathf.Lerp(.12f, 1.12f, Mathf.Clamp01(eyes / .9f));
            for (int k = -1; k <= 1; k += 2)
            {
                if (Sheet.Has("oi_cheek"))
                    m.Put(C("oi_cheek"), feet + X * (look * .045f + k * .208f) + Y * .985f, X, Y, c);
                m.Put(C("oi_eye"), feet + X * (look * .062f + k * .152f) + Y * 1.165f, X * (open < .3f ? 1.15f : 1), Y * open, c);
            }
        }

        static readonly string[] parts = { "oi_dot_b", "oi_top_b", "oi_top", "oi_dot" };

        /// <summary>The same on the glass. k: pixels per tile, tall: 1 = as it is, turn: how far it has tipped over.</summary>
        public static void Oi(Cloth m, Vector2 feet, float k, float tall, float turn, float look, float eyes, float fade)
        {
            var c = new Color(1, 1, 1, fade);
            float wide = Mathf.Pow(Mathf.Max(.2f, tall), -.62f),
                co = Mathf.Cos(turn),
                si = Mathf.Sin(turn),
                open = Mathf.Lerp(.12f, 1.12f, Mathf.Clamp01(eyes / .9f));
            Vector2 At(float x, float y)
            {
                x *= wide;
                y *= tall;
                return feet + new Vector2(co * x - si * y, -si * x - co * y) * k;
            }
            foreach (string n in parts)
                m.Put(n, feet, k, turn, c, wide, tall);
            for (int s = -1; s <= 1; s += 2)
            {
                if (m.sheet.Has("oi_cheek"))
                    m.Put("oi_cheek", At(look * .045f + s * .208f, .985f), k, turn, c, wide, tall);
                m.Put("oi_eye", At(look * .062f + s * .152f, 1.165f), k, turn, c, wide * (open < .3f ? 1.15f : 1), tall * open);
            }
        }

        public static void One(Cutouts m, string who, Vector2 feet, float size, float sx, float sy, float skew, float flip, Color c) =>
            m.Put(C(who), feet, new Vector2(size * sx, 0), new Vector2(size * skew, size * sy * flip), c);

        public static void Zed(Cutouts m, string who, Vector2 at, float size, float turn, Color c) => m.Put(C(who), at, size, turn, c);
    }

    /// <summary>Oi: one stroke, one dot, two eyes. All of its acting is done by springs that the movement kicks.</summary>
    public sealed class OiView
    {
        readonly InkMesh back;
        readonly Cutouts body;
        public float stretch = 1,
            stretchV,
            skew,
            skewV,
            weight,
            weightV,
            lift,
            liftV,
            flip = 1,
            spin,
            run,
            blink,
            look,
            lookTo,
            hop,
            hollowT,
            age,
            sink;

        struct Ghost
        {
            public Vector2 p;
            public float sx,
                sy,
                skew,
                flip,
                weight,
                age;
        }

        readonly Ghost[] ghosts = new Ghost[24];
        int gh;
        float ghostT;
        public bool hidden;
        public Vector2 shown;
        public float grow = 1;
        float idle;

        /// <summary>Oi is not in the world while it stands in a menu.</summary>
        public bool Seen
        {
            set { body.view.enabled = back.view.enabled = value; }
        }

        public OiView(Transform root, Material mat)
        {
            back = new InkMesh(root, "trail", Look.Hero - 2, mat);
            body = new Cutouts(root, "oi", Look.Hero, Figure.Sheet);
        }

        public void Event(in MotorState s, float vyBefore)
        {
            Ev e = s.ev;
            if ((e & Ev.Jump) != 0)
            {
                stretchV += 5.2f;
                liftV += 4.5f;
            }
            if ((e & (Ev.Land | Ev.SlamHit)) != 0)
            {
                float k = Mathf.Clamp01(Mathf.Abs(vyBefore) / 24);
                stretchV -= 2.5f + 8.5f * k;
                liftV -= 3 * k;
            }
            if ((e & Ev.Line) != 0)
            {
                stretchV -= 5;
                liftV += 2;
            }
            if ((e & Ev.LongJump) != 0)
            {
                stretchV += 3;
                skewV += s.facing * 5;
            }
            if ((e & Ev.LeanStart) != 0)
                skewV += s.facing * 9;
            if ((e & Ev.SlamStart) != 0)
            {
                weightV += 16;
                stretchV += 2;
            }
            if ((e & Ev.Bounce) != 0)
            {
                stretchV += 8;
                liftV += 5;
            }
            if ((e & Ev.Bonk) != 0)
                stretchV -= 6;
            if ((e & Ev.Bump) != 0)
            {
                skewV -= s.facing * 7;
                stretchV += 1.5f;
            }
            if ((e & Ev.Turn) != 0)
            {
                stretchV += 4;
            }
            if ((e & Ev.NerveOut) != 0)
                stretchV += 6;
            if ((e & Ev.Respawn) != 0)
            {
                stretch = .2f;
                stretchV = 9;
                skew = 0;
            }
        }

        const float Size = 1.02f;

        static void SpringTo(ref float x, ref float v, float to, float k, float d, float dt)
        {
            v += ((to - x) * k - v * d) * dt;
            x += v * dt;
        }

        public void Tick(float dt, in MotorState s, Vector2 pos, bool hollow, in Kit kit, Vector2? lookAt)
        {
            age += dt;
            shown = pos;
            bool ground = s.Grounded;
            float sp = Mathf.Abs(s.vel.x);
            float wantSkew = s.mode == Mode.Lean || s.low
                    ? s.facing * .95f
                    : Mathf.Clamp(s.vel.x / 9.2f, -1.6f, 1.6f) * (ground ? .13f : .17f),
                wantStretch = s.low ? .62f
                : s.mode == Mode.Slam ? 1.12f
                : ground ? 1
                : 1 + Mathf.Clamp(Mathf.Abs(s.vel.y) / 24, 0, 1) * .16f;
            for (int k = 0; k < 2; k++)
            {
                SpringTo(ref skew, ref skewV, wantSkew, 420, 26, dt * .5f);
                SpringTo(ref stretch, ref stretchV, wantStretch, 520, 21, dt * .5f);
                SpringTo(ref weight, ref weightV, s.mode == Mode.Slam ? 1.15f : 0, 380, 24, dt * .5f);
                SpringTo(ref lift, ref liftV, ground && sp > 1 ? .02f : 0, 300, 15, dt * .5f);
            }
            stretch = Mathf.Clamp(stretch, .34f, 1.7f);
            flip = Mathf.MoveTowards(flip, s.inv ? -1 : 1, dt * 11);
            lift = Mathf.Clamp(lift, -.12f, .5f);
            if (ground && s.mode == Mode.Normal)
                run += sp * dt;
            float h = ground && s.mode == Mode.Normal && sp > .6f ? Mathf.Abs(Mathf.Sin(run * 2.5f)) * Mathf.Min(.2f, sp * .03f) : 0;
            hop = Mathf.Lerp(hop, h, 1 - Mathf.Exp(-dt * 40));
            idle = ground && sp < .1f ? idle + dt : 0;
            blink -= dt;
            if (blink < -.12f)
                blink = Random.Range(1.6f, 4.5f);
            float lx = lookAt.HasValue && idle > .5f ? Mathf.Clamp((lookAt.Value.x - pos.x) * .3f, -1, 1) : s.facing;
            look = Mathf.Lerp(look, lx, 1 - Mathf.Exp(-dt * 16));
            ghostT -= dt;
            bool fast = sp > 12 || Mathf.Abs(s.vel.y) > 21 || s.mode == Mode.Rewind || s.mode == Mode.Nerve;
            for (int i = 0; i < ghosts.Length; i++)
                ghosts[i].age += dt;
            if (fast && ghostT <= 0 && s.mode != Mode.Dead)
            {
                ghostT = .022f;
                Pose(s, pos, out var feet, out float sx, out float sy);
                ghosts[gh++ % ghosts.Length] = new Ghost
                {
                    p = feet,
                    sx = sx,
                    sy = sy,
                    skew = skew,
                    flip = flip,
                    weight = weight,
                };
            }
        }

        void Pose(in MotorState s, Vector2 pos, out Vector2 feet, out float sx, out float sy)
        {
            float breathe = 1 + Mathf.Sin(age * 2.1f) * .018f * Mathf.Clamp01(idle);
            sy = stretch * breathe;
            sx = Mathf.Pow(Mathf.Max(.2f, sy), -.62f);
            float hh = .6f;
            feet = pos + new Vector2(0, (s.inv ? hh : -hh) + (s.inv ? -hop : hop) - (s.inv ? -1 : 1) * sink);
        }

        public void Draw(in MotorState s, Vector2 pos, bool hollow, float clock)
        {
            back.Begin();
            body.Begin();
            if (!hidden)
            {
                for (int i = 0; i < ghosts.Length; i++)
                {
                    var g = ghosts[i];
                    float a = 1 - g.age / .26f;
                    if (a <= 0 || g.sx == 0)
                        continue;
                    back.Bang(g.p, g.sx, g.sy, g.skew, g.weight, new Color(1, .82f, .52f, a * a * .42f), g.flip);
                }
                if (s.mode != Mode.Dead)
                {
                    Pose(s, pos, out var feet, out float sx, out float sy);
                    back.Glow(pos + new Vector2(0, grow - 1), 2.1f * grow, new Color(1, .72f, .4f), .34f);
                    float eyes =
                        blink < 0 ? .04f
                        : s.mode == Mode.Slam ? .25f
                        : Mathf.Abs(s.vel.y) > 16 ? .98f
                        : .8f;
                    bool w = s.mode == Mode.Nerve || s.mode == Mode.Rewind;
                    Figure.Oi(body, feet, (w ? .72f : Size) * grow, sx, sy, skew, weight, hollow, lift, look, eyes, flip);
                }
            }
            back.End();
            body.End();
        }

        /// <summary>A line under nothing: one long stitch, pulled through the air from left to right. It holds for a second, then it gives way.</summary>
        public static void Underline(Cutouts m, InkMesh glow, Vector2 at, float age, bool gold)
        {
            if (age < 0 || age >= 1)
                return;
            var c = m.sheet[gold && m.sheet.Has("drawn_gold") ? "drawn_gold" : "drawn_line"];
            var b = c.box;
            float grow = Mathf.Clamp01(age * 14),
                end = Mathf.Clamp01((age - .72f) / .28f),
                a = 1 - end * end;
            var p = at + new Vector2(0, -.08f - end * end * .5f);
            var t = new Color(1, 1, 1, a);
            void Pull(Sheet.Cut q)
            {
                var e = q.box;
                float x = Mathf.Lerp(e.x, e.z, grow),
                    bend = end * .16f;
                m.Piece(
                    q,
                    p,
                    new Vector2(1, bend),
                    new Vector2(0, 1),
                    new Vector2(e.x, e.y),
                    new Vector2(e.x, e.w),
                    new Vector2(x, e.w),
                    new Vector2(x, e.y),
                    t,
                    t
                );
            }
            glow.Glow(at, 1.9f, gold ? Look.Gold : Look.Mint, .30f * a * grow);
            if (c.shade != null)
                Pull(c.shade);
            Pull(c);
        }
    }

    /// <summary>All the Reflexes of one course. They know one run and they are proud of it.</summary>
    public sealed class Crowd
    {
        public readonly int zone;
        public Track track;
        float[] off = new float[8],
            want = new float[8];
        bool[] fast = new bool[8],
            boom = new bool[8],
            dream = new bool[8];
        int n,
            quick,
            loud,
            dreamy;
        double clock;
        readonly System.Collections.Generic.List<int> order = new System.Collections.Generic.List<int>();
        public int Count => n;
        public float born;

        public Crowd(int zone)
        {
            this.zone = zone;
        }

        public void Set(int count, int q, int l, int d = 0)
        {
            if (count > off.Length)
            {
                int room = Mathf.Max(count, off.Length * 2);
                System.Array.Resize(ref off, room);
                System.Array.Resize(ref want, room);
                System.Array.Resize(ref fast, room);
                System.Array.Resize(ref boom, room);
                System.Array.Resize(ref dream, room);
            }
            float f = (float)(clock - System.Math.Floor(clock));
            int has = 0;
            for (int i = n; i < count; i++)
            {
                off[i] = -f;
                fast[i] = boom[i] = dream[i] = false;
            } // newcomers set off from the start line
            n = count;
            quick = Mathf.Min(q, n);
            loud = Mathf.Min(l, n);
            dreamy = Mathf.Min(d, n);
            for (int i = 0; i < n; i++)
                if (fast[i])
                    has++;
            for (int i = n - 1; i >= 0 && has != quick; i--)
                if (fast[i] == has > quick)
                {
                    fast[i] = !fast[i];
                    has += fast[i] ? 1 : -1;
                    off[i] += fast[i] ? -f : f;
                } // only as many as it takes change their pace, from where they are
            // the places are dealt out in the order in which they run, so that nobody has to overtake or turn round
            float Key(int i)
            {
                float a = off[i] + .5f / Mathf.Max(1, fast[i] ? quick : n - quick);
                return a - Mathf.Floor(a);
            }
            order.Clear();
            for (int i = 0; i < n; i++)
                order.Add(i);
            order.Sort(
                (a, b) =>
                {
                    int c = Key(a).CompareTo(Key(b));
                    return c != 0 ? c : a - b;
                }
            );
            int qi = 0,
                si = 0;
            foreach (int i in order)
                want[i] = fast[i] ? (float)qi++ / quick : (float)si++ / (n - quick);
            Deal(boom, loud, dream);
            Deal(dream, dreamy, boom);
        }

        /// <summary>Makes so many of them one of a kind: whoever already is stays it, and a new one is found where there is nobody of the kind far and wide.</summary>
        void Deal(bool[] who, int most, bool[] rather)
        {
            int has = 0;
            for (int i = 0; i < n; i++)
                if (who[i])
                    has++;
            while (has != most)
            {
                bool more = has < most;
                int best = -1;
                float top = -9;
                for (int i = 0; i < n; i++)
                {
                    if (who[i] == more)
                        continue;
                    float gap = 1;
                    for (int j = 0; j < n; j++)
                        if (j != i && who[j])
                        {
                            float x = Mathf.Abs(want[i] - want[j]);
                            gap = Mathf.Min(gap, Mathf.Min(x, 1 - x));
                        }
                    if (!more)
                        gap = -gap;
                    else if (rather[i])
                        gap -= 4;
                    if (gap > top)
                    {
                        top = gap;
                        best = i;
                    }
                }
                who[best] = more;
                has += more ? 1 : -1;
            }
        }

        bool IsQuick(int i) => fast[i];

        bool IsLoud(int i) => boom[i];

        /// <summary>"?": one who has had breakfast, floats off the path, looks at something and comes back with an idea.</summary>
        bool IsDream(int i) => dream[i];

        static Vector2 Drift(int i, float u)
        {
            float e = Mathf.Sqrt(Mathf.Max(0, Mathf.Sin(u * Mathf.PI))),
                a = u * Mathf.PI * 2;
            return new Vector2(Mathf.Sin(a * 1.5f + i * 2.4f) * 1.5f, 1.3f + Mathf.Sin(a * 2 + i) * .9f) * e;
        }

        public struct Arrival
        {
            public int normal,
                loud,
                dream;
        }

        /// <summary>Moves everybody on and tells who has just come in.</summary>
        public Arrival Tick(float dt, RoomView view)
        {
            var o = new Arrival();
            if (track == null || n == 0 || track.time <= 0)
                return o;
            float T = track.time;
            double was = clock;
            clock += dt / T;
            float ease = 1 - Mathf.Exp(-dt * 1.1f);
            for (int i = 0; i < n; i++)
            {
                bool q = IsQuick(i);
                double m = q ? 2 : 1;
                float d = want[i] - off[i];
                d -= Mathf.Round(d);
                double a = was * m + off[i];
                off[i] += d * ease;
                double b = clock * m + off[i];
                if (System.Math.Floor(b) > System.Math.Floor(a))
                {
                    if (IsDream(i))
                        o.dream++;
                    else if (IsLoud(i))
                        o.loud++;
                    else
                        o.normal++;
                }
                if (view != null)
                {
                    var p = track.At((float)(b - System.Math.Floor(b)) * T);
                    if ((p.b & Track.Bit.Air) == 0 && (track.At((float)(a - System.Math.Floor(a)) * T).b & Track.Bit.Air) != 0)
                    {
                        var far = p.p - Main.I.cam.at;
                        float near = 1 - Mathf.Abs(far.x) / (Main.I.cam.Hw + 3);
                        if (near > 0)
                            Audio.Oi(p.p.y - Main.Street, .35f + .65f * near);
                    }
                    if ((p.b & Track.Bit.Gone) == 0)
                        view.Wake(
                            p.p + new Vector2(0, -.5f),
                            (p.b & Track.Bit.Air) != 0 ? 1.7f : 2.3f,
                            (p.b & Track.Bit.Air) != 0 ? .55f : .9f
                        );
                }
            }
            return o;
        }

        public void Draw(Cutouts cut, Cutouts threads, InkMesh m, float time, Vector2 cam, float hw, float hh, float pace)
        {
            if (track == null || n == 0)
                return;
            float T = track.time;
            const float Pulled = .09f;
            float last = Tuning.Default.lineTime;
            foreach (var w in track.lines)
            { // they all draw the same lines: only the freshest one is shown, or the light of forty of them would add up to a searchlight
                float best = -1;
                for (int i = 0; i < n; i++)
                {
                    bool q = IsQuick(i);
                    double k = clock * (q ? 2 : 1) + off[i];
                    float age = (float)(k - System.Math.Floor(k)) * T - w.z;
                    if (age < 0)
                        age += T;
                    age /= (q ? 2 : 1) * pace;
                    if (age < last && (best < 0 || (age >= Pulled ? best < Pulled || age < best : best < Pulled && age > best)))
                        best = age;
                }
                if (best >= 0)
                    OiView.Underline(threads, m, new Vector2(w.x, w.y), best / last, false);
            }
            for (int i = 0; i < n; i++)
            {
                bool q = IsQuick(i),
                    l = IsLoud(i);
                double k = clock * (q ? 2 : 1) + off[i];
                float u = (float)(k - System.Math.Floor(k)),
                    t = u * T;
                var p = track.At(t);
                if ((p.b & Track.Bit.Gone) != 0)
                    continue;
                if (Mathf.Abs(p.p.x - cam.x) > hw + 1 || Mathf.Abs(p.p.y - cam.y) > hh + 2)
                    continue;
                if (IsDream(i))
                {
                    var at = p.p + Drift(i, u);
                    float f = Mathf.Clamp01(u * T * 4) * Mathf.Clamp01((1 - u) * T * 4),
                        tilt = Mathf.Sin(time * 1.3f + i) * .22f;
                    var blue = new Color(.82f, .95f, 1.1f, f * .96f);
                    var up = new Vector2(-Mathf.Sin(tilt), Mathf.Cos(tilt)) * .92f;
                    Figure.Zed(cut, "dream", at - up * .66f, .92f, tilt, new Color(1, 1, 1, f));
                    for (int b = 1; b <= 2; b++)
                    {
                        float e = Mathf.Max(0, u - b * .09f / Mathf.Max(1, T));
                        m.Put(
                            Shape.Dot,
                            track.At(e * T).p + Drift(i, e) - new Vector2(0, .2f * b),
                            .1f - b * .025f,
                            .1f - b * .025f,
                            0,
                            blue.A(f * .5f)
                        );
                    }
                    continue;
                }
                bool air = (p.b & Track.Bit.Air) != 0,
                    low = (p.b & Track.Bit.Low) != 0,
                    slam = (p.b & Track.Bit.Slam) != 0,
                    inv = (p.b & Track.Bit.Inv) != 0;
                float face = (p.b & Track.Bit.Right) != 0 ? 1 : -1;
                float hop = air || low ? 0 : Mathf.Abs(Mathf.Sin(p.run * 2.5f)) * .2f,
                    sy = low ? .62f
                    : slam ? 1.15f
                    : air ? 1 + Mathf.Clamp01(Mathf.Abs(p.v.y) / 24) * .18f
                    : 1 - (hop < .05f ? .08f : 0),
                    skew = low ? face * .95f : Mathf.Clamp(p.v.x / 9.2f, -1.6f, 1.6f) * .16f + (q ? face * .3f : 0);
                float s = l ? .80f : .71f,
                    fade = Mathf.Clamp01(u * T * 8) * Mathf.Clamp01((1 - u) * T * 8);
                var c = new Color(1.06f, 1.06f, 1.06f, fade);
                Vector2 feet = p.p + new Vector2(0, (inv ? .6f : -.6f) + (inv ? -hop : hop));
                float sx = Mathf.Pow(sy, -.6f);
                float f2 = inv ? -1 : 1;
                if (l)
                {
                    Figure.One(cut, "re_loud", feet + new Vector2(-.26f, 0), s, sx, sy, skew, f2, c);
                    Figure.One(cut, "re_loud", feet + new Vector2(.26f, 0), s, sx, sy, skew, f2, c);
                }
                else
                    Figure.One(cut, "re", feet, s, sx, sy, skew, f2, c);
            }
        }

        /// <summary>The places where the crowd draws lines, seen from a run that starts now. They last as long as the pictures of them, whatever the pace.</summary>
        public void Lines(System.Collections.Generic.List<Line> to, float pace)
        {
            if (track == null || n == 0)
                return;
            int slow = n - quick,
                s0 = System.Array.IndexOf(fast, false, 0, n),
                q0 = System.Array.IndexOf(fast, true, 0, n);
            float T = track.time;
            foreach (var w in track.lines)
            {
                if (slow > 0)
                {
                    float gap = T / slow / pace;
                    double ph = clock + off[s0];
                    to.Add(new Line(w.x, w.y, (float)((w.z - (ph - System.Math.Floor(ph)) * T) / pace % gap), gap));
                }
                if (quick > 0)
                {
                    float gap = T / 2 / quick / pace;
                    double ph = clock * 2 + off[q0];
                    to.Add(new Line(w.x, w.y, (float)((w.z / 2 - (ph - System.Math.Floor(ph)) * T / 2) / pace % gap), gap));
                }
            }
        }

        public void ForEach(System.Action<Vector2> f, int most)
        {
            if (track == null)
                return;
            int step = Mathf.Max(1, n / most);
            for (int i = 0; i < n; i += step)
            {
                double k = clock * (IsQuick(i) ? 2 : 1) + off[i];
                f(track.At((float)(k - System.Math.Floor(k)) * track.time).p);
            }
        }
    }
}

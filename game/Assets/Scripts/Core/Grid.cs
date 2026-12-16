using System;
using System.Collections.Generic;

namespace Hills.Core
{
    /// <summary>A nerve: jump in at one end and you are carried along it like a spark.</summary>
    public sealed class Nerve
    {
        public int id,
            zone;
        public string tag = ""; // nerves can be numb until something wakes them
        public bool twoWay;
        public V2[] path; // cell centres, world units
        public float[] cum; // cumulative length
        public float Length => cum[cum.Length - 1];

        public void Bake()
        {
            cum = new float[path.Length];
            for (int i = 1; i < path.Length; i++)
                cum[i] = cum[i - 1] + (path[i] - path[i - 1]).Length;
        }

        public V2 At(float d, out V2 dir)
        {
            if (d <= 0)
            {
                dir = (path[1] - path[0]).Normalized;
                return path[0];
            }
            for (int i = 1; i < path.Length; i++)
                if (d <= cum[i] || i == path.Length - 1)
                {
                    float seg = cum[i] - cum[i - 1],
                        t = seg > 0 ? (d - cum[i - 1]) / seg : 1f;
                    if (t > 1f)
                        t = 1f;
                    dir = (path[i] - path[i - 1]).Normalized;
                    return V2.Lerp(path[i - 1], path[i], t);
                }
            dir = new V2(1, 0);
            return path[path.Length - 1];
        }
    }

    /// <summary>A pillow: a platform you can only land on from above, gliding between two points as a pure function of time.</summary>
    public sealed class Pillow
    {
        public const float HalfThick = .25f;
        public int zone;
        public float width = 3f,
            speed = .25f,
            phase; // speed in there-and-back trips per second
        public V2 a,
            b;
        public bool gone; // gone: nobody can stand on it any more

        public V2 At(float t) => speed == 0 ? a : V2.Lerp(a, b, .5f - .5f * (float)Math.Cos((t * speed + phase) * Math.PI * 2));

        public V2 Velocity(float t) =>
            speed == 0 ? new V2(0, 0) : (b - a) * (float)(Math.Sin((t * speed + phase) * Math.PI * 2) * Math.PI * speed);
    }

    public enum ZedPath : byte
    {
        Sway,
        Orbit,
        Drift,
    }

    /// <summary>A snore made visible: a big drifting Z that flattens whoever it touches. Its position is a pure function of time.</summary>
    public sealed class Zed
    {
        public int zone;
        public float radius = .6f,
            speed = .5f,
            phase;
        public V2 a,
            b; // Sway: a..b and back. Orbit: circles a at the distance of b. Drift: from a to b, then again from a
        public ZedPath path;
        public bool flip; // flip: the orbit turns the other way (mirrored worlds)

        public V2 At(float t)
        {
            double w = t * speed + phase;
            switch (path)
            {
                case ZedPath.Orbit:
                {
                    float r = (b - a).Length,
                        s = (float)Math.Sin(w * Math.PI * 2);
                    return new V2(a.x + (float)Math.Cos(w * Math.PI * 2) * r, a.y + (flip ? -s : s) * r);
                }
                case ZedPath.Drift:
                    return V2.Lerp(a, b, (float)(w - Math.Floor(w)));
                default:
                    return V2.Lerp(a, b, .5f - .5f * (float)Math.Cos(w * Math.PI * 2));
            }
        }

        /// <summary>Drifting Zs swell up at the start of their path and fade at its end; while they are small they are harmless.</summary>
        public float Size(float t)
        {
            if (path != ZedPath.Drift)
                return 1;
            double w = t * speed + phase;
            float k = (float)(w - Math.Floor(w)),
                len = Math.Max(.01f, (b - a).Length),
                e = Math.Min(.25f, 1.4f / len);
            return k < e ? k / e
                : k > 1 - e ? (1 - k) / e
                : 1;
        }
    }

    /// <summary>
    /// An underline the crowd keeps drawing. Somebody passes every <see cref="gap"/> seconds, so once the crowd is dense
    /// enough the line never fades and has become part of the landscape.
    /// </summary>
    public struct Line
    {
        public float x,
            y,
            at,
            gap;

        public Line(float x, float y, float at, float gap)
        {
            this.x = x;
            this.y = y;
            this.at = at;
            this.gap = gap;
        }

        public float Age(float time)
        {
            if (gap <= 0)
                return 1e9f;
            float d = (time - at) % gap;
            return d < 0 ? d + gap : d;
        }

        public bool On(float time, float life) => Age(time) < life;
    }

    /// <summary>
    /// The static world: tiles plus everything the motor needs to know about a place.
    /// Anything that changes during play lives either in <see cref="rise"/>/<see cref="tagOn"/> (slow, economy driven)
    /// or in <see cref="MotorState"/> (fast, part of a run), so the solver can copy states freely.
    /// </summary>
    public sealed class Grid
    {
        public const int Zones = 48;
        public readonly int W,
            H;
        public readonly Tile[] tile;
        public readonly byte[] zone; // which course owns the cell, 0 = shared space
        public readonly byte[] riseAt; // 0 = never; n = a goosebump stands here once rise[zone] >= n
        public readonly byte[] arg; // index of pulls, coffees and loose groups inside their zone
        public readonly int[] rise;
        public readonly uint[] pullMask;
        public readonly float[] pullHold; // 0 = a zip stays open for the rest of the run, else seconds until it closes again
        public readonly List<Nerve> nerves = new List<Nerve>();
        public readonly List<Zed> zeds = new List<Zed>();
        public readonly List<Pillow> pillows = new List<Pillow>();
        public readonly List<Line> lines = new List<Line>(); // the crowd's underlines for the course being run, set by the game
        public readonly HashSet<string> tagOn;

        public Grid(int w, int h)
            : this(w, h, null) { }

        Grid(int w, int h, Grid share)
        {
            W = w;
            H = h;
            tile = new Tile[w * h];
            zone = new byte[w * h];
            riseAt = new byte[w * h];
            arg = new byte[w * h];
            rise = share?.rise ?? new int[Zones];
            pullMask = share?.pullMask ?? new uint[Zones];
            pullHold = share?.pullHold ?? new float[Zones];
            tagOn = share?.tagOn ?? new HashSet<string>();
        }

        Grid mirror;

        /// <summary>
        /// This world turned top to bottom, for a hero whose gravity points up. Built on first use and it shares everything
        /// the economy can change. Call <see cref="Touch"/> after editing tiles.
        /// </summary>
        public Grid Mirror
        {
            get
            {
                if (mirror != null)
                    return mirror;
                var m = new Grid(W, H, this);
                for (int y = 0; y < H; y++)
                for (int x = 0; x < W; x++)
                {
                    int a = y * W + x,
                        b = (H - 1 - y) * W + x;
                    m.zone[b] = zone[a];
                    m.riseAt[b] = riseAt[a];
                    m.arg[b] = arg[a];
                    Tile t = tile[a];
                    m.tile[b] =
                        t == Tile.PinUp ? Tile.PinDown
                        : t == Tile.PinDown ? Tile.PinUp
                        : t == Tile.SpringUp ? Tile.SpringDown
                        : t == Tile.SpringDown ? Tile.SpringUp
                        : t;
                }
                V2 M(V2 p) => new V2(p.x, H - p.y);
                foreach (var t in nerves)
                {
                    var c = new Nerve
                    {
                        id = t.id,
                        zone = t.zone,
                        tag = t.tag,
                        twoWay = t.twoWay,
                        path = Array.ConvertAll(t.path, M),
                    };
                    c.Bake();
                    m.nerves.Add(c);
                }
                foreach (var r in zeds)
                    m.zeds.Add(
                        new Zed
                        {
                            zone = r.zone,
                            radius = r.radius,
                            speed = r.speed,
                            phase = r.phase,
                            a = M(r.a),
                            b = M(r.b),
                            path = r.path,
                            flip = !r.flip,
                        }
                    );
                foreach (var l in pillows)
                    m.pillows.Add(
                        new Pillow
                        {
                            zone = l.zone,
                            width = l.width,
                            speed = l.speed,
                            phase = l.phase,
                            a = M(l.a),
                            b = M(l.b),
                        }
                    );
                foreach (var l in lines)
                    m.lines.Add(new Line(l.x, H - l.y, l.at, l.gap));
                return mirror = m;
            }
        }

        public void Touch() => mirror = null;

        public void SetLines(List<Line> at)
        {
            lines.Clear();
            if (at != null)
                lines.AddRange(at);
            if (mirror == null)
                return;
            mirror.lines.Clear();
            foreach (var l in lines)
                mirror.lines.Add(new Line(l.x, H - l.y, l.at, l.gap));
        }

        public int Idx(int x, int y) => y * W + x;

        public bool In(int x, int y) => x >= 0 && y >= 0 && x < W && y < H;

        public Tile At(int x, int y) => In(x, y) ? tile[y * W + x] : Tile.Solid;

        public bool IsRisen(int x, int y)
        {
            if (!In(x, y))
                return false;
            int i = y * W + x;
            int s = riseAt[i];
            return s != 0 && rise[zone[i]] >= s;
        }

        /// <summary>Solid from every side for this state. One-way things are handled by the motor.</summary>
        public bool Solid(int x, int y, in MotorState s)
        {
            if (!In(x, y))
                return true;
            int i = y * W + x;
            if (riseAt[i] != 0 && rise[zone[i]] >= riseAt[i])
                return true;
            switch (tile[i])
            {
                case Tile.Solid:
                case Tile.Satin:
                case Tile.Sky:
                    return true;
                case Tile.Zip:
                {
                    uint m = pullMask[zone[i]];
                    return ((s.pulls & m) != m || m == 0) && (s.grace & MotorState.GraceZip) == 0;
                }
                case Tile.Loose:
                    return !s.LooseGone(arg[i]) && (s.grace & MotorState.GraceLoose) == 0;
                case Tile.Seam:
                    return !s.Ripped(arg[i]) && (s.grace & MotorState.GraceLoose) == 0;
                default:
                    return false;
            }
        }
    }
}

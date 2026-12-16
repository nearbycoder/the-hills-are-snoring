using System;
using System.Collections.Generic;
using Hills.Core;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>A run that has been learned by heart: where Oi was, sixty times a second, and where it drew its lines.</summary>
    public sealed class Track
    {
        public const int Rate = 60,
            Most = 60 * 600; // ten minutes: a browser has room for 1 MB of saves, and this is 140 KB of it

        [Flags]
        public enum Bit : byte
        {
            None = 0,
            Right = 1,
            Low = 2,
            Slam = 4,
            Inv = 8,
            Air = 16,
            Gone = 32,
            Fast = 64,
        }

        public struct Pose
        {
            public Vector2 p,
                v;
            public Bit b;
            public float run;
        }

        readonly List<short> xs = new List<short>(),
            ys = new List<short>();
        readonly List<byte> bits = new List<byte>();
        readonly List<float> run = new List<float>();
        public readonly List<Vector3> lines = new List<Vector3>(); // x, y, when
        public float time;
        public int Count => xs.Count;
        public Vector2 origin;

        public void Clear(Vector2 origin)
        {
            xs.Clear();
            ys.Clear();
            bits.Clear();
            run.Clear();
            lines.Clear();
            time = 0;
            this.origin = origin;
        }

        public void Add(in MotorState s)
        {
            Bit b =
                (s.facing > 0 ? Bit.Right : 0)
                | (s.low ? Bit.Low : 0)
                | (s.mode == Mode.Slam ? Bit.Slam : 0)
                | (s.inv ? Bit.Inv : 0)
                | (s.Grounded ? 0 : Bit.Air)
                | (s.mode == Mode.Dead ? Bit.Gone : 0)
                | (s.mode == Mode.Nerve || s.mode == Mode.Rewind ? Bit.Fast : 0);
            Add(s.pos.U(), b);
        }

        void Add(Vector2 p, Bit b)
        {
            p -= origin;
            short x = (short)Mathf.RoundToInt(p.x * 128),
                y = (short)Mathf.RoundToInt(p.y * 128);
            float d = xs.Count == 0 || (b & Bit.Air) != 0 ? 0 : Mathf.Min(1, Mathf.Abs(x - xs[xs.Count - 1]) / 128f);
            run.Add((run.Count > 0 ? run[run.Count - 1] : 0) + d);
            xs.Add(x);
            ys.Add(y);
            bits.Add((byte)b);
        }

        public Track Copy()
        {
            var t = new Track { time = time, origin = origin };
            t.xs.AddRange(xs);
            t.ys.AddRange(ys);
            t.bits.AddRange(bits);
            t.run.AddRange(run);
            t.lines.AddRange(lines);
            return t;
        }

        /// <summary>The same run in a course with left and right swapped.</summary>
        public void Flip(float width)
        {
            for (int i = 0; i < xs.Count; i++)
            {
                xs[i] = (short)(width * 128 - xs[i]);
                bits[i] ^= (byte)Bit.Right;
            }
            for (int i = 0; i < lines.Count; i++)
            {
                var l = lines[i];
                l.x = 2 * origin.x + width - l.x;
                lines[i] = l;
            }
        }

        /// <summary>The course has been put somewhere else in the world.</summary>
        public void Move(Vector2 to)
        {
            for (int i = 0; i < lines.Count; i++)
            {
                var l = lines[i];
                l.x += to.x - origin.x;
                l.y += to.y - origin.y;
                lines[i] = l;
            }
            origin = to;
        }

        /// <summary>The next moment at or after t in which Oi stood on something.</summary>
        public float Firm(float t)
        {
            int n = xs.Count;
            if (n == 0)
                return 0;
            int a = Mathf.Clamp((int)(t * Rate), 0, n - 1);
            for (int i = 0; i < n; i++)
            {
                int k = (a + i) % n;
                if ((bits[k] & (byte)(Bit.Air | Bit.Gone | Bit.Fast)) == 0)
                    return k / (float)Rate;
            }
            return t;
        }

        public Pose At(float t)
        {
            var o = new Pose();
            int n = xs.Count;
            if (n == 0)
                return o;
            float f = Mathf.Clamp(t * Rate, 0, n - 1);
            int i = Mathf.Min((int)f, n - 1),
                j = Mathf.Min(i + 1, n - 1);
            float k = f - i;
            Vector2 a = new Vector2(xs[i], ys[i]) / 128f,
                b = new Vector2(xs[j], ys[j]) / 128f;
            if ((b - a).sqrMagnitude > 9)
                k = 0;
            o.p = origin + Vector2.Lerp(a, b, k);
            o.v = k == 0 && j != i && (b - a).sqrMagnitude > 9 ? Vector2.zero : (b - a) * Rate;
            o.b = (Bit)bits[i];
            o.run = Mathf.Lerp(run[i], run[j], k);
            return o;
        }

        /// <summary>The moment in which this run came closest to p. Looks only around the moment found last time, so that paths which cross do not confuse it.</summary>
        public float Near(Vector2 p, ref int at)
        {
            int n = xs.Count,
                hit = at;
            if (n == 0)
                return 0;
            p = (p - origin) * 128;
            float best = float.MaxValue;
            for (int i = Mathf.Max(0, at - 8); i < Mathf.Min(n, at + 80); i++)
            {
                if ((bits[i] & (byte)Bit.Gone) != 0)
                    continue;
                float dx = xs[i] - p.x,
                    dy = ys[i] - p.y,
                    d = dx * dx + dy * dy + (i - at) * (i - at) * .6f;
                if (d < best)
                {
                    best = d;
                    hit = i;
                }
            }
            at = hit;
            return hit / (float)Rate;
        }

        public string Pack()
        {
            var m = new System.IO.MemoryStream();
            var w = new System.IO.BinaryWriter(m);
            w.Write((byte)1);
            w.Write(time);
            w.Write(xs.Count);
            short px = 0,
                py = 0;
            for (int i = 0; i < xs.Count; i++)
            { // steps fit into one byte each unless Oi was thrown somewhere else
                int dx = xs[i] - px,
                    dy = ys[i] - py;
                bool far = dx < -127 || dx > 127 || dy < -127 || dy > 127;
                w.Write((byte)(bits[i] | (far ? 128 : 0)));
                if (far)
                {
                    w.Write(xs[i]);
                    w.Write(ys[i]);
                }
                else
                {
                    w.Write((sbyte)dx);
                    w.Write((sbyte)dy);
                }
                px = xs[i];
                py = ys[i];
            }
            w.Write((byte)Math.Min(255, lines.Count));
            for (int i = 0; i < lines.Count && i < 255; i++)
            {
                w.Write(lines[i].x - origin.x);
                w.Write(lines[i].y - origin.y);
                w.Write(lines[i].z);
            }
            w.Flush();
            return Convert.ToBase64String(m.ToArray());
        }

        public static Track Unpack(string s, Vector2 origin)
        {
            try
            {
                var r = new System.IO.BinaryReader(new System.IO.MemoryStream(Convert.FromBase64String(s)));
                if (r.ReadByte() != 1)
                    return null;
                var t = new Track { origin = origin };
                float time = r.ReadSingle();
                int n = r.ReadInt32();
                if (n < 2 || n > Most)
                    return null;
                short px = 0,
                    py = 0;
                for (int i = 0; i < n; i++)
                {
                    byte b = r.ReadByte();
                    if ((b & 128) != 0)
                    {
                        px = r.ReadInt16();
                        py = r.ReadInt16();
                    }
                    else
                    {
                        px += r.ReadSByte();
                        py += r.ReadSByte();
                    }
                    t.Add(origin + new Vector2(px, py) / 128f, (Bit)(b & 127));
                }
                int l = r.ReadByte();
                for (int i = 0; i < l; i++)
                {
                    float x = r.ReadSingle(),
                        y = r.ReadSingle(),
                        at = r.ReadSingle();
                    t.lines.Add(new Vector3(x + origin.x, y + origin.y, at));
                }
                t.time = time;
                return t;
            }
            catch (Exception)
            {
                return null;
            }
        }
    }

    /// <summary>The last few seconds of Oi's life, for Second Thought.</summary>
    public sealed class Past : IPast
    {
        const int N = 512;
        readonly V2[] ring = new V2[N];
        int head,
            count;

        public void Clear() => count = 0;

        public void Push(V2 p)
        {
            ring[head] = p;
            head = (head + 1) % N;
            if (count < N)
                count++;
        }

        public bool At(float ago, out V2 p)
        {
            int k = (int)(ago / Motor.Dt + .5f);
            if (count == 0)
            {
                p = default;
                return false;
            }
            if (k >= count)
            {
                p = ring[(head - count + N) % N];
                return false;
            }
            p = ring[(head - 1 - k + N * 2) % N];
            return true;
        }
    }
}

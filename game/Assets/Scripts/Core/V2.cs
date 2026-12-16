using System;

namespace Hills.Core
{
    /// <summary>Tiny float vector so the simulation never touches UnityEngine and can run in plain .NET tools.</summary>
    public struct V2 : IEquatable<V2>
    {
        public float x,
            y;

        public V2(float x, float y)
        {
            this.x = x;
            this.y = y;
        }

        public static V2 operator +(V2 a, V2 b) => new V2(a.x + b.x, a.y + b.y);

        public static V2 operator -(V2 a, V2 b) => new V2(a.x - b.x, a.y - b.y);

        public static V2 operator *(V2 a, float k) => new V2(a.x * k, a.y * k);

        public float Length => (float)Math.Sqrt(x * x + y * y);
        public V2 Normalized
        {
            get
            {
                float l = Length;
                return l > 1e-6f ? new V2(x / l, y / l) : new V2(0, 0);
            }
        }

        public static V2 Lerp(V2 a, V2 b, float t) => new V2(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t);

        public bool Equals(V2 o) => x == o.x && y == o.y;

        public override bool Equals(object o) => o is V2 v && Equals(v);

        public override int GetHashCode() => x.GetHashCode() * 397 ^ y.GetHashCode();

        public override string ToString() => "(" + x.ToString("F2") + ", " + y.ToString("F2") + ")";
    }

    public struct Rect2
    {
        public float x0,
            y0,
            x1,
            y1;

        public Rect2(float x0, float y0, float x1, float y1)
        {
            this.x0 = x0;
            this.y0 = y0;
            this.x1 = x1;
            this.y1 = y1;
        }

        public bool Contains(V2 p) => p.x >= x0 && p.x <= x1 && p.y >= y0 && p.y <= y1;

        public bool Overlaps(float ax0, float ay0, float ax1, float ay1) => ax0 < x1 && ax1 > x0 && ay0 < y1 && ay1 > y0;

        public V2 Center => new V2((x0 + x1) * .5f, (y0 + y1) * .5f);
        public float W => x1 - x0;
        public float H => y1 - y0;
    }
}

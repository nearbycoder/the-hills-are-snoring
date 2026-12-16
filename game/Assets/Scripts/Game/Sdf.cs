using System;
using System.Collections.Generic;
using Hills.Core;

namespace Hills.Game
{
    /// <summary>
    /// Turns tiles into a smooth distance field: flat sides stay exactly where the tiles are (feet must touch what you see),
    /// but corners become round, as if the level had been stuffed and sewn.
    /// </summary>
    public static class Sdf
    {
        public const int N = 8,
            Round = 3,
            Fillet = 2; // samples per tile, radius of outer and inner corners in samples
        const float Far = 1e9f;

        /// <returns>distance to the surface in tiles, positive inside, N samples per tile, row by row from the bottom</returns>
        public static float[] Build(int w, int h, Func<int, int, bool> solid)
        {
            float[] r = null;
            var s = Steps(w, h, solid, d => r = d);
            while (s.MoveNext()) { }
            return r;
        }

        /// <summary>The same in about fifteen equal steps.</summary>
        public static IEnumerator<int> Steps(int w, int h, Func<int, int, bool> solid, Action<float[]> done)
        {
            int W = w * N,
                H = h * N;
            var a = new bool[W * H];
            for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++)
                if (solid(x, y))
                    for (int j = 0; j < N; j++)
                    for (int i = 0; i < N; i++)
                        a[(y * N + j) * W + x * N + i] = true;
            var d = new float[W * H];
            var f = new float[W * H];
            var buf = new Scratch(Math.Max(W, H));
            for (int k = 0; k < 3; k++)
            {
                for (int i = 0; i < a.Length; i++)
                    d[i] = a[i] ? Far : 0;
                yield return 0;
                Columns(d, W, H, buf);
                yield return 0;
                Rows(d, W, H, buf);
                yield return 0; // inside: how far to the outside
                for (int i = 0; i < a.Length; i++)
                    f[i] = a[i] ? 0 : Far;
                Columns(f, W, H, buf);
                yield return 0;
                Rows(f, W, H, buf);
                yield return 0; // outside: how far to the inside
                for (int i = 0; i < a.Length; i++)
                {
                    float o = a[i] ? (float)Math.Sqrt(Math.Min(d[i], 1e7f)) - .5f : .5f - (float)Math.Sqrt(Math.Min(f[i], 1e7f));
                    if (k == 0)
                        a[i] = o > Round;
                    else if (k == 1)
                        a[i] = o + Round > -Fillet;
                    else
                        d[i] = Math.Max(-1.6f, Math.Min(8f, (o - Fillet) / N)); // shave and grow back: rounds the outer corners. Grow and shave: rounds the inner ones
                }
                yield return 0;
            }
            for (int y = 0; y < H; y++) // take the staircase out of the curves
            for (int x = 0; x < W; x++)
            {
                int l = x > 0 ? x - 1 : 0,
                    r = x < W - 1 ? x + 1 : x;
                f[y * W + x] = (d[y * W + l] + 2 * d[y * W + x] + d[y * W + r]) * .25f;
            }
            for (int y = 0; y < H; y++)
            for (int x = 0; x < W; x++)
            {
                int u = y > 0 ? y - 1 : 0,
                    v = y < H - 1 ? y + 1 : y;
                d[y * W + x] = (f[u * W + x] + 2 * f[y * W + x] + f[v * W + x]) * .25f;
            }
            done(d);
        }

        sealed class Scratch
        {
            public readonly float[] f,
                d,
                z;
            public readonly int[] v;

            public Scratch(int n)
            {
                f = new float[n];
                d = new float[n];
                z = new float[n + 1];
                v = new int[n];
            }
        }

        // Exact squared distances in two passes (Felzenszwalb and Huttenlocher).
        static void Columns(float[] g, int W, int H, Scratch s)
        {
            for (int x = 0; x < W; x++)
            {
                for (int y = 0; y < H; y++)
                    s.f[y] = g[y * W + x];
                Pass(s, H);
                for (int y = 0; y < H; y++)
                    g[y * W + x] = s.d[y];
            }
        }

        static void Rows(float[] g, int W, int H, Scratch s)
        {
            for (int y = 0; y < H; y++)
            {
                Array.Copy(g, y * W, s.f, 0, W);
                Pass(s, W);
                Array.Copy(s.d, 0, g, y * W, W);
            }
        }

        static void Pass(Scratch s, int n)
        {
            float[] f = s.f,
                d = s.d,
                z = s.z;
            int[] v = s.v;
            int k = 0;
            v[0] = 0;
            z[0] = -Far * 4;
            z[1] = Far * 4;
            for (int q = 1; q < n; q++)
            {
                float p;
                do
                {
                    int r = v[k];
                    p = (f[q] + (float)q * q - (f[r] + (float)r * r)) / (2f * (q - r));
                } while (p <= z[k] && --k >= 0);
                if (k < 0)
                    k = 0;
                else
                    k++;
                v[k] = q;
                if (k == 0)
                    z[0] = -Far * 4;
                else
                    z[k] = p;
                z[k + 1] = Far * 4;
            }
            k = 0;
            for (int q = 0; q < n; q++)
            {
                while (z[k + 1] < q)
                    k++;
                float e = q - v[k];
                d[q] = Math.Min(e * e + f[v[k]], Far);
            }
        }
    }
}

using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using Hills.Core;

namespace Hills.Sim
{
    /// <summary>Draws maps and solved routes to PNG so a layout can be judged by eye.</summary>
    sealed class Canvas
    {
        public readonly int W,
            H;
        readonly byte[] px;

        public Canvas(int w, int h)
        {
            W = w;
            H = h;
            px = new byte[w * h * 3];
        }

        public void Dot(int x, int y, int rgb, float a = 1)
        {
            if (x < 0 || y < 0 || x >= W || y >= H)
                return;
            int k = (y * W + x) * 3;
            px[k] = Mix(px[k], rgb >> 16 & 255, a);
            px[k + 1] = Mix(px[k + 1], rgb >> 8 & 255, a);
            px[k + 2] = Mix(px[k + 2], rgb & 255, a);
        }

        static byte Mix(byte a, int b, float t) => (byte)(a + (b - a) * t);

        public void Rect(float x, float y, float w, float h, int rgb, float a = 1)
        {
            for (int j = (int)y; j < y + h; j++)
            for (int i = (int)x; i < x + w; i++)
                Dot(i, j, rgb, a);
        }

        public void Disc(float x, float y, float r, int rgb, float a = 1)
        {
            for (int j = (int)(y - r); j <= y + r; j++)
            for (int i = (int)(x - r); i <= x + r; i++)
                if ((i + .5f - x) * (i + .5f - x) + (j + .5f - y) * (j + .5f - y) <= r * r)
                    Dot(i, j, rgb, a);
        }

        public void Line(float x0, float y0, float x1, float y1, float r, int rgb, float a = 1)
        {
            int n = (int)(MathF.Max(MathF.Abs(x1 - x0), MathF.Abs(y1 - y0)) / MathF.Max(.5f, r * .7f)) + 1;
            for (int i = 0; i <= n; i++)
                Disc(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, r, rgb, a);
        }

        public void Tri(float ax, float ay, float bx, float by, float cx, float cy, int rgb)
        {
            float x0 = MathF.Min(ax, MathF.Min(bx, cx)),
                x1 = MathF.Max(ax, MathF.Max(bx, cx)),
                y0 = MathF.Min(ay, MathF.Min(by, cy)),
                y1 = MathF.Max(ay, MathF.Max(by, cy));
            for (int j = (int)y0; j <= y1; j++)
            for (int i = (int)x0; i <= x1; i++)
            {
                float px = i + .5f,
                    py = j + .5f,
                    a = (bx - ax) * (py - ay) - (by - ay) * (px - ax),
                    b = (cx - bx) * (py - by) - (cy - by) * (px - bx),
                    c = (ax - cx) * (py - cy) - (ay - cy) * (px - cx);
                if (a >= 0 && b >= 0 && c >= 0 || a <= 0 && b <= 0 && c <= 0)
                    Dot(i, j, rgb);
            }
        }

        const string Font = "0:757,1:262,2:7,:"; // unused, glyphs below
        static readonly Dictionary<char, string> G = new Dictionary<char, string>
        {
            ['0'] = "111101101101111",
            ['1'] = "010110010010111",
            ['2'] = "111001111100111",
            ['3'] = "111001111001111",
            ['4'] = "101101111001001",
            ['5'] = "111100111001111",
            ['6'] = "111100111101111",
            ['7'] = "111001010010010",
            ['8'] = "111101111101111",
            ['9'] = "111101111001111",
            ['.'] = "000000000000010",
            ['S'] = "111100111001111",
            ['s'] = "000011110011110",
            ['-'] = "000000111000000",
        };

        public void Text(int x, int y, string s, int rgb, int k = 2)
        {
            foreach (char c in s)
            {
                if (G.TryGetValue(c, out var g))
                    for (int i = 0; i < 15; i++)
                        if (g[i] == '1')
                            Rect(x + i % 3 * k, y + i / 3 * k, k, k, rgb);
                        else { }
                else if (c != ' ')
                    Rect(x, y, k * 3, k * 5, rgb, .6f);
                x += 4 * k;
            }
        }

        public void Save(string path)
        {
            using var f = File.Create(path);
            f.Write(new byte[] { 137, 80, 78, 71, 13, 10, 26, 10 });
            var ihdr = new byte[13];
            Be(ihdr, 0, W);
            Be(ihdr, 4, H);
            ihdr[8] = 8;
            ihdr[9] = 2;
            Chunk(f, "IHDR", ihdr);
            var ms = new MemoryStream();
            using (var z = new ZLibStream(ms, CompressionLevel.Fastest, true))
                for (int y = 0; y < H; y++)
                {
                    z.WriteByte(0);
                    z.Write(px, y * W * 3, W * 3);
                }
            Chunk(f, "IDAT", ms.ToArray());
            Chunk(f, "IEND", new byte[0]);
        }

        static void Be(byte[] b, int o, int v)
        {
            b[o] = (byte)(v >> 24);
            b[o + 1] = (byte)(v >> 16);
            b[o + 2] = (byte)(v >> 8);
            b[o + 3] = (byte)v;
        }

        static void Chunk(Stream f, string type, byte[] d)
        {
            var l = new byte[4];
            Be(l, 0, d.Length);
            f.Write(l);
            var t = new byte[4 + d.Length];
            for (int i = 0; i < 4; i++)
                t[i] = (byte)type[i];
            d.CopyTo(t, 4);
            f.Write(t);
            Be(l, 0, (int)Crc(t));
            f.Write(l);
        }

        static uint Crc(byte[] d)
        {
            uint c = 0xffffffff;
            foreach (byte b in d)
            {
                c ^= b;
                for (int k = 0; k < 8; k++)
                    c = (c & 1) != 0 ? 0xedb88320 ^ (c >> 1) : c >> 1;
            }
            return c ^ 0xffffffff;
        }
    }

    static class Draw
    {
        static readonly int[] PathColors = { 0xffffff, 0x37d67a, 0xff9f1c, 0x4cc9f0, 0xf72585, 0xfff07c };
        static readonly int[] RiseColors = { 0, 0xf0b27a, 0xe09a5c, 0xcf8446, 0xb86f34 };

        public static void World(World w, string file, Rect2 r, List<(string name, Solver.Result res)> routes, int T = 16)
        {
            int x0 = (int)r.x0,
                y0 = (int)r.y0,
                x1 = (int)MathF.Ceiling(r.x1),
                y1 = (int)MathF.Ceiling(r.y1);
            var g = w.grid;
            var c = new Canvas((x1 - x0) * T, (y1 - y0) * T);
            float PX(float x) => (x - x0) * T;
            float PY(float y) => (y1 - y) * T;
            for (int y = y0; y < y1; y++)
            for (int x = x0; x < x1; x++)
            {
                float px = PX(x),
                    py = PY(y + 1);
                Tile t = g.At(x, y);
                int k = g.In(x, y) ? g.Idx(x, y) : -1;
                int bg = ((x + y) & 1) == 0 ? 0xcfc6d8 : 0xc7bed0;
                if (t == Tile.Solid)
                    bg = ((x / 3 + y / 3) & 1) == 0 ? 0x39406e : 0x333a66;
                else if (t == Tile.Satin)
                    bg = 0x7f9ad0;
                else if (t == Tile.Sky)
                    bg = 0xa9b4dc;
                c.Rect(px, py, T, T, bg);
                if (k >= 0 && g.riseAt[k] != 0)
                    c.Rect(px, py, T, T, RiseColors[Math.Min(4, (int)g.riseAt[k])], g.IsRisen(x, y) ? 1 : .4f);
                switch (t)
                {
                    case Tile.Ribbon:
                        c.Rect(px, py, T, T * .3f, 0xb5467e);
                        break;
                    case Tile.Loose:
                        c.Rect(px, py, T, T * .7f, 0xe8a06a);
                        for (int i = 2; i < T; i += 5)
                            c.Rect(px + i, py, 1, T * .7f, 0x8a5430);
                        break;
                    case Tile.Seam:
                        c.Rect(px, py, T, T, 0x39406e);
                        c.Line(px + 3, py + 3, px + T - 3, py + T - 3, 1.4f, 0xfff4dc);
                        c.Line(px + T - 3, py + 3, px + 3, py + T - 3, 1.4f, 0xfff4dc);
                        break;
                    case Tile.Zip:
                        c.Rect(px, py, T, T, 0x1fa79a);
                        c.Rect(px + T * .45f, py, 2, T, 0xffffff);
                        break;
                    case Tile.Pull:
                        c.Disc(px + T / 2, py + T / 2, T * .42f, 0x1fa79a);
                        c.Disc(px + T / 2, py + T / 2, T * .2f, 0xffffff);
                        break;
                    case Tile.Coffee:
                        c.Disc(px + T / 2, py + T / 2, T * .4f, 0x5a3825);
                        c.Disc(px + T / 2, py + T / 2, T * .2f, 0xc98b55);
                        break;
                    case Tile.PinUp:
                        c.Tri(px + 1, py + T, px + T - 1, py + T, px + T / 2, py + T * .45f, 0xff3048);
                        break;
                    case Tile.PinDown:
                        c.Tri(px + 1, py, px + T - 1, py, px + T / 2, py + T * .55f, 0xff3048);
                        break;
                    case Tile.PinLeft:
                        c.Tri(px + T, py + 1, px + T, py + T - 1, px + T * .45f, py + T / 2, 0xff3048);
                        break;
                    case Tile.PinRight:
                        c.Tri(px, py + 1, px, py + T - 1, px + T * .55f, py + T / 2, 0xff3048);
                        break;
                    case Tile.SpringUp:
                        c.Rect(px + 1, py + T * .5f, T - 2, T * .5f, 0x2fbf71);
                        c.Rect(px + 1, py + T * .4f, T - 2, 3, 0xfff4dc);
                        break;
                    case Tile.SpringDown:
                        c.Rect(px + 1, py, T - 2, T * .5f, 0x2fbf71);
                        break;
                    case Tile.SpringLeft:
                        c.Rect(px + T * .5f, py + 1, T * .5f, T - 2, 0x2fbf71);
                        c.Rect(px + T * .4f, py + 1, 3, T - 2, 0xfff4dc);
                        break;
                    case Tile.SpringRight:
                        c.Rect(px, py + 1, T * .5f, T - 2, 0x2fbf71);
                        c.Rect(px + T * .5f, py + 1, 3, T - 2, 0xfff4dc);
                        break;
                    case Tile.Breath:
                        c.Rect(px, py, T, T, 0x9ad8ff, .6f);
                        c.Tri(px + 4, py + 11, px + T - 4, py + 11, px + T / 2, py + 4, 0xffffff);
                        break;
                    case Tile.Inhale:
                        c.Rect(px, py, T, T, 0x6f8fd8, .6f);
                        c.Tri(px + 4, py + 5, px + T - 4, py + 5, px + T / 2, py + 12, 0xffffff);
                        break;
                    case Tile.Snore:
                        c.Rect(px, py, T, T, 0xb59aff, .6f);
                        c.Tri(px + 4, py + 7, px + T - 4, py + 7, px + T / 2, py + 2, 0xffffff);
                        c.Tri(px + 4, py + 9, px + T - 4, py + 9, px + T / 2, py + 14, 0xffffff);
                        break;
                }
                if (x % 10 == 0)
                    c.Rect(px, py, 1, T, 0x000000, .16f);
                if (y % 10 == 0)
                    c.Rect(px, py + T - 1, T, 1, 0x000000, .16f);
            }
            foreach (var run in w.runs)
                if (run != null)
                {
                    if (run.hasStart)
                        c.Rect(PX(run.start.x0), PY(run.start.y1), run.start.W * T, run.start.H * T, 0x24c85a, .45f);
                    if (run.hasFinish)
                        c.Rect(PX(run.finish.x0), PY(run.finish.y1), run.finish.W * T, run.finish.H * T, 0xffd23f, .75f);
                    if (run.hasSpawn)
                        c.Disc(PX(run.spawn.x), PY(run.spawn.y), T * .4f, 0x24c85a);
                }
            foreach (var n in g.nerves)
                for (int i = 1; i < n.path.Length; i++)
                    c.Line(
                        PX(n.path[i - 1].x),
                        PY(n.path[i - 1].y),
                        PX(n.path[i].x),
                        PY(n.path[i].y),
                        T * .16f,
                        0xfff07c,
                        n.tag.Length == 0 || g.tagOn.Contains(n.tag) ? .8f : .35f
                    );
            foreach (var l in g.pillows)
            {
                c.Line(PX(l.a.x), PY(l.a.y), PX(l.b.x), PY(l.b.y), 1.2f, 0x2fbf71, .6f);
                foreach (var p in new[] { l.a, l.b })
                    c.Rect(PX(p.x - l.width / 2), PY(p.y + Pillow.HalfThick), l.width * T, T * .5f, 0x2fbf71, .8f);
            }
            foreach (var o in g.zeds)
            {
                for (int i = 0; i < 40; i++)
                {
                    var p = o.At(i / 40f / MathF.Max(.01f, o.speed));
                    c.Disc(PX(p.x), PY(p.y), 2, 0xff3048, .7f);
                }
                c.Disc(PX(o.At(0).x), PY(o.At(0).y), o.radius * T, 0xff3048, .55f);
            }
            foreach (var e in w.ents)
            {
                int col =
                    e.kind == "button" ? 0x2447c8
                    : e.kind == "tickle" ? 0xffc24a
                    : e.kind == "label" ? 0xffffff
                    : 0xff00ff;
                c.Disc(PX(e.pos.x), PY(e.pos.y), T * .45f, 0x000000);
                c.Disc(PX(e.pos.x), PY(e.pos.y), T * .34f, col);
                if (e.kind == "button")
                    c.Rect(PX(e.pos.x - 1.4f), PY(e.pos.y + 5f), 2.8f * T, 4 * T, 0x2447c8, .16f);
            }
            int n2 = 0;
            if (routes != null)
                foreach (var (name, res) in routes)
                {
                    int col = PathColors[n2++ % PathColors.Length];
                    if (!res.ok)
                    {
                        c.Disc(PX(res.closestAt.x), PY(res.closestAt.y), 5, 0x000000);
                        continue;
                    }
                    V2 last = res.trace[0].pos;
                    for (int i = 0; i < res.trace.Count; i++)
                    {
                        var p = res.trace[i].pos;
                        if (MathF.Abs(p.x - last.x) + MathF.Abs(p.y - last.y) > .12f || i == res.trace.Count - 1)
                        {
                            c.Line(PX(last.x), PY(last.y), PX(p.x), PY(p.y), 1.6f, col, .9f);
                            last = p;
                        }
                        if (i % 120 == 119)
                        {
                            c.Disc(PX(p.x), PY(p.y), 5, col);
                            c.Disc(PX(p.x), PY(p.y), 3, 0x000000);
                            c.Text((int)PX(p.x) + 6, (int)PY(p.y) - 12, ((i + 1) / 120).ToString(), col == 0xffffff ? 0x000000 : col);
                        }
                    }
                    foreach (var l in res.lines)
                        c.Rect(PX(l.x - Tuning.Default.lineHalf), PY(l.y), Tuning.Default.lineHalf * 2 * T, 3, col);
                    c.Text(6, 6 + (n2 - 1) * 14, res.time.ToString("F2"), col);
                }
            for (int x = x0 - x0 % 10; x < x1; x += 10)
                c.Text((int)PX(x) + 2, c.H - 12, (x - x0).ToString(), 0xffffff);
            for (int y = y0 - y0 % 10; y < y1; y += 10)
                c.Text(2, (int)PY(y) - 12, (y - y0).ToString(), 0xffffff);
            c.Save(file);
        }
    }
}

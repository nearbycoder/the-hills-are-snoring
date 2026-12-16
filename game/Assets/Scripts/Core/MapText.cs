using System;
using System.Collections.Generic;
using System.Globalization;

namespace Hills.Core
{
    /// <summary>A named thing standing in the world: a shop button, a care label, a ticklish spot, a door...</summary>
    public sealed class Ent
    {
        public string kind,
            id,
            text;
        public V2 pos; // world units, cell centre
        public Room room;
        public int pillow = -1;
        public readonly Dictionary<string, string> kv = new Dictionary<string, string>();

        public string Get(string k, string d = "") => kv.TryGetValue(k, out var v) ? v : d;

        public float Num(string k, float d = 0) =>
            kv.TryGetValue(k, out var v) && float.TryParse(v, NumberStyles.Float, CultureInfo.InvariantCulture, out var f) ? f : d;

        public override string ToString() => kind + ":" + id + pos;
    }

    /// <summary>
    /// One map file. Characters:
    ///   . or space air      # quilt (solid)    ~ satin (solid, slippery)    = ribbon (one-way)    - sky (solid lid, looks like air)
    ///   % loose patch       X seam (Bold rips it)                          D zip (opens when all k are touched)    k zip pull
    ///   ^ v &lt; &gt; pins pointing that way           C bed spring up     c hangs from a ceiling    ( throws left    ) throws right
    ///   U rising breath     u breath drawn in  W snore: up and down in turn                       o coffee (refills everything)
    ///   S where a run is set up                s start line       f finish
    /// Any other character is a MARK: empty air whose position the @ lines below the map can refer to.
    /// </summary>
    public sealed class Room
    {
        public string name = "",
            title = "";
        public int zone,
            ox,
            oy,
            w,
            h; // position in the world, in cells
        public V2 spawn;
        public bool hasSpawn;
        public string[] rows; // rows[0] is the TOP row, exactly as written
        public string[] rise; // optional overlay of digits 1-9
        public readonly Dictionary<char, List<V2>> marks = new Dictionary<char, List<V2>>(); // local cell centres
        public readonly List<string[]> lines = new List<string[]>();
        public readonly Dictionary<string, string> props = new Dictionary<string, string>();

        public string Prop(string k, string d = "") => props.TryGetValue(k, out var v) ? v : d;

        public char Cell(int x, int y) => rows[h - 1 - y][x];

        public int RiseCell(int x, int y)
        {
            if (rise == null)
                return 0;
            int r = h - 1 - y;
            if (r >= rise.Length || x >= rise[r].Length)
                return 0;
            char c = rise[r][x];
            return c >= '1' && c <= '9' ? c - '0' : 0;
        }

        public Rect2 Bounds => new Rect2(ox, oy, ox + w, oy + h);

        /// <summary>The same room with left and right swapped, for the world under the quilt.</summary>
        public Room Flipped()
        {
            string Turn(string s)
            {
                var c = s.PadRight(w, '.').ToCharArray();
                Array.Reverse(c);
                for (int i = 0; i < c.Length; i++)
                    c[i] =
                        c[i] == '<' ? '>'
                        : c[i] == '>' ? '<'
                        : c[i] == '(' ? ')'
                        : c[i] == ')' ? '('
                        : c[i];
                return new string(c);
            }
            var r = new Room
            {
                name = name,
                title = title,
                zone = zone,
                ox = ox,
                oy = oy,
                w = w,
                h = h,
                rows = Array.ConvertAll(rows, Turn),
                rise = rise == null ? null : Array.ConvertAll(rise, Turn),
            };
            foreach (var p in props)
                r.props[p.Key] = p.Value;
            foreach (var m in marks)
            {
                var l = new List<V2>();
                foreach (var q in m.Value)
                    l.Add(new V2(w - q.x, q.y));
                l.Sort((a, b) => a.y != b.y ? a.y.CompareTo(b.y) : a.x.CompareTo(b.x));
                r.marks[m.Key] = l;
            }
            foreach (var t in lines)
            {
                var c = (string[])t.Clone();
                if (c[0] == "chalk" && c.Length > 2)
                    c[2] =
                        c[2] == "left" ? "right"
                        : c[2] == "right" ? "left"
                        : c[2];
                if (c[0] == "zed" && Array.IndexOf(c, "orbit=1") >= 0)
                { // circles turn the other way round
                    double sp = .3125,
                        ph = 0;
                    var keep = new List<string>();
                    foreach (string q in c)
                        if (q.StartsWith("speed="))
                            sp = double.Parse(q.Substring(6), CultureInfo.InvariantCulture);
                        else if (q.StartsWith("phase="))
                            ph = double.Parse(q.Substring(6), CultureInfo.InvariantCulture);
                        else
                            keep.Add(q);
                    keep.Add("speed=" + (-sp).ToString(CultureInfo.InvariantCulture));
                    keep.Add("phase=" + (.5 - ph).ToString(CultureInfo.InvariantCulture));
                    c = keep.ToArray();
                }
                r.lines.Add(c);
            }
            return r;
        }
    }

    public sealed class RunDef
    {
        public int zone;
        public string title = "";
        public Room room;
        public V2 spawn;
        public bool hasSpawn,
            hasStart,
            hasFinish;
        public Rect2 start,
            finish; // bounding boxes of the s and f cells
        public Rect2 bounds; // the whole room
        public bool Valid => hasSpawn && hasStart && hasFinish;

        /// <summary>Which way the start strip is crossed. A run only begins when you leave the strip on the side away from S. A strip that is wider than high lies in a floor or a ceiling.</summary>
        public V2 Way
        {
            get
            {
                if (start.W > start.H)
                    return new V2(0, spawn.y < start.Center.y ? 1 : -1);
                float dx =
                    spawn.x < start.x0 ? 1
                    : spawn.x > start.x1 ? -1
                    : 0;
                return dx != 0 ? new V2(dx, 0) : new V2(0, spawn.y < start.y0 ? 1 : -1);
            }
        }

        public bool Entered(V2 p)
        {
            V2 w = Way;
            return w.x > 0 ? p.x > start.Center.x
                : w.x < 0 ? p.x < start.Center.x
                : w.y > 0 ? p.y > start.Center.y
                : p.y < start.Center.y;
        }
    }

    /// <summary>Cells that become something else while a tag is on (things served in the dream, crumbs in the bed).</summary>
    public sealed class Swap
    {
        public string tag;
        public Tile on;
        public readonly List<int> cells = new List<int>();
        public readonly List<Tile> off = new List<Tile>();
    }

    public sealed class World
    {
        public Grid grid;
        public readonly List<Room> rooms = new List<Room>();
        public readonly RunDef[] runs = new RunDef[Grid.Zones];
        public readonly List<Ent> ents = new List<Ent>();
        public readonly List<Swap> swaps = new List<Swap>();
        public V2 spawn;

        public Ent Find(string kind, string id)
        {
            foreach (var e in ents)
                if (e.kind == kind && e.id == id)
                    return e;
            return null;
        }

        public IEnumerable<Ent> All(string kind)
        {
            foreach (var e in ents)
                if (e.kind == kind)
                    yield return e;
        }

        public Room RoomNamed(string n)
        {
            foreach (var r in rooms)
                if (r.name == n)
                    return r;
            return null;
        }

        public Room RoomAt(V2 p)
        {
            Room best = null;
            foreach (var r in rooms)
                if (p.x >= r.ox && p.x < r.ox + r.w && p.y >= r.oy && p.y < r.oy + r.h)
                {
                    if (best == null || r.zone != 0 && best.zone == 0)
                        best = r;
                }
            return best;
        }

        /// <summary>Switches a tag and everything that depends on it. Returns the cells that changed so a renderer can redraw them.</summary>
        public List<int> SetTag(string tag, bool on)
        {
            var changed = new List<int>();
            bool was = grid.tagOn.Contains(tag);
            if (was == on)
                return changed;
            if (on)
                grid.tagOn.Add(tag);
            else
                grid.tagOn.Remove(tag);
            foreach (var s in swaps)
                if (s.tag == tag)
                    for (int i = 0; i < s.cells.Count; i++)
                    {
                        grid.tile[s.cells[i]] = on ? s.on : s.off[i];
                        changed.Add(s.cells[i]);
                    }
            if (changed.Count > 0)
                grid.Touch();
            return changed;
        }
    }

    public static class MapText
    {
        const string TileChars = ".# ~=-%XDk^v<>Cc()UuWoSsf";

        public static List<Room> Parse(string text)
        {
            var rooms = new List<Room>();
            Room r = null;
            List<string> sink = null;
            string layer = null;
            void Close()
            {
                if (sink != null && r != null)
                {
                    if (layer == "map")
                        r.rows = sink.ToArray();
                    else
                        r.rise = sink.ToArray();
                }
                sink = null;
                layer = null;
            }
            foreach (string raw in text.Replace("\r", "").Split('\n'))
            {
                if (raw.StartsWith("//"))
                    continue;
                if (raw.StartsWith("@"))
                {
                    var tok = Tokens(raw.Substring(1));
                    string k = tok[0];
                    if (k == "map" || k == "rise")
                    {
                        Close();
                        sink = new List<string>();
                        layer = k;
                        continue;
                    }
                    Close();
                    if (k == "room")
                    {
                        r = new Room { name = tok[1] };
                        rooms.Add(r);
                        continue;
                    }
                    if (r == null)
                        throw new FormatException("line before @room: " + raw);
                    switch (k)
                    {
                        case "title":
                            r.title = raw.Substring(7).Trim();
                            break;
                        case "zone":
                            r.zone = int.Parse(tok[1]);
                            break;
                        case "at":
                            r.ox = int.Parse(tok[1]);
                            r.oy = int.Parse(tok[2]);
                            break;
                        case "set":
                            r.props[tok[1]] = tok.Length > 2 ? string.Join(" ", tok, 2, tok.Length - 2) : "1";
                            break;
                        case "end":
                            break;
                        default:
                            r.lines.Add(tok);
                            break;
                    }
                    continue;
                }
                if (sink != null && raw.Length > 0)
                    sink.Add(raw);
            }
            Close();
            foreach (var m in rooms)
                Finish(m);
            return rooms;
        }

        static void Finish(Room r)
        {
            if (r.rows == null || r.rows.Length == 0)
                throw new FormatException("room " + r.name + " has no @map");
            r.h = r.rows.Length;
            r.w = 0;
            foreach (var l in r.rows)
                r.w = Math.Max(r.w, l.Length);
            for (int i = 0; i < r.h; i++)
                r.rows[i] = r.rows[i].PadRight(r.w, '.');
            for (int y = 0; y < r.h; y++)
            for (int x = 0; x < r.w; x++)
            {
                char c = r.Cell(x, y);
                if (TileChars.IndexOf(c) >= 0)
                    continue;
                if (!r.marks.TryGetValue(c, out var list))
                    r.marks[c] = list = new List<V2>();
                list.Add(new V2(x + .5f, y + .5f));
            }
        }

        /// <summary>Splits on spaces, keeping "quoted text" together.</summary>
        static string[] Tokens(string s)
        {
            var o = new List<string>();
            int i = 0;
            while (i < s.Length)
            {
                while (i < s.Length && s[i] == ' ')
                    i++;
                if (i >= s.Length)
                    break;
                int a = i;
                bool q = false;
                var b = new System.Text.StringBuilder();
                for (; i < s.Length && (q || s[i] != ' '); i++)
                {
                    if (s[i] == '"')
                        q = !q;
                    else
                        b.Append(s[i]);
                }
                if (i > a)
                    o.Add(b.ToString());
            }
            return o.ToArray();
        }

        public static Tile ToTile(char c)
        {
            switch (c)
            {
                case '#':
                    return Tile.Solid;
                case '~':
                    return Tile.Satin;
                case '=':
                    return Tile.Ribbon;
                case '-':
                    return Tile.Sky;
                case '%':
                    return Tile.Loose;
                case 'X':
                    return Tile.Seam;
                case 'D':
                    return Tile.Zip;
                case 'k':
                    return Tile.Pull;
                case '^':
                    return Tile.PinUp;
                case 'v':
                    return Tile.PinDown;
                case '<':
                    return Tile.PinLeft;
                case '>':
                    return Tile.PinRight;
                case 'C':
                    return Tile.SpringUp;
                case 'c':
                    return Tile.SpringDown;
                case '(':
                    return Tile.SpringLeft;
                case ')':
                    return Tile.SpringRight;
                case 'U':
                    return Tile.Breath;
                case 'u':
                    return Tile.Inhale;
                case 'W':
                    return Tile.Snore;
                case 'o':
                    return Tile.Coffee;
                default:
                    return Tile.Air;
            }
        }

        /// <summary>Stamps rooms into one world. Cells no room covers stay solid.</summary>
        public static World Build(List<Room> rooms)
        {
            int W = 0,
                H = 0;
            foreach (var r in rooms)
            {
                if (r.ox < 0 || r.oy < 0)
                    throw new FormatException(r.name + ": negative position");
                W = Math.Max(W, r.ox + r.w);
                H = Math.Max(H, r.oy + r.h);
            }
            var w = new World();
            var g = w.grid = new Grid(W, H);
            for (int i = 0; i < g.tile.Length; i++)
                g.tile[i] = Tile.Solid;
            var pulls = new int[Grid.Zones];
            var coffees = new int[Grid.Zones];
            var groups = new int[Grid.Zones];
            foreach (var r in rooms)
            {
                w.rooms.Add(r);
                RunDef run = null;
                if (r.zone > 0)
                {
                    run = w.runs[r.zone];
                    if (run == null)
                        w.runs[r.zone] = run = new RunDef
                        {
                            zone = r.zone,
                            title = r.title,
                            room = r,
                            bounds = r.Bounds,
                        };
                }
                for (int y = 0; y < r.h; y++)
                for (int x = 0; x < r.w; x++)
                {
                    char c = r.Cell(x, y);
                    int k = g.Idx(r.ox + x, r.oy + y);
                    Tile t = ToTile(c);
                    g.tile[k] = t;
                    g.zone[k] = (byte)r.zone;
                    g.riseAt[k] = (byte)r.RiseCell(x, y);
                    var p = new V2(r.ox + x + .5f, r.oy + y + .5f);
                    if (t == Tile.Pull)
                    {
                        int n = pulls[r.zone]++;
                        g.arg[k] = (byte)n;
                        g.pullMask[r.zone] |= 1u << n;
                    }
                    if (t == Tile.Coffee)
                        g.arg[k] = (byte)(coffees[r.zone]++ & 31);
                    if (c == 'S')
                    {
                        r.spawn = new V2(p.x, p.y - .5f + Tuning.Default.hh + .001f);
                        r.hasSpawn = true;
                        if (run != null)
                        {
                            run.spawn = new V2(p.x, p.y - .5f + Tuning.Default.hh + .001f);
                            run.hasSpawn = true;
                        }
                        else
                            w.spawn = new V2(p.x, p.y - .5f + Tuning.Default.hh + .001f);
                    }
                    if (c == 's' && run != null)
                        Grow(ref run.start, ref run.hasStart, r.ox + x, r.oy + y);
                    if (c == 'f' && run != null)
                        Grow(ref run.finish, ref run.hasFinish, r.ox + x, r.oy + y);
                }
                if (r.props.TryGetValue("pullhold", out var kh))
                    g.pullHold[r.zone] = float.Parse(kh, CultureInfo.InvariantCulture);
                // neighbouring loose patches fall together, and a seam rips along its whole length
                for (int y = 0; y < r.h; y++)
                for (int x = 0; x < r.w; x++)
                {
                    char c = r.Cell(x, y);
                    if (c != '%' && c != 'X')
                        continue;
                    int k = g.Idx(r.ox + x, r.oy + y);
                    if (x > 0 && r.Cell(x - 1, y) == c)
                        g.arg[k] = g.arg[k - 1];
                    else if (c == 'X' && y > 0 && r.Cell(x, y - 1) == c)
                        g.arg[k] = g.arg[k - g.W];
                    else
                    {
                        if (groups[r.zone] > 15)
                            throw new FormatException(r.name + ": more than 16 groups of loose patches and seams");
                        g.arg[k] = (byte)groups[r.zone]++;
                    }
                }
                foreach (var l in r.lines)
                    AddLine(w, r, l);
            }
            return w;
        }

        static void Grow(ref Rect2 b, ref bool has, int x, int y)
        {
            if (!has)
            {
                b = new Rect2(x, y, x + 1, y + 1);
                has = true;
                return;
            }
            b.x0 = Math.Min(b.x0, x);
            b.y0 = Math.Min(b.y0, y);
            b.x1 = Math.Max(b.x1, x + 1);
            b.y1 = Math.Max(b.y1, y + 1);
        }

        public const float ButtonHeight = 2;

        static V2 Mark(Room r, char c, int n = 0)
        {
            if (!r.marks.TryGetValue(c, out var l) || n >= l.Count)
                throw new FormatException("room " + r.name + ": mark '" + c + "' is not in the map");
            return new V2(l[n].x + r.ox, l[n].y + r.oy);
        }

        static void AddLine(World w, Room r, string[] t)
        {
            var kv = new Dictionary<string, string>();
            var plain = new List<string>();
            for (int i = 1; i < t.Length; i++)
            {
                int e = t[i].IndexOf('=');
                if (e > 0 && t[i].Length > 1 && t[i].IndexOf(' ') < 0)
                    kv[t[i].Substring(0, e)] = t[i].Substring(e + 1);
                else
                    plain.Add(t[i]);
            }
            string V(string k, string d) => kv.TryGetValue(k, out var v) ? v : d;
            float F(string k, float d) => kv.TryGetValue(k, out var v) ? float.Parse(v, CultureInfo.InvariantCulture) : d;
            switch (t[0])
            {
                case "nerve":
                {
                    string path = V("path", "");
                    var tb = new Nerve
                    {
                        id = w.grid.nerves.Count,
                        zone = r.zone,
                        tag = V("tag", ""),
                        twoWay = V("two", "0") == "1",
                        path = new V2[path.Length],
                    };
                    if (path.Length < 2)
                        throw new FormatException(r.name + ": a nerve needs path=ab...");
                    for (int i = 0; i < path.Length; i++)
                        tb.path[i] = Mark(r, path[i]);
                    for (int i = 1; i < path.Length - 1; i++)
                    { // a mark in the middle of the cloth leaves no hole behind
                        int x = (int)tb.path[i].x,
                            y = (int)tb.path[i].y;
                        bool S(int a, int b) => w.grid.At(a, b) == Tile.Solid;
                        if (S(x - 1, y) && S(x + 1, y) && S(x, y - 1) && S(x, y + 1))
                            w.grid.tile[w.grid.Idx(x, y)] = Tile.Solid;
                    }
                    tb.Bake();
                    w.grid.nerves.Add(tb);
                    break;
                }
                case "zed":
                {
                    string path = V("path", "");
                    var a = Mark(r, path[0]);
                    var b = path.Length > 1 ? Mark(r, path[1]) : a;
                    w.grid.zeds.Add(
                        new Zed
                        {
                            zone = r.zone,
                            a = a,
                            b = b,
                            radius = F("r", .6f),
                            speed = F("speed", .3125f),
                            phase = F("phase", 0),
                            path =
                                V("orbit", "0") == "1" ? ZedPath.Orbit
                                : V("drift", "0") == "1" ? ZedPath.Drift
                                : ZedPath.Sway,
                        }
                    );
                    break;
                }
                case "pillow":
                {
                    string path = V("path", "");
                    if (path.Length != 2)
                        throw new FormatException(r.name + ": a pillow needs path=ab");
                    w.grid.pillows.Add(
                        new Pillow
                        {
                            zone = r.zone,
                            a = Mark(r, path[0]),
                            b = Mark(r, path[1]),
                            width = F("w", 3f),
                            speed = F("speed", .3125f),
                            phase = F("phase", 0),
                        }
                    );
                    break;
                }
                case "when":
                { // @when x toast1 =      every cell marked x turns into '=' while the tag toast1 is on
                    if (plain.Count < 3 || plain[0].Length != 1 || plain[2].Length != 1)
                        throw new FormatException(r.name + ": expected @when <mark> <tag> <tile>");
                    if (!r.marks.TryGetValue(plain[0][0], out var cells))
                        throw new FormatException("room " + r.name + ": mark '" + plain[0] + "' is not in the map");
                    var s = new Swap { tag = plain[1], on = ToTile(plain[2][0]) };
                    foreach (var c in cells)
                    {
                        int k = w.grid.Idx(r.ox + (int)c.x, r.oy + (int)c.y);
                        s.cells.Add(k);
                        s.off.Add(w.grid.tile[k]);
                    }
                    w.swaps.Add(s);
                    break;
                }
                default:
                { // @button 1 step1, @label ! l1 "text", @tickle $ t1 ...
                    if (plain.Count == 0 || plain[0].Length != 1)
                        throw new FormatException(r.name + ": expected a one-character mark after @" + t[0]);
                    var e = new Ent
                    {
                        kind = t[0],
                        room = r,
                        pos = Mark(r, plain[0][0]),
                        id = plain.Count > 1 ? plain[1] : "",
                        text = plain.Count > 2 ? plain[2] : "",
                    };
                    foreach (var p in kv)
                        e.kv[p.Key] = p.Value;
                    // a thing to buy is a stuffed object two tiles high: you walk past it and you can land on it
                    if (e.kind == "button")
                    {
                        var at = new V2(e.pos.x, e.pos.y - .5f + F("h", ButtonHeight) - Pillow.HalfThick);
                        e.pillow = w.grid.pillows.Count;
                        w.grid.pillows.Add(
                            new Pillow
                            {
                                zone = r.zone,
                                a = at,
                                b = at,
                                width = F("w", 2.4f),
                                speed = 0,
                            }
                        );
                    }
                    w.ents.Add(e);
                    break;
                }
            }
        }
    }
}

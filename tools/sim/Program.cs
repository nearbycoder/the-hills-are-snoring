using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using Hills.Core;

namespace Hills.Sim
{
    static class Program
    {
        public static readonly string Root = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "..", ".."));
        public static string MapDir => Path.Combine(Root, "game", "Assets", "Resources", "Maps");
        const string Help =
            @"sim feel                              measurable feel of the motor
sim check                             promises of the movement that must never break again
sim econ  [--skill 1.15] [--v]         how long act 1 takes a made-up player
sim show  <map.txt>                   map with rulers, marks and warnings
sim solve <map.txt> [options]         fastest route from S through the start strip to the finish.
                                      prints two times: a good person (decides every 0.1 s) and perfect play
sim go    <map.txt> <from> <to> [..]  can you get from one mark to another? marks are single characters, S = spawn, f = finish, in / out = the ways in and out of the hall
                                      add ':name' to pick a room when a character is used twice (e.g. e:hall)
sim replay <map.txt> <demo.txt> [--v]  runs a saved route through the motor, exactly as the game does, and says how long it takes
sim fuzz  [map.txt ..]                presses anything at any time in every course and looks for what must never happen; --people 60 --seconds 120 --kit u,ui --threads 6
sim draw  <map.txt> <out.png> [..]    picture of the map; with --kit it also draws the solved routes with a dot every second
options:
  --kit 0,u,ui,uib,uibr   comma separated ability sets. letters: u underline, i italic, b bold, r second thought, t upside down (replaces u), 0 nothing
  --zone n            only this course       --rise n   goosebump level 0-4
  --crowd n           n Reflexes have learned the best route and keep drawing its underlines
  --quick             skip the perfect-play polish            --max 60   give up after this many seconds of play
  --again 8           when every way hangs on a hair, search again up to so many times without those moments
  --cap 160000        how many situations to follow at once   --path     ascii route        --save demo.txt
  --track run.txt     replay only: the run as the guide in the game wants it
  --tags a,b          switch on tagged things                 --flip     the other way round, as in act 2         --v        progress
  --open              with the way out of the hall that has to be bought      --at 152,37   where the room stands
  --world             replay: in all the places where the game puts the course (act 1, act 2 swapped, act 3)";

        static int Main(string[] a)
        {
            string cmd = a.Length > 0 ? a[0] : "help";
            var opt = new Dictionary<string, string>();
            var pos = new List<string>();
            for (int i = 1; i < a.Length; i++)
                if (a[i].StartsWith("--"))
                {
                    string k = a[i].Substring(2);
                    if (i + 1 < a.Length && !a[i + 1].StartsWith("--"))
                        opt[k] = a[++i];
                    else
                        opt[k] = "1";
                }
                else
                    pos.Add(a[i]);
            switch (cmd)
            {
                case "feel":
                    Feel.Report();
                    return 0;
                case "check":
                    return Checks.All();
                case "econ":
                    Balance.Play(opt);
                    return 0;
                case "solve":
                    return Solve(pos, opt);
                case "show":
                    return Show(pos, opt);
                case "go":
                    return Go(pos, opt);
                case "draw":
                    return DrawMap(pos, opt);
                case "replay":
                    return Replay(pos, opt);
                case "fuzz":
                    return Fuzz.All(pos, opt);
                default:
                    Console.WriteLine(Help);
                    return 1;
            }
        }

        public static Kit ParseKit(string s) =>
            Kit.Make(line: s.Contains('u'), lean: s.Contains('i'), bold: s.Contains('b'), rewind: s.Contains('r'), turn: s.Contains('t'));

        public static World Load(string path, bool flip = false, string at = null)
        {
            var l = MapText.Parse(File.ReadAllText(path)).Select(r => flip ? r.Flipped() : r).ToList();
            if (at != null)
            {
                var o = at.Split(',');
                l[0].ox = int.Parse(o[0]);
                l[0].oy = int.Parse(o[1]);
            }
            return MapText.Build(l);
        }

        static string G(Dictionary<string, string> opt, string k, string d) => opt.TryGetValue(k, out var v) ? v : d;

        static World Open(string path, Dictionary<string, string> opt)
        {
            var w = Load(path, opt.ContainsKey("flip"), G(opt, "at", null));
            foreach (var tag in G(opt, "tags", "").Split(',', StringSplitOptions.RemoveEmptyEntries))
                w.SetTag(tag, true);
            for (int z = 0; z < w.grid.rise.Length; z++)
                w.grid.rise[z] = int.Parse(G(opt, "rise", "0"));
            if (opt.ContainsKey("open"))
                WayOut(w, opt.ContainsKey("flip"));
            return w;
        }

        /// <summary>What the game does to the border of a hall when its way out has been bought (Main.Opening).</summary>
        static void WayOut(World w, bool flip)
        {
            var r = w.rooms[0];
            var g = w.grid;
            int street = r.oy + int.Parse(r.Prop("street", "3")),
                dir = flip ? -1 : 1,
                x = flip ? r.ox : r.ox + r.w - 1;
            bool Walled(int c) => g.tile[g.Idx(c, street)] == Tile.Solid && g.tile[g.Idx(c, street + 1)] == Tile.Solid;
            for (int i = 0; i < 4; i++)
            for (int y = street; y < street + 3; y++)
            {
                int k = g.Idx(x - dir * i, y);
                if (g.tile[k] == Tile.Solid && (i == 0 || Walled(x - dir * i)))
                    g.tile[k] = Tile.Air;
            }
            g.Touch();
        }

        /// <summary>Where a course of the game stands in the three acts, laid out as Main.LoadWorld does it: one hall after the other, in the second act swapped and from the last to the first.</summary>
        static List<Solver.Place> Places(string path, Dictionary<string, string> opt)
        {
            var o = new List<Solver.Place>();
            string dir = Path.GetDirectoryName(Path.GetFullPath(path)),
                me = Path.GetFileNameWithoutExtension(path);
            if (
                opt.ContainsKey("at")
                || opt.ContainsKey("flip")
                || opt.ContainsKey("far")
                || me.Length != 3
                || me[0] != 'r'
                || !int.TryParse(me.Substring(1), out int z)
            )
                return o;
            for (int act = 1; act <= 3; act++)
            {
                int last = act * 5,
                    x = 2;
                bool flip = act == 2;
                for (int i = 0; i < last; i++)
                {
                    int n = flip ? last - i : i + 1;
                    string file = Path.Combine(dir, "r" + n.ToString("00") + ".txt");
                    if (!File.Exists(file))
                        continue;
                    var r = MapText.Parse(File.ReadAllText(file))[0];
                    if (n == z)
                    {
                        int oy = 40 - int.Parse(r.Prop("street", "3"));
                        var q = new Dictionary<string, string>(opt) { ["at"] = x + "," + oy };
                        if (flip)
                            q["flip"] = "1";
                        o.Add(
                            new Solver.Place
                            {
                                w = Open(path, q),
                                ox = x,
                                oy = oy,
                                width = r.w,
                                flip = flip,
                                name = "act " + act,
                            }
                        );
                        break;
                    }
                    x += r.w;
                }
            }
            return o;
        }

        static List<Solver.Place> places = new List<Solver.Place>();

        static Solver Make(World w, string kit, Dictionary<string, string> opt) =>
            new Solver(w, ParseKit(kit))
            {
                places = places,
                Cap = int.Parse(G(opt, "cap", "160000")),
                Again = int.Parse(G(opt, "again", "0")),
                MaxTime = float.Parse(G(opt, "max", "60")),
                Quiet = !opt.ContainsKey("v"),
                Fine = !opt.ContainsKey("quick"),
            };

        /// <summary>Solve, then let a crowd learn that route and solve again on top of its underlines, until it stops getting faster.</summary>
        static Solver.Result SolveZone(World w, string k, Dictionary<string, string> opt, int zone)
        {
            w.grid.SetLines(null);
            var r = Make(w, k, opt).Run(zone);
            int crowd = int.Parse(G(opt, "crowd", "0"));
            for (int i = 0; i < 4 && crowd > 0 && r.ok && r.lines.Count > 0; i++)
            {
                w.grid.SetLines(r.lines.Select(l => new Line(l.x, l.y, l.at, r.time / crowd)).ToList());
                var b = Make(w, k, opt).Run(zone);
                if (!b.ok || b.time > r.time - .03f)
                    break;
                Console.WriteLine($"    with {crowd} Reflexes underlining: {b.human:F2} / {b.time:F2}");
                r = b;
            }
            return r;
        }

        static int Show(List<string> pos, Dictionary<string, string> opt)
        {
            foreach (var r in MapText.Parse(File.ReadAllText(pos[0])))
            {
                Console.WriteLine($"{r.name}  zone {r.zone}  {r.w}x{r.h} at {r.ox},{r.oy}");
                Ruler(r.w);
                for (int y = r.h - 1; y >= 0; y--)
                    Console.WriteLine($"{y, 3} {r.rows[r.h - 1 - y]}");
                Ruler(r.w);
                foreach (var m in r.marks)
                    Console.WriteLine($"   mark {m.Key}: {string.Join(" ", m.Value)}");
                var raw = File.ReadAllLines(pos[0]);
                if (r.rows.Any(x => x.Length != r.w))
                    Console.WriteLine("   WARNING: rows differ in length");
            }
            Load(pos[0]);
            return 0;
        }

        static void Ruler(int w)
        {
            var t = new StringBuilder("    ");
            var o = new StringBuilder("    ");
            for (int x = 0; x < w; x++)
            {
                t.Append(x % 10 == 0 ? (char)('0' + x / 10 % 10) : ' ');
                o.Append((char)('0' + x % 10));
            }
            Console.WriteLine(t);
            Console.WriteLine(o);
        }

        static int Solve(List<string> pos, Dictionary<string, string> opt)
        {
            var w = Open(pos[0], opt);
            places = Places(pos[0], opt);
            int bad = 0;
            int only = int.Parse(G(opt, "zone", "0"));
            foreach (var run in w.runs.Where(r => r != null && (only == 0 || r.zone == only)))
            {
                if (!run.Valid)
                {
                    Console.WriteLine(
                        $"zone {run.zone}: missing {(run.hasSpawn ? "" : "S ")}{(run.hasStart ? "" : "s ")}{(run.hasFinish ? "" : "f")}"
                    );
                    bad++;
                    continue;
                }
                foreach (string k in G(opt, "kit", "0").Split(','))
                {
                    var sw = Stopwatch.StartNew();
                    var r = SolveZone(w, k, opt, run.zone);
                    Console.WriteLine(
                        $"zone {run.zone} '{run.title}' kit={k} rise={G(opt, "rise", "0")}: "
                            + (
                                r.ok
                                    ? $"good {r.human:F2}s  perfect {r.time:F2}s{(r.shaky ? "  (on a knife's edge)" : "")}"
                                    : $"NO ROUTE (nearest {r.closest:F2}s away at room-local {r.closestAt.x - run.bounds.x0:F1},{r.closestAt.y - run.bounds.y0:F1})"
                            )
                            + $"   [{r.states / 1000}k situations, {sw.Elapsed.TotalSeconds:F1}s]"
                    );
                    if (!r.ok)
                        bad++;
                    if (opt.ContainsKey("path") && r.ok)
                        DrawPath(run.room, r);
                    if (opt.TryGetValue("save", out var f) && r.ok)
                    {
                        File.WriteAllText(f, Demo(run.zone, k, r));
                        File.WriteAllLines(f + ".way", r.path.Select(p => FormattableString.Invariant($"{p.x:F3} {p.y:F3}")));
                    }
                }
            }
            return bad == 0 ? 0 : 2;
        }

        static V2 Find(World w, string m, bool flip = false)
        {
            if (m == "out" || m == "in")
            {
                var r0 = w.rooms[0];
                int sy = int.Parse(r0.Prop("street", "3"));
                return new V2(r0.ox + ((m == "out") != flip ? r0.w - .5f : .5f), r0.oy + sy + Tuning.Default.hh + .001f);
            }
            string room = null;
            int c = m.IndexOf(':');
            if (c > 0)
            {
                room = m.Substring(c + 1);
                m = m.Substring(0, c);
            }
            foreach (var r in w.rooms)
            {
                if (room != null && r.name != room)
                    continue;
                if (r.marks.TryGetValue(m[0], out var l))
                    return new V2(l[0].x + r.ox, l[0].y - .5f + Tuning.Default.hh + r.oy + .001f);
                for (int y = 0; y < r.h; y++)
                for (int x = 0; x < r.w; x++)
                    if (r.Cell(x, y) == m[0])
                        return new V2(x + .5f + r.ox, y + Tuning.Default.hh + r.oy + .001f);
            }
            throw new Exception("mark " + m + " not found");
        }

        static int Go(List<string> pos, Dictionary<string, string> opt)
        {
            var w = Open(pos[0], opt);
            places = Places(pos[0], opt);
            bool flip = opt.ContainsKey("flip");
            V2 a = Find(w, pos[1], flip),
                b = Find(w, pos[2], flip);
            int bad = 0;
            int zone = 0;
            {
                int x = (int)a.x,
                    y = (int)a.y;
                if (w.grid.In(x, y))
                    zone = w.grid.zone[w.grid.Idx(x, y)];
            }
            foreach (string k in G(opt, "kit", "0").Split(','))
            {
                var r = Make(w, k, opt)
                    .Go(a, new Rect2(MathF.Floor(b.x), MathF.Floor(b.y), MathF.Floor(b.x) + 1, MathF.Floor(b.y) + 1), zone);
                Console.WriteLine(
                    $"go {pos[1]} -> {pos[2]} kit={k} rise={G(opt, "rise", "0")}: "
                        + (
                            r.ok
                                ? $"OK {r.human:F2}s{(r.shaky ? "  (on a knife's edge)" : "")}"
                                : $"NO ROUTE (nearest {r.closest:F2}s away at {r.closestAt})"
                        )
                );
                if (!r.ok)
                    bad++;
                if (opt.ContainsKey("path") && r.ok)
                    foreach (var rm in w.rooms)
                        DrawPath(rm, r);
                if (opt.TryGetValue("save", out var f) && r.ok)
                    File.WriteAllText(f, Demo(zone, k, r));
            }
            return bad == 0 ? 0 : 2;
        }

        /// <summary>The same buttons once more, from the spawn, step by step: the proof that the game and the solver live in the same world.</summary>
        static int Replay(List<string> pos, Dictionary<string, string> opt)
        {
            if (opt.Remove("world"))
            { // in all the places where the game puts this course
                int ok = 0;
                var all = Places(pos[0], opt);
                foreach (var p in all)
                {
                    var o = new Dictionary<string, string>(opt) { ["at"] = p.ox + "," + p.oy };
                    if (p.flip)
                        o["flip"] = "1";
                    Console.Write(p.name + ": ");
                    if (Replay(pos, o) == 0)
                        ok++;
                }
                Console.WriteLine($"holds {ok} of {all.Count}");
                return ok == all.Count ? 0 : 2;
            }
            var w = Open(pos[0], opt);
            var lines = File.ReadAllLines(pos[1]);
            var head = lines[0].Split(' ');
            int zone = int.Parse(head[1]);
            var kit = ParseKit(head[3]);
            var run = w.runs[zone];
            var s = MotorState.At(run.spawn);
            var past = new Checks.Ring();
            bool armed = false,
                running = false;
            float t = 0,
                best = -1;
            int n = 0,
                off = 0;
            var way =
                File.Exists(pos[1] + ".way") && !opt.ContainsKey("at")
                    ? File.ReadAllLines(pos[1] + ".way")
                        .Select(l => l.Split(' '))
                        .Select(l => new V2(
                            float.Parse(l[0], System.Globalization.CultureInfo.InvariantCulture),
                            float.Parse(l[1], System.Globalization.CultureInfo.InvariantCulture)
                        ))
                        .ToArray()
                    : null;
            int legs = lines.Skip(1).Count(l => l.Split(' ').Length == 5),
                leg = 0;
            var tape = opt.ContainsKey("track") ? new Tape(run.room) : null;
            float far = float.Parse(G(opt, "far", "0")); // places rounded as they are that far out in the world
            s.pos.x += float.Parse(G(opt, "off", "0"), System.Globalization.CultureInfo.InvariantCulture);
            foreach (var line in lines.Skip(1))
            {
                var q = line.Split(' ');
                if (q.Length != 5)
                    continue;
                int j = int.Parse(q[2]),
                    steps = int.Parse(q[4]);
                for (int u = 0; u < steps && best < 0; u++, n++)
                {
                    if (opt.ContainsKey("v") && n % 12 == 0)
                        Console.WriteLine(FormattableString.Invariant($"{n * Motor.Dt:F1} {s.pos} v {s.vel} {running}"));
                    if (s.mode != Mode.Rewind)
                        past.Put(s.pos);
                    Motor.Step(
                        ref s,
                        new MotorInput
                        {
                            x = (sbyte)(sbyte.Parse(q[0]) * (opt.ContainsKey("flip") ? -1 : 1)),
                            y = sbyte.Parse(q[1]),
                            jump = j == 1 || j == 2 && u > 0,
                            lean = q[3][0] == '1' && u < 3,
                            bold = q[3][1] == '1' && u < 3,
                            rewind = q[3][2] == '1' && u < 3,
                        },
                        kit,
                        w.grid,
                        past,
                        Tuning.Default
                    );
                    if (far > 0)
                    {
                        s.pos.x = (s.pos.x + far) - far;
                        s.pos.y = (s.pos.y + 40f) - 40f;
                    }
                    var g = Tuning.Default;
                    bool Over(Rect2 r) =>
                        r.Overlaps(s.pos.x - g.hw, s.pos.y - g.hh, s.pos.x + g.hw, s.pos.y - g.hh + (s.low ? g.lowH : 2 * g.hh));
                    bool on = Over(run.start);
                    if (on)
                    {
                        armed = true;
                        running = false;
                        s.ResetCourse();
                    }
                    else if (armed)
                    {
                        armed = false;
                        if (run.Entered(s.pos))
                        {
                            running = true;
                            t = 0;
                            tape?.Clear();
                            if (s.lineT > 0)
                                tape?.Own(s, s.lineT - g.lineTime);
                        }
                    }
                    if (running)
                    {
                        t += Motor.Dt;
                        tape?.Put(s, t);
                        if (Over(run.finish))
                            best = t;
                    }
                }
                leg++;
                int wi = way == null ? -1 : leg - 1 - (legs - way.Length);
                if (wi >= 0 && wi < way.Length && best < 0 && (way[wi] - s.pos).Length > .02f && off++ < 3)
                    Console.WriteLine(
                        FormattableString.Invariant(
                            $"  apart after {n * Motor.Dt:F2}s: solver {way[wi]}, here {s.pos}, {line}, {s.mode} {s.footing}"
                        )
                    );
            }
            if (tape != null && best > 0)
                File.WriteAllText(
                    opt["track"],
                    FormattableString.Invariant(
                        $"{zone} {(head[3] == "0" ? "-" : head[3])} {G(opt, "rise", "0")} {best:F3} {tape.Pack(best)}\n"
                    )
                );
            Console.WriteLine(
                best < 0
                    ? $"zone {zone}: does NOT finish, ends at {s.pos}"
                    : FormattableString.Invariant($"zone {zone}: {best:F3}s, the solver says {head[5]}")
            );
            return best < 0 ? 2 : 0;
        }

        static int DrawMap(List<string> pos, Dictionary<string, string> opt)
        {
            var w = Open(pos[0], opt);
            var routes = new List<(string, Solver.Result)>();
            int only = int.Parse(G(opt, "zone", "0"));
            if (opt.ContainsKey("kit"))
                foreach (var run in w.runs.Where(r => r != null && r.Valid && (only == 0 || r.zone == only)))
                foreach (var k in opt["kit"].Split(','))
                {
                    var r = SolveZone(w, k, opt, run.zone);
                    routes.Add((k, r));
                    Console.WriteLine($"zone {run.zone} kit={k}: " + (r.ok ? $"good {r.human:F2}s perfect {r.time:F2}s" : "no route"));
                }
            Draw.World(w, pos[1], new Rect2(0, 0, w.grid.W, w.grid.H), routes);
            Console.WriteLine("wrote " + Path.GetFullPath(pos[1]));
            return 0;
        }

        static void DrawPath(Room rm, Solver.Result r)
        {
            var c = rm.rows.Select(x => x.ToCharArray()).ToArray();
            const string m = "0123456789abcdefghijklmnopqrstuvwxyz";
            int i = 0;
            bool any = false;
            foreach (var p in r.path)
            {
                int x = (int)(p.x - rm.ox),
                    y = rm.h - 1 - (int)(p.y - rm.oy);
                if (p.x >= rm.ox && y >= 0 && y < rm.h && x >= 0 && x < rm.w)
                {
                    any = true;
                    if (c[y][x] == '.' || c[y][x] == ' ')
                        c[y][x] = m[(int)(i * r.step / .5f) % 36];
                }
                i++;
            }
            if (!any)
                return;
            Ruler(rm.w);
            for (int y = 0; y < rm.h; y++)
                Console.WriteLine($"{rm.h - 1 - y, 3} " + new string(c[y]));
            Console.WriteLine("    (digits/letters on the path advance every 0.5 s)");
        }

        /// <summary>A run as the game keeps it (Track.Pack): where Oi was, sixty times a second, seen from the lower left corner of the room, and where it drew its lines.</summary>
        sealed class Tape
        {
            readonly Room room;
            readonly List<(short x, short y, byte b)> l = new();
            readonly List<(float x, float y, float t)> lines = new();
            int half;

            public Tape(Room room) => this.room = room;

            public void Clear()
            {
                l.Clear();
                lines.Clear();
                half = 0;
            }

            public void Own(in MotorState s, float t) => lines.Add((s.line.x - room.ox, s.line.y - room.oy, t));

            public void Put(in MotorState s, float t)
            {
                if ((s.ev & Ev.Line) != 0)
                    Own(s, t);
                if ((half++ & 1) != 0)
                    return;
                int b =
                    (s.facing > 0 ? 1 : 0)
                    | (s.low ? 2 : 0)
                    | (s.mode == Mode.Slam ? 4 : 0)
                    | (s.inv ? 8 : 0)
                    | (s.Grounded ? 0 : 16)
                    | (s.mode == Mode.Dead ? 32 : 0)
                    | (s.mode == Mode.Nerve || s.mode == Mode.Rewind ? 64 : 0);
                l.Add(((short)MathF.Round((s.pos.x - room.ox) * 128), (short)MathF.Round((s.pos.y - room.oy) * 128), (byte)b));
            }

            public string Pack(float time)
            {
                var m = new MemoryStream();
                var w = new BinaryWriter(m);
                w.Write((byte)1);
                w.Write(time);
                w.Write(l.Count);
                short px = 0,
                    py = 0;
                foreach (var (x, y, b) in l)
                {
                    int dx = x - px,
                        dy = y - py;
                    bool far = dx < -127 || dx > 127 || dy < -127 || dy > 127;
                    w.Write((byte)(b | (far ? 128 : 0)));
                    if (far)
                    {
                        w.Write(x);
                        w.Write(y);
                    }
                    else
                    {
                        w.Write((sbyte)dx);
                        w.Write((sbyte)dy);
                    }
                    px = x;
                    py = y;
                }
                w.Write((byte)Math.Min(255, lines.Count));
                foreach (var (x, y, t) in lines.Take(255))
                {
                    w.Write(x);
                    w.Write(y);
                    w.Write(t);
                }
                w.Flush();
                return Convert.ToBase64String(m.ToArray());
            }
        }

        static string Demo(int zone, string kit, Solver.Result r)
        {
            var b = new StringBuilder();
            b.Append(FormattableString.Invariant($"zone {zone} kit {kit} time {r.time:F3}\n"));
            foreach (var (a, dt) in r.acts)
                b.Append(
                    FormattableString.Invariant(
                        $"{a.x} {a.y} {a.jump} {(a.lean ? 1 : 0)}{(a.bold ? 1 : 0)}{(a.rewind ? 1 : 0)} {(int)MathF.Round(dt / Motor.Dt)}\n"
                    )
                );
            return b.ToString();
        }
    }
}

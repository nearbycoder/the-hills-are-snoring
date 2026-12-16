using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Hills.Core;

namespace Hills.Sim
{
    /// <summary>Somebody who presses anything at any time, in every course, with every set of abilities. Looks for what must never happen: Oi inside the cloth, outside of the world, or stuck for good.</summary>
    static class Fuzz
    {
        static bool Inside(World w, in MotorState s)
        {
            var t = Tuning.Default;
            const float E = .004f;
            float h = s.low ? t.lowH : 2 * t.hh;
            float lo = s.inv ? s.pos.y + t.hh - h : s.pos.y - t.hh;
            int x0 = (int)MathF.Floor(s.pos.x - t.hw + E),
                x1 = (int)MathF.Floor(s.pos.x + t.hw - E),
                y0 = (int)MathF.Floor(lo + E),
                y1 = (int)MathF.Floor(lo + h - E);
            for (int y = y0; y <= y1; y++)
            for (int x = x0; x <= x1; x++)
            {
                var q = w.grid.At(x, y);
                if ((q == Tile.Solid || q == Tile.Satin || w.grid.IsRisen(x, y)) && x >= 0 && x < w.grid.W)
                    return true;
            }
            return false;
        }

        /// <summary>Every place with room for a standing Oi and firm ground under it that hangs together with the spawn.</summary>
        static List<(int x, int y)> Reach(World w)
        {
            var l = new List<(int, int)>();
            var run = w.runs.FirstOrDefault(r => r != null && r.Valid);
            if (run == null)
                return l;
            var g = w.grid;
            var seen = new HashSet<(int, int)>();
            var q = new Queue<(int, int)>();
            var at = ((int)run.spawn.x, (int)run.spawn.y);
            q.Enqueue(at);
            seen.Add(at);
            bool Free(int x, int y)
            {
                var t = g.At(x, y);
                return t != Tile.Solid
                    && t != Tile.Satin
                    && x >= run.room.ox
                    && x < run.room.ox + run.room.w
                    && y >= run.room.oy
                    && y < run.room.oy + run.room.h;
            }
            bool Air(int x, int y) => g.At(x, y) == Tile.Air;
            while (q.Count > 0)
            {
                var (x, y) = q.Dequeue();
                if (Air(x, y) && Air(x, y + 1) && g.At(x, y - 1) == Tile.Solid)
                    l.Add((x, y));
                foreach (var (a, b) in new[] { (1, 0), (-1, 0), (0, 1), (0, -1) })
                    if (Free(x + a, y + b) && seen.Add((x + a, y + b)))
                        q.Enqueue((x + a, y + b));
            }
            return l;
        }

        public static int All(List<string> pos, Dictionary<string, string> opt)
        {
            var files = pos.Count > 0 ? pos : Directory.GetFiles(Program.MapDir, "*.txt").OrderBy(f => f).ToList();
            int people = int.Parse(opt.GetValueOrDefault("people", "60"));
            float seconds = float.Parse(opt.GetValueOrDefault("seconds", "120"), CultureInfo.InvariantCulture);
            int bad = 0,
                only = int.Parse(opt.GetValueOrDefault("only", "-1"));
            float from = float.Parse(opt.GetValueOrDefault("from", "1e9"), CultureInfo.InvariantCulture),
                to = float.Parse(opt.GetValueOrDefault("to", "1e9"), CultureInfo.InvariantCulture);
            string[] kits = (opt.GetValueOrDefault("kit") ?? "0,u,ui,uib,uibr,ibrt").Split(',');
            foreach (var f in files)
            {
                var open = Reach(Program.Load(f));
                int inside = 0,
                    gone = 0,
                    stuck = 0,
                    nerves = 0,
                    deaths = 0;
                string first = null;
                var gate = new object();
                Parallel.For(
                    0,
                    people * kits.Length,
                    new ParallelOptions { MaxDegreeOfParallelism = int.Parse(opt.GetValueOrDefault("threads", "6")) },
                    n =>
                    {
                        if (only >= 0 && n != only)
                            return;
                        var w = Program.Load(f);
                        string kit = kits[n % kits.Length];
                        int rise = n / kits.Length % 4;
                        for (int z = 0; z < w.grid.rise.Length; z++)
                            w.grid.rise[z] = rise;
                        var run = w.runs.FirstOrDefault(r => r != null && r.Valid);
                        if (run == null)
                            return;
                        var rnd = new Random(n * 7919 + 17);
                        var s = MotorState.At(run.spawn);
                        var past = new Checks.Ring();
                        var now = new MotorInput();
                        int hold = 0,
                            still = 0;
                        V2 last = s.pos;
                        var log = new List<string>();
                        bool was = false;
                        for (int i = 0; i < seconds / Motor.Dt; i++)
                        {
                            if (hold-- <= 0)
                            {
                                hold = rnd.Next(4, 30);
                                now = new MotorInput
                                {
                                    x = (sbyte)(
                                        rnd.Next(5) == 0 ? 0
                                        : rnd.Next(3) > 0 ? 1
                                        : -1
                                    ),
                                    y = (sbyte)(rnd.Next(5) == 0 ? -1 : 0),
                                    jump = rnd.Next(3) > 0,
                                    lean = rnd.Next(6) == 0,
                                    bold = rnd.Next(7) == 0,
                                    rewind = rnd.Next(50) == 0,
                                };
                            }
                            if (i % 2400 == 1200 && rnd.Next(2) == 0)
                            {
                                int tries = 0;
                                do
                                {
                                    var c = open[rnd.Next(open.Count)];
                                    s = MotorState.At(new V2(c.x + .5f, c.y + .6f));
                                } while (Inside(w, s) && tries++ < 50);
                                past = new Checks.Ring();
                                was = false;
                            } // put down somewhere else, so that the far corners get their share
                            if (s.mode != Mode.Rewind)
                                past.Put(s.pos);
                            var b4 = s;
                            Motor.Step(ref s, now, Program.ParseKit(kit), w.grid, past, Tuning.Default);
                            if (only >= 0 && i * Motor.Dt >= from && i * Motor.Dt <= to)
                                Console.WriteLine(
                                    FormattableString.Invariant(
                                        $"{i * Motor.Dt:F3} {s.pos} v {s.vel} {s.mode} {s.footing} low {s.low} inv {s.inv} f {s.facing} ev {s.ev}  keys {now.x} {now.y} {(now.jump ? "J" : "-")}{(now.lean ? "L" : "-")}{(now.bold ? "B" : "-")}{(now.rewind ? "R" : "-")}"
                                    )
                                );
                            if ((s.ev & Ev.NerveIn) != 0)
                                Interlocked.Increment(ref nerves);
                            if ((s.ev & Ev.Death) != 0)
                                Interlocked.Increment(ref deaths);
                            if (
                                float.IsNaN(s.pos.x)
                                || s.pos.x < run.room.ox - 3
                                || s.pos.x > run.room.ox + run.room.w + 3
                                || s.pos.y > run.room.oy + run.room.h + 30
                            )
                            {
                                Interlocked.Increment(ref gone);
                                lock (gate)
                                    first ??= FormattableString.Invariant(
                                        $"gone: kit {kit} rise {rise} person {n} after {i * Motor.Dt:F2}s at {s.pos}, before {b4.pos}"
                                    );
                                s = MotorState.At(run.spawn);
                                past = new Checks.Ring();
                            }
                            bool now_ = s.mode != Mode.Dead && s.mode != Mode.Rewind && s.mode != Mode.Nerve && Inside(w, s);
                            if (now_ && !was)
                            {
                                Interlocked.Increment(ref inside);
                                lock (gate)
                                    first ??= FormattableString.Invariant(
                                        $"inside: kit {kit} rise {rise} person {n} after {i * Motor.Dt:F2}s at {s.pos} {s.mode} {s.footing} low {s.low} inv {s.inv} ev {s.ev} rep {s.ev}, before {b4.pos} {b4.mode} {b4.footing} low {b4.low} v {b4.vel}"
                                    );
                            }
                            was = now_;
                            if ((s.pos - last).Length > .6f)
                            {
                                last = s.pos;
                                still = 0;
                            }
                            else if (++still == 120 * 25)
                            {
                                Interlocked.Increment(ref stuck);
                                lock (gate)
                                    first ??= FormattableString.Invariant(
                                        $"stuck: kit {kit} rise {rise} person {n} after {i * Motor.Dt:F1}s at {s.pos} {s.mode} low {s.low} inv {s.inv}"
                                    );
                                s = MotorState.At(run.spawn);
                                past = new Checks.Ring();
                                still = 0;
                            }
                        }
                    }
                );
                bool ok = inside + gone + stuck == 0;
                if (!ok)
                    bad++;
                Console.WriteLine(
                    $"{(ok ? "ok    " : "WRONG ")}{Path.GetFileName(f)}: {people * kits.Length * seconds / 60:F0} minutes of play, {deaths} pricks, {nerves} rides, inside the cloth {inside}, out of the world {gone}, stuck {stuck}{(first == null ? "" : "\n        " + first)}"
                );
            }
            return bad == 0 ? 0 : 1;
        }
    }
}

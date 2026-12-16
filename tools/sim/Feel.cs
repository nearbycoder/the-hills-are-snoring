using System;
using Hills.Core;

namespace Hills.Sim
{
    /// <summary>Prints the measurable feel of the motor: heights, distances, times.</summary>
    static class Feel
    {
        static Grid Flat(int w = 400, int h = 60)
        {
            var g = new Grid(w, h);
            for (int x = 0; x < w; x++)
            for (int y = 0; y < 5; y++)
                g.tile[g.Idx(x, y)] = Tile.Solid;
            return g;
        }

        delegate MotorInput Pilot(int n, in MotorState s);

        static MotorState Run(Grid g, Kit k, V2 at, int steps, Pilot p, Action<int, MotorState> see = null)
        {
            var t = Tuning.Default;
            var s = MotorState.At(at);
            for (int n = 0; n < steps; n++)
            {
                var i = p(n, s);
                Motor.Step(ref s, i, k, g, null, t);
                see?.Invoke(n, s);
            }
            return s;
        }

        public static void Report()
        {
            var t = Tuning.Default;
            var g = Flat();
            float y0 = 5 + t.hh;
            var at = new V2(20, y0 + .01f);
            float top = 0,
                air = 0;
            int hold = 1000;
            void Hop(int h)
            {
                hold = h;
                top = 0;
                air = 0;
                bool flew = false,
                    done = false;
                Run(
                    g,
                    Kit.None,
                    at,
                    240,
                    (int n, in MotorState s) => new MotorInput { jump = n >= 10 && n < 10 + hold },
                    (n, s) =>
                    {
                        if (!s.Grounded && !done)
                        {
                            flew = true;
                            air += Motor.Dt;
                            top = Math.Max(top, s.pos.y - y0);
                        }
                        else if (flew && n > 12)
                            done = true;
                    }
                );
            }
            Hop(1000);
            Console.WriteLine($"full jump       height {top:F2} tiles, air {air:F3}s");
            Hop(1);
            Console.WriteLine($"tap jump        height {top:F2} tiles, air {air:F3}s");
            Hop(12);
            Console.WriteLine($"0.1s jump       height {top:F2} tiles, air {air:F3}s");
            var lines = Kit.Make(line: true);
            var it = Kit.Make(line: true, lean: true);
            var all = Kit.Make(line: true, lean: true, bold: true);
            // how wide a gap can be crossed: run off an edge and land at the same height
            float Gap(Kit k, Func<int, MotorState, MotorInput> f)
            {
                float best = 0;
                for (int gap = 4; gap < 34; gap++)
                {
                    var h = new Grid(400, 60);
                    for (int x = 0; x < 400; x++)
                        if (x < 60 || x >= 60 + gap)
                            for (int y = 0; y < 20; y++)
                                h.tile[h.Idx(x, y)] = Tile.Solid;
                    var s = MotorState.At(new V2(44, 20 + t.hh + .01f));
                    bool ok = false;
                    for (int n = 0; n < 900; n++)
                    {
                        Motor.Step(ref s, f(n, s), k, h, null, t);
                        if (s.mode == Mode.Dead)
                            break;
                        if (s.pos.x > 60 + gap && s.Grounded && s.footing == Footing.Firm)
                        {
                            ok = true;
                            break;
                        }
                    }
                    if (ok)
                        best = gap;
                }
                return best;
            }
            bool Edge(MotorState s) => s.pos.x > 59.6f;
            Console.WriteLine($"run jump        gap {Gap(Kit.None, (n, s) => new MotorInput { x = 1, jump = Edge(s) })}");
            Console.WriteLine(
                $"jump underline  gap {Gap(lines, (n, s) => new MotorInput { x = 1, jump = s.Grounded ? Edge(s) && !s.jumpHeld : s.vel.y > 0 || s.lineReady && s.vel.y < -9 })}"
            );
            Console.WriteLine(
                $"lean jump       gap {Gap(it, (n, s) => new MotorInput { x = 1, lean = s.pos.x > 57, jump = s.mode == Mode.Lean && Edge(s) || s.rising } )}"
            );
            Console.WriteLine(
                $"jump dive       gap {Gap(it, (n, s) => new MotorInput { x = 1, lean = !s.Grounded && s.vel.y < 0 && s.vel.y > -6, jump = Edge(s) && (s.Grounded || s.rising) } )}"
            );
            Console.WriteLine(
                $"lean jump+line  gap {Gap(it, (n, s) => new MotorInput { x = 1, lean = s.pos.x > 57 && s.pos.x < 59, jump = s.Grounded ? Edge(s) && !s.jumpHeld : s.rising || s.lineReady && s.vel.y < -9 } )}"
            );
            float reach = 0;
            Run(
                g,
                lines,
                at,
                300,
                (int n, in MotorState s) =>
                    new MotorInput { jump = s.Grounded ? n >= 10 && !s.jumpHeld : s.rising || s.lineReady && s.vel.y < -.5f },
                (n, s) => reach = Math.Max(reach, s.pos.y - y0)
            );
            Console.WriteLine($"jump underline  height {reach:F2}");
            foreach (float drop in new[] { 0f, 3f, 6f, 10f })
            { // a slam from the top of a jump taken on a ledge this much higher
                var h = Flat();
                for (int x = 0; x < 24; x++)
                for (int y = 5; y < 5 + (int)drop; y++)
                    h.tile[h.Idx(x, y)] = Tile.Solid;
                float up = 0;
                bool hit = false;
                float land = 0;
                Run(
                    h,
                    all,
                    new V2(22, y0 + drop + .01f),
                    600,
                    (int n, in MotorState s) =>
                        new MotorInput
                        {
                            x = (sbyte)(n > 5 && !hit ? 1 : 0),
                            jump = s.pos.x > 23.2f && !hit,
                            bold = s.pos.x > 24.8f && s.vel.y < 0 && !hit,
                        },
                    (n, s) =>
                    {
                        if ((s.ev & Ev.SlamHit) != 0)
                        {
                            hit = true;
                            land = s.pos.y;
                        }
                        if (hit)
                            up = Math.Max(up, s.pos.y - land);
                    }
                );
                Console.WriteLine($"bold from +{drop:F0}    bounce {up:F2} high");
            }
            float tr = 0;
            Run(
                g,
                Kit.None,
                at,
                300,
                (int n, in MotorState s) => new MotorInput { x = 1 },
                (n, s) =>
                {
                    if (tr == 0 && s.vel.x >= t.run * .99f)
                        tr = n * Motor.Dt;
                }
            );
            Console.WriteLine($"0 to run        {tr:F3}s");
            float stop = 0;
            float x1 = 0;
            Run(
                g,
                Kit.None,
                at,
                300,
                (int n, in MotorState s) => new MotorInput { x = (sbyte)(n < 60 ? 1 : 0) },
                (n, s) =>
                {
                    if (n == 60)
                        x1 = s.pos.x;
                    if (stop == 0 && n > 60 && s.vel.x == 0)
                    {
                        stop = s.pos.x - x1;
                    }
                }
            );
            Console.WriteLine($"stopping takes  {stop:F2} tiles");
            float far = 0,
                time = 0;
            Run(
                g,
                it,
                at,
                200,
                (int n, in MotorState s) => new MotorInput { x = 1, lean = n == 60 },
                (n, s) =>
                {
                    if (n == 60)
                        x1 = s.pos.x;
                    if (s.mode == Mode.Lean)
                    {
                        far = s.pos.x - x1;
                        time += Motor.Dt;
                    }
                }
            );
            Console.WriteLine($"slide           {far:F2} tiles in {time:F2}s");
            for (int big = 0; big < 2; big++)
            {
                var h = Flat();
                h.tile[h.Idx(30, 5)] = Tile.SpringUp;
                float up = 0;
                Run(
                    h,
                    all,
                    new V2(30.5f, y0 + 4 + .01f),
                    400,
                    (int n, in MotorState s) => new MotorInput { bold = big == 1 && n > 12 },
                    (n, s) =>
                    {
                        if (n > 60)
                            up = Math.Max(up, s.pos.y - y0);
                    }
                );
                Console.WriteLine($"spring{(big == 1 ? " + bold " : "        ")}  height {up:F2}");
            }
        }
    }
}

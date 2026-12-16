using System;
using System.Collections.Generic;
using System.Globalization;
using Hills.Core;

namespace Hills.Sim
{
    /// <summary>Promises of the movement that have been broken before. Each one is a tiny room and a question with a yes or no.</summary>
    static class Checks
    {
        internal sealed class Ring : IPast
        {
            readonly List<V2> l = new List<V2>();

            public void Put(V2 p) => l.Add(p);

            public bool At(float ago, out V2 p)
            {
                int i = l.Count - 1 - (int)MathF.Round(ago / Motor.Dt);
                p = l.Count == 0 ? default : l[Math.Max(0, i)];
                return l.Count > 0;
            }
        }

        static World Room(string map) =>
            MapText.Build(MapText.Parse("@room t\n@title t\n@zone 4\n@at 0 0\n@set street 3\n@map\n" + map.Trim('\n') + "\n@end\n"));

        /// <summary>Runs the motor. press gives the input for a tick, done looks at the state after it.</summary>
        static bool Run(World w, MotorState s, Kit kit, float seconds, Func<int, MotorInput> press, Func<MotorState, bool> done)
        {
            var past = new Ring();
            for (int i = 0; i < seconds / Motor.Dt; i++)
            {
                if (s.mode != Mode.Rewind)
                    past.Put(s.pos);
                Motor.Step(ref s, press(i), kit, w.grid, past, Tuning.Default);
                if (done(s))
                    return true;
            }
            return false;
        }

        static int bad;

        static void Say(string what, int ok, int of)
        {
            if (ok < of)
                bad++;
            Console.WriteLine((ok == of ? "ok    " : "WRONG ") + what + ": " + ok.ToString(CultureInfo.InvariantCulture) + " of " + of);
        }

        public static int All()
        {
            bad = 0;
            string sky = "";
            for (int i = 0; i < 12; i++)
                sky += "#..................#\n";
            const string seam = "#####XXXXXXXXXX#####\n",
                wall = "####################\n";

            // Bold opens a seam from every height, the right way up and upside down
            int hit = 0,
                of = 0;
            for (int n = 0; n < 240; n++)
            {
                var w = Room(wall + sky + seam + sky + "#..S...............#\n" + wall);
                var s = MotorState.At(new V2(10, 15.62f + n * .031f));
                of++;
                if (Run(w, s, Kit.Make(bold: true), 1.5f, i => new MotorInput { bold = i == 0 }, q => (q.ev & Ev.Rip) != 0))
                    hit++;
            }
            Say("Bold rips a seam it is slammed onto", hit, of);
            hit = of = 0;
            for (int n = 0; n < 240; n++)
            {
                var w = Room(wall + sky + seam + sky + "#..S...............#\n" + wall);
                var s = MotorState.At(new V2(10, 12.3f - n * .031f));
                s.inv = true;
                of++;
                if (Run(w, s, Kit.Make(bold: true, turn: true), 1.5f, i => new MotorInput { bold = i == 0 }, q => (q.ev & Ev.Rip) != 0))
                    hit++;
            }
            Say("the same upside down", hit, of);

            // and goes on through it instead of bouncing off
            hit = of = 0;
            for (int n = 0; n < 240; n++)
            {
                var w = Room(wall + sky + seam + sky + "#..S...............#\n" + wall);
                var s = MotorState.At(new V2(10, 15.62f + n * .031f));
                of++;
                if (Run(w, s, Kit.Make(bold: true), 1.5f, i => new MotorInput { bold = i == 0 }, q => q.pos.y < 11))
                    hit++;
            }
            Say("and falls through", hit, of);

            // nothing is so fast that it ends up inside the cloth
            hit = of = 0;
            var rnd = new Random(7);
            for (int n = 0; n < 400; n++)
            {
                var w = Room(wall + sky + "#....####....####..#\n" + sky + "#..S...............#\n" + wall);
                var s = MotorState.At(new V2(2 + (float)rnd.NextDouble() * 16, 2 + (float)rnd.NextDouble() * 10));
                int seed = n;
                var keys = new Random(seed);
                var now = new MotorInput();
                bool inside = false;
                of++;
                Run(
                    w,
                    s,
                    Kit.Make(lean: true, bold: true, rewind: true, turn: (n & 1) == 1, line: (n & 1) == 0),
                    6,
                    i =>
                    {
                        if (i % 9 == 0)
                            now = new MotorInput
                            {
                                x = (sbyte)keys.Next(-1, 2),
                                y = (sbyte)keys.Next(-1, 2),
                                jump = keys.Next(3) > 0,
                                bold = keys.Next(9) == 0,
                                lean = keys.Next(7) == 0,
                                rewind = keys.Next(40) == 0,
                            };
                        return now;
                    },
                    q =>
                    {
                        int x = (int)MathF.Floor(q.pos.x),
                            y = (int)MathF.Floor(q.pos.y);
                        if (q.mode != Mode.Dead && w.grid.At(x, y) == Tile.Solid)
                            inside = true;
                        return inside;
                    }
                );
                if (!inside)
                    hit++;
            }
            Say("random pressing never ends up inside the cloth", hit, of);

            // jump and Italic together are the long leap, whichever key comes a blink earlier
            World Long()
            {
                string air = "";
                for (int i = 0; i < 12; i++)
                    air += "#" + new string('.', 58) + "#\n";
                return Room(new string('#', 60) + "\n" + air + "#..S" + new string('.', 55) + "#\n" + new string('#', 60));
            }
            hit = of = 0;
            for (int late = -8; late <= 5; late++)
            {
                var w = Long();
                var s = MotorState.At(new V2(4, 1.61f));
                int jump = 60 + Math.Max(0, -late),
                    lean = 60 + Math.Max(0, late);
                float x0 = 0,
                    x1 = 0,
                    top = 0;
                of++;
                Run(
                    w,
                    s,
                    Kit.Make(line: true, lean: true),
                    3,
                    i => new MotorInput
                    {
                        x = 1,
                        jump = i >= jump && i < jump + 50,
                        lean = i >= lean && i < lean + 12,
                    },
                    q =>
                    {
                        if ((q.ev & Ev.Jump) != 0)
                            x0 = q.pos.x;
                        top = Math.Max(top, q.pos.y - 1.6f);
                        if (x0 > 0 && q.Grounded && q.mode == Mode.Normal && q.airT == 0 && (q.ev & Ev.Land) != 0)
                        {
                            x1 = q.pos.x;
                            return true;
                        }
                        return false;
                    }
                );
                if (x1 - x0 > 9.5f && top > 2.4f && top < 2.9f)
                    hit++;
                else
                    Console.WriteLine(
                        FormattableString.Invariant($"      Italic {late} steps after the jump: {x1 - x0:F2} far, {top:F2} high")
                    );
            }
            Say("jump and Italic at once are the leap", hit, of);

            // a jump pressed a blink before landing is kept for the landing on everything one can stand on
            hit = of = 0;
            for (int what = 0; what < 3; what++)
            for (int early = 1; early <= 7; early++)
            {
                var w = Long();
                if (what == 1)
                    w.grid.pillows.Add(
                        new Pillow
                        {
                            a = new V2(20, 5),
                            b = new V2(20, 5),
                            width = 3,
                        }
                    );
                if (what == 2)
                    w.grid.SetLines(new List<Line> { new Line(20, 5, 0, .5f) });
                int steps = 0;
                var s = MotorState.At(new V2(20, 10));
                of++;
                Run(
                    w,
                    s,
                    Kit.Make(line: true),
                    3,
                    i => default,
                    q =>
                    {
                        if (q.Grounded)
                            return true;
                        steps++;
                        return false;
                    }
                );
                bool hop = false;
                Run(
                    w,
                    s,
                    Kit.Make(line: true),
                    3,
                    i => new MotorInput { jump = i >= steps - early && i < steps + 20 },
                    q =>
                    {
                        if ((q.ev & Ev.Line) != 0)
                            return true;
                        if ((q.ev & Ev.Jump) != 0)
                            hop = true;
                        return hop;
                    }
                );
                if (hop)
                    hit++;
            }
            Say("a press just before landing waits for the jump", hit, of);

            // whoever stands on a pillow stays on it, however fast it goes
            hit = of = 0;
            foreach (float speed in new[] { .3125f, .625f })
            foreach (float path in new[] { 2f, 3f, 4f })
            {
                var w = Long();
                w.grid.pillows.Add(
                    new Pillow
                    {
                        a = new V2(20, 4),
                        b = new V2(20, 4 + path),
                        width = 3,
                        speed = speed,
                    }
                );
                var s = MotorState.At(new V2(20, 10));
                int off = 0,
                    on = 0;
                of++;
                Run(
                    w,
                    s,
                    Kit.None,
                    12,
                    i => default,
                    q =>
                    {
                        if (q.Grounded)
                            on++;
                        else if (on > 0)
                            off++;
                        return false;
                    }
                );
                if (off == 0 && on > 900)
                    hit++;
                else
                    Console.WriteLine(FormattableString.Invariant($"      {path} tiles at {speed}: {off} steps in the air"));
            }
            Say("nobody loses a moving pillow", hit, of);

            // a line drawn on the start strip is still there behind it
            hit = of = 0;
            {
                var w = Long();
                var s = MotorState.At(new V2(20, 5));
                of++;
                bool held = false;
                Run(
                    w,
                    s,
                    Kit.Make(line: true),
                    1,
                    i => new MotorInput { jump = i == 8 },
                    q =>
                    {
                        if (q.lineT > 0 && q.time > .3f)
                            held = true;
                        return held;
                    }
                );
                var r = s;
                var past = new Ring();
                int on = 0;
                for (int i = 0; i < 60; i++)
                {
                    past.Put(r.pos);
                    Motor.Step(ref r, new MotorInput { jump = i == 8 }, Kit.Make(line: true), w.grid, past, Tuning.Default);
                    if (i < 20)
                        r.ResetCourse();
                    if (i > 20 && r.footing == Footing.Line)
                        on++;
                }
                if (held && on > 30)
                    hit++;
            }
            Say("a line drawn on the start strip stays", hit, of);

            // Second Thought twice in a row never reaches past the start of the run
            hit = of = 0;
            for (int one = 60; one <= 160; one += 20)
            for (int two = one + 60; two <= 270; two += 15)
            {
                var w = Long();
                var s = MotorState.At(new V2(4, 1.61f));
                var past = new Ring();
                bool began = false;
                float min = 99;
                of++;
                for (int i = 0; i < 400; i++)
                {
                    if (s.mode != Mode.Rewind)
                        past.Put(s.pos);
                    Motor.Step(
                        ref s,
                        new MotorInput { x = 1, rewind = i == one + 30 || i == two + 30 },
                        Kit.Make(rewind: true),
                        w.grid,
                        past,
                        Tuning.Default
                    );
                    if (s.pos.x < 6)
                        s.ResetCourse();
                    else
                        began = true;
                    if (began)
                        min = Math.Min(min, s.pos.x);
                    if (s.pos.x > 50)
                        break;
                }
                if (min >= 5.95f)
                    hit++;
            }
            Say("Second Thought stays behind the start", hit, of);
            Console.WriteLine(bad == 0 ? "all promises kept" : bad + " broken");
            return bad == 0 ? 0 : 1;
        }
    }
}

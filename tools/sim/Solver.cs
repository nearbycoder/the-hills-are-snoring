using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Hills.Core;

namespace Hills.Sim
{
    /// <summary>
    /// Finds routes by playing the real motor. First it explores everything that can be reached, in order of time, deciding
    /// every 0.1 s (about what a person does), so "no route" means nobody can do it. Then it polishes the best routes with
    /// finer decisions to find out what perfect play looks like.
    /// </summary>
    sealed class Solver
    {
        public int Sub = 12,
            Cap = 160000,
            FineSub = 6,
            FineBeam = 14000,
            Again = 0;
        public float MaxTime = 60;
        public bool Fine = true,
            Quiet = true;
        readonly World w;
        readonly Grid g;
        readonly Kit kit;
        readonly Tuning t = Tuning.Default;

        public Solver(World w, Kit kit)
        {
            this.w = w;
            g = w.grid;
            this.kit = kit;
        }

        public struct Act
        {
            public sbyte x,
                y;
            public byte jump; // 0 up, 1 down, 2 pressed again
            public bool lean,
                bold,
                rewind;
        }

        public sealed class Result
        {
            public bool ok,
                shaky; // only frame-perfect ways were found
            public float time = 1e9f,
                human = 1e9f,
                step;
            public V2 start,
                closestAt;
            public float closest = 1e9f;
            public long states;
            public List<(Act a, float dt)> acts = new List<(Act, float)>();
            public List<V2> path = new List<V2>();
            public List<MotorState> trace = new List<MotorState>();
            public List<Line> lines = new List<Line>();
        }

        /// <summary>The same course where the game puts it: somewhere far out in the world, in the second act swapped.</summary>
        public sealed class Place
        {
            public World w;
            public int ox,
                oy,
                width;
            public bool flip;
            public string name;

            public V2 Put(V2 p) => new V2(flip ? ox + width - p.x : ox + p.x, oy + p.y);

            public V2 Back(V2 p) => new V2(flip ? ox + width - p.x : p.x - ox, p.y - oy);

            public Rect2 Put(Rect2 r) =>
                flip
                    ? new Rect2(ox + width - r.x1, oy + r.y0, ox + width - r.x0, oy + r.y1)
                    : new Rect2(ox + r.x0, oy + r.y0, ox + r.x1, oy + r.y1);
        }

        public List<Place> places = new List<Place>();

        struct Node
        {
            public MotorState s;
            public int parent,
                rwL,
                rwI;
            public Act a;
            public float doneAt,
                score;
            public ulong key;
            public bool done,
                left;
        }

        struct Hist
        {
            public int parent;
            public Act a;
            public V2 pos;
            public Trail way;
        }

        /// <summary>Where Oi was after every 1/120 s of a step, measured from its beginning, and before which of them the game writes the place down (it does not on the way back in time).</summary>
        [System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential, Size = 50)]
        struct Trail
        {
            short first;

            static ref short S(ref Trail t, int i) => ref System.Runtime.CompilerServices.Unsafe.Add(ref t.first, i);

            static short Q(float v) => (short)Math.Clamp(v * 4096f + (v < 0 ? -.5f : .5f), -32768f, 32767f);

            public static void Set(ref Trail t, int u, V2 d)
            {
                S(ref t, u * 2) = Q(d.x);
                S(ref t, u * 2 + 1) = Q(d.y);
            }

            public static V2 Get(ref Trail t, int u) => new V2(S(ref t, u * 2) / 4096f, S(ref t, u * 2 + 1) / 4096f);

            public static void Put(ref Trail t, int u) => S(ref t, 24) |= (short)(1 << u);

            public static bool Has(ref Trail t, int u) => (S(ref t, 24) >> u & 1) != 0;
        }

        sealed class Past : IPast
        {
            public List<Hist[]> hist;
            public V2[] roots;
            public int layer,
                idx,
                sub;
            public V2 now;

            /// <summary>hist[layer][idx] is the moment we are in. As in the game, the time spent going back is not remembered.</summary>
            public bool At(float ago, out V2 p)
            {
                int k = (int)MathF.Round(ago / Motor.Dt),
                    l = layer,
                    i = idx;
                p = now;
                if (l < 0)
                    return false;
                while (k > 0 && l >= 0 && i >= 0)
                {
                    ref Hist h = ref hist[l][i];
                    int pi = h.parent;
                    bool first = l == 0 || pi < 0;
                    V2 was = first ? roots[pi < 0 ? -1 - pi : 0] : hist[l - 1][pi].pos;
                    for (int u = sub - 1; u >= 0; u--)
                        if (Trail.Has(ref h.way, u) && --k == 0)
                        {
                            p = u == 0 ? was : was + Trail.Get(ref h.way, u - 1);
                            return true;
                        }
                    p = was;
                    if (first)
                        break;
                    l--;
                    i = pi;
                }
                return true;
            }
        }

        // ---------------------------------------------------------------- a rough sense of where the goal is
        bool shut; // while a field is measured: are closed zips walls?

        float[] Field(IEnumerable<int> goals, bool zipsShut = false)
        {
            shut = zipsShut;
            var d = new float[g.W * g.H];
            Array.Fill(d, 1e9f);
            var q = new PriorityQueue<int, float>();
            foreach (int k in goals)
            {
                d[k] = 0;
                q.Enqueue(k, 0);
            }
            while (q.TryDequeue(out int k, out float dk))
            {
                if (dk > d[k])
                    continue;
                int x = k % g.W,
                    y = k / g.W;
                foreach (var n in g.nerves)
                { // a nerve makes its mouth as close to the goal as its far end is
                    if (n.tag.Length != 0 && !g.tagOn.Contains(n.tag))
                        continue;
                    Link(n.path[n.path.Length - 1], n.path[0], n.Length);
                    if (n.twoWay)
                        Link(n.path[0], n.path[n.path.Length - 1], n.Length);
                }
                void Link(V2 from, V2 to, float len)
                {
                    if (MathF.Abs(from.x - x - .5f) > 1.6f || MathF.Abs(from.y - y - .5f) > 1.6f)
                        return;
                    int nk = Cell(to);
                    if (nk < 0)
                        return;
                    float c = dk + len / t.nerveSpeed;
                    if (c < d[nk])
                    {
                        d[nk] = c;
                        q.Enqueue(nk, c);
                    }
                }
                for (int dx = -1; dx <= 1; dx++)
                for (int dy = -1; dy <= 1; dy++)
                {
                    if (dx == 0 && dy == 0)
                        continue;
                    int nx = x + dx,
                        ny = y + dy;
                    if (!g.In(nx, ny) || !Pass(nx, ny))
                        continue;
                    if (dx != 0 && dy != 0 && (!Pass(nx, y) || !Pass(x, ny)))
                        continue;
                    float c =
                        (dx != 0 ? .105f : 0)
                        + (
                            dy < 0 && !kit.turn ? .1f
                            : dy != 0 ? .052f
                            : 0
                        );
                    if (dx != 0 && dy != 0)
                        c *= .72f;
                    if (dy <= 0 && !kit.turn && !kit.rewind && g.At(x, y) == Tile.Seam && g.At(nx, ny) != Tile.Seam)
                        c += 30; // a seam only opens from above: do not point up through stitched ceilings
                    int nk = g.Idx(nx, ny);
                    if (dk + c < d[nk])
                    {
                        d[nk] = dk + c;
                        q.Enqueue(nk, d[nk]);
                    }
                }
            }
            return d;
        }

        Rect2 strip;
        bool sewn; // the start strip is a wall for the sense of direction: touching it again ends the run

        bool Pass(int x, int y)
        {
            if (sewn && x >= strip.x0 && x < strip.x1 && y >= strip.y0 && y < strip.y1)
                return false;
            if (g.IsRisen(x, y))
                return false;
            Tile c = g.At(x, y);
            return !(c == Tile.Solid || c == Tile.Satin || c == Tile.Sky || c == Tile.Seam && !kit.bold || c == Tile.Zip && shut);
        }

        static IEnumerable<int> Cells(Grid g, Rect2 r)
        {
            for (int y = (int)r.y0; y < r.y1; y++)
            for (int x = (int)r.x0; x < r.x1; x++)
                if (g.In(x, y))
                    yield return g.Idx(x, y);
        }

        int Cell(V2 p)
        {
            int x = (int)MathF.Floor(p.x),
                y = (int)MathF.Floor(p.y);
            return g.In(x, y) ? g.Idx(x, y) : -1;
        }

        RunDef def;
        float[][] pullField;
        float[] goal,
            around; // to the finish without opening any zip
        int nPulls;
        V2[] pullPos;
        int period;
        bool[] lively;

        float Remaining(in MotorState s, int zone)
        {
            int k = Cell(s.pos);
            if (k < 0)
                return 1e9f;
            uint left = nPulls == 0 ? 0 : g.pullMask[zone] & ~s.pulls;
            return left == 0 ? goal[k] : MathF.Min(around[k], Tour(k, left));
        }

        float Tour(int cell, uint left)
        { // few pulls, so try every order
            float best = 1e9f;
            for (int i = 0; i < nPulls; i++)
                if ((left & (1u << i)) != 0)
                {
                    uint rest = left & ~(1u << i);
                    int kc = Cell(pullPos[i]);
                    float r = pullField[i][cell] + (rest == 0 ? goal[kc] : Tour(kc, rest));
                    if (r < best)
                        best = r;
                }
            return best;
        }

        public Result Run(int zone)
        {
            var run = w.runs[zone];
            if (run == null || !run.Valid)
                return new Result();
            def = run;
            return Search(run.spawn, run.start, run.finish, zone, true);
        }

        /// <summary>Any two places, without a clock. The start strip still closes every zip that has been opened, as in the game.</summary>
        public Result Go(V2 from, Rect2 to, int zone = 0) =>
            Search(from, zone > 0 && w.runs[zone] != null && w.runs[zone].hasStart ? w.runs[zone].start : default, to, zone, false);

        /// <summary>Moving things make a place differ from one moment to the next; find how often the whole room repeats itself.</summary>
        void FindRhythm(int zone)
        {
            var speeds = new List<float>();
            lively = new bool[g.W * g.H];
            void Wake(V2 a, V2 b, float r)
            {
                for (int y = (int)(MathF.Min(a.y, b.y) - r); y <= MathF.Max(a.y, b.y) + r; y++)
                for (int x = (int)(MathF.Min(a.x, b.x) - r); x <= MathF.Max(a.x, b.x) + r; x++)
                    if (g.In(x, y))
                        lively[g.Idx(x, y)] = true;
            }
            foreach (var p in g.pillows)
                if (p.speed > 0 && (zone == 0 || p.zone == zone))
                {
                    speeds.Add(p.speed);
                    Wake(p.a, p.b, 6);
                }
            foreach (var z in g.zeds)
                if (z.speed > 0 && (zone == 0 || z.zone == zone))
                {
                    speeds.Add(z.speed);
                    if (z.path == ZedPath.Orbit)
                    {
                        float r = (z.b - z.a).Length + 5;
                        Wake(z.a, z.a, r);
                    }
                    else
                        Wake(z.a, z.b, 5);
                }
            for (int i = 0; i < g.tile.Length; i++)
                if (g.tile[i] == Tile.Snore && (zone == 0 || g.zone[i] == zone))
                {
                    if (!speeds.Contains(.3125f))
                        speeds.Add(1 / (2 * t.snoreHalf));
                    Wake(new V2(i % g.W, i / g.W), new V2(i % g.W, i / g.W), 4);
                }
            foreach (var l in g.lines)
            {
                speeds.Add(1 / MathF.Max(.1f, l.gap));
                Wake(new V2(l.x, l.y), new V2(l.x, l.y), 5);
            }
            period = 0;
            if (speeds.Count == 0)
                return;
            float dt = Sub * Motor.Dt;
            period = 1;
            foreach (float v in speeds)
            {
                int p = (int)MathF.Round(1 / v / dt);
                if (p < 1)
                    continue;
                period = Lcm(period, p);
                if (period > 96)
                {
                    period = 1 << 20;
                    return;
                }
            }
        }

        static int Lcm(int a, int b)
        {
            int x = a,
                y = b;
            while (y != 0)
            {
                int r = x % y;
                x = y;
                y = r;
            }
            return a / x * b;
        }

        Result Search(V2 from, Rect2 start, Rect2 finish, int zone, bool timed)
        {
            strip = start;
            sewn = timed;
            goal = Field(Cells(g, finish));
            around = Field(Cells(g, finish), true);
            var kl = new List<V2>();
            pullField = new float[32][];
            uint km = zone > 0 ? g.pullMask[zone] : 0;
            _ = kit.turn ? g.Mirror : null;
            if (km != 0)
                for (int i = 0; i < g.tile.Length; i++)
                    if (g.tile[i] == Tile.Pull && g.zone[i] == zone)
                    {
                        while (kl.Count <= g.arg[i])
                            kl.Add(default);
                        kl[g.arg[i]] = new V2(i % g.W + .5f, i / g.W + .5f);
                    }
            pullPos = kl.ToArray();
            nPulls = pullPos.Length;
            for (int i = 0; i < nPulls; i++)
                pullField[i] = Field(new[] { Cell(pullPos[i]) });
            FindRhythm(zone);

            var res = new Result { start = from, step = Sub * Motor.Dt };
            var first = new Node
            {
                s = MotorState.At(from),
                parent = -1,
                rwL = -1,
            }; // in the game Oi finds the ground in its first step, so it has to begin like that here, too
            // before the clock starts: every way to leave the start strip
            var pre = new List<Hist[]>();
            var starts = new List<Node>();
            var lead = new List<List<(Act, float)>>();
            if (timed)
            {
                var seen = new HashSet<ulong>();
                var cur = new List<Node> { first };
                var acts = new Act[40];
                for (int layer = 0; layer < 14 && cur.Count > 0; layer++)
                {
                    var next = new List<Node>();
                    for (int n = 0; n < cur.Count; n++)
                    {
                        int na = Actions(cur[n].s, acts);
                        for (int a = 0; a < na; a++)
                        {
                            Node c = cur[n];
                            c.parent = n;
                            c.a = acts[a];
                            if (c.a.rewind)
                                continue;
                            MotorState at = cur[n].s;
                            int used = 0;
                            bool on = c.left,
                                off = false,
                                dead = false;
                            for (int u = 0; u < Sub; u++)
                            {
                                Motor.Step(ref c.s, In(c.a, u), kit, g, null, t);
                                if (c.s.mode == Mode.Dead)
                                {
                                    dead = true;
                                    break;
                                }
                                if (Over(start, c.s))
                                {
                                    c.s.ResetCourse();
                                    on = true;
                                    at = c.s;
                                    used = u + 1;
                                }
                                else if (on)
                                {
                                    off = true;
                                    break;
                                }
                            }
                            if (dead)
                                continue;
                            c.left = on;
                            if (off && !def.Entered(c.s.pos))
                                continue;
                            if (off)
                            {
                                c.s = at;
                                c.s.ResetCourse();
                                ulong k2 = Key(c.s, default, 0);
                                if (seen.Add(k2 ^ 0x9e3779b97f4a7c15UL))
                                {
                                    c.left = true;
                                    starts.Add(c);
                                    var tr = new List<(Act, float)>();
                                    if (used > 0)
                                        tr.Add((c.a, used * Motor.Dt));
                                    int l = layer - 1,
                                        i = n;
                                    while (l >= 0)
                                    {
                                        tr.Add((pre[l][i].a, Sub * Motor.Dt));
                                        i = pre[l][i].parent;
                                        l--;
                                    }
                                    tr.Reverse();
                                    lead.Add(tr);
                                }
                                continue;
                            }
                            c.key = Key(c.s, default, 0) ^ (on ? 77UL : 0);
                            if (seen.Add(c.key))
                                next.Add(c);
                        }
                    }
                    cur = next;
                    if (cur.Count > 1500)
                        cur = cur.OrderBy(c => MathF.Abs(c.s.pos.x - start.Center.x) + MathF.Abs(c.s.pos.y - start.Center.y))
                            .Take(1500)
                            .ToList();
                    pre.Add(
                        cur.Select(c => new Hist
                            {
                                parent = c.parent,
                                a = c.a,
                                pos = c.s.pos,
                            })
                            .ToArray()
                    );
                }
                if (starts.Count == 0)
                    return res;
                for (int i = 0; i < starts.Count; i++)
                {
                    var c = starts[i];
                    c.parent = -1 - i;
                    starts[i] = c;
                }
            }
            else
                starts.Add(first);

            var hist = new List<Hist[]>();
            var finishers = Explore(starts.ToArray(), hist, start, finish, zone, timed, res, null, Sub, Cap, true);
            if (finishers.Count == 0)
                return res;
            var best = Sound(finishers, res, hist, starts, lead, Sub, timed, start, finish);
            for (int again = 0; again < Again && res.shaky; again++)
            { // every way found so far hangs on a hair somewhere: search once more without those moments
                var h1 = new List<Hist[]>();
                var r1 = new Result { start = from, step = Sub * Motor.Dt };
                var f1 = Explore(starts.ToArray(), h1, start, finish, zone, timed, r1, null, Sub, Cap, true);
                if (f1.Count == 0)
                    break;
                var b1 = Sound(f1, r1, h1, starts, lead, Sub, timed, start, finish);
                r1.states += res.states;
                if (!r1.shaky || b1.time < best.time)
                {
                    res = r1;
                    hist = h1;
                    finishers = f1;
                    best = b1;
                }
                if (!Quiet)
                    Console.Error.WriteLine(
                        FormattableString.Invariant(
                            $"  once more without {banned.Count} lucky moments: {b1.time:F2}s{(r1.shaky ? ", still lucky" : "")}"
                        )
                    );
            }
            res.human = best.time;
            if (Fine)
            { // polish: stay near the routes that worked, decide more often
                var togo = new float[g.W * g.H];
                Array.Fill(togo, 1e9f);
                float dt = Sub * Motor.Dt;
                foreach (var f in finishers)
                {
                    int l = f.layer,
                        i = f.idx;
                    while (l >= 0 && i >= 0)
                    {
                        var h = hist[l][i];
                        int k = Cell(h.pos);
                        float v = f.time - (l + 1) * dt;
                        if (k >= 0 && v < togo[k])
                            togo[k] = MathF.Max(0, v);
                        i = h.parent;
                        l--;
                    }
                }
                var wide = (float[])togo.Clone();
                for (int k = 0; k < wide.Length; k++)
                {
                    int x = k % g.W,
                        y = k / g.W;
                    for (int dx = -1; dx <= 1; dx++)
                    for (int dy = -1; dy <= 1; dy++)
                        if (g.In(x + dx, y + dy))
                            wide[k] = MathF.Min(wide[k], togo[g.Idx(x + dx, y + dy)] + .08f * (Math.Abs(dx) + Math.Abs(dy)));
                }
                var h2 = new List<Hist[]>();
                var fine = new Result { start = from, step = FineSub * Motor.Dt };
                var f2 = Explore(starts.ToArray(), h2, start, finish, zone, timed, fine, wide, FineSub, FineBeam, false, best.time + .1f);
                if (f2.Count > 0)
                {
                    var b2 = Sound(f2, fine, h2, starts, lead, FineSub, timed, start, finish);
                    if (b2.time < res.time && (!fine.shaky || res.shaky))
                    {
                        fine.human = res.human;
                        fine.states = res.states;
                        return fine;
                    }
                }
            }
            return res;
        }

        /// <summary>The fastest way that does not live on a knife's edge: it has to arrive as well when everything stands a hair to the left or to the right, and where the game puts the room: up to tile 900, where places are rounded more coarsely, and somewhere else in every act.</summary>
        (float time, int layer, int idx) Sound(
            List<(float time, int layer, int idx)> finishers,
            Result r,
            List<Hist[]> hist,
            List<Node> starts,
            List<List<(Act, float)>> lead,
            int sub,
            bool timed,
            Rect2 start,
            Rect2 finish
        )
        {
            var all = finishers.OrderBy(f => f.time).ToList();
            var weak = new HashSet<(int, int)>();
            int tries = 0;
            foreach (var f in all)
            {
                int l = f.layer,
                    i = f.idx;
                bool known = false;
                while (l >= 0 && i >= 0)
                {
                    if (weak.Contains((l, i)))
                    {
                        known = true;
                        break;
                    }
                    i = hist[l][i].parent;
                    l--;
                }
                if (known)
                    continue;
                if (++tries > 3000)
                    break;
                Take(r, hist, f, starts, lead, sub, timed, start);
                bool ok = true;
                int from = timed ? -1 - i : 0;
                int skip = r.acts.Count - (f.layer + 1),
                    bad = -1;
                foreach (
                    var (off, far) in places.Count > 0
                        ? new[] { (0f, 0f), (3e-4f, 0f), (-3e-4f, 0f) }
                        : new[] { (0f, 0f), (3e-4f, 0f), (-3e-4f, 0f), (0f, 64f), (0f, 128f), (0f, 256f), (0f, 512f) }
                )
                {
                    MotorState s = starts[from].s;
                    s.pos.x += off;
                    var past = new Ring();
                    bool there = false;
                    for (int k = skip; k < r.acts.Count + 2 && !there; k++)
                    {
                        if (bad < 0 && k > skip && k - skip <= r.path.Count && (r.path[k - skip - 1] - s.pos).Length > .3f)
                            bad = k - skip - 1;
                        for (int u = 0; u < sub && !there; u++)
                        {
                            if (s.mode != Mode.Rewind)
                                past.Put(s.pos);
                            Motor.Step(ref s, k < r.acts.Count ? In(r.acts[k].a, u) : default, kit, g, past, t);
                            if (!timed && Over(start, s))
                                s.ResetCourse();
                            if (far > 0)
                            {
                                s.pos.x = (s.pos.x + far) - far;
                                s.pos.y = (s.pos.y + 40f) - 40f;
                            }
                            there = Over(finish, s);
                        }
                    }
                    if (!there)
                    {
                        ok = false;
                        if (bad < 0)
                            bad = f.layer;
                        break;
                    }
                    bad = -1;
                }
                if (ok && g.lines.Count == 0)
                    foreach (var q in places)
                        if (!Holds(q, r, skip, sub, start, finish, out bad))
                        {
                            ok = false;
                            if (bad < 0 || bad > f.layer)
                                bad = f.layer;
                            break;
                        }
                if (ok)
                    return f;
                l = f.layer;
                i = f.idx;
                while (l > bad)
                {
                    i = hist[l][i].parent;
                    l--;
                }
                weak.Add((l, i));
                int at = (l + 1) * sub - 1;
                if (at < r.trace.Count)
                    banned.Add(Spot(sub, l, r.trace[at]));
            }
            Take(r, hist, all[0], starts, lead, sub, timed, start);
            r.shaky = true;
            return all[0];
        }

        /// <summary>Presses the buttons of a route where the game has put the course. bad is the step in which it began to go another way.</summary>
        bool Holds(Place q, Result r, int lead, int sub, Rect2 start, Rect2 finish, out int bad)
        {
            bad = -1;
            V2 from = q.Put(r.start);
            foreach (var run in q.w.runs)
                if (run != null && run.hasSpawn && (run.spawn - from).Length < .01f)
                    from = run.spawn;
            MotorState s = MotorState.At(from);
            var past = new Ring();
            start = q.Put(start);
            finish = q.Put(finish);
            for (int k = 0; k < r.acts.Count + 2; k++)
            {
                int done = k - lead - 1;
                if (bad < 0 && done >= 0 && done < r.path.Count && (r.path[done] - q.Back(s.pos)).Length > .3f)
                    bad = done;
                var (a, dt) = k < r.acts.Count ? r.acts[k] : (default, sub * Motor.Dt);
                if (q.flip)
                    a.x = (sbyte)-a.x;
                int steps = (int)MathF.Round(dt / Motor.Dt);
                for (int u = 0; u < steps; u++)
                {
                    if (s.mode != Mode.Rewind)
                        past.Put(s.pos);
                    Motor.Step(ref s, In(a, u), kit, q.w.grid, past, t);
                    if (Over(start, s))
                        s.ResetCourse();
                    if (Over(finish, s))
                        return true;
                }
            }
            return false;
        }

        readonly HashSet<(int, int, int, int, int)> banned = new HashSet<(int, int, int, int, int)>(); // moments in which an earlier search relied on luck

        static (int, int, int, int, int) Spot(int sub, int layer, in MotorState s) =>
            (
                layer * 64 + sub,
                (int)MathF.Floor(s.pos.x * 32),
                (int)MathF.Floor(s.pos.y * 32),
                (int)MathF.Floor(s.vel.x),
                (int)MathF.Floor(s.vel.y)
            );

        void Take(
            Result r,
            List<Hist[]> hist,
            (float time, int layer, int idx) f,
            List<Node> starts,
            List<List<(Act, float)>> lead,
            int sub,
            bool timed,
            Rect2 start
        )
        {
            r.ok = true;
            r.time = f.time;
            r.acts.Clear();
            r.path.Clear();
            r.trace.Clear();
            r.lines.Clear();
            int l = f.layer,
                i = f.idx;
            float dt = sub * Motor.Dt;
            while (l >= 0 && i >= 0)
            {
                r.acts.Add((hist[l][i].a, dt));
                r.path.Add(hist[l][i].pos);
                i = hist[l][i].parent;
                l--;
            }
            r.acts.Reverse();
            r.path.Reverse();
            r.step = dt;
            int from = timed ? -1 - i : 0;
            // play it once more to collect what it drew on the way
            MotorState s = starts[from].s;
            var past = new Ring();
            if (timed && s.lineT > 0)
                r.lines.Add(new Line(s.line.x, s.line.y, s.lineT - t.lineTime, 0));
            foreach (var (a, _) in r.acts)
                for (int u = 0; u < sub; u++)
                {
                    if (s.mode != Mode.Rewind)
                        past.Put(s.pos);
                    Motor.Step(ref s, In(a, u), kit, g, past, t);
                    if (!timed && Over(start, s))
                        s.ResetCourse();
                    if ((s.ev & Ev.Line) != 0)
                        r.lines.Add(new Line(s.line.x, s.line.y, s.time, 0));
                    r.trace.Add(s);
                }
            if (Environment.GetEnvironmentVariable("HILLS_DEBUG") != null)
            {
                int bad = 0;
                for (int k = 0; k < r.path.Count && bad < 4; k++)
                {
                    int at = (k + 1) * sub - 1;
                    if (at < r.trace.Count && (r.trace[at].pos - r.path[k]).Length > .0005f)
                    {
                        bad++;
                        Console.WriteLine(
                            FormattableString.Invariant(
                                $"   trace and search part at step {k}: {r.path[k]} / {r.trace[at].pos} after {r.acts[k].a.x} {r.acts[k].a.y} {r.acts[k].a.jump} {r.acts[k].a.lean} {r.acts[k].a.bold} {r.acts[k].a.rewind} {r.trace[at].mode} {r.trace[at].footing}"
                            )
                        );
                    }
                }
                Console.WriteLine(
                    FormattableString.Invariant(
                        $"   starts from {starts[from].s.pos} v {starts[from].s.vel} {starts[from].s.mode} {starts[from].s.footing}, lead {(timed ? string.Join(" | ", lead[from].Select(q => $"{q.Item1.x} {q.Item1.y} {q.Item1.jump} {q.Item1.lean} {MathF.Round(q.Item2 / Motor.Dt)}")) : "")}"
                    )
                );
            }
            if (timed && lead.Count > from)
                r.acts.InsertRange(0, lead[from]);
        }

        sealed class Ring : IPast
        {
            readonly List<V2> l = new List<V2>();

            public void Put(V2 p) => l.Add(p);

            public bool At(float ago, out V2 p)
            {
                int i = l.Count - 1 - (int)MathF.Round(ago / Motor.Dt);
                if (l.Count == 0)
                {
                    p = default;
                    return false;
                }
                p = l[Math.Max(0, i)];
                return true;
            }
        }

        /// <summary>Everything one worker produced in a layer, sorted into shards so that duplicates can be removed in parallel. Reused between layers.</summary>
        sealed class Bag
        {
            public Node[] n = new Node[512];
            public Trail[] way = new Trail[512];
            public int count;
            public readonly int[][] ix = new int[Shards][];
            public readonly int[] ixn = new int[Shards];

            public Bag()
            {
                for (int i = 0; i < Shards; i++)
                    ix[i] = new int[8];
            }

            public void Clear()
            {
                count = 0;
                Array.Clear(ixn, 0, Shards);
            }

            public void Add(in Node c, in Trail w, int sh)
            {
                if (count == n.Length)
                {
                    Array.Resize(ref n, count * 2);
                    Array.Resize(ref way, count * 2);
                }
                n[count] = c;
                way[count] = w;
                if (ixn[sh] == ix[sh].Length)
                    Array.Resize(ref ix[sh], ixn[sh] * 2);
                ix[sh][ixn[sh]++] = count++;
            }
        }

        const int Shards = 64,
            Chunks = 72;
        readonly Bag[] bags = new Bag[Chunks];

        List<(float time, int layer, int idx)> Explore(
            Node[] beam,
            List<Hist[]> hist,
            Rect2 start,
            Rect2 finish,
            int zone,
            bool timed,
            Result res,
            float[] corridor,
            int sub,
            int cap,
            bool global,
            float limit = 1e9f
        )
        {
            float dt = sub * Motor.Dt;
            var found = new List<(float, int, int)>();
            int stopAt = int.MaxValue;
            float bestSoFar = 1e9f;
            var seen = new HashSet<ulong>[Shards];
            for (int i = 0; i < Shards; i++)
                seen[i] = new HashSet<ulong>();
            int maxLayers = (int)(MathF.Min(MaxTime, limit) / dt);
            int count0 = beam.Length;
            var spare = new Node[0];
            var roots = beam.Select(n => n.s.pos).ToArray();
            var kept = new int[Shards][];
            var keptN = new int[Shards];
            for (int i = 0; i < Shards; i++)
                kept[i] = new int[1024];
            for (int layer = 0; layer < maxLayers && layer <= stopAt && count0 > 0; layer++)
            {
                var cur = beam;
                int curN = count0,
                    ly = layer,
                    chunks = Math.Min(curN, Chunks);
                float t0 = layer * dt;
                Parallel.For(0, chunks, b =>
                {
                    var bag = bags[b] ??= new Bag();
                    bag.Clear();
                    var acts = new Act[40];
                    var past = new Past
                    {
                        hist = hist,
                        roots = roots,
                        sub = sub,
                    };
                    for (int n = (int)((long)curN * b / chunks), e = (int)((long)curN * (b + 1) / chunks); n < e; n++)
                    {
                        if (cur[n].done)
                            continue;
                        int na = Actions(cur[n].s, acts);
                        bool back = cur[n].s.mode == Mode.Rewind;
                        for (int a = 0; a < na; a++)
                        {
                            Node c = cur[n];
                            c.parent = ly == 0 ? (timed ? c.parent : -1) : n;
                            c.a = acts[a];
                            bool dead = false;
                            V2 p0 = c.s.pos;
                            Trail way = default;
                            if (back)
                            {
                                past.layer = c.rwL;
                                past.idx = c.rwI;
                                past.now = ly > 0 && c.rwL >= 0 ? hist[c.rwL][c.rwI].pos : c.s.pos;
                            }
                            else
                            {
                                past.layer = ly - 1;
                                past.idx = n;
                                past.now = c.s.pos;
                                c.rwL = ly - 1;
                                c.rwI = n;
                            }
                            for (int u = 0; u < sub; u++)
                            {
                                if (c.s.mode != Mode.Rewind)
                                    Trail.Put(ref way, u);
                                Motor.Step(ref c.s, In(c.a, u), kit, g, ly > 0 ? past : null, t);
                                Trail.Set(ref way, u, c.s.pos - p0);
                                if (c.s.mode == Mode.Dead)
                                {
                                    dead = true;
                                    break;
                                }
                                if (Over(start, c.s))
                                {
                                    if (timed && (ly > 0 || u > 1))
                                    {
                                        dead = true;
                                        break;
                                    }
                                    c.s.ResetCourse();
                                } // touching the strip again ends the run
                                if (c.s.mode != Mode.Rewind && Over(finish, c.s))
                                {
                                    c.done = true;
                                    c.doneAt = t0 + (u + 1) * Motor.Dt;
                                    break;
                                }
                            }
                            if (dead)
                                continue;
                            if (banned.Count > 0 && !c.done && banned.Contains(Spot(sub, ly, c.s)))
                                continue;
                            int cell = Cell(c.s.pos);
                            if (cell < 0)
                                continue;
                            if (corridor != null)
                            {
                                c.score = corridor[cell];
                                if (c.score > 1e8f)
                                    continue;
                            }
                            else
                            {
                                c.score = Remaining(c.s, zone);
                                if (c.score > 1e8f)
                                    c.score = 60 + goalFallback;
                            }
                            V2 ago = default;
                            if (kit.rewind && c.s.rewindReady && ly > 2)
                            {
                                past.layer = ly - 1;
                                past.idx = n;
                                past.now = cur[n].s.pos;
                                past.At(MathF.Min(t.rewindSpan, c.s.runT) - dt, out ago);
                            }
                            int phase =
                                period > 1 && (lively[cell] || c.s.Grounded && MathF.Abs(c.s.vel.x) < 1 || period >= 1 << 20)
                                    ? 1 + (int)(c.s.time / (Sub * Motor.Dt) + .5f) % period
                                    : 0;
                            c.key = global ? Key(c.s, ago, phase) : FineKey(c.s, ago);
                            bag.Add(c, way, (int)(c.key >> 40 & (Shards - 1)));
                        }
                    }
                });
                // keep one node per distinct situation; with global memory, only the first time it is ever reached
                Parallel.For(0, Shards, sh =>
                {
                    var set = seen[sh];
                    var local = global ? null : new Dictionary<ulong, int>();
                    int m = 0;
                    var o = kept[sh];
                    for (int b = 0; b < chunks; b++)
                    {
                        var bag = bags[b];
                        var ix = bag.ix[sh];
                        for (int q = 0, e = bag.ixn[sh]; q < e; q++)
                        {
                            ref Node c = ref bag.n[ix[q]];
                            int id = b << 24 | ix[q];
                            bool take = c.done || (global ? set.Add(c.key) : !local.ContainsKey(c.key));
                            if (take)
                            {
                                if (!global && !c.done)
                                    local[c.key] = m;
                                if (m == o.Length)
                                    Array.Resize(ref o, m * 2);
                                o[m++] = id;
                            }
                            else if (!global)
                            {
                                int at = local[c.key];
                                if (c.score < bags[o[at] >> 24].n[o[at] & 0xffffff].score)
                                    o[at] = id;
                            }
                        }
                    }
                    kept[sh] = o;
                    keptN[sh] = m;
                });
                int total = 0;
                for (int i = 0; i < Shards; i++)
                    total += keptN[i];
                if (total == 0)
                    break;
                res.states += total;
                var all = new int[total];
                {
                    int at = 0;
                    for (int i = 0; i < Shards; i++)
                    {
                        Array.Copy(kept[i], 0, all, at, keptN[i]);
                        at += keptN[i];
                    }
                }
                if (total > cap)
                { // too many: the nearest to the goal first, but never too many in one spot, which keeps detours alive
                    var sc = new float[total];
                    for (int i = 0; i < total; i++)
                    {
                        ref Node c = ref bags[all[i] >> 24].n[all[i] & 0xffffff];
                        sc[i] = c.done ? -1 : c.score;
                    }
                    Array.Sort(sc, all);
                    int per = Math.Max(24, cap / 160);
                    var count = new Dictionary<int, int>();
                    var pick = new int[cap];
                    int pn = 0;
                    var rest = new List<int>();
                    foreach (int id in all)
                    {
                        ref Node q = ref bags[id >> 24].n[id & 0xffffff];
                        int c = ((int)q.s.pos.x / 2) * 4096 + (int)q.s.pos.y / 2 + (int)(q.s.pulls & 15) * (1 << 24);
                        count.TryGetValue(c, out int n);
                        if (n >= per && !q.done)
                        {
                            rest.Add(id);
                            continue;
                        }
                        count[c] = n + 1;
                        pick[pn++] = id;
                        if (pn >= cap)
                            break;
                    }
                    foreach (int id in rest)
                    {
                        if (pn >= cap)
                            break;
                        pick[pn++] = id;
                    }
                    Array.Resize(ref pick, pn);
                    all = pick;
                    total = pn;
                }
                if (spare.Length < total)
                    spare = new Node[Math.Max(total, Math.Min(cap, spare.Length * 2 + 4096))];
                var next = spare;
                var h = new Hist[total];
                Parallel.For(0, (total + 4095) / 4096, b =>
                {
                    for (int i = b * 4096, e = Math.Min(total, i + 4096); i < e; i++)
                    {
                        next[i] = bags[all[i] >> 24].n[all[i] & 0xffffff];
                        h[i] = new Hist
                        {
                            parent = next[i].parent,
                            a = next[i].a,
                            pos = next[i].s.pos,
                            way = bags[all[i] >> 24].way[all[i] & 0xffffff],
                        };
                    }
                });
                spare = layer == 0 ? new Node[0] : cur;
                beam = next;
                count0 = total;
                for (int i = 0; i < total; i++)
                {
                    ref Node q = ref beam[i];
                    if (q.done)
                    {
                        found.Add((q.doneAt, layer, i));
                        if (q.doneAt < bestSoFar)
                        {
                            bestSoFar = q.doneAt;
                            stopAt = Math.Min(stopAt, layer + (global ? 5 : 8));
                        }
                    }
                    else if (q.score < res.closest)
                    {
                        res.closest = q.score;
                        res.closestAt = q.s.pos;
                    }
                }
                hist.Add(h);
                if (!Quiet && layer % 20 == 0)
                    Console.Error.WriteLine($"  t={t0:F1}s situations={total} closest={res.closest:F2} at {res.closestAt}");
            }
            return found;
        }

        const float goalFallback = 0;

        bool Over(Rect2 r, in MotorState s) =>
            r.Overlaps(s.pos.x - t.hw, s.pos.y - t.hh, s.pos.x + t.hw, s.pos.y - t.hh + (s.low ? t.lowH : 2 * t.hh));

        static MotorInput In(in Act a, int u) =>
            new MotorInput
            {
                x = a.x,
                y = a.y,
                jump = a.jump == 1 || a.jump == 2 && u > 0,
                lean = a.lean && u < 3,
                bold = a.bold && u < 3,
                rewind = a.rewind && u < 3,
            };

        int Actions(in MotorState s, Act[] o)
        {
            int n = 0;
            sbyte f = s.facing;
            if (s.mode == Mode.Nerve || s.mode == Mode.Rewind || s.mode == Mode.Dead)
            {
                o[n++] = new Act { x = f };
                return n;
            }
            if (s.mode == Mode.Slam)
            {
                for (sbyte x = -1; x <= 1; x++)
                    o[n++] = new Act { x = x };
                o[n++] = new Act { y = -1, x = f };
                return n;
            }
            bool ground = s.Grounded || s.coyote > 0,
                air = !ground,
                mid = (kit.line || kit.turn) && s.lineReady;
            if (s.mode == Mode.Lean)
            {
                o[n++] = new Act { x = f };
                if (ground || mid)
                    o[n++] = new Act { x = f, jump = 2 };
                if (air)
                {
                    o[n++] = new Act { x = (sbyte)-f };
                    if (kit.bold && s.boldReady)
                        o[n++] = new Act { x = f, bold = true };
                }
                if (ground)
                    o[n++] = new Act { x = (sbyte)-f, jump = 2 };
                if (kit.rewind && s.rewindReady && s.rewindCd <= 0)
                    o[n++] = new Act { x = f, rewind = true };
                return n;
            }
            for (sbyte x = -1; x <= 1; x++)
            {
                o[n++] = new Act { x = x };
                if (s.rising && s.jumpHeld || !s.rising && air && MathF.Abs(s.vel.y) < 5)
                    o[n++] = new Act { x = x, jump = 1 }; // holding jump at the top hangs longer
                if (ground || mid)
                    o[n++] = new Act { x = x, jump = 2 };
            }
            byte j = (byte)(s.rising && s.jumpHeld ? 1 : 0);
            if (kit.lean && s.leanReady && s.leanCd <= 0)
            {
                o[n++] = new Act
                {
                    x = -1,
                    jump = j,
                    lean = true,
                };
                o[n++] = new Act
                {
                    x = 1,
                    jump = j,
                    lean = true,
                };
            }
            if (kit.bold && s.boldReady && air)
            {
                o[n++] = new Act { x = f, bold = true };
                o[n++] = new Act { x = (sbyte)-f, bold = true };
            }
            if (s.footing == Footing.Ribbon)
                o[n++] = new Act
                {
                    x = 0,
                    y = -1,
                    jump = 2,
                };
            if (air && s.vel.y < -6 && !s.inv)
                o[n++] = new Act { x = (sbyte)Math.Sign(s.vel.x), y = -1 };
            if (kit.rewind && s.rewindReady && s.rewindCd <= 0)
                o[n++] = new Act { x = f, rewind = true };
            return n;
        }

        static int R(float v) => (int)MathF.Round(v);

        struct Hash
        {
            public ulong h;

            public void Mix(int v)
            {
                h = (h ^ (uint)v) * 1099511628211UL;
                h ^= h >> 29;
            }
        }

        static ulong Key(in MotorState s, V2 ago, int phase)
        {
            var h = new Hash { h = 1469598103934665603UL };
            h.Mix(R(s.pos.x * 2.5f) * 65536 + R(s.pos.y * 2.5f));
            h.Mix(R(s.vel.x * .34f) * 65536 + R(s.vel.y * .28f));
            Flags(s, ref h);
            if (s.lineT > 0)
                h.Mix((R(s.lineT * 2.5f) + 100) * 1000000 + R(s.line.x) * 1000 + R(s.line.y * 2));
            h.Mix((R(ago.x * .6f) * 1000 + R(ago.y * .6f)) * 97 + phase);
            return h.h;
        }

        static ulong FineKey(in MotorState s, V2 ago)
        {
            var h = new Hash { h = 1469598103934665603UL };
            h.Mix(R(s.pos.x * 6) * 65536 + R(s.pos.y * 6));
            h.Mix(R(s.vel.x * .5f) * 65536 + R(s.vel.y * .4f));
            Flags(s, ref h);
            if (s.lineT > 0)
            {
                h.Mix(R(s.lineT * 5) + 100);
                h.Mix(R(s.line.x * 2) * 65536 + R(s.line.y * 4));
            }
            h.Mix(R(ago.x) * 1000 + R(ago.y));
            return h.h;
        }

        static void Flags(in MotorState s, ref Hash h)
        {
            h.Mix(
                (int)s.mode
                    | (s.Grounded ? 8 : 0)
                    | (s.rising ? 16 : 0)
                    | (s.jumpHeld ? 32 : 0)
                    | (s.lineReady ? 64 : 0)
                    | (s.leanReady ? 128 : 0)
                    | (s.boldReady ? 256 : 0)
                    | (s.rewindReady ? 512 : 0)
                    | (s.inv ? 1024 : 0)
                    | (s.low ? 2048 : 0)
                    | (s.facing + 1) << 12
                    | (s.coyote > 0 ? 1 << 15 : 0)
                    | (s.pillow + 1) << 16
            );
            if (s.pulls != 0)
                h.Mix((int)s.pulls);
            if (s.pullT > 0)
                h.Mix(R(s.pullT * 5) + 1000);
            if (s.coffees != 0)
                h.Mix((int)s.coffees ^ 0x5555);
            if (s.mode == Mode.Slam)
            {
                h.Mix(R(s.slamY));
                h.Mix(R(s.held.x * .3f));
            }
            if (s.mode == Mode.Nerve)
            {
                h.Mix(s.nerve);
                h.Mix(R(s.nerveD * 2));
            }
            if (s.mode == Mode.Rewind)
                h.Mix(R(s.modeT * 20));
            if ((s.looseA | s.looseB) != 0)
                for (int i = 0; i < 16; i++)
                {
                    byte v = s.Patch(i);
                    if (v != 0)
                        h.Mix(i * 1000 + (v < Motor.LooseGoneAt ? 1 : 2 + v / 40));
                }
        }
    }
}

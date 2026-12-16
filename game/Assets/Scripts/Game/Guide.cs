using System.Collections.Generic;
using System.Globalization;
using Hills.Core;
using UnityEngine;
using Grid = Hills.Core.Grid;

namespace Hills.Game
{
    /// <summary>
    /// "?": a daydreamer who knows the way. It goes ahead of Oi, leaves a seam to follow, waits wherever one can stand and bows out after a new best.
    /// The ways it knows were found by the solver (tools/guide.sh) and lie in Resources/Guide/ways.txt, one to a line: course, acts, goosebumps, seconds, run.
    /// </summary>
    public sealed class Guide
    {
        // ---------------------------------------------------------------- what it knows

        public sealed class Way
        {
            public int zone,
                rise;
            public string kit = "";
            public float time;
            internal string run;

            /// <summary>Whether all the acts it needs have been learned.</summary>
            public bool Can(in Kit k)
            {
                foreach (char c in kit)
                    if (
                        !(
                            c == 'u' ? k.line
                            : c == 'i' ? k.lean
                            : c == 'b' ? k.bold
                            : c == 'r' ? k.rewind
                            : c == 't' && k.turn
                        )
                    )
                        return false;
                return true;
            }
        }

        static List<Way> known;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Forget() => known = null;

        static List<Way> Known
        {
            get
            {
                if (known != null)
                    return known;
                known = new List<Way>();
                var t = Resources.Load<TextAsset>("Guide/ways");
                if (t == null)
                    return known;
                foreach (var l in t.text.Split('\n'))
                {
                    var w = l.Split(' ');
                    if (w.Length == 5)
                        known.Add(
                            new Way
                            {
                                zone = int.Parse(w[0]),
                                kit = w[1] == "-" ? "" : w[1],
                                rise = int.Parse(w[2]),
                                time = float.Parse(w[3], CultureInfo.InvariantCulture),
                                run = w[4],
                            }
                        );
                }
                known.Sort((a, b) => a.time.CompareTo(b.time));
                return known;
            }
        }

        /// <summary>The quickest way through a course with these acts, as the ground lies now. Null when nobody knows one.</summary>
        public static Way Best(int zone, in Kit kit, Grid g)
        {
            foreach (var w in Known)
                if (w.zone == zone && w.rise <= g.rise[zone] && w.Can(kit))
                    return w;
            return null;
        }

        /// <summary>The same as a run in the world: null when the ground has swollen up across it since.</summary>
        static Track Walk(Way w, RunDef rd, bool mirrored, Grid g)
        {
            var t = Track.Unpack(w.run, new Vector2(rd.room.ox, rd.room.oy));
            if (t == null)
                return null;
            if (mirrored)
                t.Flip(rd.room.w);
            for (float u = 0; u < t.time; u += 1 / 30f)
            {
                var q = t.At(u);
                if ((q.b & (Track.Bit.Gone | Track.Bit.Fast)) == 0 && g.IsRisen(Mathf.FloorToInt(q.p.x), Mathf.FloorToInt(q.p.y)))
                    return null;
            }
            return t;
        }

        // ---------------------------------------------------------------- where it is

        const float Lead = .85f,
            Pitch = .68f,
            Reach = .47f;
        static readonly Color blue = new Color(.80f, .93f, 1);
        Track track;
        float[] arc = new float[0];
        int zone,
            at;
        float first,
            now,
            near,
            fade,
            lost,
            hop,
            tilt,
            face = 1;
        bool leaving,
            waiting;
        Vector2 last;
        Kit acts;
        public bool Here => track != null && !leaving;
        public int Zone => track != null ? zone : 0;
        public Way Shown { get; private set; }

        /// <summary>Whether it came with the same acts in mind.</summary>
        public bool Means(in Kit k) =>
            k.line == acts.line && k.lean == acts.lean && k.bold == acts.bold && k.rewind == acts.rewind && k.turn == acts.turn;

        /// <summary>Starts to show the quickest way that can be walked just now. Says whether there is one.</summary>
        public bool Come(RunDef rd, in Kit kit, Grid g, bool mirrored, Vector2 oi, bool running)
        {
            foreach (var w in Known)
            {
                if (w.zone != rd.zone || w.rise > g.rise[rd.zone] || !w.Can(kit))
                    continue;
                var t = Walk(w, rd, mirrored, g);
                if (t == null)
                    continue;
                track = t;
                Shown = w;
                acts = kit;
                zone = rd.zone;
                leaving = false;
                int n = t.Count;
                if (arc.Length < n)
                    arc = new float[n];
                var was = t.At(0).p;
                arc[0] = 0;
                for (int i = 1; i < n; i++)
                {
                    var q = t.At(i / (float)Track.Rate).p;
                    float d = (q - was).magnitude;
                    arc[i] = arc[i - 1] + (d > 3 ? 0 : d);
                    was = q;
                }
                first = 0;
                while (first < 1.1f && Arc(first) < 8.5f)
                    first += 1 / 30f; // at the start it waits where it can be seen
                Again();
                if (running)
                {
                    at = Anywhere(oi);
                    near = now = at / (float)Track.Rate;
                }
                last = t.At(now).p;
                return true;
            }
            return false;
        }

        /// <summary>Back to the start, for another go.</summary>
        public void Again()
        {
            if (track == null)
                return;
            at = 0;
            now = near = 0;
            fade = 0;
            lost = 0;
            last = track.At(0).p;
        }

        public void Leave()
        {
            if (track != null)
                leaving = true;
        }

        public void Gone()
        {
            track = null;
            leaving = false;
        }

        public Vector2 Spot => track.At(now).p + new Vector2(0, .25f);

        int Anywhere(Vector2 p)
        {
            int hit = at;
            float best = float.MaxValue;
            for (int i = 0; i < track.Count; i += 2)
            {
                var q = track.At(i / (float)Track.Rate);
                if ((q.b & (Track.Bit.Gone | Track.Bit.Fast)) != 0)
                    continue;
                float d = (q.p - p).sqrMagnitude + Mathf.Abs(i - at) * .012f;
                if (d < best)
                {
                    best = d;
                    hit = i;
                }
            }
            return hit;
        }

        /// <summary>The next moment in which it can stand still, or the end.</summary>
        float Stop(float t)
        {
            float f = track.Firm(t);
            return f < t - .02f ? track.time : f;
        }

        public void Tick(float dt, Vector2 oi, bool running)
        {
            if (track == null)
                return;
            fade = Mathf.MoveTowards(fade, leaving ? 0 : 1, dt * (leaving ? 1.6f : 3));
            if (leaving)
            {
                now = Mathf.Min(now + dt * .4f, track.time);
                if (fade <= 0)
                    Gone();
                return;
            }
            if (running)
            {
                near = track.Near(oi, ref at);
                lost = (track.At(near).p - oi).sqrMagnitude > 25 ? lost + dt : 0;
                if (lost > .35f)
                {
                    at = Anywhere(oi);
                    near = at / (float)Track.Rate;
                    lost = 0;
                }
            }
            else
            {
                at = 0;
                near = 0;
            }
            float goal = running ? Stop(near + Lead) : first;
            waiting = now >= goal - .001f;
            if (!waiting)
                now = Mathf.Min(goal, now + dt * (1 + Mathf.Clamp((goal - now) * 1.3f, 0, 1.5f)));
            else if (now > goal + 1.6f)
                now = Mathf.Max(goal, now - dt * 5);
            var p = Spot;
            float vx = dt > 0 ? (p.x - last.x) / dt : 0;
            last = p;
            float lean = waiting ? 0 : Mathf.Clamp(vx * .022f, -.42f, .42f);
            tilt = Mathf.Lerp(tilt, lean, 1 - Mathf.Exp(-dt * 9));
            hop = waiting ? hop + dt : 0;
            face = Mathf.Lerp(face, waiting && oi.x < p.x ? -1 : 1, 1 - Mathf.Exp(-dt * 8));
        }

        // ---------------------------------------------------------------- how it looks

        /// <summary>The place that lies s tiles along the way.</summary>
        Vector2 Along(float s, out Track.Bit b)
        {
            int a = 0,
                z = track.Count - 1;
            while (a < z)
            {
                int m = (a + z) >> 1;
                if (arc[m] < s)
                    a = m + 1;
                else
                    z = m;
            }
            float t = a,
                d = a > 0 ? arc[a] - arc[a - 1] : 0;
            if (d > 0)
                t = a - (arc[a] - s) / d;
            var q = track.At(t / Track.Rate);
            b = q.b;
            return q.p;
        }

        float Arc(float t)
        {
            float f = Mathf.Clamp(t * Track.Rate, 0, track.Count - 1);
            int i = (int)f,
                j = Mathf.Min(i + 1, track.Count - 1);
            return Mathf.Lerp(arc[i], arc[j], f - i);
        }

        public void Draw(Cutouts felt, Cutouts threads, InkMesh ink, float clock, Vector2 cam, float hw, float hh)
        {
            if (track == null)
                return;
            var kit = threads.sheet;
            float from = Arc(near - .12f),
                to = Arc(now);
            var stitch = kit.Has("stitch") ? kit["stitch"] : null;
            // the seam: every stitch keeps its place, only the youngest is still being pulled through
            if (stitch != null)
                for (int i = Mathf.Max(0, Mathf.CeilToInt(from / Pitch)); i * Pitch < to; i++)
                {
                    float s = i * Pitch,
                        grown = Mathf.Clamp01((to - s) / Pitch),
                        a = fade * Mathf.Clamp01((s - from) / 1.6f) * .96f;
                    var p = Along(s, out var b);
                    var q = Along(s + Reach, out var c);
                    var d = q - p;
                    if (((b | c) & (Track.Bit.Gone | Track.Bit.Fast)) != 0 || d.sqrMagnitude < .03f || d.sqrMagnitude > .3f)
                        continue;
                    var mid = (p + q) * .5f;
                    if (Mathf.Abs(mid.x - cam.x) > hw + 1 || Mathf.Abs(mid.y - cam.y) > hh + 1)
                        continue;
                    threads.Drop(stitch, mid, .8f + .2f * grown, Mathf.Atan2(d.y, d.x), new Color(1, 1, 1, a * grown));
                }
            foreach (var w in track.lines)
                if (w.z > near - .1f && w.z < now)
                {
                    float k = Mathf.Clamp01((now - w.z) * 6);
                    threads.Put(
                        kit["drawn_line"],
                        new Vector2(w.x, w.y - .08f),
                        new Vector2(k, 0),
                        new Vector2(0, 1),
                        new Color(blue.r, blue.g, blue.b, fade * (.5f + .12f * Mathf.Sin(clock * 5)))
                    );
                }
            var here = track.At(now);
            if ((here.b & Track.Bit.Gone) != 0)
                return;
            float up = waiting ? Mathf.Abs(Mathf.Sin(hop * 4.4f)) * .42f : 0,
                bob = Mathf.Sin(clock * 2.6f) * .09f,
                size =
                    ((here.b & Track.Bit.Fast) != 0 ? .62f : .98f) * Mathf.SmoothStep(.4f, 1, fade) * (leaving ? 1 + (1 - fade) * .5f : 1),
                turn = -tilt + Mathf.Sin(clock * 1.7f) * .06f + (leaving ? (1 - fade) * 5 : 0);
            var at_ = here.p + new Vector2(0, .22f + up + bob + (leaving ? (1 - fade) * 2.2f : 0));
            ink.Glow(at_, 1.9f, blue, .42f * fade);
            var y = new Vector2(-Mathf.Sin(turn), Mathf.Cos(turn)) * size;
            var x = new Vector2(y.y, -y.x) * Mathf.Lerp(.82f, 1, Mathf.Abs(face));
            felt.Put(Figure.Sheet["dream"], at_ - y * .66f, x, y, new Color(1.04f, 1.04f, 1.04f, fade));
        }
    }

    public sealed partial class Main
    {
        readonly Guide guide = new Guide();
        Cutouts guideCut;
        float stuckT;

        /// <summary>Whether somebody knows a way through this course that is clearly quicker than the best so far.</summary>
        bool Better(int z)
        {
            var w = Guide.Best(z, kit, grid);
            return w != null && (p.best[z] <= 0 || p.best[z] > w.time * 1.04f + .1f);
        }

        /// <summary>For the menu: only where it makes sense to ask.</summary>
        public bool CanAsk =>
            !guide.Here && !staged && !InScene && world.runs[zone] != null && world.runs[zone].Valid && Guide.Best(zone, kit, grid) != null;
        public bool Guided => guide.Here;

        public void Ask(bool on)
        {
            if (!on)
            {
                guide.Leave();
                tries = dull = 0;
                stuckT = 0;
                return;
            }
            if (Follow())
                hud.Hint("the ? knows the way. follow its thread", 5, true);
        }

        bool Follow()
        {
            var rd = world.runs[zone];
            if (rd == null || !rd.Valid || !guide.Come(rd, kit, grid, p.act == 2, oi.pos.U(), running))
                return false;
            Sfx.Play("pull", 1.26f);
            fx.Sparks(guide.Spot, 14, 8, idea, 3, .6f);
            fx.Ring(guide.Spot, .2f, 1.8f, .4f, idea.A(.8f));
            return true;
        }

        /// <summary>Somebody who has tried again and again without getting there, or without getting any better, is shown how.</summary>
        void Guiding(float dt)
        {
            if (guide.Zone != 0 && guide.Zone != zone)
                guide.Gone();
            if (title || staged)
                return;
            if (guide.Here && !running && !guide.Means(kit) && !Follow())
                guide.Leave();
            guide.Tick(dt, oi.pos.U(), running);
            if (running)
                stuckT += dt;
            if (running || guide.Here || !Prefs.Tips || InScene)
                return;
            var rd = world.runs[zone];
            if (rd == null || !rd.Valid || (oi.pos - rd.spawn).Length > 4)
                return;
            bool never = p.clears[zone] == 0;
            if (never ? tries < 6 || stuckT < 50 : dull < 8)
                return;
            if (!Better(zone) || !Follow())
            {
                stuckT = 0;
                dull = 0;
                tries = 0;
                return;
            }
            hud.Hint(never ? "the ? has dreamt of this. follow its thread" : "the ? has dreamt of a quicker way. follow its thread", 7);
        }

        /// <summary>A lap is over. What the guide makes of it.</summary>
        void Followed(int z, float T, bool record)
        {
            stuckT = 0;
            var w = Guide.Best(z, kit, grid);
            if (record && p.act > 0 && w != null && T < w.time * 1.02f && Once("heart" + z))
                hud.Then("BY HEART", "nobody knows a quicker way through " + world.runs[z].title, 3.2f, Look.Gold, true);
            if (!guide.Here)
                return;
            if (!record)
            {
                guide.Again();
                return;
            }
            fx.Sparks(guide.Spot, 20, 12, idea, 6, .8f);
            guide.Leave();
        }
    }
}

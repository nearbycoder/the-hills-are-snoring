using Hills.Core;
using TMPro;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>What stands at the start and at the finish of a course: an arrow with its name, a curtain of ribbons to run through, an embroidery hoop to arrive in.</summary>
    public sealed class Gate
    {
        readonly RunDef run;
        readonly Transform t;
        readonly TextMeshPro title,
            time,
            crowd;
        readonly Vector2 foot,
            mid,
            board;
        readonly float high,
            way;
        readonly int strips;
        readonly float wide;
        readonly float[] bend,
            bendV;
        float busy,
            lit,
            size = 1,
            sizeV,
            turn,
            turnV,
            sign,
            signV,
            refresh,
            show;
        static Sheet Sheet => Hills.Game.Sheet.Kit;

        public Gate(Transform parent, RunDef run)
        {
            this.run = run;
            foot = new Vector2((run.start.x0 + run.start.x1) * .5f, run.start.y0);
            high = run.start.H;
            mid = run.finish.Center.U();
            wide = Mathf.Max(1.9f, run.start.x1 - run.start.x0 - .4f);
            strips = Mathf.RoundToInt(wide / .385f);
            bend = new float[strips];
            bendV = new float[strips];
            bool flat = run.hasSpawn && run.start.x1 - run.start.x0 > high;
            float side = run.spawn.x > foot.x ? 1 : -1;
            way =
                flat ? -side
                : run.Way.x < 0 ? -1
                : 1;
            board = flat
                ? new Vector2(side < 0 ? run.start.x0 - 1.7f : run.start.x1 + 1.7f, Mathf.Floor(run.spawn.y) + 1.95f) // the strip is a hole in the floor or in the ceiling: the arrow stands in the hall
                : foot + new Vector2(-way * 2.42f, high > 3.5f ? 2.62f : 1.95f);
            t = new GameObject("gate " + run.zone).transform;
            t.SetParent(parent, false);
            title = Line(Type.Round, .54f, .52f, Look.Cream);
            time = Line(Type.Black, .47f, -.07f, Look.Cream);
            crowd = Line(Type.Black, .44f, -.58f, Look.Hex("FFCB52"));
            crowd.alignment = way > 0 ? TextAlignmentOptions.CaplineRight : TextAlignmentOptions.CaplineLeft;
            crowd.transform.position = new Vector3(board.x - way * .78f, board.y - .58f); // beside Oi, who waits in front of it
            title.text = run.title;
            float w = title.preferredWidth;
            if (w > 2.72f)
                title.fontSize *= 2.72f / w;
        }

        TextMeshPro Line(TMP_FontAsset f, float size, float y, Color c)
        {
            var q = Type.World(t, "text", f, size, Look.Back + 2);
            q.alignment = TextAlignmentOptions.Capline;
            q.color = c;
            q.rectTransform.sizeDelta = new Vector2(4, 1);
            q.transform.position = new Vector3(board.x - way * .24f, board.y + y);
            return q;
        }

        /// <summary>Somebody runs through the ribbons.</summary>
        public void Pass(float v)
        {
            for (int i = 0; i < strips; i++)
                bendV[i] += (Mathf.Abs(v) < 2 ? (i * 2 < strips ? -9 : 9) : v) * (.95f + .4f * Mathf.Sin(i * 2.4f + 1));
            signV += v * 3;
        }

        /// <summary>Somebody arrives in the hoop.</summary>
        public void Arrive(float k)
        {
            sizeV = Mathf.Min(9, sizeV + k * 2.4f);
            turnV += k * 26 * (turnV < 0 ? -1 : 1);
        }

        static void Spring(ref float x, ref float v, float to, float k, float d, float dt)
        {
            v += ((to - x) * k - v * d) * dt;
            x += v * dt;
        }

        public void Tick(float dt, float clock, Econ econ)
        {
            for (int i = 0; i < 2; i++)
            {
                for (int j = 0; j < strips; j++)
                    Spring(
                        ref bend[j],
                        ref bendV[j],
                        Mathf.Sin(clock * 1.3f + j * .8f + foot.x) * .06f + Mathf.Sin(clock * (4.3f + j * .31f) + j * 2) * .10f * busy,
                        44,
                        3.4f,
                        dt * .5f
                    );
                Spring(ref size, ref sizeV, 1, 240, 11, dt * .5f);
                Spring(ref turn, ref turnV, Mathf.Sin(clock * .8f) * 2.2f, 90, 5.5f, dt * .5f);
                Spring(ref sign, ref signV, 0, 70, 5, dt * .5f);
            }
            show = Mathf.MoveTowards(show, Main.I.title ? 0 : 1, dt * 2.4f);
            refresh -= dt;
            if (refresh > 0)
                return;
            refresh = .4f;
            double b = econ.p.best[run.zone];
            int n = econ.Reflexes(run.zone);
            busy = Mathf.Min(1, n * .07f);
            time.text = b <= 0 ? "nobody yet" : "best " + Num.Clock(b);
            crowd.text = n <= 0 ? "" : Num.Text(n) + (n == 1 ? " Reflex" : " Reflexes");
            title.transform.localPosition = new Vector3(title.transform.localPosition.x, board.y + (n > 0 ? .52f : .45f));
            time.transform.localPosition = new Vector3(time.transform.localPosition.x, board.y + (n > 0 ? -.07f : -.14f));
        }

        /// <summary>back: behind the ground and the crowd, front: in front of Oi, so that it really runs through.</summary>
        public void Draw(Cutouts back, Cutouts front, InkMesh glow, float clock, bool running, float since)
        {
            float a = show * show * (3 - 2 * show);
            if (t.gameObject.activeSelf != a > 0)
                t.gameObject.SetActive(a > 0);
            var white = Color.white;
            var s = Sheet;
            if (run.hasStart)
            {
                float lean = sign * Mathf.Deg2Rad * .12f;
                if (a > 0)
                    back.Drop(
                        s["sign_start"],
                        board + new Vector2(0, (a - 1) * 1.2f),
                        new Vector2(way, way * lean * .4f),
                        new Vector2(-lean, 1),
                        white.A(a)
                    );
                title.alpha = time.alpha = crowd.alpha = a;
                float top = foot.y + high - .14f;
                for (int layer = 0; layer < 2; layer++)
                for (int i = 0; i < strips; i++)
                { // every other ribbon hangs in front of Oi, so that it really runs through
                    if ((i & 1) != layer)
                        continue;
                    var c = s["ribbon_" + (i * 5 + run.zone * 2) % 6];
                    float x = ((i + .5f) / strips - .5f) * wide;
                    (layer == 0 ? back : front).Hang(
                        c,
                        new Vector2(foot.x + x, top - layer * .02f),
                        (high - .20f) / (c.box.w - c.box.y),
                        Mathf.Clamp(-bend[i], -1.5f, 1.5f),
                        white,
                        9
                    );
                }
                front.Drop(s["ribbon_rod"], new Vector2(foot.x, top + .02f), new Vector2((wide + .5f) / 2.6f, 0), new Vector2(0, 1), white);
                if (!running)
                    glow.Glow(foot + new Vector2(0, .9f), 2.6f, Look.Cream, .12f + .05f * Mathf.Sin(clock * 3));
            }
            if (run.hasFinish)
            {
                float flash = Mathf.Exp(-since * 5);
                lit = Mathf.MoveTowards(lit, running || flash > .1f ? 1 : 0, Time.deltaTime * 5);
                glow.Glow(
                    mid,
                    4.2f + lit * .8f + flash * 2.4f,
                    Look.Gold,
                    (.14f + .24f * lit) + .08f * lit * Mathf.Sin(clock * 5) + flash * .6f
                );
                back.Drop(
                    s["hoop"],
                    mid + new Vector2(0, Mathf.Sin(clock * 1.4f) * .05f),
                    size * (.94f + lit * .06f),
                    turn * Mathf.Deg2Rad,
                    Color.Lerp(new Color(.72f, .70f, .92f), white, lit)
                );
            }
        }
    }
}

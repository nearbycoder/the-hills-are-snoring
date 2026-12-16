using System.Collections.Generic;
using Hills.Core;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>A nerve as a picture: a cord sewn onto the giant, frayed where one can get in, with sparks that show where it goes.</summary>
    public sealed class NerveView
    {
        public readonly Nerve nerve;
        readonly int index;
        readonly Material mat;
        float ride,
            hot,
            at,
            on = 1;
        const float Thick = .15f,
            Room = .46f;
        readonly List<Vector3> v = new List<Vector3>();
        readonly List<Vector4> uv = new List<Vector4>(),
            k = new List<Vector4>();
        readonly List<Vector2> side = new List<Vector2>();
        readonly List<int> idx = new List<int>();

        public NerveView(Nerve n, int index, Transform parent, int act)
        {
            nerve = n;
            this.index = index;
            mat = Look.Mat("Nerve");
            mat.SetFloat("_Len", n.Length);
            mat.SetFloat("_Two", n.twoWay ? 1 : 0);
            mat.SetFloat("_On", 1);
            mat.SetColor("_Ply0", Look.Hex(act == 3 ? "1FA58E" : "2FC8A8").linear);
            mat.SetColor("_Ply1", Look.Hex("C9FFE9").linear);
            mat.SetColor("_Spark", Look.Hex("FFC65A").linear);
            mat.SetColor("_Stitch", Look.Hex("FFF0D6").linear);
            Cord();
            int e = n.path.Length;
            Vector2 a = n.path[0].U(),
                b = n.path[e - 1].U();
            Fray(a, (a - n.path[1].U()).normalized, 7, 78, .62f, 0);
            if (n.twoWay)
                Fray(b, (b - n.path[e - 2].U()).normalized, 7, 78, .62f, n.Length);
            else
                Fray(b, (b - n.path[e - 2].U()).normalized, 3, 34, .40f, n.Length);
            var m = new Mesh { name = "nerve" };
            m.SetVertices(v);
            m.SetUVs(0, uv);
            m.SetUVs(1, k);
            m.SetUVs(2, side);
            m.SetTriangles(idx, 0);
            m.RecalculateBounds();
            var box = m.bounds;
            box.Expand(1.2f);
            m.bounds = box;
            var go = new GameObject("nerve");
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = m;
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            r.sortingOrder = Look.Ground + 2;
            RoomView.Plain(r);
        }

        /// <summary>The way Oi is carried, with its corners rounded off.</summary>
        void Cord()
        {
            var p = new List<Vector2>();
            var q = nerve.path;
            int e = q.Length;
            for (int i = 0; i < e; i++)
            {
                Vector2 c = q[i].U();
                if (i == 0 || i == e - 1)
                {
                    p.Add(c);
                    continue;
                }
                Vector2 a = q[i - 1].U() - c,
                    b = q[i + 1].U() - c;
                float l = Mathf.Min(1.1f, a.magnitude * .5f, b.magnitude * .5f);
                Vector2 s = c + a.normalized * l,
                    t = c + b.normalized * l;
                for (int j = 0; j <= 8; j++)
                {
                    float f = j / 8f;
                    p.Add((1 - f) * (1 - f) * s + 2 * f * (1 - f) * c + f * f * t);
                }
            }
            float all = 0;
            for (int i = 1; i < p.Count; i++)
                all += (p[i] - p[i - 1]).magnitude;
            float scale = nerve.Length / all, // the rounded way is a little shorter; the sparks should not notice
                d = 0;
            int from = v.Count,
                n = p.Count;
            for (int i = -1; i <= n; i++)
            {
                int j = Mathf.Clamp(i, 0, n - 1);
                Vector2 dir = (
                    (j + 1 < n ? p[j + 1] - p[j] : Vector2.zero).normalized + (j > 0 ? p[j] - p[j - 1] : Vector2.zero).normalized
                ).normalized;
                if (i > 0 && i < n)
                    d += (p[i] - p[i - 1]).magnitude * scale;
                float over = i < 0 ? -Room
                    : i == n ? Room
                    : 0,
                    l = Room,
                    r = Room;
                Vector2 at = p[j] + dir * over,
                    w = new Vector2(-dir.y, dir.x);
                if (j > 0 && j < n - 1)
                {
                    Vector2 a = p[j] - p[j - 1],
                        b = p[j + 1] - p[j];
                    float bend = (a.x * b.y - a.y * b.x) / Mathf.Max(1e-5f, a.magnitude * b.magnitude * (a.magnitude + b.magnitude) * .5f);
                    if (bend > 0)
                        l = Mathf.Min(Room, .9f / bend);
                    else if (bend < 0)
                        r = Mathf.Min(Room, -.9f / bend);
                } // on the inside of a bend there is less room
                Two(at - w * r, at + w * l, d + over, r, l, 0, Thick, default);
            }
            Join(from);
        }

        /// <summary>Loose ends that stand away from the end of the cord.</summary>
        void Fray(Vector2 foot, Vector2 dir, int count, float open, float reach, float along)
        {
            for (int c = 0; c < count; c++)
            {
                float f = count == 1 ? 0 : c / (count - 1f) * 2 - 1,
                    turn = f * open,
                    l = reach * (.86f + .28f * Rnd(c * 7 + index)) * (1 - .12f * Mathf.Abs(f));
                Vector2 to = Quaternion.Euler(0, 0, turn) * dir,
                    s = foot - dir * .16f,
                    m = foot + dir * reach * .28f,
                    t = foot + to * l;
                int from = v.Count;
                for (int i = 0; i <= 10; i++)
                {
                    float q = i / 10f;
                    Vector2 at = (1 - q) * (1 - q) * s + 2 * q * (1 - q) * m + q * q * t,
                        g = (2 * (1 - q) * (m - s) + 2 * q * (t - m)).normalized;
                    if (i == 10)
                        at += g * .07f;
                    Vector2 w = new Vector2(-g.y, g.x) * .2f;
                    Two(
                        at - w,
                        at + w,
                        along + (along > 0 ? 1 : -1) * q * l,
                        .2f,
                        .2f,
                        q,
                        .062f,
                        new Vector4(foot.x, foot.y, c + index * 3, 1)
                    );
                }
                Join(from);
            }
        }

        void Two(Vector2 a, Vector2 b, float along, float w0, float w1, float t, float thick, Vector4 q)
        {
            v.Add(a);
            v.Add(b);
            uv.Add(new Vector4(along, -w0, t, thick));
            uv.Add(new Vector4(along, w1, t, thick));
            k.Add(q);
            k.Add(q);
            var s = (b - a).normalized;
            side.Add(s);
            side.Add(s);
        }

        void Join(int from)
        {
            for (int a = from; a + 3 < v.Count; a += 2)
            {
                idx.Add(a);
                idx.Add(a + 1);
                idx.Add(a + 3);
                idx.Add(a);
                idx.Add(a + 3);
                idx.Add(a + 2);
            }
        }

        static float Rnd(int n)
        {
            uint h = (uint)(n * 374761393 + 668265263);
            h = (h ^ (h >> 13)) * 1274126177;
            return ((h ^ (h >> 16)) & 0xFFFF) / 65535f;
        }

        public void Tick(float dt, in MotorState s, bool mine, bool awake)
        {
            bool inside = mine && s.mode == Mode.Nerve && s.nerve == index;
            if (inside)
            {
                at = s.nerveD;
                hot = 1;
            }
            ride = Mathf.MoveTowards(ride, inside ? 1 : 0, dt * (inside ? 12 : 5));
            hot = Mathf.MoveTowards(hot, 0, dt * 1.6f);
            on = Mathf.MoveTowards(on, awake ? 1 : 0, dt * 2);
            mat.SetVector("_Ride", new Vector4(at, ride, 0, 0));
            mat.SetFloat("_Hot", hot * hot * .55f);
            mat.SetFloat("_On", on);
        }

        public void Remove() => Object.Destroy(mat);
    }
}

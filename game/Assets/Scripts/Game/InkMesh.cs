using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.Rendering;

namespace Hills.Game
{
    /// <summary>Shapes the Ink shader knows.</summary>
    public enum Shape
    {
        Bang,
        Zed,
        Query,
        Underline,
        Glow,
        Spark,
        Lint,
        Thread,
        Ring,
        Arrow,
        Box,
        Breath,
        Dot,
    }

    /// <summary>One mesh that is filled with little quads every frame: everything that is type, light or dust goes through here in a handful of draw calls.</summary>
    public sealed class InkMesh
    {
        [StructLayout(LayoutKind.Sequential)]
        struct Vx
        {
            public Vector3 p;
            public Color c;
            public Vector4 uv,
                k;
        } // Unity wants the attributes in this order

        static readonly VertexAttributeDescriptor[] layout =
        {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.Float32, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord1, VertexAttributeFormat.Float32, 4),
        };
        Vx[] v = new Vx[4 * 256];
        int n;
        readonly Mesh mesh;
        int capacity;
        public readonly MeshRenderer view;

        public InkMesh(Transform parent, string name, int order, Material mat)
        {
            mesh = new Mesh { name = name };
            mesh.MarkDynamic();
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            view = go.AddComponent<MeshRenderer>();
            view.sharedMaterial = mat;
            view.sortingOrder = order;
            view.shadowCastingMode = ShadowCastingMode.Off;
            view.receiveShadows = false;
            view.lightProbeUsage = LightProbeUsage.Off;
            view.reflectionProbeUsage = ReflectionProbeUsage.Off;
        }

        public void Begin() => n = 0;

        /// <summary>A quad around c spanned by the half axes ax and ay. uv runs over the given rectangle.</summary>
        public void Quad(Vector2 c, Vector2 ax, Vector2 ay, Vector4 uv, Vector4 k, Color col, float z = 0, float w = 0)
        {
            if (n + 4 > v.Length)
                System.Array.Resize(ref v, v.Length * 2);
            void P(float sx, float sy, float u, float t)
            {
                v[n].p = new Vector3(c.x + ax.x * sx + ay.x * sy, c.y + ax.y * sx + ay.y * sy, 0);
                v[n].uv = new Vector4(u, t, z, w);
                v[n].k = k;
                v[n].c = col;
                n++;
            }
            P(-1, -1, uv.x, uv.y);
            P(-1, 1, uv.x, uv.w);
            P(1, 1, uv.z, uv.w);
            P(1, -1, uv.z, uv.y);
        }

        /// <summary>A shape in its own -1..1 square.</summary>
        public void Put(Shape s, Vector2 at, float rx, float ry, float turn, Color c, float a = 0, float b = 0, float d = 0)
        {
            float q = Mathf.Cos(turn),
                r = Mathf.Sin(turn);
            Quad(at, new Vector2(q * rx, r * rx), new Vector2(-r * ry, q * ry), new Vector4(-1, -1, 1, 1), new Vector4((int)s, a, b, d), c);
        }

        public void Glow(Vector2 at, float r, Color c, float k) => Put(Shape.Glow, at, r, r, 0, new Color(c.r, c.g, c.b, k));

        /// <summary>The outline of a "!". feet is the lower end of the dot; skew leans the head over without moving the feet.</summary>
        public void Bang(Vector2 feet, float sx, float sy, float skew, float weight, Color c, float flip = 1)
        {
            const float x1 = .64f,
                y0 = -.14f,
                y1 = 1.6f;
            Vector2 X = new Vector2(sx, 0),
                Y = new Vector2(skew, sy * flip);
            Quad(
                feet + Y * ((y0 + y1) * .5f),
                X * x1,
                Y * ((y1 - y0) * .5f),
                new Vector4(-x1, y0, x1, y1),
                new Vector4((int)Shape.Bang, weight, 0, 0),
                c
            );
        }

        public void End()
        {
            int q = n / 4;
            if (q > capacity || capacity == 0)
            {
                capacity = Mathf.Max(256, Mathf.NextPowerOfTwo(Mathf.Max(q, 1)));
                mesh.Clear();
                mesh.SetVertexBufferParams(capacity * 4, layout);
                var idx = new int[capacity * 6];
                for (int i = 0; i < capacity; i++)
                {
                    int a = i * 4,
                        b = i * 6;
                    idx[b] = a;
                    idx[b + 1] = a + 1;
                    idx[b + 2] = a + 2;
                    idx[b + 3] = a;
                    idx[b + 4] = a + 2;
                    idx[b + 5] = a + 3;
                }
                mesh.SetIndexBufferParams(idx.Length, IndexFormat.UInt32);
                mesh.SetIndexBufferData(idx, 0, 0, idx.Length, MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices);
            }
            if (n > 0)
                mesh.SetVertexBufferData(
                    v,
                    0,
                    0,
                    n,
                    0,
                    MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices | MeshUpdateFlags.DontNotifyMeshUsers
                );
            mesh.subMeshCount = 1;
            mesh.SetSubMesh(
                0,
                new SubMeshDescriptor(0, q * 6),
                MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices
            );
            mesh.bounds = new Bounds(Vector3.zero, new Vector3(1e5f, 1e5f, 10));
            view.enabled = q > 0;
        }
    }
}

using UnityEngine;

namespace Hills.Game
{
    /// <summary>A piece of hanging quilt that can be lifted.</summary>
    public sealed class Veil
    {
        public readonly Transform t;
        readonly Material m;
        readonly MeshRenderer r;
        public float lift,
            to,
            speed = 1.1f;
        public int zone;
        public Vector4 box;

        public Veil(Transform parent, string name, int order, float scale, float fold)
        {
            m = Look.Mat("Veil");
            m.SetTexture("_Shape", Art.Tex("fabric/quilt_shape"));
            m.SetTexture("_Patch", Art.Tex("fabric/quilt_patch"));
            m.SetFloat("_Scale", scale);
            m.SetFloat("_Fold", fold);
            m.SetFloat("_Sway", .5f);
            var g = new GameObject(name);
            t = g.transform;
            t.SetParent(parent, false);
            g.AddComponent<MeshFilter>().sharedMesh = RoomView.Quad(0, 0, 1, 1);
            r = g.AddComponent<MeshRenderer>();
            r.sharedMaterial = m;
            r.sortingOrder = order;
            RoomView.Plain(r);
            Colours(Look.Hex("C8566A"), Look.Hex("E2A04F"), Look.Hex("5C7FB8"));
        }

        public void Colours(Color a, Color b, Color c, Color? cord = null)
        {
            m.SetVector("_C0", a.linear);
            m.SetVector("_C1", b.linear);
            m.SetVector("_C2", c.linear);
            m.SetVector("_Cord", (cord ?? Look.Hex("FFE2A0")).linear);
        }

        public void Place(float x, float y, float w, float h)
        {
            box = new Vector4(x, y, w, h);
            t.localPosition = new Vector3(x, y - 1.2f);
            t.localScale = new Vector3(w, h + 1.2f, 1);
            m.SetVector("_Box", box);
        }

        public float Lamp
        {
            set => m.SetFloat("_Lamp", value);
        }

        public void Show()
        {
            r.enabled = lift < .995f;
            m.SetFloat("_Lift", lift);
        }

        public void Tick(float dt)
        {
            lift = Mathf.MoveTowards(lift, to, dt * speed);
            Show();
        }
    }
}

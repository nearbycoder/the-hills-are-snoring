using Hills.Core;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Hills.Game
{
    /// <summary>What lies behind the courses: the countryside at dusk, the inside of the quilt, the dream, the morning, or the inside of an ear.</summary>
    public enum Scenery
    {
        Outside,
        Covers,
        Dream,
        Morning,
        Ear,
    }

    /// <summary>The colours of one course. Numb is how cloth looks when nobody has been there for a while, awake is how it looks under running feet.</summary>
    public sealed class Palette
    {
        public string cloth = "quilt";
        public float scale = 1 / 32f;
        public Color n0,
            n1,
            n2,
            w0,
            w1,
            w2,
            thread,
            cordN,
            cordW,
            deep,
            skyTop,
            skyMid,
            skyLow,
            sun,
            fill,
            ground,
            haze;
        public Scenery scenery;
    }

    /// <summary>Colours, materials, draw order. All decisions about how things look in one place.</summary>
    public static class Look
    {
        // draw order, back to front
        public const int Sky = -100,
            Moon = -92,
            Clouds = -88,
            Peaks = -80,
            Giant = -70,
            Far = -62,
            Mid = -60,
            Near = -58,
            Back = -30,
            Crowd = -20,
            Ground = 0,
            Props = 10,
            Label = 14,
            Hero = 30,
            Fx = 40,
            Words = 50;

        public static readonly Color Cream = Hex("FFF2D8"),
            Ink = Hex("17132E"),
            Gold = Hex("FFC94A"),
            Amber = Hex("FF9A3C"),
            Pink = Hex("FF3D7F"),
            Mint = Hex("5FE0B0"),
            Night = Hex("1C1B3F"),
            Plum = Hex("4B3A73");

        public static Color Hex(string s)
        {
            ColorUtility.TryParseHtmlString("#" + s, out var c);
            return c;
        }

        static Color L(string s) => Hex(s).linear;

        public static Color A(this Color c, float a) => new Color(c.r, c.g, c.b, a);

        public static Color Bright(this Color c, float k) => new Color(c.r * k, c.g * k, c.b * k, c.a);

        public static Vector2 U(this V2 v) => new Vector2(v.x, v.y);

        public static V2 S(this Vector2 v) => new V2(v.x, v.y);

        static Palette Make(
            string numb,
            string awake,
            string sky,
            string thread = "FFF0D6",
            string cordN = "C9B9E8",
            string cordW = "FFE2A0",
            string deep = "1B1C46"
        )
        {
            var n = numb.Split(' ');
            var w = awake.Split(' ');
            var s = sky.Split(' ');
            return new Palette
            {
                n0 = L(n[0]),
                n1 = L(n[1]),
                n2 = L(n[2]),
                w0 = L(w[0]),
                w1 = L(w[1]),
                w2 = L(w[2]),
                skyTop = L(s[0]),
                skyMid = L(s[1]),
                skyLow = L(s[2]),
                thread = L(thread),
                cordN = L(cordN),
                cordW = L(cordW),
                deep = L(deep),
                sun = new Color(1.35f, .92f, .66f),
                fill = new Color(.50f, .56f, .92f),
                ground = new Color(.30f, .22f, .42f),
                haze = L(s[1]),
            };
        }

        static Palette Skin(string patches, string awake)
        {
            var q = Make("7A4A5E 94596A B0727A", awake, patches, "FFE2C4", "C98B8B", "FFD9A8", "3A1F3C");
            q.cloth = "skin";
            q.scenery = Scenery.Covers;
            q.sun = new Color(1.25f, .95f, .72f);
            q.fill = new Color(.62f, .46f, .66f);
            q.ground = new Color(.42f, .22f, .34f);
            return q;
        }

        static Palette Morning(string numb, string awake, string sky)
        {
            var q = Make(numb, awake, sky, "FFF6E4", "E6ECFF", "FFE9B8", "2B4A86");
            q.cloth = "flannel";
            q.scenery = Scenery.Morning;
            q.sun = new Color(1.5f, 1.12f, .78f);
            q.fill = new Color(.62f, .74f, 1.02f);
            q.ground = new Color(.46f, .36f, .46f);
            return q;
        }

        static Palette[] outside,
            covers,
            morning;
        static Palette dream,
            ear;

        public static Palette Of(Room r, int act)
        {
            var q = Of(r.zone, act);
            return r.name == "ear" ? ear : q;
        }

        /// <summary>The colours of a course in an act. Course 0 is the dream.</summary>
        public static Palette Of(int zone, int act = 1)
        {
            if (outside == null)
            {
                outside = new[]
                {
                    Make("2E3A6B 40508A 55508C", "F6B45C F3C98B E98F5A", "26305F C86F8C FFB27A"),
                    Make("2E3A6B 40508A 55508C", "F6B45C F3C98B E98F5A", "26305F C86F8C FFB27A"),
                    Make("23486B 2F6A7D 4C5F92", "F2C14E F7DDA4 E6A15A", "1F3A66 7E6BB0 FFA98F", cordN: "BFD9E8"),
                    Make("3D2F6B 5A3F86 2F4E86", "F9A56B F6D08A E8845C", "2B2560 A85C9C FF9E7C", cordN: "D9B4E6"),
                    Make("1F4A57 2C6B68 3E5A7C", "F4B77B F9E0B0 E7926A", "123036 1F5A5C 2F7F7A", cordN: "A9DACB", deep: "0E2A38"),
                    Make("33375E 4A4478 6A4A7E", "FFC56E FFE3AE F09A62", "1B1F4A 6A4C93 E8799A", cordN: "D6BCE4"),
                };
                covers = new[]
                {
                    Skin("B5474E E98A4B F2C166", "FFB889 FFD9A8 FF9F7A"),
                    Skin("B5474E E98A4B F2C166", "FFB889 FFD9A8 FF9F7A"),
                    Skin("3F7F8C 6FB0A0 F0CF8A", "FFC08A FFDDB0 FFA47C"),
                    Skin("8C4A86 C9709A F2B48A", "FFB08A FFD4B0 FF977A"),
                    Skin("3E6E57 8DB070 F2D98A", "FFBE85 FFE2B4 FFA56E"),
                    Skin("4A55A0 8A78C8 F4B0A0", "FFBC94 FFDDBC FFA088"),
                    Skin("B04A3C E07A48 FFC97A", "FFB889 FFD9A8 FF9F7A"),
                    Skin("A02F50 E0607A FFB48A", "FFA98F FFD0AE FF8F7A"),
                    Skin("9A6A2E D9A04A FFE48F", "FFC489 FFE4B4 FFAE6E"),
                    Skin("2E7A80 62B8A0 F7E4A4", "FFB889 FFE0B8 FF9F7A"),
                    Skin("5A4AA0 A078C8 FFC4B8", "FFBFA0 FFE0C4 FFA58A"),
                };
                morning = new Palette[16];
                for (int z = 0; z < 16; z++)
                    morning[z] = Morning(
                        "4E78C4 DCE6FA 6C93D8",
                        "FFD08A FFF1CF FFB56E",
                        z < 11 ? "6FA8E6 FFD9B8 FFF0C8" : "5C98E4 FFC9A8 FFEFC0"
                    );
                dream = Make(
                    "E9B7C8 F7E3C6 B9D6EA",
                    "FFD9A0 FFF4DC FFC0A0",
                    "BFD9F6 FBE3E6 FFF3D6",
                    "FFFFFF",
                    "FFFFFF",
                    "FFE7A8",
                    "D79AB4"
                );
                dream.cloth = "quilt";
                dream.scenery = Scenery.Dream;
                dream.sun = new Color(.98f, .86f, .74f);
                dream.fill = new Color(.76f, .78f, .90f);
                dream.ground = new Color(.72f, .60f, .68f);
                ear = Skin("4A2348 B0567A FFC08C", "FFB889 FFD9A8 FF9F7A");
                ear.scenery = Scenery.Ear;
            }
            if (zone <= 0 && act >= 2)
                return dream;
            var set =
                act == 2 ? covers
                : act >= 3 ? morning
                : outside;
            return set[Mathf.Clamp(zone, 0, set.Length - 1)];
        }

        public static Material Mat(string shader)
        {
            var s = Resources.Load<Shader>("Shaders/" + shader);
            if (s == null)
            {
                Debug.LogError("no shader " + shader);
                s = Shader.Find("Universal Render Pipeline/Unlit");
            }
            return new Material(s) { name = shader };
        }

        /// <summary>What is done to the finished picture: a glow, dark corners, a little more colour. Setup keeps a copy of it in the project, because a build only takes along the effects it can find there.</summary>
        public static VolumeProfile Grade()
        {
            var p = ScriptableObject.CreateInstance<VolumeProfile>();
            p.name = "Grade";
            var b = p.Add<Bloom>(true);
            b.threshold.value = .92f;
            b.intensity.value = .55f;
            b.scatter.value = .62f;
            b.highQualityFiltering.value = false;
            var w = p.Add<Vignette>(true);
            w.intensity.value = .24f;
            w.smoothness.value = .55f;
            w.color.value = new Color(.06f, .03f, .16f);
            var t = p.Add<Tonemapping>(true);
            t.mode.value = TonemappingMode.None;
            var a = p.Add<ColorAdjustments>(true);
            a.saturation.value = 6;
            a.contrast.value = 5;
            return p;
        }

        static Material prop;
        public static Material Prop => prop != null ? prop : prop = Mat("Prop");
    }

    /// <summary>Pictures. Missing ones turn into a plain placeholder so that the game runs at every stage of the artwork.</summary>
    public static class Art
    {
        // photographs that are smaller than a landscape lie on sheets together: things to run into, the sky, the hand that comes down, the end
        static readonly string[] packs = { "pack/props", "pack/sky", "pack/scene", "pack/end" };
        static readonly System.Collections.Generic.Dictionary<string, Texture2D> textures = new System.Collections.Generic.Dictionary<
            string,
            Texture2D
        >();
        static System.Collections.Generic.Dictionary<string, string> home;

        public static void Forget()
        {
            textures.Clear();
            home = null;
            Sheet.Forget();
        }

        public static Texture2D Tex(string path)
        {
            if (!textures.TryGetValue(path, out var t) || t == null)
            {
                t = Resources.Load<Texture2D>("Art/" + path);
                textures[path] = t;
            }
            return t;
        }

        /// <summary>The sheet a photograph lies on. A sheet is only loaded when something on it is wanted.</summary>
        static Sheet Home(string name)
        {
            if (home == null)
            {
                home = new System.Collections.Generic.Dictionary<string, string>();
                foreach (string p in packs)
                {
                    var j = Resources.Load<TextAsset>("Art/" + p);
                    if (j == null)
                    {
                        Debug.LogError("no sheet " + p);
                        continue;
                    }
                    foreach (
                        System.Text.RegularExpressions.Match m in System.Text.RegularExpressions.Regex.Matches(
                            j.text,
                            "\"name\":\\s*\"([^\"]+)\""
                        )
                    )
                        home[m.Groups[1].Value] = p;
                }
            }
            if (home.TryGetValue(name, out string at))
                return Sheet.Get(at);
            Debug.LogError("no picture " + name);
            return Sheet.Get(packs[0]);
        }

        public static Sheet.Cut Cut(string name) => Home(name)[name];

        public static Sprite Get(string name) => Home(name).Sprite(name);

        public static SpriteRenderer Put(Transform parent, string name, Vector2 at, int order)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = at;
            var r = go.AddComponent<SpriteRenderer>();
            r.sprite = Get(name);
            r.sharedMaterial = Look.Prop;
            r.sortingOrder = order;
            return r;
        }
    }
}

using System.Collections.Generic;
using System.IO;
using Hills.Core;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Hills.Game
{
    /// <summary>Plays the game by itself: used for the title screen, for tests and for pictures. Time only moves when it is told to.</summary>
    public static class Qa
    {
        public static float Tall = 400; // how high the pretended screen is, in points: 820 for a tablet
        public static bool Manual;
        public static List<MotorInput> Script;
        static int at;
        public static bool Loop;

        public static MotorInput Next()
        {
            if (at >= Script.Count)
            {
                if (Loop)
                    at = 0;
                else
                {
                    Script = null;
                    return default;
                }
            }
            return Script[at++];
        }

        /// <summary>"r30 rj12 .5": buttons and for how many steps (1/120 s). l r u d move, j jump, i lean, b bold, v second thought, . nothing</summary>
        public static List<MotorInput> Parse(string s)
        {
            var o = new List<MotorInput>();
            foreach (string w in s.Split(new[] { ' ', '\n' }, System.StringSplitOptions.RemoveEmptyEntries))
            {
                int k = 0;
                while (k < w.Length && !char.IsDigit(w[k]))
                    k++;
                var i = new MotorInput();
                foreach (char c in w.Substring(0, k))
                    switch (c)
                    {
                        case 'l':
                            i.x = -1;
                            break;
                        case 'r':
                            i.x = 1;
                            break;
                        case 'u':
                            i.y = 1;
                            break;
                        case 'd':
                            i.y = -1;
                            break;
                        case 'j':
                            i.jump = true;
                            break;
                        case 'i':
                            i.lean = true;
                            break;
                        case 'b':
                            i.bold = true;
                            break;
                        case 'v':
                            i.rewind = true;
                            break;
                    }
                int n = k < w.Length ? int.Parse(w.Substring(k)) : 1;
                for (int q = 0; q < n; q++)
                    o.Add(i);
            }
            return o;
        }

        public static void Play(string s, bool loop = false)
        {
            Script = Parse(s);
            at = 0;
            Loop = loop;
        }

        /// <summary>A route saved by the solver: x y jump(0 no, 1 hold, 2 press) lean/bold/rewind(3 digits) steps</summary>
        public static void Route(string file)
        {
            var o = new List<MotorInput>();
            foreach (string line in File.ReadAllLines(file))
            {
                var w = line.Split(' ');
                if (w.Length != 5 || w[0] == "zone")
                    continue;
                int j = int.Parse(w[2]),
                    n = int.Parse(w[4]);
                for (int q = 0; q < n; q++)
                    o.Add(
                        new MotorInput
                        {
                            x = sbyte.Parse(w[0]),
                            y = sbyte.Parse(w[1]),
                            jump = j == 1 || j == 2 && q > 0,
                            lean = w[3][0] == '1' && q < 3,
                            bold = w[3][1] == '1' && q < 3,
                            rewind = w[3][2] == '1' && q < 3,
                        }
                    );
            }
            Script = o;
            at = 0;
            Loop = false;
        }

        public static void Run(float seconds, float fps = 60)
        {
            Manual = true;
            int n = Mathf.Max(1, Mathf.RoundToInt(seconds * fps));
            for (int i = 0; i < n; i++)
                Main.I.Tick(1 / fps);
        }

        /// <summary>Drops Oi onto the stool of a thing.</summary>
        public static void On(string id)
        {
            var l =
                (List<ShopButton>)
                    typeof(Main)
                        .GetField("buttons", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance)
                        .GetValue(Main.I);
            foreach (var b in l)
                if (b.item.id == id)
                {
                    Main.I.Put((b.Top + new Vector2(0, 1.2f)).S());
                    Main.I.running = false;
                    return;
                }
            throw new System.Exception("no stool for " + id);
        }

        /// <summary>Starts one of the story scenes by its name.</summary>
        public static void Scene(string name)
        {
            const System.Reflection.BindingFlags any = System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance;
            var m = typeof(Main).GetMethod(name, any);
            System.Func<IEnumerator<float>> f = () => (IEnumerator<float>)m.Invoke(Main.I, null);
            typeof(Main).GetMethod("Cut", any).Invoke(Main.I, new object[] { f });
        }

        /// <summary>A film as single pictures, f_0001.jpg and so on.</summary>
        public static int Film(string dir, float seconds, int fps = 30, int w = 1280, int h = 720, int from = 0)
        {
            Directory.CreateDirectory(dir);
            int n = Mathf.RoundToInt(seconds * fps);
            for (int i = 0; i < n; i++)
            {
                Run(1f / fps);
                Shot(dir + "/f_" + (from + i).ToString("0000") + ".jpg", w, h);
            }
            return from + n;
        }

        static RenderTexture rt,
            still;
        static Canvas back;

        public static void Frame(int w, int h)
        {
            var c = Main.I.cam.cam;
            if (rt == null || rt.width != w || rt.height != h)
            {
                if (rt != null)
                {
                    rt.Release();
                    still.Release();
                }
                rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
                still = new RenderTexture(rt.descriptor);
            }
            c.targetTexture = rt;
            c.aspect = (float)w / h;
            Ui.Film(c);
        }

        /// <summary>A picture with nothing behind it: drawn once on black and once on white, what differs is how much one can see through it. "draw" puts something on a 1920 by 1080 sheet. Without it this is the world: everything but the landscape, or "only" what is wanted.</summary>
        public static string Paper(
            string path,
            int w,
            int h,
            System.Action<RectTransform> draw = null,
            System.Func<Renderer, bool> only = null
        )
        {
            Frame(w, h);
            Main.I.Tick(0);
            var c = Main.I.cam.cam;
            var gone = new List<Renderer>();
            only ??= r => !Main.I.backdrop.Owns(r.transform);
            if (draw == null)
                foreach (var r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude))
                    if (r.enabled && !only(r))
                    {
                        r.enabled = false;
                        gone.Add(r);
                    }
            Canvas sheet = null;
            if (draw != null)
            {
                sheet = Ui.Canvas(null, "paper", c, 999);
                draw(Ui.Box(sheet.transform, "sheet", Vector2.one * .5f, Vector2.zero, new Vector2(1920, 1080)));
                foreach (var q in sheet.GetComponentsInChildren<Transform>(true))
                    q.gameObject.layer = 30;
            }
            foreach (var t in Object.FindObjectsByType<Canvas>(FindObjectsInactive.Exclude))
                if (t != sheet)
                    foreach (var q in t.GetComponentsInChildren<Transform>(true))
                        q.gameObject.layer = Ui.Layer;
            Canvas.ForceUpdateCanvases();
            var d = c.GetUniversalAdditionalCameraData();
            int mask = c.cullingMask;
            var flags = c.clearFlags;
            var ground = c.backgroundColor;
            bool hdr = c.allowHDR;
            d.renderPostProcessing = false;
            c.allowHDR = false;
            c.clearFlags = CameraClearFlags.SolidColor;
            c.cullingMask = draw != null ? 1 << 30 : ~(1 << Ui.Layer);
            Color[] Take(Color on)
            {
                c.backgroundColor = on;
                c.Render();
                var old = RenderTexture.active;
                RenderTexture.active = rt;
                var o = new Texture2D(w, h, TextureFormat.RGB24, false);
                o.ReadPixels(new UnityEngine.Rect(0, 0, w, h), 0, 0);
                o.Apply();
                RenderTexture.active = old;
                var px = o.GetPixels();
                Object.DestroyImmediate(o);
                return px;
            }
            var dark = Take(Color.black);
            var light = Take(Color.white);
            foreach (var r in gone)
                r.enabled = true;
            d.renderPostProcessing = true;
            c.allowHDR = hdr;
            c.clearFlags = flags;
            c.backgroundColor = ground;
            c.cullingMask = mask;
            if (sheet != null)
                Object.DestroyImmediate(sheet.gameObject);
            for (int i = 0; i < dark.Length; i++)
            {
                Color a = dark[i],
                    b = light[i];
                float s = Mathf.Clamp01(1 - ((b.r - a.r) + (b.g - a.g) + (b.b - a.b)) / 3);
                dark[i] = s <= .004f ? Color.clear : new Color(Mathf.Min(1, a.r / s), Mathf.Min(1, a.g / s), Mathf.Min(1, a.b / s), s);
            }
            var all = new Texture2D(w, h, TextureFormat.RGBA32, false);
            all.SetPixels(dark);
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            File.WriteAllBytes(path, all.EncodeToPNG());
            Object.Destroy(all);
            return path;
        }

        /// <summary>Takes a picture in two steps, like the real thing: first the world with everything that is done to it afterwards, then the glass on top.</summary>
        public static string Shot(string path, int w = 1920, int h = 1080)
        {
            Frame(w, h);
            Main.I.Tick(0);
            var c = Main.I.cam.cam;
            var d = c.GetUniversalAdditionalCameraData();
            if (back == null)
            {
                back = Ui.Canvas(null, "what the camera saw", c, -999);
                var i = back.gameObject.AddComponent<UnityEngine.UI.RawImage>();
                i.texture = still;
            }
            back.GetComponent<UnityEngine.UI.RawImage>().texture = still;
            foreach (var t in Object.FindObjectsByType<Canvas>(FindObjectsInactive.Exclude))
            foreach (var q in t.GetComponentsInChildren<Transform>(true))
                q.gameObject.layer = Ui.Layer;
            Canvas.ForceUpdateCanvases();
            int mask = ~(1 << Ui.Layer);
            bool hdr = c.allowHDR;
            c.cullingMask = mask;
            c.Render();
            Graphics.CopyTexture(rt, still);
            c.cullingMask = ~mask;
            d.renderPostProcessing = false;
            c.allowHDR = false;
            c.Render();
            c.cullingMask = mask;
            d.renderPostProcessing = Prefs.Fine;
            c.allowHDR = hdr;
            var old = RenderTexture.active;
            RenderTexture.active = rt;
            var o = new Texture2D(w, h, TextureFormat.RGB24, false);
            o.ReadPixels(new UnityEngine.Rect(0, 0, w, h), 0, 0);
            o.Apply();
            RenderTexture.active = old;
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            File.WriteAllBytes(path, path.EndsWith(".jpg") ? o.EncodeToJPG(96) : o.EncodeToPNG());
            Object.DestroyImmediate(o);
            return path;
        }
    }
}

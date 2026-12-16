using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Hills.Game
{
    /// <summary>Something that can be switched off and has a strength. Switching it on again finds the strength it had.</summary>
    public sealed class Knob
    {
        readonly string name;
        readonly float usual;
        readonly bool first;

        public Knob(string name, float usual, bool first)
        {
            this.name = name;
            this.usual = usual;
            this.first = first;
        }

        public bool On
        {
            get => Prefs.Get(name + " on", first ? 1 : 0) > .5f;
            set => Prefs.Set(name + " on", value ? 1 : 0);
        }
        public float At
        {
            get => Prefs.Get(name, usual);
            set
            {
                if (value < .01f)
                {
                    On = false;
                    return;
                }
                Prefs.Set(name, Mathf.Clamp01(value));
                On = true;
            }
        }
        public float Now => On ? At : 0;

        public void Flip()
        {
            if (!On && At < .2f)
                Prefs.Set(name, usual);
            On = !On;
        }
    }

    /// <summary>What the player has set up. Kept apart from the save, so that starting over keeps it.</summary>
    public static class Prefs
    {
        static readonly Dictionary<string, float> seen = new Dictionary<string, float>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Forget() => seen.Clear();

        public static float Get(string k, float d)
        {
            if (!seen.TryGetValue(k, out float v))
                seen[k] = v = PlayerPrefs.GetFloat("hills." + k, d);
            return v;
        }

        public static void Set(string k, float v)
        {
            seen[k] = v;
            PlayerPrefs.SetFloat("hills." + k, v);
        }

        static bool Yes(string k, bool d) => Get(k, d ? 1 : 0) > .5f;

        static void Yes(string k, bool d, bool v) => Set(k, v ? 1 : 0);

        // kind: how forgiving jumps are, from 0 as designed to 1 twice as patient
        public static readonly Knob music = new Knob("music", .7f, true),
            sound = new Knob("sound", .8f, true),
            shake = new Knob("shake", 1, true),
            flash = new Knob("flash", 1, true),
            kind = new Knob("kind", .5f, false),
            buzz = new Knob("buzz", .7f, true);
        public static float Music => music.Now;
        public static float Sound => sound.Now;
        public static float Shake => shake.Now;
        public static float Flash => flash.Now;
        public static float Kind => kind.Now;
        public static float Buzz => buzz.Now;

        /// <summary>Whether the hills go on snoring while another window is in front.</summary>
        public static bool Behind
        {
            get => Yes("behind", false);
            set => Yes("behind", false, value);
        }
        public static bool Tips
        {
            get => Yes("tips", true);
            set => Yes("tips", true, value);
        }

        /// <summary>Larger figures and words on the glass, for televisions and small screens.</summary>
        public static bool Large
        {
            get => Yes("large", false);
            set => Yes("large", false, value);
        }

        /// <summary>How large the buttons for thumbs are.</summary>
        public static float Pads
        {
            get => Get("pads", .5f);
            set => Set("pads", Mathf.Clamp01(value));
        }

        /// <summary>The buttons for thumbs change sides.</summary>
        public static bool Lefty
        {
            get => Yes("lefty", false);
            set => Yes("lefty", false, value);
        }

        /// <summary>How sharp the world is drawn: 0 means as sharp as this machine can do smoothly, otherwise hundredths of the screen.</summary>
        public static int Sharp
        {
            get => (int)Get("sharp", 0);
            set => Set("sharp", value);
        }

        /// <summary>Pictures a second, 0: as many as the screen shows.</summary>
        public static int Rate
        {
            get => (int)Get("rate", 0);
            set => Set("rate", value);
        }

        /// <summary>Glow and soft corners.</summary>
        public static bool Fine
        {
            get => Yes("fine", true);
            set => Yes("fine", true, value);
        }
    }

    /// <summary>The window everything is seen through: its size, how sharp and how often it is drawn.</summary>
    public static class Window
    {
        public static bool Web => Application.platform == RuntimePlatform.WebGLPlayer;
        public static bool Phone => Application.isMobilePlatform;
        public static bool Desktop => !Phone && !Web;
        static readonly int[] sharps =  { 0, 100, 85, 70, 55 },
            rates =  { 0, 144, 120, 60, 30 },
            phoneRates =  { 120, 60, 30 };
        static float scale = 1,
            sum,
            calm,
            set = 1,
            first, // how long a picture took at full size
            bottom; // and at the lowest step, if even that was not enough
        static int count,
            slow,
            ups;
        const float Floor = .55f; // at exactly half URP takes a filter that is not in the build, and the screen goes black
        static Vector2Int now;
        static float nowT = -9;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Forget()
        {
            scale = 1;
            sum = calm = bottom = 0;
            count = slow = ups = 0;
            nowT = -9;
            Sharpness();
        }

        // ---------------------------------------------------------------- size

        static readonly Vector2Int[] common =
        {
            new Vector2Int(1024, 768),
            new Vector2Int(1280, 720),
            new Vector2Int(1280, 800),
            new Vector2Int(1366, 768),
            new Vector2Int(1440, 900),
            new Vector2Int(1600, 900),
            new Vector2Int(1920, 1080),
            new Vector2Int(1920, 1200),
            new Vector2Int(2560, 1080),
            new Vector2Int(2560, 1440),
            new Vector2Int(2560, 1600),
            new Vector2Int(3440, 1440),
            new Vector2Int(3840, 1600),
            new Vector2Int(3840, 2160),
        };
        static Vector2Int Whole =>
            new Vector2Int(Mathf.Max(640, UnityEngine.Display.main.systemWidth), Mathf.Max(360, UnityEngine.Display.main.systemHeight));

        /// <summary>Every size there is, the smallest first: on the whole screen what the screen can do, in a window whatever fits on it.</summary>
        static List<Vector2Int> Sizes()
        {
            var l = new List<Vector2Int>();
            var all = Whole;
            if (Screen.fullScreen)
            {
                foreach (var r in Screen.resolutions)
                {
                    var q = new Vector2Int(r.width, r.height);
                    if (q.x >= 960 && q.y >= 540 && !l.Contains(q))
                        l.Add(q);
                }
                if (!l.Contains(all))
                    l.Add(all);
            }
            else
                foreach (var q in common)
                    if (q.x <= all.x && q.y <= all.y)
                        l.Add(q);
            if (l.Count == 0)
                l.Add(all);
            l.Sort((a, b) => a.x != b.x ? a.x - b.x : a.y - b.y);
            return l;
        }

        /// <summary>The size it has, or the one it is just getting: windows take a moment.</summary>
        static Vector2Int Size => Time.unscaledTime - nowT < 1 ? now : new Vector2Int(Screen.width, Screen.height);
        public static string SizeName
        {
            get
            {
                var s = Size;
                return s.x + " × " + s.y;
            }
        }

        static void Take(Vector2Int s, bool full)
        {
            now = s;
            nowT = Time.unscaledTime;
            Screen.SetResolution(s.x, s.y, full ? FullScreenMode.FullScreenWindow : FullScreenMode.Windowed);
        }

        public static void Resize(int by)
        {
            var l = Sizes();
            var s = Size;
            int at = 0;
            long best = long.MaxValue;
            for (int i = 0; i < l.Count; i++)
            {
                long d = System.Math.Abs((long)l[i].x - s.x) + System.Math.Abs((long)l[i].y - s.y);
                if (d < best)
                {
                    best = d;
                    at = i;
                }
            }
            Take(l[(at + by + l.Count) % l.Count], Screen.fullScreen);
        }

        /// <summary>Takes the whole screen, or goes back to the window it was before.</summary>
        public static void Fill(bool on)
        {
            if (!Desktop)
            {
                Screen.fullScreen = on;
                return;
            }
            if (on)
            {
                Prefs.Set("w", Screen.width);
                Prefs.Set("h", Screen.height);
                Take(Whole, true);
                return;
            }
            var all = Whole;
            var s = new Vector2Int((int)Prefs.Get("w", 1600), (int)Prefs.Get("h", 900));
            if (s.x >= all.x || s.y >= all.y)
                s = new Vector2Int(all.x * 3 / 4, all.y * 3 / 4);
            Take(s, false);
        }

        // ---------------------------------------------------------------- sharpness and speed

        static int Next(int[] l, int now, int by)
        {
            int at = System.Array.IndexOf(l, now);
            return l[((at < 0 ? 0 : at) + by + l.Length) % l.Length];
        }

        public static void Sharpen(int by)
        {
            Prefs.Sharp = Next(sharps, Prefs.Sharp, -by);
            Apply();
        }

        public static string SharpName => Prefs.Sharp == 0 ? "automatic" : Prefs.Sharp + "%";
        static int Rate => Phone && Prefs.Rate == 0 ? 60 : Prefs.Rate;

        public static void Quicken(int by)
        {
            Prefs.Rate = Next(Phone ? phoneRates : rates, Rate, -by);
            Apply();
        }

        public static string RateName => Rate == 0 ? "like the screen" : Rate + " a second";

        public static void Apply()
        {
            int r = Rate;
            if (r == 0)
            {
                QualitySettings.vSyncCount = 1;
                Application.targetFrameRate = Web ? -1 : 240;
            }
            else
            {
                QualitySettings.vSyncCount = 0;
                Application.targetFrameRate = r;
            }
            scale = Prefs.Sharp > 0 ? Prefs.Sharp / 100f : 1;
            slow = count = ups = 0;
            sum = calm = bottom = 0;
            Sharpness();
        }

        static void Sharpness()
        {
            if (set == scale)
                return;
            var a = UniversalRenderPipeline.asset;
            if (a != null)
            {
                a.renderScale = scale;
                set = scale;
            }
        }

        /// <summary>When the machine cannot keep up the world is drawn a little less sharp, step by step. Words and figures always stay sharp. If not even the last step has helped, something else is holding it back, and then it is drawn as sharp as before.</summary>
        public static void Tick(float dt, bool playing)
        {
            if (Prefs.Sharp != 0 || Application.isEditor || !playing || !Application.isFocused || dt > .25f)
                return;
            sum += dt;
            if (++count < 90)
                return;
            float mean = sum / count,
                most = Mathf.Min(60, Rate == 0 ? 60 : Rate),
                hz = (float)Screen.currentResolution.refreshRateRatio.value;
            if (hz > 20 && hz < most)
                most = hz;
            float goal = 1 / most;
            count = 0;
            sum = 0;
            if (mean > goal * 1.28f)
            {
                calm = 0;
                if (++slow < 2)
                    return;
                slow = 0;
                if (scale >= 1)
                    first = mean;
                if (bottom > 0)
                {
                    if (scale < 1 || mean < bottom * 1.1f)
                        return;
                    scale = Floor;
                }
                else if (scale > Floor)
                    scale = Mathf.Max(Floor, scale * .84f);
                else
                {
                    bottom = mean;
                    if (mean > first * .9f)
                        scale = 1;
                }
                Sharpness();
            }
            else
            { // and up again when there has been room for a while, every time after a longer wait
                slow = 0;
                if (scale >= 1)
                {
                    bottom = 0;
                    return;
                }
                calm += mean * 90;
                if (calm < 25 << ups)
                    return;
                calm = 0;
                ups = Mathf.Min(ups + 1, 6);
                bottom = 0;
                scale = Mathf.Min(1, scale / .9f);
                Sharpness();
            }
        }
    }
}

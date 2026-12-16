using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Hills.Game
{
    /// <summary>The web page around the game, if there is one.</summary>
    static class Page
    {
#if UNITY_WEBGL && !UNITY_EDITOR
        [System.Runtime.InteropServices.DllImport("__Internal")]
        static extern void PageReady();

        static int frames;

        /// <summary>Called once a frame: as soon as there is something to see the page may take its cover away.</summary>
        public static void Frame()
        {
            if (frames < 4 && ++frames == 4)
                PageReady();
        }

        [System.Runtime.InteropServices.DllImport("__Internal")]
        static extern int PageTall();

        /// <summary>How high the picture is in the measure in which fingers are always equally large: 360 to 430 on a phone, 740 and more on a tablet.</summary>
        public static float Tall => PageTall();
#else
        public static void Frame() { }

        public static float Tall =>
            Application.isEditor ? Qa.Tall
            : Screen.dpi > 50 ? Screen.height * 163 / Screen.dpi
            : 400;
#endif
    }

    /// <summary>What the player has in hand, as far as it is not about running: the mouse, a controller that comes or goes, and what the hands feel.</summary>
    public sealed partial class Main
    {
        UniversalAdditionalCameraData lens;
        Texture2D needle;
        ShopButton aimed;
        bool pointing,
            pressing;

        void Hands(float dt)
        {
            if (lens == null)
                lens = cam.cam.GetUniversalAdditionalCameraData();
            if (lens.renderPostProcessing != Prefs.Fine)
                lens.renderPostProcessing = Prefs.Fine;
            bool playing = !title && !menu.Open;
            Buzz.Tick(dt);
            Window.Tick(dt, playing && !InScene);
            if (Inp.news != 0)
                News();
            Mouse(dt, playing);
        }

        /// <summary>Everything stands still, the clock of a run, too.</summary>
        void Pause()
        {
            menu.Show(Menu.Page.Pause);
            Inp.locked = true;
            Inp.pause = false;
            Buzz.Off();
            Sfx.Play("open");
        }

        /// <summary>A controller has been plugged in, or the one in use has gone. Nobody should lose a run over an empty battery.</summary>
        void News()
        {
            bool came = Inp.news > 0;
            Inp.news = 0;
            string s =
                came ? "controller connected"
                : Window.Phone ? "the controller is gone"
                : "the controller is gone. keys work, too";
            if (!came && !title && !menu.Open && !staged)
                Pause();
            if (menu.Open)
                menu.Tell(s);
            else if (!staged)
                hud.Hint(s, 3, true);
        }

        /// <summary>The mouse has its own pointer, which hides when nobody moves it. It can pause, and it can buy whatever it points at without Oi having to walk there.</summary>
        void Mouse(float dt, bool playing)
        {
            if (needle == null)
                Pointer();
            bool here = Inp.mouseIdle < (playing ? 2.5f : 30);
            if (here != pointing)
            {
                pointing = here;
                Cursor.visible = here;
            }
            ShopButton b = null;
            if (here && playing && Inp.device != Device.Touch && Inp.Pointer(out var at, out _))
            {
                bool click = Inp.Click(out _);
                if (click && hud.OnRest(at))
                {
                    Inp.pause = true;
                    return;
                }
                if (!running && !InScene && !staged && !calling && !Inp.locked)
                {
                    Vector2 w = cam.cam.ScreenToWorldPoint(at);
                    foreach (var q in buttons)
                        if ((q.item.zone == zone || zone == 0) && q != standing && q.Under(w))
                            b = q;
                }
            }
            if (aimed != b)
            {
                if (aimed != null)
                {
                    aimed.aimed = false;
                    if (pressing && aimed != standing)
                        aimed.Leave();
                }
                aimed = b;
                pressing = false;
            }
            if (b == null)
                return;
            b.aimed = true;
            if (Inp.Click(out _))
            {
                pressing = true;
                b.Hold(0);
                b.wait = b.gap;
                Press(b);
            }
            else if (pressing && !Inp.Held(out _))
            {
                pressing = false;
                b.Leave();
            }
            else if (pressing && b.Hold(dt))
                Press(b);
        }

        void Pointer()
        {
            var file = Resources.Load<TextAsset>("Art/ui/pointer");
            if (file == null)
                return;
            var t = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            t.LoadImage(file.bytes);
            needle = new Texture2D(t.width, t.height, TextureFormat.RGBA32, false) { name = "pointer", wrapMode = TextureWrapMode.Clamp };
            needle.SetPixels32(t.GetPixels32());
            needle.Apply();
            Destroy(t);
            Cursor.SetCursor(needle, new Vector2(2, 2), CursorMode.Auto);
            Cursor.visible = false;
        }
    }
}

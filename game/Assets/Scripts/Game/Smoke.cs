#if !UNITY_WEBGL || UNITY_EDITOR
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>
    /// A finished player tries itself out. Started with "-smoke DIR" it plays for half a minute, takes pictures, listens, measures and leaves; with "-fill" it also takes the whole screen for a moment, with "-dark" it does not need a screen that is switched on.
    /// Started by tools/smoke.sh after a build, never by somebody who plays. Nothing it does is remembered.
    /// </summary>
    public sealed class Smoke : MonoBehaviour
    {
        string dir;
        bool fill,
            dark;
        int shots;
        readonly List<float> frames = new List<float>();
        readonly float[] heard = new float[1024];
        double loud;
        float peak;
        int ears;
        readonly System.Text.StringBuilder said = new System.Text.StringBuilder();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Look()
        {
            var a = System.Environment.GetCommandLineArgs();
            int i = System.Array.IndexOf(a, "-smoke");
            if (i < 0 || i + 1 >= a.Length || Application.isEditor)
                return;
            Save.off = true;
            var s = new GameObject("smoke").AddComponent<Smoke>();
            DontDestroyOnLoad(s.gameObject);
            s.dir = a[i + 1];
            s.fill = System.Array.IndexOf(a, "-fill") > 0;
            s.dark = System.Array.IndexOf(a, "-dark") > 0;
            Directory.CreateDirectory(s.dir);
        }

        void Update()
        {
            if (dark)
            {
                QualitySettings.vSyncCount = 0;
                Application.targetFrameRate = 60;
            }
            frames.Add(Time.unscaledDeltaTime);
            AudioListener.GetOutputData(heard, 0);
            foreach (float v in heard)
            {
                loud += v * v;
                peak = Mathf.Max(peak, Mathf.Abs(v));
            }
            ears += heard.Length;
        }

        void Fresh()
        {
            frames.Clear();
            loud = 0;
            peak = 0;
            ears = 0;
        }

        void Say(string s)
        {
            said.Append(s).Append('\n');
            Debug.Log("SMOKE " + s);
            File.WriteAllText(Path.Combine(dir, "smoke.txt"), said.ToString());
        }

        void Note(string what)
        {
            if (frames.Count == 0)
                return;
            var f = new List<float>(frames);
            f.Sort();
            float sum = 0;
            foreach (float v in f)
                sum += v;
            Say(
                $"{what}: {f.Count} frames, {f.Count / sum:0} a second, middle {f[f.Count / 2] * 1000:0.0} ms, 1 in 100 over {f[f.Count * 99 / 100] * 1000:0.0} ms, worst {f[f.Count - 1] * 1000:0.0} ms, loudness {10 * System.Math.Log10(loud / System.Math.Max(1, ears) + 1e-12):0.0} dB, peak {peak:0.00}, picture {Screen.width} x {Screen.height} {Screen.fullScreenMode}, sharpness {Window.SharpName}"
            );
        }

        void Take(string name)
        {
            string f = Path.Combine(dir, ++shots + "_" + name + ".png");
            if (dark)
            {
                Qa.Shot(f, 1600, 900);
                var c = Main.I.cam.cam;
                c.targetTexture = null;
                c.ResetAspect();
            }
            else
                ScreenCapture.CaptureScreenshot(f);
        }

        static IEnumerator For(float s)
        {
            for (float t = 0; t < s; t += Time.unscaledDeltaTime)
                yield return null;
        }

        IEnumerator Start()
        {
            while (Main.I == null)
                yield return null;
            var m = Main.I;
            Say(
                SystemInfo.operatingSystem
                    + ", "
                    + SystemInfo.graphicsDeviceName
                    + ", "
                    + SystemInfo.graphicsDeviceType
                    + ", "
                    + SystemInfo.processorType
            );
            Audio.Focus(true);
            yield return For(1.5f);
            Fresh();
            yield return For(3);
            Note("title");
            Take("title");
            yield return For(.3f);
            m.Begin();
            yield return For(2);
            m.hud.Hush();
            Qa.Play("r70 rj14 r50 rj22 r60 .30 l60 lj20 l70 .20", true);
            Fresh();
            yield return For(8);
            Note("play");
            Take("play");
            yield return For(.3f);
            Qa.Script = null;
            int sync = QualitySettings.vSyncCount,
                rate = Application.targetFrameRate;
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = 2000;
            yield return For(.5f);
            Fresh();
            yield return For(3);
            Note("as fast as it can");
            QualitySettings.vSyncCount = sync;
            Application.targetFrameRate = rate;
            m.menu.Show(Menu.Page.Settings);
            yield return For(1.2f);
            Fresh();
            yield return For(1);
            Note("settings");
            Take("settings");
            yield return For(.3f);
            m.menu.Close();
            yield return For(.6f);
            int sharp = Prefs.Sharp;
            Prefs.Sharp = 55;
            Window.Apply();
            yield return For(.5f);
            Take("soft");
            yield return For(.3f);
            Prefs.Sharp = sharp;
            Window.Apply();
            Window.Resize(1);
            yield return For(1.5f);
            Fresh();
            yield return For(1);
            Note("one size larger");
            Take("larger");
            yield return For(.3f);
            Window.Resize(-1);
            yield return For(1.5f);
            Say("and back: " + Screen.width + " x " + Screen.height);
            if (fill)
            {
                int w = Screen.width,
                    h = Screen.height;
                Window.Fill(true);
                yield return For(3);
                Fresh();
                yield return For(2);
                Note("whole screen");
                Take("full");
                yield return For(.5f);
                Window.Resize(-1);
                yield return For(2);
                Note("whole screen, one size smaller");
                Take("full_smaller");
                yield return For(.5f);
                Window.Resize(1);
                yield return For(1);
                Window.Fill(false);
                yield return For(3);
                Say($"window again: {Screen.width} x {Screen.height} {Screen.fullScreenMode}, it was {w} x {h}");
            }
            Say("done");
            yield return For(.5f);
            Application.Quit();
        }
    }
}
#endif

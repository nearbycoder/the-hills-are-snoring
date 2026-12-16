using System.Collections.Generic;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>
    /// The band and the sewing box. Music is a stack of eight-bar loops that all hang on one clock; the body waking up fades them in. Small sounds that belong to the crowd
    /// (a Reflex landing, a Reflex coming home) wait for the next semiquaver, so that a busy course plays a tune and not a noise.
    /// </summary>
    public static class Audio
    {
        public const double Beat = .8,
            Bar = 3.2,
            Tick16 = .2;

        sealed class Layer
        {
            public string id;
            public float gain,
                want,
                idle;
            public bool on,
                stale;
        }

        static readonly Dictionary<string, Layer> layers = new Dictionary<string, Layer>();
        static readonly Dictionary<string, List<string>> box = new Dictionary<string, List<string>>();
        static readonly Dictionary<string, int> last = new Dictionary<string, int>();
        static readonly Dictionary<string, double> when = new Dictionary<string, double>();
        static Transform root;
        static double epoch,
            sixteenth,
            pulse,
            heard,
            now; // the game may be left open for days
        static float hold,
            holdTo,
            duck,
            duckT,
            once,
            focus = 1,
            open = 1,
            quiet = 9;
        static string solo = "";
        static bool call;
        static uint seed = 7;
        static int oiNote;
        static float oiVol;
        static int payN;
        static bool payLoud;
        static int payStep,
            payRest;

        static float R(float a, float b)
        {
            seed = seed * 1664525 + 1013904223;
            return a + (b - a) * ((seed >> 8) / 16777216f);
        }

        public static void Boot(Transform parent)
        {
            layers.Clear();
            box.Clear();
            last.Clear();
            when.Clear();
            hold = holdTo = duck = duckT = once = 0;
            solo = "";
            call = false;
            focus = 1;
            oiVol = 0;
            payN = 0;
            pulse = 0;
            quiet = 9;
            root = new GameObject("sound").transform;
            root.SetParent(parent, false);
            Deck.Boot(root);
            epoch = Deck.Now + .1;
            sixteenth = epoch;
            AudioSettings.OnAudioConfigurationChanged -= Rewired;
            AudioSettings.OnAudioConfigurationChanged += Rewired;
            foreach (string c in Deck.All)
            {
                Put(c, c);
                int k = c.LastIndexOf('_');
                if (k > 0 && k < c.Length - 1 && char.IsDigit(c[k + 1]))
                    Put(c.Substring(0, k), c);
            }
            Sfx.player = Play;
            void Put(string id, string c)
            {
                if (!box.TryGetValue(id, out var l))
                    box[id] = l = new List<string>();
                l.Add(c);
            }
        }

        /// <summary>Headphones in or out: Unity stops everything and begins to count anew. The band picks up where it was.</summary>
        static void Rewired(bool device)
        {
            if (root == null)
                return;
            foreach (var l in layers.Values)
            {
                Deck.Stop(l.id, true);
                l.on = l.stale = false;
                l.gain = 0;
            }
            epoch = Deck.Now - pulse;
            sixteenth = Next(Tick16);
        }

        // ---------------------------------------------------------------- small sounds

        static float Loud => Prefs.Sound * Prefs.Sound * focus;

        static string Pick(string id)
        {
            if (!box.TryGetValue(id, out var l))
                return null;
            if (l.Count == 1)
                return l[0];
            last.TryGetValue(id, out int was);
            int n = (was + 1 + (int)R(0, l.Count - 1.001f)) % l.Count;
            last[id] = n;
            return l[n];
        }

        public static void Play(string id, float pitch, float vol)
        {
            if (root == null)
                return;
            if (id.StartsWith("st_"))
            {
                Cue(id, vol);
                return;
            }
            if (Loud <= 0)
                return;
            string c = Pick(id);
            if (c == null)
                return;
            if (when.TryGetValue(id, out double t) && now - t < .028)
                return;
            when[id] = now;
            if (id == "jump" || id == "land" || id == "lean")
                pitch *= R(.99f, 1.01f);
            Deck.Shot(c, pitch, Mathf.Clamp01(vol) * Loud);
            if (Deck.Length(c) > 1.2f && vol > .5f)
                Duck(.45f, Deck.Length(c) * .7f);
        }

        /// <summary>The short pieces of music wait for the next quaver, the band steps back for them. Returns how long the wait is, so that a scene can fall in with the piece.</summary>
        public static float Cue(string id, float vol = 1)
        {
            if (root == null || Deck.Length(id) <= 0)
                return 0;
            double t = Next(Beat / 2);
            float v = vol * Mathf.Max(Prefs.Music * Prefs.Music, Prefs.Sound * Prefs.Sound * .8f) * focus;
            if (v > 0)
                Deck.Shot(id, 1, v, t);
            Duck(.3f, Deck.Length(id));
            return Mathf.Clamp((float)(t - Deck.Now), 0, .5f);
        }

        static double Next(double grid)
        {
            double n = Deck.Now + .02;
            return epoch + System.Math.Ceiling((n - epoch) / grid) * grid;
        }

        static void Duck(float to, float life)
        {
            duck = Mathf.Max(duck, 1 - to);
            duckT = Mathf.Max(duckT, life);
        }

        static readonly int[] scale = { 0, 2, 4, 7, 9 };

        /// <summary>The n-th step up the five notes everything here is made of, as a pitch. Goes up seven steps and down again.</summary>
        public static float Step(int n)
        {
            n %= 12;
            if (n > 6)
                n = 12 - n;
            return Mathf.Pow(2, (scale[n % 5] + 12 * (n / 5)) / 12f);
        }

        /// <summary>A Reflex has landed this high above the street: it sings a tiny "oi".</summary>
        public static void Oi(float height, float near)
        {
            if (near <= oiVol)
                return;
            oiVol = near;
            oiNote = Mathf.Clamp(1 + Mathf.FloorToInt(height / 1.7f), 1, 8);
        }

        /// <summary>Somebody has come home.</summary>
        public static void Pay(int n, bool loud)
        {
            payN += n;
            payLoud |= loud;
        }

        static readonly int[] tune = { 3, 2, 1, 5, 4, 3, 4, 5, 4, 3, 2, 1, 2, 3, 2, 1, 6, 5, 4, 5, 6, 5, 4, 3, 2, 1 }; // the tune of the game, so a busy crowd hums it

        static void Sing()
        {
            double dsp = Deck.Now;
            if (sixteenth < dsp - 1 || sixteenth > dsp + 1)
                sixteenth = Next(Tick16);
            if (sixteenth > dsp + .05)
                return;
            if (oiVol > 0)
            {
                At("oi_" + oiNote, sixteenth, oiVol * .34f);
                oiVol = 0;
            }
            if (payN > 0)
            {
                payStep = payRest > 6 ? 0 : payStep + 1;
                payRest = 0;
                At("pay_" + tune[payStep % tune.Length], sixteenth, Mathf.Min(.66f, .34f + payN * .04f), payLoud ? .5f : 1);
                payN = 0;
                payLoud = false;
            }
            else
                payRest++;
            sixteenth += Tick16;
        }

        static void At(string id, double t, float vol, float pitch = 1)
        {
            if (Loud > 0)
                Deck.Shot(id, pitch, vol * Loud, t);
        }

        // ---------------------------------------------------------------- the band

        /// <summary>Silence for a story scene.</summary>
        public static void Hold(bool on) => holdTo = on ? 1 : 0;

        /// <summary>Plays one piece from the beginning instead of the band, then the band comes back and keeps its time.</summary>
        public static void Once(string id)
        {
            if (Deck.Length(id) <= 0)
                return;
            solo = id;
            once = Deck.Length(id);
            epoch = Deck.Now + .1;
            sixteenth = epoch;
            pulse = -.1;
            foreach (var l in layers.Values)
                if (l.on)
                    l.stale = true;
        }

        public static void EndOnce()
        {
            once = 0;
            solo = "";
        }

        public static void Call(bool on) => call = on;

        public static void Focus(bool on) => focus = on ? 1 : 0;

        static void Want(string id, float v)
        {
            if (v <= 0 && !layers.ContainsKey(id))
                return;
            if (!layers.TryGetValue(id, out var l))
                layers[id] = l = new Layer { id = id };
            l.want = v;
        }

        /// <summary>Seconds of music so far, without the steps in which a sound card counts. In the first half of every bar the giant breathes in, in the second half out, and the bass with it.</summary>
        public static float Pulse => (float)pulse;

        static void Beats(float dt)
        {
            pulse += dt;
            if (Qa.Manual)
            {
                quiet = 0;
                return;
            }
            double n = Deck.Now;
            if (n != heard)
            {
                heard = n;
                quiet = 0;
            }
            else
                quiet += dt;
            if (quiet > .3f)
                return; // a browser keeps its clock standing still until somebody presses a key
            double off = n - epoch - pulse;
            if (System.Math.Abs(off) < .4)
            {
                pulse += off * Mathf.Min(1, dt * 3);
                return;
            }
            bool band = false;
            foreach (var l in layers.Values)
                band |= l.on;
            if (band)
                pulse = n - epoch;
            else
                epoch = n - pulse; // loops that are running have slept along with the clock and keep their place, so everybody else has to follow them
        }

        static void Mix()
        {
            var m = Main.I;
            var e = m.econ;
            var p = m.p;
            foreach (var l in layers.Values)
                l.want = 0;
            if (solo.Length > 0)
            {
                Want(solo, 1);
                return;
            }
            if (m.title)
            {
                Want("title", 1);
                Want("wind", .5f);
                return;
            }
            int z = m.zone,
                crowd = e.Reflexes(z),
                act = p.act;
            bool run = m.running || call;
            if (z == 0 && act > 1)
            {
                Want(m.InEar ? "title" : "dream", 1);
                return;
            }
            if (act == 1)
            {
                open = 1;
                Want("d_snore", 1);
                Want("wind", z <= 2 ? .35f : .12f);
                Want("d_heart", p.total > 0 ? 1 : 0);
                Want("d_pluck", e.Reflexes(1) > 0 ? 1 : 0);
                Want("d_box", e.Reflexes(1) >= 5 || z > 1 ? 1 : 0);
                Want(
                    "d_brush",
                    run ? 1
                        : e.Has("lean") ? .55f
                        : 0
                );
                Want("d_choir", Mathf.Clamp01((crowd - 10) / 20f));
                Want(
                    "d_march",
                    z >= 5 || e.Has("rewind") ? 1
                        : e.Has("bold") && run ? .7f
                        : 0
                );
            }
            else if (act == 2)
            {
                int up = 0;
                for (int i = 1; i <= 10; i++)
                    if (e.Reflexes(i) > 0 && !e.Asleep(i))
                        up++;
                open = Mathf.Clamp01(.18f + up * .14f);
                Want("c_snore", z == 9 ? .22f : 1);
                Want("c_heart", 1);
                Want("c_felt", up > 0 ? 1 : .35f);
                Want("c_pluck", run || z >= 6 ? 1 : .4f);
                Want("c_glass", up > 2 || z >= 6 ? 1 : 0);
                Want("c_box", up > 1 ? 1 : 0);
                Want("c_brush", run && up > 0 ? 1 : 0);
                Want("c_choir", e.Asleep(z) ? 0 : Mathf.Clamp01((crowd - 10) / 20f));
            }
            else
            {
                open = 1;
                Want("s_step", 1);
                Want("s_box", 1);
                Want("s_strings", run || z > 10 ? 1 : .6f);
                Want("s_brass", call || z > 11 || crowd > 60 ? 1 : .5f);
                Want("s_drum", run ? 1 : .25f);
                Want("s_choir", call || crowd > 30 ? 1 : 0);
            }
        }

        public static void Tick(float dt)
        {
            if (root == null)
                return;
            now += dt;
            Deck.Behind(Prefs.Behind);
            Beats(dt);
            if (once > 0)
            {
                once -= dt;
                if (once <= 0)
                    solo = "";
            }
            Mix();
            Sing();
            hold = Mathf.MoveTowards(hold, holdTo, dt * (holdTo > hold ? 4 : .8f));
            duckT -= dt;
            if (duckT <= 0)
                duck = Mathf.MoveTowards(duck, 0, dt * 1.2f);
            float all = Prefs.Music * Prefs.Music * (1 - hold) * (1 - duck) * focus;
            Deck.Tone(Mathf.Lerp(700, 21000, open * open));
            foreach (var l in layers.Values)
            {
                float want = l.stale ? 0 : l.want;
                if (want > 0 && !l.on && Deck.Ready(l.id) && quiet < .3f)
                {
                    double t = l.id == solo ? System.Math.Max(epoch, Deck.Now + .03) : Next(Bar),
                        len = Deck.Length(l.id);
                    Deck.Loop(l.id, t, (t - epoch) % len, l.id.StartsWith("c_"));
                    l.on = true;
                    l.gain = 0;
                    l.idle = 0;
                }
                l.gain = Mathf.MoveTowards(
                    l.gain,
                    l.on ? want : 0,
                    dt
                        * (
                            want > l.gain
                                ? l.id == solo
                                    ? 4
                                    : .45f
                                : .7f
                        )
                );
                if (!l.on)
                    continue;
                Deck.Gain(l.id, l.gain * all);
                if (l.gain <= 0 && want <= 0)
                {
                    l.idle += dt;
                    if (l.stale)
                    {
                        Deck.Stop(l.id, false);
                        l.on = l.stale = false;
                    }
                    else if (l.idle > 8)
                    {
                        Deck.Stop(l.id, true);
                        l.on = false;
                    }
                }
                else
                    l.idle = 0;
            }
        }

        /// <summary>What is playing, for tests.</summary>
        public static string Report()
        {
            var s = new System.Text.StringBuilder();
            s.Append("now " + Deck.Now.ToString("0.00") + " pulse " + pulse.ToString("0.00") + "; ");
            foreach (var l in layers.Values)
                s.Append(l.id + " want " + l.want.ToString("0.00") + " gain " + l.gain.ToString("0.00") + (l.on ? " on" : "") + "; ");
            return s.ToString();
        }
    }
}

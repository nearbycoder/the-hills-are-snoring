using System.Collections.Generic;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>
    /// What the sounds come out of. Everywhere but in a browser that is Unity's own mixer. A browser gets a small player of its own (Plugins/WebGL/deck.jslib), because what Unity
    /// makes of music there has a gap at the end of every loop, and because the band can then be fetched act by act instead of all of it before the first step.
    /// </summary>
    static class Deck
    {
        static readonly Dictionary<string, float> length = new Dictionary<string, float>();

        /// <summary>Every sound there is, with its length in seconds. Written by tools/audio/index.py.</summary>
        static void Index()
        {
            length.Clear();
            var t = Resources.Load<TextAsset>("Audio/index");
            foreach (string line in t.text.Split('\n'))
            {
                var w = line.Split(' ');
                if (w.Length == 2)
                    length[w[0]] = float.Parse(w[1], System.Globalization.CultureInfo.InvariantCulture);
            }
        }

        public static IEnumerable<string> All => length.Keys;

        public static float Length(string id) => length.TryGetValue(id, out float s) ? s : 0;

#if UNITY_WEBGL && !UNITY_EDITOR
        const string In = "__Internal";

        [System.Runtime.InteropServices.DllImport(In)]
        static extern void DeckBoot();

        [System.Runtime.InteropServices.DllImport(In)]
        static extern double DeckNow();

        [System.Runtime.InteropServices.DllImport(In)]
        static extern void DeckShot(string id, float pitch, float vol, double at);

        [System.Runtime.InteropServices.DllImport(In)]
        static extern int DeckReady(string id);

        [System.Runtime.InteropServices.DllImport(In)]
        static extern void DeckLoop(string id, double at, double from, int filtered);

        [System.Runtime.InteropServices.DllImport(In)]
        static extern void DeckGain(string id, float vol);

        [System.Runtime.InteropServices.DllImport(In)]
        static extern void DeckTone(float hz);

        [System.Runtime.InteropServices.DllImport(In)]
        static extern void DeckStop(string id, int forget);

        [System.Runtime.InteropServices.DllImport(In)]
        static extern void DeckBehind(int on);

        static int behind = -1;

        public static void Boot(Transform parent)
        {
            Index();
            DeckBoot();
        }

        /// <summary>Whether the band goes on while the page lies behind another one.</summary>
        public static void Behind(bool on)
        {
            int b = on ? 1 : 0;
            if (b != behind)
                DeckBehind(behind = b);
        }

        public static double Now => DeckNow();

        public static void Shot(string id, float pitch, float vol, double at = 0) => DeckShot(id, pitch, vol, at);

        public static bool Ready(string id) => DeckReady(id) != 0;

        public static void Loop(string id, double at, double from, bool filtered) => DeckLoop(id, at, from, filtered ? 1 : 0);

        public static void Gain(string id, float vol) => DeckGain(id, vol);

        public static void Tone(float hz) => DeckTone(hz);

        public static void Stop(string id, bool forget) => DeckStop(id, forget ? 1 : 0);
#else
        sealed class Reel
        {
            public AudioClip clip;
            public AudioSource src;
            public AudioLowPassFilter low;
        }

        static Transform root;
        static readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>();
        static readonly Dictionary<string, Reel> reels = new Dictionary<string, Reel>();
        static AudioSource[] voice;
        static int next;
        static float tone = 22000;

        public static void Boot(Transform parent)
        {
            root = parent;
            Index();
            clips.Clear();
            reels.Clear();
            foreach (var c in Resources.LoadAll<AudioClip>("Audio/sfx"))
                clips[c.name] = c;
            voice = new AudioSource[28];
            for (int i = 0; i < voice.Length; i++)
                voice[i] = New("voice");
            AudioListener.volume = .72f; // 3 dB of room: a full stop landing on the loudest beat of the full band would otherwise be over the top
        }

        static AudioSource New(string n)
        {
            var g = new GameObject(n);
            g.transform.SetParent(root, false);
            var s = g.AddComponent<AudioSource>();
            s.playOnAwake = false;
            s.spatialBlend = 0;
            s.bypassReverbZones = true;
            return s;
        }

        static AudioClip Clip(string id)
        {
            if (!clips.TryGetValue(id, out var c) || c == null)
                clips[id] = c = Resources.Load<AudioClip>("Audio/music/" + id);
            return c;
        }

        static AudioSource Free()
        {
            for (int i = 0; i < voice.Length; i++)
            {
                next = (next + 1) % voice.Length;
                if (!voice[next].isPlaying)
                    return voice[next];
            }
            next = (next + 1) % voice.Length;
            return voice[next];
        }

        public static double Now => AudioSettings.dspTime;

        public static void Behind(bool on) { }

        /// <summary>Plays something once, now or at a certain moment.</summary>
        public static void Shot(string id, float pitch, float vol, double at = 0)
        {
            var c = Clip(id);
            if (c == null)
                return;
            var s = Free();
            s.clip = c;
            s.pitch = pitch;
            s.volume = Mathf.Clamp01(vol);
            s.loop = false;
            if (at > 0)
                s.PlayScheduled(at);
            else
                s.Play();
        }

        /// <summary>Asks for a loop, and says whether it has arrived.</summary>
        public static bool Ready(string id)
        {
            if (!reels.TryGetValue(id, out var r))
            {
                reels[id] = r = new Reel { clip = Clip(id) };
                if (r.clip != null)
                    r.clip.LoadAudioData();
            }
            return r.clip != null && r.clip.loadState == AudioDataLoadState.Loaded;
        }

        public static void Loop(string id, double at, double from, bool filtered)
        {
            var r = reels[id];
            if (r.src == null)
            {
                r.src = New(id);
                r.src.clip = r.clip;
                r.src.loop = true;
                r.src.priority = 0;
                if (filtered)
                {
                    r.low = r.src.gameObject.AddComponent<AudioLowPassFilter>();
                    r.low.lowpassResonanceQ = 1;
                    r.low.cutoffFrequency = tone;
                }
            }
            r.src.timeSamples = (int)(from * r.clip.frequency + .5) % r.clip.samples;
            r.src.volume = 0;
            r.src.PlayScheduled(at);
        }

        public static void Gain(string id, float vol)
        {
            if (reels.TryGetValue(id, out var r) && r.src != null)
                r.src.volume = vol;
        }

        /// <summary>How much of the band comes through the quilt: everything above this many hertz stays outside.</summary>
        public static void Tone(float hz)
        {
            tone = hz;
            foreach (var r in reels.Values)
                if (r.low != null)
                    r.low.cutoffFrequency = hz;
        }

        public static void Stop(string id, bool forget)
        {
            if (!reels.TryGetValue(id, out var r))
                return;
            if (r.src != null)
                r.src.Stop();
            if (!forget)
                return;
            if (r.src != null)
            {
                r.src.clip = null;
                Object.Destroy(r.src.gameObject);
            }
            if (r.clip != null && !r.clip.preloadAudioData)
                r.clip.UnloadAudioData();
            reels.Remove(id);
        }
#endif
    }
}

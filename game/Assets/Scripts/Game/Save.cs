using System.Collections.Generic;
using System.Globalization;
using Hills.Core;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>One line per fact, so that a save can be read, repaired and extended. Lives in PlayerPrefs, which works the same on all platforms.</summary>
    public static class Save
    {
        const string Key = "hills.save.1";
        static readonly CultureInfo C = CultureInfo.InvariantCulture;
        public static bool off; // for tests
        public static int here = 1;
        static bool wiped; // until the new game has been loaded

        public static string Write(Progress p, Dictionary<int, Track> tracks)
        {
            var b = new System.Text.StringBuilder();
            void L(string k, string v) => b.Append(k).Append(' ').Append(v).Append('\n');
            string D(double d) => d.ToString("R", C);
            L("act", p.act.ToString(C));
            L("naps", p.naps.ToString(C));
            L("deeds", p.deeds.ToString(C));
            L("here", here.ToString(C));
            L("open", p.open.ToString(C));
            L("waking", p.waking.ToString(C));
            L("high", D(p.high));
            L("call", D(p.call));
            L("bank", D(p.bank));
            L("total", D(p.total));
            L("peak", D(p.peak));
            L("winks", D(p.winks));
            L("notions", D(p.notions));
            L("played", D(p.played));
            L("when", System.DateTimeOffset.UtcNow.ToUnixTimeSeconds().ToString(C));
            foreach (var k in p.level)
                L("level", k.Key + " " + k.Value.ToString(C));
            foreach (var a in p.abilities)
                L("ability", a);
            foreach (var a in p.tickles)
                L("tickle", a);
            foreach (var a in p.asleep)
                L("asleep", a);
            foreach (var a in p.flags)
                L("flag", a);
            for (int z = 0; z < p.best.Length; z++)
                if (p.best[z] > 0)
                    L("best", z.ToString(C) + " " + D(p.best[z]) + " " + p.clears[z].ToString(C));
            foreach (var t in tracks)
                L("track", t.Key.ToString(C) + " " + t.Value.Pack());
            return b.ToString();
        }

        public static Progress Read(string s, out Dictionary<int, string> tracks, out double away)
        {
            var p = new Progress();
            here = 1;
            tracks = new Dictionary<int, string>();
            away = 0;
            if (string.IsNullOrEmpty(s))
                return p;
            foreach (string line in s.Split('\n'))
            {
                var w = line.Split(' ');
                if (w.Length < 2)
                    continue;
                double.TryParse(w[1], NumberStyles.Float, C, out double d);
                double e = 0;
                if (w.Length > 2)
                    double.TryParse(w[2], NumberStyles.Float, C, out e);
                switch (w[0])
                {
                    case "act":
                        p.act = (int)d;
                        break;
                    case "naps":
                        p.naps = (int)d;
                        break;
                    case "deeds":
                        p.deeds = (int)d;
                        break;
                    case "here":
                        here = (int)d;
                        break;
                    case "open":
                        p.open = (int)d;
                        break;
                    case "waking":
                        p.waking = (int)d;
                        break;
                    case "high":
                        p.high = d;
                        break;
                    case "call":
                        p.call = d;
                        break;
                    case "asleep":
                        p.asleep.Add(w[1]);
                        break;
                    case "bank":
                        p.bank = d;
                        break;
                    case "total":
                        p.total = d;
                        break;
                    case "peak":
                        p.peak = d;
                        break;
                    case "winks":
                        p.winks = d;
                        break;
                    case "notions":
                        p.notions = d;
                        break;
                    case "played":
                        p.played = d;
                        break;
                    case "when":
                        away = System.Math.Max(0, System.DateTimeOffset.UtcNow.ToUnixTimeSeconds() - d);
                        break;
                    case "level":
                        p.level[w[1]] = (int)e;
                        break;
                    case "ability":
                        p.abilities.Add(w[1]);
                        break;
                    case "tickle":
                        p.tickles.Add(w[1]);
                        break;
                    case "flag":
                        p.flags.Add(w[1]);
                        break;
                    case "best":
                        if (d > 0 && d < p.best.Length)
                        {
                            p.best[(int)d] = e;
                            if (w.Length > 3 && int.TryParse(w[3], out int c))
                                p.clears[(int)d] = c;
                        }
                        break;
                    case "track":
                        if (w.Length > 2)
                            tracks[(int)d] = w[2];
                        break;
                }
            }
            return p;
        }

        public static void Store(Progress p, Dictionary<int, Track> tracks)
        {
            if (off || wiped)
                return;
            try
            {
                PlayerPrefs.SetString(Key, Write(p, tracks));
            }
            catch (PlayerPrefsException)
            {
                var few = new Dictionary<int, Track>();
                foreach (var t in tracks)
                    if (t.Value.Count < 120 * Track.Rate)
                        few[t.Key] = t.Value;
                PlayerPrefs.SetString(Key, Write(p, few));
            } // full: rather lose the memory of a few long runs than everything
            PlayerPrefs.Save();
        }

        public static string Load()
        {
            wiped = false;
            return off ? "" : PlayerPrefs.GetString(Key, "");
        }

        public static bool Any => !off && PlayerPrefs.HasKey(Key);

        public static void Wipe()
        {
            wiped = true;
            PlayerPrefs.DeleteKey(Key);
            PlayerPrefs.Save();
        }
    }
}

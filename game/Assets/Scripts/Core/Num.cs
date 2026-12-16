using System;
using System.Globalization;

namespace Hills.Core
{
    /// <summary>How numbers are written everywhere in the game.</summary>
    public static class Num
    {
        static readonly string[] Suffix =
        {
            "",
            " K",
            " M",
            " B",
            " T",
            " Qa",
            " Qi",
            " Sx",
            " Sp",
            " Oc",
            " No",
            " Dc",
            " UDc",
            " DDc",
            " TDc",
            " QaDc",
            " QiDc",
            " SxDc",
            " SpDc",
            " OcDc",
            " NoDc",
            " Vg",
            " UVg",
            " DVg",
            " TVg",
            " QaVg",
            " QiVg",
            " SxVg",
            " SpVg",
            " OcVg",
            " NoVg",
            " Tg",
            " UTg",
            " DTg",
            " TTg",
            " QaTg",
            " QiTg",
            " SxTg",
            " SpTg",
            " OcTg",
            " NoTg",
        };

        /// <summary>What the giant does the first time your number reaches a size (index = thousands).</summary>
        public static readonly string[] Deed =
        {
            "",
            "Twitch",
            "Fidget",
            "Stir",
            "Stretch",
            "Yawn",
            "Groan",
            "Roll",
            "Grumble",
            "Scratch",
            "Sniff",
            "Smack",
            "Blink",
            "Squint",
            "Sit",
            "Stand",
            "Sway",
            "Step",
            "March",
            "Rise",
            "Shine",
            "Wake",
        };

        public static int Size(double v)
        {
            v = Math.Abs(v);
            if (v < 999.5)
                return 0;
            int e = (int)Math.Floor(Math.Log10(v) / 3 + 1e-9);
            if (v / Math.Pow(1000, e) >= 999.5)
                e++;
            return e;
        }

        public static string Text(double v, bool whole = false)
        {
            if (double.IsNaN(v))
                return "?";
            if (double.IsInfinity(v))
                return "∞";
            if (v < 0)
                return "−" + Text(-v, whole);
            int s = Size(v);
            if (s == 0)
                return v < 10 && !whole && Math.Abs(v - Math.Round(v)) > .004
                    ? v.ToString(v < 1 ? "0.0#" : "0.0", CultureInfo.InvariantCulture)
                    : Math.Floor(v + .0001).ToString("0", CultureInfo.InvariantCulture);
            if (s >= Suffix.Length)
            {
                int e = (int)Math.Floor(Math.Log10(v));
                return (v / Math.Pow(10, e)).ToString("0.00", CultureInfo.InvariantCulture) + "e" + e;
            }
            double m = v / Math.Pow(1000, s);
            return m.ToString(
                    m < 9.995 ? "0.00"
                        : m < 99.95 ? "0.0"
                        : "0",
                    CultureInfo.InvariantCulture
                ) + Suffix[s];
        }

        public static string Seconds(double s)
        {
            if (s < 0 || double.IsNaN(s) || s > 1e7)
                return "ages";
            if (s < 1)
                return "a second";
            if (s < 100)
                return s.ToString("0", CultureInfo.InvariantCulture) + " s";
            if (s < 5400)
                return (s / 60).ToString("0", CultureInfo.InvariantCulture) + " min";
            return (s / 3600).ToString("0.0", CultureInfo.InvariantCulture) + " h";
        }

        public static string Clock(double s) =>
            s >= 60
                ? (int)(s / 60) + ":" + (s % 60).ToString("00.00", CultureInfo.InvariantCulture)
                : s.ToString("0.00", CultureInfo.InvariantCulture);
    }
}

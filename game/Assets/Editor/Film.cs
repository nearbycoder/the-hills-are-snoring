using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using Hills.Core;
using Hills.Game;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Hills.EditorTools
{
    /// <summary>
    /// Takes the pictures and clips that the website shows, out of the real game. Every take starts the game anew, sets the stage (which act, which moves, how many Reflexes) and lets the routes of the solver do the acting.
    /// tools/film.sh starts it and turns the single pictures into clips. The takes whose names begin with "t_" are the trailer, see tools/trailer.sh: they also write down which sounds the game made, and when.
    /// </summary>
    public static class Film
    {
        const BindingFlags Any = BindingFlags.NonPublic | BindingFlags.Public | BindingFlags.Instance;
        const float Dt = 1 / 60f;
        static Main M;
        static string routes,
            to;
        static bool bare; // nothing on the glass
        static List<string> heard; // picture, sound, pitch, loudness
        static int picture;
        static bool trailer;

        // ---------------------------------------------------------------- the list

        static readonly Dictionary<string, Action> takes = new Dictionary<string, Action>
        {
            // you and the crowd that has learned your run
            ["run"] = () =>
            {
                Game(1, 1, "", 14);
                M.p.level["step1"] = 4;
                Crowd(1, "0", 22, 9);
                Play(1, "0");
                Roll("run", 6.8f);
            },
            // one short loop for each move
            ["line"] = () =>
            {
                Game(1, 2, "line", 3e4);
                Crowd(2, "u", 18, 12);
                Play(2, "u", 2.6f);
                Roll("line", 5.6f, .34f);
            },
            ["lean"] = () =>
            {
                Game(1, 3, "line lean", 3e8);
                Crowd(3, "ui", 18, 14);
                Play(3, "ui", 4.6f);
                Roll("lean", 5.6f, .34f);
            },
            ["bold"] = () =>
            {
                Game(1, 4, "line lean bold", 5e13);
                Crowd(4, "uib", 18, 17);
                Play(4, "uib", 4.6f);
                Roll("bold", 5.6f, .34f);
            },
            ["back"] = () =>
            {
                Game(1, 5, "line lean bold rewind", 4e17);
                Crowd(5, "uibr", 14, 19);
                Play(5, "uibr", 6.6f);
                Roll("back", 5.6f, .34f);
            },
            // the land turns from blue to gold
            ["wake"] = () =>
            {
                Game(1, 2, "line", 3e4);
                M.p.deeds = 35;
                Crowd(1, "u", 12, 6);
                M.ToTitle();
                bare = true;
                for (float s = 0; s < 2; s += Dt)
                {
                    M.p.total = 1;
                    Tick();
                }
                Roll("wake", 7.2f, 0, s =>
                {
                    float k = Mathf.SmoothStep(0, 1, (s - .5f) / 5.6f);
                    M.p.total = Math.Pow(10, 24 * k);
                    Gild(k * 1.15f);
                });
            },
            // act 2
            ["covers"] = () =>
            {
                Game(2, 8, "line lean bold rewind", 4e33);
                Crowd(7, "uibr", 30, 16);
                Play(7, "uibr", 2);
                Roll("covers", 7);
            },
            // ---- the trailer. A bar of the music is 3.2 s
            ["t_hills"] = () =>
            {
                Game(1, 1, "", 0);
                M.ToTitle();
                Wait(2);
                Cards((.5f, "", "a quiet place in the country", 2.5f), (3.6f, "", "it has overslept", 2.6f));
                Roll("t_hills", 2 * Bar, 0, s => M.cam.punch = .012f * s);
            },
            ["t_oi"] = () =>
            {
                Game(1, 1, "", 0);
                M.here = 1;
                M.Put(M.world.runs[1].spawn);
                M.cam.Snap();
                Cards((.3f, "OI", "you are the urge to get up", 2.6f));
                Wait(.8f);
                Qa.Play(".26 j14 .30 l4 .14 r6 .20 j20 .40 j8 .12 j8 .3 r3 .60");
                Roll("t_oi", Bar, .45f);
            },
            ["t_once"] = () =>
            {
                Game(1, 1, "", 0);
                M.p.best[1] = 0;
                Play(1, "0");
                Roll("t_once", 1.5f * Bar);
            },
            ["t_twice"] = () =>
            {
                Game(1, 1, "", 0);
                Play(1, "0", 5.4f);
                M.hud.Hush();
                M.p.bank = M.p.total = 40;
                Wait(.4f);
                Qa.On("reflex1");
                Roll("t_twice", 1.5f * Bar);
            },
            ["t_crowd"] = () =>
            {
                Game(1, 1, "", 40);
                M.p.level["step1"] = 3;
                Crowd(1, "0", 2, 5);
                Play(1, "0");
                Roll("t_crowd", 2 * Bar, 0, s =>
                    Grow(
                        1,
                        s < .4f ? 2
                            : s < .8f ? 4
                            : s < 1.2f ? 8
                            : s < 1.6f ? 14
                            : s < 2 ? 24
                            : 40
                    )
                );
            },
            ["t_line"] = () => Move("t_line", 2, "line", 3e4, "u", 18, 2.7f, "UNDERLINE", "jump in mid-air, land on nothing"),
            ["t_lean"] = () => Move("t_lean", 3, "line lean", 3e8, "ui", 18, 6.1f, "ITALIC", "slide low, leap long"),
            ["t_bold"] = () => Move("t_bold", 4, "line lean bold", 5e13, "uib", 18, 4.4f, "BOLD", "drop, and bounce higher than you fell"),
            ["t_back"] = () =>
                Move("t_back", 5, "line lean bold rewind", 4e17, "uibr", 14, 7.1f, "SECOND THOUGHT", "be where you were two seconds ago"),
            ["t_wake"] = () =>
            {
                Game(1, 2, "line", 3e4);
                M.p.deeds = 35;
                Crowd(1, "u", 12, 6);
                M.ToTitle();
                for (float s = 0; s < 2; s += Dt)
                {
                    M.p.total = 1;
                    Tick();
                }
                Cards((.35f, "WAKE THE HILLS", "it only wanted five more minutes", 5.6f));
                Roll("t_wake", 2 * Bar, 0, s =>
                {
                    float k = Mathf.SmoothStep(0, 1, (s - .5f) / 5);
                    M.p.total = Math.Pow(10, 24 * k);
                    Gild(k * 1.15f);
                });
            },
            ["t_covers"] = () =>
            {
                Game(2, 8, "line lean bold rewind", 4e33);
                Crowd(7, "uibr", 30, 16);
                Cards((.1f, "", "and then under the covers", 1.5f));
                Play(7, "uibr", 2.7f);
                Roll("t_covers", .5f * Bar, .16f);
            },
            ["t_nose"] = () =>
            {
                Game(2, 9, "line lean bold rewind", 4e45);
                Crowd(9, "uibr", 40, 20);
                Cards();
                Play(9, "uibr", 6.6f);
                Roll("t_nose", .5f * Bar, .16f);
            },
            ["t_spine"] = () =>
            {
                Game(2, 9, "line lean bold rewind", 4e33);
                Crowd(6, "uibr", 40, 12);
                Cards();
                Play(6, "uibr", .9f);
                Roll("t_spine", .5f * Bar, .16f);
            },
            ["t_table"] = () =>
            {
                Game(2, 8, "line lean bold rewind", 4e26);
                M.p.naps = 1;
                M.p.winks = 34;
                typeof(Main).GetMethod("Enter", Any).Invoke(M, new object[] { M.dream });
                Cards();
                Wait(1.6f);
                Qa.Play("r22 rj16 r30 rj18 r60");
                Roll("t_table", .5f * Bar, .1f);
            },
            ["t_end"] = () =>
            {
                Game(1, 2, "line", 3e4);
                M.p.deeds = 35;
                Crowd(1, "u", 12, 6);
                M.ToTitle();
                for (float s = 0; s < 4; s += Dt)
                {
                    M.p.total = 1e24;
                    Tick();
                }
                bare = true;
                Roll("t_end", 2.5f * Bar, 0, s =>
                {
                    M.p.total = 1e24;
                    Gild(1.15f);
                });
            },
            ["shot_01"] = () => Still("shot_01", 1, "", 60, 1, "0", 14, 1.0f),
            ["shot_02"] = () => Still("shot_02", 1, "line", 3e5, 2, "u", 24, 5.1f),
            ["shot_03"] = () => Still("shot_03", 1, "line lean", 6e8, 3, "ui", 30, 6.2f),
            ["shot_04"] = () => Still("shot_04", 1, "line lean bold", 3e13, 4, "uib", 30, 6.6f),
            ["shot_05"] = () => Still("shot_05", 1, "line lean bold rewind", 4e17, 5, "uibr", 30, 7.4f),
            ["shot_06"] = () => Still("shot_06", 2, "line lean bold rewind", 4e33, 7, "uibr", 40, 6.5f),
            ["shot_07"] = () => Still("shot_07", 2, "line lean bold rewind", 4e39, 8, "uibr", 40, 8.5f),
            ["shot_08"] = () => Still("shot_08", 2, "line lean bold rewind", 4e45, 9, "uibr", 40, 11.5f),
        };

        // ---------------------------------------------------------------- the stage

        static T Get<T>(string field) => (T)typeof(Main).GetField(field, Any).GetValue(M);

        static void Tick()
        {
            Get<Hills.Core.Grid>("grid").SetLines(null); // the lines of the crowd are there to be seen. The routes were found without them
            M.Tick(Dt);
            if (bare || trailer)
                Hide("menu");
            if (bare)
                Hide("hud");
        }

        static void Wait(float seconds)
        {
            for (float s = 0; s < seconds; s += Dt)
                Tick();
        }

        /// <summary>A game in the middle: which act, how far one has come, what one has learned, what one has in the purse.</summary>
        static void Game(int act, int open, string moves, double purse)
        {
            M = Main.I;
            Save.off = true;
            Qa.Manual = true;
            Qa.Script = null;
            Qa.Frame(1920, 1080);
            var p = M.p;
            p.played = 99;
            foreach (string m in moves.Split(' ').Where(m => m.Length > 0))
                p.abilities.Add(m);
            if (act > 1)
            {
                M.econ.Cover();
                p.asleep.Clear();
            }
            if (act > 2)
                Turns.Rise(M.econ);
            p.open = open;
            p.bank = p.total = p.peak = purse;
            p.deeds = purse < 100 ? 0 : 1 + (int)(Math.Log10(purse) / 3);
            typeof(Main).GetMethod("Rebuild", Any).Invoke(M, new object[] { Math.Max(1, act - 1) });
            M.Learn();
            M.Begin();
            Wait(1.2f);
        }

        /// <summary>The way through a course, with the goosebumps it has now.</summary>
        static string Road(int z, string kit)
        {
            for (int rise = Get<Hills.Core.Grid>("grid").rise[z]; rise >= 0; rise--)
            {
                string f = $"{routes}/r{z:00}_{kit}_{rise}.txt";
                if (File.Exists(f))
                    return f;
            }
            throw new Exception("no route for " + z + " with " + kit);
        }

        /// <summary>Starts a run and lets it go on for a while.</summary>
        static void Play(int z, string kit, float seconds = 0)
        {
            M.Put(M.world.runs[z].spawn);
            M.here = z;
            Tick();
            M.Restart();
            Tick();
            M.Restart();
            Qa.Route(Road(z, kit));
            if (M.p.act == 2)
                Qa.Script = Qa
                    .Script.Select(i =>
                    {
                        i.x = (sbyte)-i.x;
                        return i;
                    })
                    .ToList();
            M.cam.Snap();
            Wait(seconds);
        }

        /// <summary>Runs the course once, gives the run to a crowd and lets it spread.</summary>
        static void Crowd(int z, string kit, int many, float seconds)
        {
            int had = M.p.clears[z];
            double purse = M.p.bank;
            Play(z, kit);
            for (float s = 0; s < 40 && M.p.clears[z] == had; s += Dt)
                Tick();
            if (M.p.clears[z] == had)
                throw new Exception("the route through " + z + " does not arrive");
            M.p.level["reflex" + z] = many;
            M.Learn();
            M.Muster();
            for (float s = 0; s < seconds; s += 1)
            {
                Wait(1);
                M.p.bank = M.p.total = M.p.peak = purse; // the giant shall not stir in the middle of a take
            }
            M.hud.Hush();
            Wait(.5f);
        }

        /// <summary>The cloth in front wakes as well, from the left edge of the picture to the right one.</summary>
        static void Gild(float share)
        {
            float x0 = M.cam.pos.x - M.cam.Hw,
                x1 = x0 + M.cam.Hw * 2 * share;
            foreach (var r in Get<List<RoomView>>("rooms"))
                for (float x = x0; x < x1; x += 2)
                for (float y = -M.cam.Hh; y <= M.cam.Hh; y += 2)
                    r.Wake(new Vector2(x, M.cam.pos.y + y), 3.5f, 1);
        }

        static void Hide(string canvas)
        {
            foreach (var c in UnityEngine.Object.FindObjectsByType<Canvas>(FindObjectsInactive.Include))
                if (c.name == canvas)
                { // the menu switches its canvas on by itself
                    var all = c.GetComponent<CanvasGroup>();
                    if (all == null)
                        all = c.gameObject.AddComponent<CanvasGroup>();
                    all.alpha = 0;
                }
        }

        // ---------------------------------------------------------------- the camera

        /// <summary>Sixty pictures a second. near: how much closer than in the game, 0 to 1. Then the camera stays with Oi and there is nothing on the glass.</summary>
        static void Roll(string name, float seconds, float near = 0, Action<float> each = null)
        {
            bare |= near > 0 && !trailer;
            heard = new List<string>();
            Vector2 at = M.cam.pos;
            int n = Mathf.RoundToInt(seconds * 60);
            for (int i = 0; i < n; i++)
            {
                picture = i;
                each?.Invoke(i * Dt);
                foreach (var c in cards.Where(c => Mathf.RoundToInt(c.at * 60) == i))
                {
                    loud.localScale = Vector3.one * (c.big.Length == 0 ? 1.4f : 1.08f);
                    loud.anchoredPosition = new Vector2(
                        0,
                        c.big.Length > 0 ? 46
                            : near > 0 ? 230
                            : -20
                    );
                    M.hud.Say(c.big, c.small, c.life);
                }
                Tick();
                var kept = M.cam.pos;
                if (near > 0)
                {
                    Vector2 oi = new Vector2(M.oi.pos.x, M.oi.pos.y + 1);
                    at = i == 0 ? oi : Vector2.Lerp(at, oi + new Vector2(M.oi.vel.x * .16f, 0), 1 - Mathf.Exp(-Dt * 5));
                    Vector2 room = new Vector2(M.cam.Hw, M.cam.Hh) * near; // no further than the picture of the game goes
                    M.cam.pos = new Vector2(
                        Mathf.Clamp(at.x, kept.x - room.x, kept.x + room.x),
                        Mathf.Clamp(at.y, kept.y - room.y, kept.y + room.y)
                    );
                    M.cam.punch = near;
                }
                Qa.Shot($"{to}/{name}/f_{i:0000}.jpg", 1920, 1080);
                M.cam.pos = kept;
                if (near > 0)
                    M.cam.punch = 0;
            }
            if (trailer)
                File.WriteAllLines($"{to}/{name}/sounds.txt", heard);
            heard = null;
        }

        // ---------------------------------------------------------------- what only the trailer needs

        const float Bar = 3.2f;
        static readonly List<(float at, string big, string small, float life)> cards = new List<(float, string, string, float)>();

        static RectTransform loud;

        /// <summary>What the game says in big letters, and when. Larger than in the game, for it is read on small screens, and nothing else is on the glass.</summary>
        static void Cards(params (float, string, string, float)[] all)
        {
            cards.AddRange(all);
            M.hud.visible = 0;
            M.hud.Hush();
            foreach (var t in UnityEngine.Object.FindObjectsByType<RectTransform>(FindObjectsInactive.Include))
                if (t.name == "headline" && t.parent.name == "hud")
                {
                    loud = new GameObject("loud", typeof(RectTransform)).GetComponent<RectTransform>();
                    loud.SetParent(t.parent, false);
                    loud.anchorMin = Vector2.zero;
                    loud.anchorMax = Vector2.one;
                    loud.pivot = new Vector2(.5f, 1);
                    loud.offsetMin = loud.offsetMax = Vector2.zero;
                    t.SetParent(loud, false);
                }
        }

        static void Move(string name, int z, string moves, double purse, string kit, int many, float from, string big, string small)
        {
            Game(1, z, moves, purse);
            Crowd(z, kit, many, 14);
            Cards((.1f, big, small, 2.7f));
            Play(z, kit, from);
            Roll(name, Bar, .34f);
        }

        static void Grow(int z, int many)
        {
            if (M.p.level["reflex" + z] >= many)
                return;
            M.p.level["reflex" + z] = many;
            M.Learn();
            M.Muster();
            Sfx.Play("bump", 1, .5f);
        }

        static void Still(string name, int act, string moves, double purse, int z, string kit, int many, float at)
        {
            Game(act, Mathf.Max(z, 5), moves, purse);
            Crowd(z, kit, many, 18);
            Play(z, kit, at);
            Qa.Shot(to + "/" + name + ".png", 3840, 2160);
        }

        // ---------------------------------------------------------------- starting it

        /// <summary>One take, in a game that has just been started.</summary>
        public static string Take(string name, string routesIn, string into)
        {
            routes = routesIn;
            to = into;
            bare = false;
            trailer = name.StartsWith("t_");
            cards.Clear();
            var sounds = Sfx.player;
            Sfx.player = (id, pitch, loud) =>
            {
                heard?.Add($"{picture} {id} {pitch:0.000} {loud:0.00}");
                sounds?.Invoke(id, pitch, loud);
            };
            takes[name]();
            return name;
        }

        /// <summary>For tools/film.sh: the names in $HILLS_TAKES or all of them, one after the other.</summary>
        public static void Run()
        {
            string names = Environment.GetEnvironmentVariable("HILLS_TAKES");
            SessionState.SetString(
                "film",
                string.IsNullOrWhiteSpace(names) ? string.Join(" ", takes.Keys.Where(k => !k.StartsWith("t_"))) : names.Trim()
            );
            EditorSceneManager.OpenScene("Assets/Scenes/Main.unity");
            Wake();
        }

        [InitializeOnLoadMethod]
        static void Wake()
        {
            EditorApplication.update -= Go;
            if (SessionState.GetString("film", "").Length > 0)
                EditorApplication.update += Go;
        }

        static void Go()
        {
            string left = SessionState.GetString("film", "");
            if (!EditorApplication.isPlaying)
            {
                if (EditorApplication.isPlayingOrWillChangePlaymode)
                    return;
                if (left.Length == 0)
                {
                    EditorApplication.update -= Go;
                    EditorApplication.Exit(0);
                }
                else
                    EditorApplication.EnterPlaymode();
                return;
            }
            if (Main.I == null || left.Length == 0)
                return;
            string name = left.Split(' ')[0];
            SessionState.SetString("film", left.Substring(name.Length).Trim());
            try
            {
                Debug.Log(
                    "TAKE "
                        + Take(
                            name,
                            Path.GetFullPath(Environment.GetEnvironmentVariable("HILLS_ROUTES")),
                            Path.GetFullPath(Environment.GetEnvironmentVariable("HILLS_FILM"))
                        )
                );
            }
            catch (Exception e)
            {
                Debug.LogError("TAKE " + name + " failed: " + e);
                EditorApplication.Exit(1);
            }
            EditorApplication.ExitPlaymode();
        }
    }
}

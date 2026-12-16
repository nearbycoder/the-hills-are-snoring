using System.Collections.Generic;
using Hills.Core;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Grid = Hills.Core.Grid;

namespace Hills.Game
{
    /// <summary>The whole game, in one object that builds everything else from code.</summary>
    public sealed partial class Main : MonoBehaviour
    {
        public static Main I;

        // the rules
        public World world;
        public Grid grid;
        public Econ econ;
        public Progress p;
        public MotorState oi;
        public Kit kit;
        readonly Tuning tune = new Tuning();
        readonly Past past = new Past();
        V2 before;
        float acc;
        public float clock;
        double ticks;
        const double Round = 4000 * System.Math.PI; // sines of tenths and hundredths of it start anew just there
        public int zone;
        public readonly Dictionary<int, Track> tracks = new Dictionary<int, Track>();
        readonly Crowd[] crowds = new Crowd[Grid.Zones];
        readonly List<Line> lines = new List<Line>();

        // the run
        public bool running,
            armed;
        public float runTime;
        int runZone,
            half,
            tries;
        readonly Track rec = new Track();
        float warmT;
        float finishT = 9;

        // the picture
        Transform stage;
        public Cam cam;
        internal Backdrop backdrop;
        OiView view;
        InkMesh crowdInk,
            markInk;
        Cutouts crowdCut,
            snores,
            shopCut,
            gateCut,
            frontCut,
            boardCut,
            threads;
        Board board;
        readonly Gate[] gates = new Gate[Grid.Zones];
        Fx fx;
        public Hud hud;
        public Menu menu;
        TouchPads pads;
        readonly List<RoomView> rooms = new List<RoomView>();
        readonly List<ShopButton> buttons = new List<ShopButton>();
        readonly Dictionary<int, ShopButton> byPillow = new Dictionary<int, ShopButton>();
        Material ink;
        float slow,
            freeze,
            saveT,
            popT;
        double popSum;
        int popN;
        ShopButton standing;
        public const int Street = 40;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Reset()
        {
            I = null;
            Inp.locked = false;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (FindAnyObjectByType<Main>() == null)
                new GameObject("Game").AddComponent<Main>();
        }

        void Awake()
        {
            if (I != null && I != this)
            {
                Destroy(gameObject);
                return;
            }
            I = this;
            Window.Apply();
            Art.Forget();
            Build();
        }

        // ---------------------------------------------------------------- building

        void Build()
        {
            stage = new GameObject("stage").transform;
            ink = Look.Mat("Ink");
            var c = new GameObject("eye").AddComponent<Camera>();
            c.orthographic = true;
            c.clearFlags = CameraClearFlags.SolidColor;
            c.backgroundColor = Look.Night;
            c.nearClipPlane = .1f;
            c.farClipPlane = 50;
            c.allowHDR = true;
            c.allowMSAA = false;
            c.cullingMask = ~(1 << Ui.Layer);
            c.gameObject.AddComponent<AudioListener>();
            var d = c.GetUniversalAdditionalCameraData();
            d.renderPostProcessing = true;
            d.antialiasing = AntialiasingMode.None;
            d.renderShadows = false;
            d.requiresColorOption = CameraOverrideOption.Off;
            d.requiresDepthOption = CameraOverrideOption.Off;
            cam = new Cam(c);
            Grade(c.transform);
            p = Save.Read(Save.Load(), out var packed, out double away);
            econ = new Econ(p);
            here = Mathf.Clamp(Save.here, 1, Econ.Courses);
            backdrop = new Backdrop(stage, ink) { street = Street };
            crowdInk = new InkMesh(stage, "crowd", Look.Crowd, ink);
            markInk = new InkMesh(stage, "marks", Look.Back, ink);
            crowdCut = new Cutouts(stage, "crowd in felt", Look.Crowd + 1, Figure.Sheet);
            snores = new Cutouts(stage, "snores", Look.Back + 1, Figure.Sheet);
            gateCut = new Cutouts(stage, "gates", Look.Back + 1, Sheet.Kit);
            frontCut = new Cutouts(stage, "ribbons", Look.Hero + 2, Sheet.Kit);
            shopCut = new Cutouts(stage, "stools", Look.Props + 1, Sheet.Kit);
            boardCut = new Cutouts(stage, "board", Look.Label + 4, Sheet.Kit);
            threads = new Cutouts(stage, "threads", Look.Hero - 1, Sheet.Kit);
            guideCut = new Cutouts(stage, "guide", Look.Hero - 3, Figure.Sheet);
            board = new Board(stage);
            view = new OiView(stage, ink);
            fx = new Fx(stage, ink);
            hud = new Hud(stage, c, econ);
            menu = new Menu(this, stage, c);
            pads = new TouchPads(stage, c);
            theatre = new Theatre(stage, c);
            Hangings();
            Audio.Boot(stage);
            foreach (var q in packed)
            {
                var t = Track.Unpack(q.Value, Vector2.zero);
                if (t != null)
                    tracks[q.Key] = t;
            }
            Raise();
            if (world.runs[here] == null)
                here = 1;
            Put(world.runs[here].spawn);
            if (ear != null && p.call > 0 && !p.flags.Contains("end"))
                Put(ear.spawn);
            Return(away);
            hud.Snap();
            ToTitle();
        }

        Vector2 RoomOrigin(int z)
        {
            var r = world.runs[z].room;
            return new Vector2(r.ox, r.oy);
        }

        void Grade(Transform at)
        {
            var v = new GameObject("grade").AddComponent<Volume>();
            v.transform.SetParent(stage, false);
            v.isGlobal = true;
            v.priority = 10;
            v.sharedProfile = Look.Grade();
        }

        readonly List<TMPro.TextMeshPro> words = new List<TMPro.TextMeshPro>();

        sealed class Flag
        {
            public Vector2 foot;
            public float way,
                more,
                phase,
                seen = 1;
            public TMPro.TextMeshPro[] lines;
            public Vector2 Mid => foot + new Vector2((1.34f + more * .5f) * way, 2.2f);
        }

        readonly List<Flag> flags = new List<Flag>();

        /// <summary>Short warnings fly from needles that are stuck into the ground below their marks.</summary>
        void PlaceWords()
        {
            flags.Clear();
            foreach (var e in world.All("label"))
            {
                float way = p.act == 2 && e.room.zone > 0 ? -1 : 1; // under the quilt left is right, but not in the dream
                var foot = e.pos.U();
                if (e.kv.TryGetValue("flag", out var fl))
                {
                    var o = fl.Split(',');
                    float F(int i) => float.Parse(o[i], System.Globalization.CultureInfo.InvariantCulture);
                    foot += new Vector2(F(0) * way, F(1));
                }
                else
                {
                    int x = Mathf.FloorToInt(foot.x),
                        y = Mathf.FloorToInt(foot.y);
                    for (int n = 0; n < 16 && y > 0 && grid.At(x, y - 1) != Tile.Solid && grid.At(x, y - 1) != Tile.Satin; n++)
                        y--;
                    foot.y = y;
                }
                var w = e.text.Split(' ');
                int cut = 1,
                    least = int.MaxValue;
                for (int i = 1; i < w.Length; i++)
                {
                    int l = string.Join(" ", w, 0, i).Length,
                        r = string.Join(" ", w, i, w.Length - i).Length;
                    if (Mathf.Max(l, r) < least)
                    {
                        least = Mathf.Max(l, r);
                        cut = i;
                    }
                }
                var lines = new TMPro.TextMeshPro[2];
                var f = new Flag
                {
                    foot = foot,
                    way = way,
                    phase = e.pos.x * 1.7f,
                    lines = lines,
                };
                for (int i = 0; i < 2; i++)
                {
                    var q = Type.World(place, "flag", Type.Round, .58f, Look.Back + 2);
                    q.alignment = TMPro.TextAlignmentOptions.Capline;
                    q.color = Look.Cream;
                    q.rectTransform.sizeDelta = new Vector2(12, 1);
                    q.text =
                        i == 0 ? string.Join(" ", w, 0, Mathf.Min(cut, w.Length))
                        : cut < w.Length ? string.Join(" ", w, cut, w.Length - cut)
                        : "";
                    f.more = Mathf.Max(f.more, q.preferredWidth - 2.02f);
                    lines[i] = q;
                    words.Add(q);
                }
                for (int i = 0; i < 2; i++)
                    lines[i].transform.position =
                        foot + new Vector2((1.34f + f.more * .5f) * way, lines[1].text.Length == 0 ? 2.19f : 2.50f - i * .62f);
                flags.Add(f);
            }
        }

        /// <summary>A flag whose cloth is long enough for what is written on it: the piece between the needle and the tail is laid down again and again, every other time the other way round.</summary>
        void Fly(Flag f)
        {
            if (f.seen <= 0)
                return;
            var c0 = Color.white.A(f.seen);
            var X = new Vector2(f.way, 0);
            var Y = new Vector2(Mathf.Sin(clock * 1.2f + f.phase) * .012f, 1);
            void Sew(Sheet.Cut c)
            {
                const float a = .75f,
                    z = 2.15f;
                var b = c.box;
                int n =
                    f.more < .7f ? 1
                    : f.more < 3.4f ? 3
                    : 5;
                float s = (z - a + f.more) / ((z - a) * n);
                gateCut.Part(c, f.foot, X, Y, new Vector4(b.x, b.y, a, b.w), 0, 0, c0);
                gateCut.Part(c, f.foot + X * f.more, X, Y, new Vector4(z, b.y, b.z, b.w), 0, 0, c0);
                for (int i = 0; i < n; i++)
                {
                    float at = a + (z - a) * s * i;
                    bool turned = (i & 1) == 1;
                    gateCut.Part(
                        c,
                        f.foot + X * (turned ? at + z * s : at - a * s),
                        X * (turned ? -s : s),
                        Y,
                        new Vector4(a, b.y, z, b.w),
                        0,
                        0,
                        c0
                    );
                }
            }
            var flag = Sheet.Kit["sign_flag"];
            if (flag.shade != null)
                Sew(flag.shade);
            Sew(flag);
        }

        /// <summary>The crowd runs on while nobody looks: the game was closed, its tab hidden, the phone in a pocket or the computer asleep. The first minute counts in full, after that they take it easier.</summary>
        void Return(double seconds)
        {
            if (!(seconds > 2))
                return;
            econ.Pass(seconds);
            double part = System.Math.Min(seconds, econ.AwayHours * 3600),
                v = econ.Rate() * (System.Math.Min(part, 60) + System.Math.Max(0, part - 60) * econ.AwayShare);
            if (!(v > 0) || double.IsInfinity(v))
                return;
            econ.Earn(v);
            if (seconds > 60)
                Tell(() => Welcome(v));
        }

        IEnumerator<float> Welcome(double v)
        {
            hud.Say("+" + Num.Text(v), "they kept running while you were away", 3.2f, Look.Gold);
            fx.Sparks(oi.pos.U(), 24, 12, Look.Gold, 8);
            Sfx.Play("record");
            yield return 2;
        }

        /// <summary>What Oi can do is what has been bought.</summary>
        public void Learn()
        {
            bool H(string a) => calling ? regained.Contains(a) : econ.Has(a);
            kit = Kit.Make(H("line"), H("lean"), H("bold"), H("rewind"), !calling && econ.Has("turn") && p.flags.Contains("turned"));
        }

        public void Muster()
        {
            for (int z = 1; z < Grid.Zones; z++)
                if (crowds[z] != null)
                    crowds[z].Set(econ.Reflexes(z), econ.Quick(z), econ.Loud(z), econ.Dreamers(z));
        }

        public void Put(V2 at)
        {
            oi = MotorState.At(at);
            before = at;
            past.Clear();
            running = armed = false;
            zone = world.RoomAt(at)?.zone ?? 0;
            if (world.runs[zone] != null)
                here = zone;
        }

        // ---------------------------------------------------------------- time

        System.DateTime seen = System.DateTime.UtcNow;

        void Update()
        {
            Page.Frame();
            var now = System.DateTime.UtcNow;
            double gap = (now - seen).TotalSeconds;
            seen = now;
            if (Qa.Manual)
                return;
            Return(gap);
            Inp.Poll(Time.unscaledDeltaTime);
            Tick(Mathf.Min(Time.unscaledDeltaTime, .1f));
        }

        void OnApplicationPause(bool on)
        {
            if (on)
                Store();
        }

        void OnApplicationQuit() => Store();

        void OnApplicationFocus(bool on)
        {
            Audio.Focus(on || Application.isEditor || Prefs.Behind);
            if (!on)
            {
                Buzz.Off();
                Store();
            }
        }

        public void Store()
        {
            Save.here = here;
            if (p != null)
                Save.Store(p, tracks);
        }

        public void Tick(float real)
        {
            menu.Tick(real, clock);
            Audio.Tick(real);
            Hands(real);
            if (Inp.pause && !menu.Open && !title && !staged)
                Pause();
            float easy = 1 + Prefs.Kind * .9f + (Inp.touchUsed ? .3f : 0);
            tune.coyote = Tuning.Default.coyote * easy;
            tune.jumpBuffer = Tuning.Default.jumpBuffer * easy;
            tune.actBuffer = Tuning.Default.actBuffer * easy;
            pads.scale = .8f + Prefs.Pads * .4f;
            pads.fit = Mathf.Clamp(430 / Mathf.Max(1, Page.Tall), .55f, 1);
            hud.touch = Inp.touchUsed;
            pads.Tick(
                real,
                InEar ? default : kit, // nothing but running is needed there, and the thumbs should not cover the words
                oi,
                !title && !menu.Open && !staged,
                !staged,
                CanSwap && !running
            );
            if (menu.Pauses)
            {
                if (!menu.Covered)
                    Show(0, real, oi.pos.U());
                return;
            }
            Sizes();
            Direct(real);
            Teach(real);
            Calling(real);
            if (freeze > 0)
            {
                freeze -= real;
            }
            float dt = freeze > 0 ? 0 : real * (1 - slow);
            slow = Mathf.MoveTowards(slow, 0, real * 1.4f);
            if (!title)
                p.played += real;
            ticks = (ticks + dt) % Round;
            clock = (float)ticks;
            acc += dt;
            int guard = 0;
            if (Inp.restart && !Inp.locked)
                Restart();
            Habits(real);
            Guiding(real);
            Breathing();
            if (Inp.buyAll && !Inp.locked && !running)
                Spree(real);
            while (acc >= Motor.Dt && guard++ < 24)
            {
                acc -= Motor.Dt;
                Step();
                if (freeze > 0)
                {
                    acc = 0;
                    break;
                }
            }
            if (guard >= 24)
                acc = 0;
            float k = acc / Motor.Dt;
            var pos = (oi.pos - before).Length > 1.5f ? oi.pos.U() : Vector2.Lerp(before.U(), oi.pos.U(), k);
            Show(dt, real, pos);
            saveT += real;
            if (saveT > 12)
            {
                saveT = 0;
                Store();
            }
        }

        /// <summary>For the picture behind the menus, in which Oi stands itself.</summary>
        public void Away(bool on) => view.Seen = !on;

        bool Over(Rect2 r) =>
            r.Overlaps(oi.pos.x - tune.hw, oi.pos.y - tune.hh, oi.pos.x + tune.hw, oi.pos.y - tune.hh + (oi.low ? tune.lowH : 2 * tune.hh));

        void Step()
        {
            before = oi.pos;
            float vy = oi.vel.y;
            if (oi.mode != Mode.Rewind)
                past.Push(oi.pos);
            var i = Qa.Script != null ? Qa.Next() : Inp.Take();
            Motor.Step(ref oi, i, kit, grid, past, tune);
            finishT += Motor.Dt;
            var room = world.RoomAt(oi.pos);
            int z = room?.zone ?? zone;
            if (z != zone)
            {
                zone = z;
                if (world.runs[z] != null)
                    here = z;
                if (running)
                    EndRun();
                tries = 0;
                dull = 0;
                badStarts = 0;
            }
            var rd = world.runs[zone];
            if (rd != null && rd.Valid)
            {
                if (Over(rd.start))
                {
                    if (running)
                        EndRun();
                    oi.ResetCourse();
                    armed = true;
                }
                else if (armed)
                {
                    armed = false;
                    if (rd.Entered(oi.pos))
                        BeginRun(rd);
                }
                if (running)
                {
                    runTime += Motor.Dt;
                    if ((half++ & 1) == 0 && rec.Count < Track.Most)
                        rec.Add(oi);
                    if ((oi.ev & Ev.Line) != 0)
                        rec.lines.Add(new Vector3(oi.line.x, oi.line.y, runTime));
                    else if (oi.footing == Footing.Line)
                        Borrow();
                    if (Over(rd.finish))
                        Finish(rd);
                }
            }
            Events(vy);
            Stand();
            Touching();
        }

        // ---------------------------------------------------------------- running

        /// <summary>A run that stands on a line of the crowd needs that line the next time, too, when the crowd runs this run.</summary>
        void Borrow()
        {
            float feet = oi.pos.y + (oi.inv ? tune.hh : -tune.hh);
            if (oi.lineT > 0 && Mathf.Abs(oi.line.y - feet) < .02f && Mathf.Abs(oi.line.x - oi.pos.x) < tune.lineHalf + tune.hw)
                return;
            foreach (var l in grid.lines)
                if (Mathf.Abs(l.y - feet) < .02f && Mathf.Abs(l.x - oi.pos.x) < tune.lineHalf + tune.hw && l.On(oi.time, tune.lineTime))
                {
                    foreach (var q in rec.lines)
                        if (q.x == l.x && q.y == l.y && runTime - q.z < tune.lineTime)
                            return;
                    rec.lines.Add(new Vector3(l.x, l.y, runTime));
                    return;
                }
        }

        void BeginRun(RunDef rd)
        {
            gates[rd.zone]?.Pass(oi.vel.x);
            running = true;
            runTime = 0;
            paceAt = 0;
            hud.Started();
            hud.Hint(
                calling && callAt > 1 && !kit.line
                    ? "Underline is in the alarm clock on the little toe. nobody gets through II without it"
                    : null,
                8,
                true
            );
            runZone = rd.zone;
            half = 0;
            rec.Clear(RoomOrigin(rd.zone));
            if (
                oi.lineT > 0
                && (oi.ev & Ev.Line) == 0 // the one of this very step is written down with the step
            )
                rec.lines.Add(new Vector3(oi.line.x, oi.line.y, oi.lineT - tune.lineTime)); // drawn before the tape, still there behind it
            lines.Clear();
            crowds[rd.zone].Lines(lines, (float)econ.Pace);
            grid.SetLines(lines);
            Sfx.Play("start");
            fx.Ring(oi.pos.U(), .3f, 1.5f, .35f, Look.Cream.A(.7f));
            tries++;
        }

        void EndRun()
        {
            running = false;
            guide.Again();
            if (runTime > 1 && ++badStarts == 2 && Once("restart"))
                hud.Hint(
                    Inp.touchUsed ? "the bent arrow up there puts you back at the start" : "{restart} puts you back at the start at once",
                    6
                );
        }

        public void Restart()
        {
            var rd = world.runs[zone];
            if (rd == null || !rd.hasSpawn)
                return;
            fx.Flash(oi.pos.U(), 1.4f, .25f, Look.Cream, .8f);
            fx.Threads(oi.pos.U(), 6, 5, Look.Cream);
            int f = rd.Way.x < 0 ? -1 : 1;
            var keep = oi.inv;
            if (running)
                guide.Again();
            Put(rd.spawn);
            oi.facing = (sbyte)f;
            view.stretch = .3f;
            view.stretchV = 8;
            Sfx.Play("restart");
        }

        void Finish(RunDef rd)
        {
            running = false;
            int z = rd.zone;
            float T = runTime;
            gates[z]?.Arrive(3);
            rec.time = T;
            double was = p.best[z];
            bool record = was <= 0 || T < was - .0005;
            double pay = econ.Pay(z);
            p.clears[z]++;
            finishT = 0;
            warmT = (float)Econ.WarmTime;
            econ.warm = z;
            var at = new Vector2(Mathf.Clamp(oi.pos.x, rd.finish.x0, rd.finish.x1), oi.pos.y);
            econ.Earn(pay);
            bool slept = Wake(z, at);
            fx.Say(at + new Vector2(0, .6f), "+" + Num.Text(pay), Look.Gold, record ? 1.05f : .8f, 1.3f, 1.9f);
            fx.Sparks(at, record ? 34 : 16, record ? 15 : 10, Look.Gold, 9);
            fx.Ring(at, .4f, record ? 4.4f : 2.6f, .5f, Look.Gold.A(.8f), .055f);
            fx.Flash(at, record ? 6 : 3.5f, .4f, Look.Gold, record ? 1 : .7f);
            hud.Bump(1.4f);
            hud.Fly(at, record ? 18 : 8);
            cam.Shake(record ? .42f : .22f);
            if (record)
            {
                dull = 0;
                p.best[z] = T;
                tracks[z] = rec.Copy();
                crowds[z].track = tracks[z];
                if (was <= 0)
                {
                    hud.Say(Num.Clock(T), "the body remembers", 2.2f, Look.Cream);
                }
                else
                { // everybody pays at once, wherever they are, and learns the new way
                    int n = crowds[z].Count;
                    double jackpot = 0;
                    if (n > 0)
                    {
                        jackpot = econ.Bring(z) * (n + econ.Loud(z) * (Econ.LoudGain - 1));
                        econ.Earn(jackpot);
                        crowds[z]
                            .ForEach(
                                q =>
                                {
                                    fx.Sparks(q, 3, 6, Look.Gold, 6);
                                    fx.Ring(q, .2f, 1.1f, .4f, Look.Gold.A(.7f));
                                },
                                40
                            );
                    }
                    hud.Say(
                        Num.Clock(T),
                        "new best, " + Num.Clock(was - T) + " quicker" + (jackpot > 0 ? "   +" + Num.Text(jackpot) : ""),
                        2.4f,
                        Look.Cream,
                        "rosette"
                    );
                }
                Sfx.Play("record");
                slow = .55f;
                Muster();
                Store();
            }
            else
            {
                dull++;
                hud.Say(
                    Num.Clock(T),
                    T - was < .005 ? "exactly as quick as your best"
                        : T - was < .05 ? "so close: " + Num.Clock(T - was) + " behind"
                        : Num.Clock(T - was) + " behind your best",
                    1.5f,
                    Look.Hex("FFE3B8")
                );
                Sfx.Play("finish");
            }
            foreach (var r in rooms)
                if (r.room == rd.room)
                    r.Wake(at, 7, 1);
            Followed(z, T, record);
            if (slept)
            {
                hud.Then("THEY ARE UP", z < 10 ? "the crowd lifts the quilt off the way on" : "", 2.8f, Look.Gold, true);
                Sfx.Play("tent");
            }
            Reach(z, at);
        }

        // ---------------------------------------------------------------- buttons

        void Stand()
        {
            ShopButton b = null;
            if (oi.footing == Footing.Pillow && oi.pillow >= 0)
                byPillow.TryGetValue(oi.pillow, out b);
            if (standing != null && standing != b)
                standing.Leave();
            standing = b;
            if (b == null || staged || title)
                return;
            bool calm = Mathf.Abs(oi.vel.x) < 5f;
            if (!calm)
                return;
            if (!b.Hold(Motor.Dt))
                return;
            Press(b);
        }

        void Press(ShopButton b)
        {
            var i = b.item;
            if (calling)
            {
                string a = i == bell ? "line" : i.ability;
                if (a.Length > 0 && !regained.Contains(a) && callAt > i.zone)
                {
                    regained.Add(a);
                    Learn();
                    b.Bought();
                    fx.Flash(oi.pos.U(), 6, .5f, Look.Cream, 1);
                    fx.Sparks(oi.pos.U(), 24, 14, Look.Cream, 4);
                    hud.Say((i == bell ? econ.Find("line").name : i.name).ToUpperInvariant(), "", 1);
                    Sfx.Play("ability", 1.335f);
                }
                return;
            }
            if (i == bell)
            {
                b.Bought();
                Ring();
                return;
            }
            if (econ.Maxed(i))
            {
                return;
            }
            if (!econ.CanBuy(i))
            {
                if (b.Refuse())
                    Sfx.Play("nope");
                return;
            }
            if (i.stat == Stat.Alarm)
            {
                if (p.act > 1)
                    return;
                b.Bought();
                Cut(Twist);
                return;
            }
            if (i.stat == Stat.Snooze)
            {
                b.Bought();
                Cut(Doze);
                return;
            }
            int had = econ.Lv(i.id);
            econ.Buy(i);
            if (econ.Lv("jam") > 0 && i.coin == Coin.Tingles && i.cap > 1)
                for (int n = 0; n < 99 && econ.Buy(i); n++) { }
            b.Bought();
            if (i.stat == Stat.Dream || i.stat == Stat.Tin)
                Served(i);
            if (i.stat == Stat.Next || i.ability.Length > 0)
                OpenWays(true);
            if (i.id == "five")
                Everybody();
            if (sinceBuy > 1.2f)
                spree = 0;
            sinceBuy = 0;
            var at = b.Top;
            fx.Threads(at, 5, 7, Look.Gold);
            fx.Ring(at, .6f, 2.1f, .35f, Look.Cream.A(.8f));
            Sfx.Play("buy", Audio.Step(spree));
            spree++;
            hud.Bump(.5f);
            Muster();
            if (i.stat == Stat.Reflex && had == 0)
                hud.Grand("OI", "one of you stays behind and repeats your best run", 3.6f, Look.Gold);
            if (i.stat == Stat.Ability)
                Taught(i);
            if (i.stat == Stat.Shudder)
                Shudder(i);
            if (i.stat == Stat.Breath)
            {
                cam.Shake(.5f);
                hud.Grand("AAAAH", "a deep breath: everything pays more", 2.4f);
            }
        }

        float spreeT;
        int spree;
        double hops;

        /// <summary>Spends the bank on whatever pays back soonest, as fast as the eye can follow.</summary>
        void Spree(float dt)
        {
            spreeT -= dt;
            if (spreeT > 0)
                return;
            spreeT = .055f;
            ShopButton best = null;
            double pay = double.MaxValue;
            foreach (var b in buttons)
            {
                var i = b.item;
                if (
                    i.zone != zone
                    || i.ability.Length > 0
                    || i.stat == Stat.Alarm
                    || i.stat == Stat.Next
                    || i.stat == Stat.Snooze
                    || !econ.CanBuy(i)
                )
                    continue;
                double t = econ.Payback(i);
                if (t < 0)
                    t = -t * 3;
                if (i.stat == Stat.Shudder || i.stat == Stat.Breath)
                    t = 0;
                if (t == 0 && i.stat != Stat.Shudder && i.stat != Stat.Breath)
                    continue;
                if (t < pay)
                {
                    pay = t;
                    best = b;
                }
            }
            if (best != null)
                Press(best);
        }

        static readonly Dictionary<string, string> lesson = new Dictionary<string, string>
        {
            { "line", "{jump}{jump} jump again in mid-air" },
            { "lean", "{lean} slide low, jump out of it to leap" },
            { "bold", "{bold} drop, and bounce higher than you fell" },
            { "rewind", "{rewind} be where you were two seconds ago" },
            { "turn", "{jump}{jump} jump in mid-air, and up is down" },
        };

        void Taught(Item i)
        {
            if (i.id == "turn")
                p.flags.Add("turned");
            Learn();
            hud.Grand(i.name.ToUpperInvariant(), lesson[i.id], 4.4f, Look.Cream, ShopButton.Picture(i));
            if (i.id == "turn")
                hud.Hint(
                    Inp.touchUsed
                        ? "the small button changes over between Underline and Upside Down"
                        : "{swap} changes over between Underline and Upside Down",
                    12,
                    true
                );
            fx.Flash(oi.pos.U(), 9, .7f, Look.Cream, 1);
            fx.Ring(oi.pos.U(), .5f, 9, .8f, Look.Cream, .06f);
            fx.Sparks(oi.pos.U(), 40, 16, Look.Cream, 4, .8f);
            slow = .8f;
            cam.Shake(.5f);
            Sfx.Play("ability");
            Sfx.Play("st_ability");
            Store();
        }

        void Shudder(Item i)
        {
            cam.Shake(1);
            hud.Grand("SHUDDER", "every old course pays like this one now", 3.4f);
            foreach (var r in rooms)
                if (r.room.zone < i.zone)
                    r.Wake(new Vector2(r.room.ox + r.room.w * .5f, r.room.oy + r.room.h * .5f), 60, 1);
            Sfx.Play("shudder");
        }

        // ---------------------------------------------------------------- what the movement sets off

        void Events(float vy)
        {
            Ev e = oi.ev;
            if (e == Ev.None)
                return;
            view.Event(oi, vy);
            var at = oi.pos.U();
            float up = oi.inv ? -1 : 1;
            var feet = at - new Vector2(0, .6f * up);
            RoomView here = null;
            foreach (var r in rooms)
                if (r.room.zone == zone)
                    here = r;
            if ((e & Ev.Jump) != 0)
            {
                fx.Dust(feet, 5, 3, up);
                Sfx.Play((e & Ev.LongJump) != 0 ? "leap" : "jump");
            }
            if ((e & (Ev.Land | Ev.SlamHit)) != 0)
            {
                float k = Mathf.Clamp01(Mathf.Abs(vy) / 22);
                if (k > .2f)
                    fx.Dust(feet, 3 + (int)(k * 8), 2 + k * 5, up);
                if (oi.footing == Footing.Pillow && oi.pillow >= 0)
                    here?.Press(oi.pillow, 1 + k * 3);
                if (oi.footing == Footing.Ribbon)
                    here?.Dip(feet, 1.5f + k * 4);
                if ((e & Ev.SlamHit) == 0)
                    Sfx.Play("land", 1, k);
                here?.Wake(feet, 1.5f + k * 2.2f, 1);
            }
            if ((e & Ev.HardLand) != 0)
                cam.Shake(.16f);
            if ((e & Ev.Line) != 0)
            {
                fx.Ring(feet, .2f, 1.3f, .3f, Look.Cream.A(.6f));
                fx.Sparks(feet, 5, 5, Look.Cream, 6, .35f);
                Sfx.Play("line");
            }
            if ((e & Ev.LeanStart) != 0)
            {
                fx.Dust(feet, 6, 5, up);
                Sfx.Play("lean");
            }
            if ((e & Ev.LongJump) != 0)
                fx.Sparks(feet, 8, 8, Look.Cream, 4, .35f);
            if ((e & Ev.SlamStart) != 0)
                Sfx.Play("slam");
            if ((e & Ev.SlamHit) != 0)
            {
                fx.Ring(feet, .5f, 3.6f, .4f, Look.Cream.A(.9f), .09f);
                fx.Dust(feet, 14, 9, up);
                cam.Shake(.42f);
                freeze = .035f;
                here?.Wake(feet, 5, 1);
                Sfx.Play("thud");
            }
            if ((e & Ev.Rip) != 0)
            {
                fx.Threads(feet, 22, 13, Look.Cream);
                cam.Shake(.3f);
                Sfx.Play("rip");
            }
            if ((e & Ev.Bounce) != 0 && (e & Ev.SlamHit) == 0)
            {
                here?.Boing(at);
                fx.Ring(feet, .3f, 1.7f, .35f, Look.Mint);
                fx.Sparks(feet, 8, 8, Look.Mint, 6);
                Sfx.Play("boing");
            }
            if ((e & Ev.Death) != 0)
            {
                fx.Sparks(at, 18, 12, Look.Pink, 10, .5f);
                fx.Threads(at, 12, 11, Look.Cream);
                fx.Ring(at, .3f, 2.2f, .35f, Look.Pink);
                cam.Shake(.4f);
                freeze = .05f;
                Sfx.Play("ouch");
                if (running && !p.flags.Contains("died"))
                {
                    p.flags.Add("died");
                    hud.Hint("the clock keeps running, and so can you");
                }
            }
            if ((e & Ev.Respawn) != 0)
            {
                fx.Ring(at, 1.4f, .2f, .22f, Look.Cream);
                Sfx.Play("back");
            }
            if ((e & Ev.Coffee) != 0)
            {
                fx.Sparks(at, 12, 9, Look.Cream, 2);
                fx.Ring(at, .3f, 1.8f, .3f, Look.Cream);
                Sfx.Play("coffee");
            }
            if ((e & Ev.Pull) != 0)
            {
                fx.Sparks(at, 12, 8, Look.Mint, 4);
                fx.Ring(at, .3f, 2, .35f, Look.Mint);
                Sfx.Play("pull");
            }
            if ((e & Ev.ZipOpen) != 0)
            {
                cam.Shake(.25f);
                Sfx.Play("zip");
            }
            if ((e & Ev.NerveIn) != 0)
            {
                fx.Flash(at, 3, .3f, Look.Gold);
                Sfx.Play("nerve");
            }
            if ((e & Ev.NerveOut) != 0)
            {
                fx.Ring(at, .3f, 2.4f, .35f, Look.Gold);
                cam.Shake(.2f);
            }
            if ((e & Ev.RewindStart) != 0)
            {
                fx.Ring(at, 2.2f, .2f, .25f, Look.Cream);
                Sfx.Play("rewind");
            }
            if ((e & Ev.RewindEnd) != 0)
            {
                fx.Ring(at, .2f, 2.2f, .3f, Look.Cream);
                fx.Sparks(at, 10, 9, Look.Cream);
            }
            if ((e & Ev.Bonk) != 0)
            {
                fx.Dust(at + new Vector2(0, .6f * up), 4, 3, -up);
                Sfx.Play("bonk");
            }
            if ((e & Ev.Turn) != 0)
            {
                fx.Ring(at, .3f, 2.2f, .35f, Look.Cream);
                Sfx.Play("turn");
            }
            if ((e & Ev.Loose) != 0)
                Sfx.Play("loose");
            if ((e & Ev.NoCharge) != 0)
                Sfx.Play("empty", 1, .4f);
        }

        // ---------------------------------------------------------------- showing it

        /// <summary>How far one can look past the end of a hall on the side where the shop is, so that no thumb lies on a stool: further where the buttons for all the moves are.</summary>
        float Aside(bool moves) =>
            !hud.touch ? 0
            : moves ? 9
            : 5;

        void Show(float dt, float real, Vector2 pos)
        {
            var rd = world.runs[zone];
            var room = rd != null ? rd.room : world.RoomAt(oi.pos) ?? world.rooms[0];
            warmT -= dt;
            if (warmT <= 0)
                econ.warm = 0;
            cam.want =
                float.Parse(room.Prop("view", "20"), System.Globalization.CultureInfo.InvariantCulture)
                * (hud.touch || Prefs.Large ? .46f : .5f);
            cam.over = oi.inv;
            cam.thumbs = hud.touch;
            cam.Tick(
                real,
                pos,
                oi.mode == Mode.Dead ? Vector2.zero : oi.vel.U(),
                oi.facing,
                room.ox - (p.act != 2 ? Aside(Prefs.Lefty) : 0),
                room.oy - (hud.touch ? 3.4f : .5f), // the hints lie under the price tags
                room.ox + room.w + (p.act == 2 ? Aside(!Prefs.Lefty) : 0),
                Mathf.Max(room.oy + room.h, Street + 15)
            );
            Drape(real);
            float hw = cam.Hw,
                hh = cam.Hh;
            var eye = cam.at;
            Shader.SetGlobalVector("_Oi", new Vector4(pos.x, pos.y, 4.4f, view.hidden ? 0 : .85f));
            backdrop.close = title || cam.holdK > 0 && p.act == 1 && backdrop.rung == 0 && !staged ? cam.holdK : 0;
            backdrop.awake = Mathf.Clamp01((float)(System.Math.Log10(1 + p.total) / 24));
            backdrop.clockTime = Mathf.Lerp(4.2f, 6.95f, backdrop.awake);
            if (p.winks != hops)
            {
                backdrop.hops += Mathf.Clamp((float)(p.winks - hops), 0, 1) * .25f;
                hops = p.winks;
            }
            backdrop.Tick(eye, hw, hh, Look.Of(room, p.act), real, clock);
            backdrop.Flock(eye, hw, clock);
            crowdInk.Begin();
            markInk.Begin();
            if (!view.hidden)
                markInk.Glow(pos + new Vector2(0, .2f), 4.3f, new Color(1, .80f, .55f), .34f);
            crowdCut.Begin();
            snores.Begin();
            gateCut.Begin();
            frontCut.Begin();
            shopCut.Begin();
            threads.Begin();
            double offstage = 0;
            board.Tick(dt, aimed ?? standing);
            boardCut.Begin();
            board.Draw(boardCut, cam);
            boardCut.End();
            bool bare = !place.gameObject.activeSelf;
            foreach (var r in rooms) // in some scenes there is nothing but the countryside
            {
                int z = r.room.zone;
                bool near = !bare && r.Near(eye, hw, hh);
                r.Shown = near;
                r.Knead();
                var cr = crowds[z];
                bool hot = econ.warm == z && (z > 1 || p.act > 1);
                r.warmth = Mathf.MoveTowards(r.warmth, (hot ? .34f : 0) + Mathf.Min(.2f, (cr?.Count ?? 0) * .004f), dt * .3f);
                if (!near)
                {
                    if (cr != null)
                    {
                        offstage += econ.Rate(z);
                        if (dt > 0 && p.best[z] > 0)
                            econ.p.notions += econ.Dreamers(z) / p.best[z] * econ.Pace * dt;
                    }
                    continue;
                }
                r.Wake(pos - new Vector2(0, .5f), 1.9f, oi.Grounded ? .95f : .4f);
                if (cr != null)
                {
                    var a = cr.Tick(dt * (float)econ.Pace, r);
                    if (a.dream > 0)
                        Ideas(world.runs[z], a.dream);
                    if (a.normal + a.loud > 0)
                        Arrive(world.runs[z], a);
                    cr.Draw(crowdCut, threads, crowdInk, clock, eye, hw, hh, (float)econ.Pace);
                }
                foreach (var b in buttons)
                    if (b.item.zone == z || z == 0)
                    {
                        b.Tick(dt, clock, pos);
                        if (b.ent.pillow >= 0)
                            grid.pillows[b.ent.pillow].gone = b.Gone;
                        b.Light(r);
                        b.Draw(shopCut, markInk, clock);
                    }
                r.Tick(dt, oi, z == zone, clock);
                Sleepers(r, hw, hh);
                Marks(r, hw, dt);
            }
            if (offstage > 0 && dt > 0)
                econ.Earn(offstage * dt);
            if (!bare)
            {
                Followers(hw);
                Twinkle(hw);
                guideCut.Begin();
                guide.Draw(guideCut, threads, markInk, clock, eye, hw, hh);
                guideCut.End();
            }
            if (oi.lineT > 0 && !view.hidden)
                OiView.Underline(threads, markInk, oi.line.U(), 1 - oi.lineT / Tuning.Default.lineTime, false);
            threads.End();
            crowdInk.End();
            markInk.End();
            crowdCut.End();
            snores.End();
            gateCut.End();
            frontCut.End();
            shopCut.End();
            Pops(dt);
            econ.Pass(dt);
            Dishes(dt);
            foreach (var w in ways)
                w.veil.Tick(dt);
            view.sink = standing != null ? standing.Sink : Mathf.MoveTowards(view.sink, 0, real * 4);
            view.Tick(dt, oi, pos, false, kit, standing != null ? standing.at + new Vector2(0, 6) : (Vector2?)null);
            bool spent = (kit.line || kit.turn) && !oi.lineReady;
            view.Draw(oi, pos, spent, clock);
            fx.Tick(dt);
            fx.Draw();
            Goal();
            Nudge(real);
            Pace(pos);
            hud.dreaming = InDream && !title;
            hud.Tick(real, running, runTime, p.best[zone], Title(zone), oi, kit);
        }

        /// <summary>The dearest thing in this shop, and how far away it is. In debt there is only one aim.</summary>
        void Goal()
        {
            if (p.bank < 0)
            {
                hud.goal = "out of debt";
                hud.goalCost = "0";
                hud.goalPic = "tingle";
                hud.goalPart = (float)System.Math.Max(0, System.Math.Min(1, 1 + p.bank / (3 * Econ.UnderCovers * econ.Global())));
                return;
            }
            Item g = null;
            foreach (var b in buttons)
                if (
                    b.item.zone == zone
                    && !econ.Maxed(b.item)
                    && (b.item.ability.Length > 0 || b.item.stat == Stat.Alarm || b.item.stat == Stat.Next || b.item.id == "five")
                )
                    g = b.item;
            if (p.act >= 2)
            {
                var nap = econ.Find("snooze");
                bool can = p.clears[6] > 0 && econ.CanBuy(nap);
                if (!can)
                    napTold = false;
                else
                {
                    g = nap;
                    if (p.naps > 0 && zone != 6 && !napTold && !running && !hud.Hinting && !calling && !InScene && !title)
                    {
                        napTold = true;
                        hud.Hint("the pillow in " + (world.runs[6]?.title ?? "VI") + " is warm enough for another snooze", 7);
                    }
                }
            }
            if (g == null || p.total < 5)
            {
                hud.goal = "";
                return;
            }
            double c = econ.Price(g);
            hud.goal = g.name;
            hud.goalCost =
                g.stat == Stat.Snooze
                    ? zone == 6
                        ? "now"
                        : Econ.Roman[6]
                    : Num.Text(c);
            hud.goalPic = ShopButton.Picture(g);
            hud.goalPart = c > 0 ? (float)System.Math.Max(0, System.Math.Min(1, econ.Purse(g) / c)) : 1;
        }

        int paceAt;
        bool napTold;

        /// <summary>How far Oi is along the course, and how many seconds before or after its best run it is there.</summary>
        void Pace(Vector2 pos)
        {
            if (!running)
                return;
            var rd = world.runs[runZone];
            double best = p.best[runZone];
            if (best > 0 && tracks.TryGetValue(runZone, out var t) && t.Count > 0)
            {
                float at = t.Near(pos, ref paceAt);
                hud.ahead = at - runTime;
                hud.meAt = at / (float)best;
                hud.bestAt = runTime / (float)best;
                return;
            }
            Vector2 a = rd.start.Center.U(),
                b = rd.finish.Center.U();
            hud.meAt = 1 - Mathf.Clamp01((b - pos).magnitude / Mathf.Max(1, (b - a).magnitude));
        }

        string Title(int z)
        {
            string t = world.runs[z]?.title ?? "";
            return z > 0 && z < Econ.Roman.Length && t.Length > 0 ? "<color=#FFCB52>" + Econ.Roman[z] + "</color>   " + t : t;
        }

        void Arrive(RunDef rd, Crowd.Arrival a)
        {
            int z = rd.zone;
            double v = econ.Bring(z) * (a.normal + a.loud * Econ.LoudGain) * (econ.warm == z && (z > 1 || p.act > 1) ? econ.Warmth : 1);
            econ.Earn(v);
            gates[z]?.Arrive(.35f + .1f * a.loud);
            popSum += v;
            popN += a.normal + a.loud;
            popAt = rd.finish.Center.U();
            if (a.loud > 0)
                popLoud = true;
            Audio.Pay(a.normal + a.loud, a.loud > 0);
        }

        Vector2 popAt;
        bool popLoud;

        void Pops(float dt)
        { // never more than nine numbers a second: what arrives in between is added up
            popT -= dt;
            if (popT > 0 || popN == 0)
                return;
            popT = .11f;
            var q = popAt + new Vector2(fx.R(-1.1f, 1.1f), fx.R(-.5f, .6f));
            fx.Say(
                q,
                "+" + Num.Text(popSum),
                popLoud ? new Color(1, .62f, .25f) : Look.Gold,
                Mathf.Min(.80f, .52f + popN * .03f) * (popLoud ? 1.35f : 1),
                .75f,
                2.6f
            );
            fx.Sparks(popAt, Mathf.Min(8, 2 + popN), 6, Look.Gold, 7, .35f);
            popSum = 0;
            popN = 0;
            popLoud = false;
        }

        /// <summary>Start strip, finish and the chalk on the ground.</summary>
        void Marks(RoomView r, float hw, float dt)
        {
            var rd = world.runs[r.room.zone];
            var gate = rd != null ? gates[rd.zone] : null;
            if (gate != null)
            {
                gate.Tick(dt, clock, econ);
                gate.Draw(gateCut, frontCut, markInk, clock, running && rd.zone == runZone, rd.zone == zone ? finishT : 9);
            }
            foreach (var f in flags)
                if (Mathf.Abs(f.foot.x - cam.at.x) < hw + 8 && f.foot.x >= r.room.ox - 1 && f.foot.x < r.room.ox + r.room.w)
                {
                    f.seen = Mathf.MoveTowards(f.seen, board.Over(f.Mid, 1.9f + f.more * .5f) ? 0 : 1, dt * 7);
                    foreach (var l in f.lines)
                        l.alpha = f.seen;
                    Fly(f);
                }
            foreach (var e in world.ents)
                if (e.kind == "chalk" && e.room == r.room)
                {
                    string d = e.id;
                    float a =
                        d == "right" ? 0
                        : d == "left" ? 180
                        : d == "up" ? 90
                        : -90;
                    float m = Mathf.Sin(clock * 2.6f + e.pos.x) * .08f;
                    var v = new Vector2(Mathf.Cos(a * Mathf.Deg2Rad), Mathf.Sin(a * Mathf.Deg2Rad));
                    if (Sheet.Kit.Has("arrow"))
                        gateCut.Drop(Sheet.Kit["arrow"], e.pos.U() + v * m, .60f, a * Mathf.Deg2Rad, Color.white);
                    else
                        markInk.Put(Shape.Arrow, e.pos.U() + v * m, .78f, .78f, a * Mathf.Deg2Rad, Look.Cream.A(.66f), e.pos.x * .13f);
                }
            foreach (var b in r.draughts)
            {
                bool up = b.kind == Tile.Breath || b.kind == Tile.Snore && Motor.SnoreUp(r.room.zone == zone ? oi.time : clock, tune);
                float ph = clock * (up ? 5.5f : -5.5f);
                markInk.Put(Shape.Breath, b.at, 1.1f, 1.7f, 0, up ? Look.Mint.A(.42f) : new Color(.74f, .7f, 1, .36f), ph);
            }
            foreach (var q in grid.zeds)
                if (q.zone == r.room.zone)
                {
                    float t = r.room.zone == zone ? oi.time : clock,
                        s = q.Size(t) * q.radius * 1.5f;
                    if (s < .05f)
                        continue;
                    var at = q.At(t).U();
                    markInk.Glow(at, s * 2.4f, Look.Pink, .25f);
                    fxZ.Add(new Vector4(at.x, at.y, s, Mathf.Sin(clock * 1.7f + at.x * .2f) * .25f));
                }
            foreach (var z in fxZ)
                Figure.Zed(snores, "zed_pink", z, z.z * 1.28f, z.w, Color.white);
            fxZ.Clear();
        }

        readonly List<Vector4> fxZ = new List<Vector4>();

        /// <summary>Ticklish spots give themselves away by a little twinkle now and then.</summary>
        void Twinkle(float hw)
        {
            foreach (var t in spots)
            {
                if (p.tickles.Contains(t.id) || Mathf.Abs(t.pos.x - cam.at.x) > hw + 1)
                    continue;
                float k = Mathf.Repeat(clock * .4f + t.pos.x * .37f, 1),
                    s = Mathf.Sin(Mathf.Clamp01(k * 3) * Mathf.PI);
                if (s <= 0)
                    continue;
                var q = t.pos.U();
                markInk.Put(Shape.Spark, q + new Vector2(.12f, .1f), .3f * s, .3f * s, clock, Look.Cream.A(.9f * s));
                markInk.Put(Shape.Spark, q + new Vector2(-.28f, -.2f), .17f * s, .17f * s, -clock, Look.Cream.A(.7f * s));
            }
        }
    }
}

using System;

namespace Hills.Core
{
    public enum Mode : byte
    {
        Normal,
        Lean,
        Slam,
        Rewind,
        Nerve,
        Dead,
    }

    /// <summary>What you are standing on.</summary>
    public enum Footing : byte
    {
        None,
        Firm,
        Ribbon,
        Line,
        Pillow,
        Loose,
    }

    [Flags]
    public enum Ev : uint
    {
        None = 0,
        Jump = 1,
        Land = 2,
        Line = 4,
        LeanStart = 8,
        LeanEnd = 16,
        LongJump = 32,
        SlamStart = 64,
        SlamHit = 128,
        Bounce = 256,
        Death = 512,
        Respawn = 1024,
        Coffee = 2048,
        Pull = 4096,
        ZipOpen = 8192,
        ZipShut = 1 << 14,
        NerveIn = 1 << 15,
        NerveOut = 1 << 16,
        RewindStart = 1 << 17,
        RewindEnd = 1 << 18,
        Loose = 1 << 19,
        Rip = 1 << 20,
        Bonk = 1 << 21,
        Drop = 1 << 22,
        Turn = 1 << 23,
        HardLand = 1 << 24,
        NoCharge = 1 << 25,
        Ride = 1 << 26,
        Bump = 1 << 27,
    }

    public struct MotorInput
    {
        public sbyte x,
            y;
        public bool jump,
            lean,
            bold,
            rewind;
        public bool jumpNew; // pressed again although another jump key never went up
    }

    /// <summary>The emphasis Oi can put on things right now.</summary>
    public struct Kit
    {
        public bool line,
            lean,
            bold,
            rewind,
            turn; // Underline, Italic, Bold, Second Thought, Upside Down (takes Underline's place)

        public static Kit Make(bool line = false, bool lean = false, bool bold = false, bool rewind = false, bool turn = false) =>
            new Kit
            {
                line = line && !turn,
                lean = lean,
                bold = bold,
                rewind = rewind,
                turn = turn,
            };

        public static Kit None => new Kit();
    }

    /// <summary>All movement constants in tiles and seconds. One shared instance; tools may tweak copies.</summary>
    public sealed class Tuning
    {
        public float hw = .27f,
            hh = .6f,
            lowH = .62f; // half width, half height standing, full height while leaning
        public float run = 9.2f,
            accG = 105f,
            accA = 74f,
            turnG = 170f,
            turnA = 125f,
            fricG = 95f,
            fricA = 34f;
        public float overG = 26f,
            overA = 8f; // how fast speed above the run cap bleeds away
        public float jump = 17.6f,
            gUp = 47f,
            gDown = 68f,
            cut = .45f,
            hangV = 2.4f,
            hang = .52f,
            maxFall = 19.5f,
            fastFall = 27f;
        public float jumpPush = .8f; // little forward shove on take-off
        public float coyote = .095f,
            jumpBuffer = .13f,
            actBuffer = .11f;
        public float corner = .4f,
            lip = .3f;
        public float lineTime = 1.15f,
            lineHalf = 1.5f,
            lineAhead = .55f,
            lineNear = .09f;
        public float leanSpeed = 20f,
            leanTime = .3f,
            leanExit = 14f,
            leanCrawl = 11f,
            leanCd = .1f;
        public float leapX = 19f,
            leapY = 15.8f,
            both = .05f; // jump out of a lean; a jump pressed this much too early still becomes one
        public float diveX = 16f,
            diveUp = 4.2f,
            diveTime = .5f,
            diveG = .82f,
            slideOn = .24f;
        public float slamHang = .06f,
            slamSpeed = 32f,
            slamGain = 2.2f,
            slamMax = 8.2f,
            slamSteer = 4f;
        public float spring = 25.5f,
            springSideX = 20f,
            springSideY = 10.5f;
        public float nerveSpeed = 27f,
            nerveExit = 17f,
            nerveCd = .35f;
        public float rewindSpan = 2f,
            rewindTime = .2f,
            rewindCd = .25f,
            rewindKeep = 18f;
        public float breath = 118f,
            breathMax = 10.5f,
            inhale = 62f,
            inhaleMax = 25f,
            snoreHalf = 1.6f;
        public float deadTime = .46f;
        public float pillowX = .85f,
            pillowY = .6f; // how much of a pillow's speed a jump keeps
        public static readonly Tuning Default = new Tuning();
    }

    /// <summary>Where was I a moment ago? The game answers from a ring buffer, the solver from its search tree.</summary>
    public interface IPast
    {
        bool At(float secondsAgo, out V2 pos);
    }

    public struct MotorState
    {
        public V2 pos,
            vel; // pos is the middle of the STANDING box; feet are always hh below it
        public Mode mode;
        public Footing footing;
        public float modeT;
        public sbyte facing,
            nerveDir;
        public bool jumpHeld,
            leanHeld,
            boldHeld,
            rewindHeld,
            rising,
            low;
        public bool lineReady,
            leanReady,
            boldReady,
            rewindReady;
        public bool inv,
            turn,
            safeInv; // gravity points up (Upside Down); turn = change over at the end of this step
        public float coyote,
            jumpBuf,
            leanBuf,
            boldBuf,
            leanCd,
            nerveCd,
            rewindCd,
            pullT;
        public byte grace; // kinds of block we were inside when they turned solid; ignored until we have left them
        public short pillow,
            nerve; // indexes into the grid's lists, -1 = none
        public V2 held,
            line; // speed kept through a slam or rewind; middle of the top of our own underline
        public float lineT,
            slamY,
            nerveD;
        public uint pulls,
            coffees,
            tick;
        public ulong looseA,
            looseB;
        public float runT; // seconds since the run began; Second Thought cannot reach past it
        public float time; // the world's clock since the run (or the visit) began; drives everything that moves
        public V2 safe;
        public float safeT,
            airT,
            heldT,
            fallFrom;
        public Ev ev;

        public bool Grounded => footing != Footing.None;
        public const byte GraceZip = 1,
            GraceLoose = 2;

        public bool LooseGone(int g)
        {
            byte v = Cr(g);
            return v >= Motor.LooseGoneAt;
        }

        public bool Ripped(int g) => Cr(g) >= Motor.RipAt;

        /// <summary>0 = whole, 1..12 = about to fall, then gone. For the renderer.</summary>
        public byte Patch(int g) => Cr(g);

        internal byte Cr(int g) => g < 8 ? (byte)(looseA >> (g * 8)) : (byte)(looseB >> ((g - 8) * 8));

        internal void SetCr(int g, byte v)
        {
            if (g < 8)
            {
                int k = g * 8;
                looseA = (looseA & ~(0xFFul << k)) | ((ulong)v << k);
            }
            else
            {
                int k = (g - 8) * 8;
                looseB = (looseB & ~(0xFFul << k)) | ((ulong)v << k);
            }
        }

        public static MotorState At(V2 p) =>
            new MotorState
            {
                pos = p,
                safe = p,
                facing = 1,
                nerve = -1,
                pillow = -1,
                runT = 1000,
                fallFrom = p.y,
                lineReady = true,
                leanReady = true,
                boldReady = true,
                rewindReady = true,
            };

        /// <summary>Same state seen in a world mirrored top to bottom.</summary>
        internal void Mirror(float h)
        {
            pos.y = h - pos.y;
            vel.y = -vel.y;
            held.y = -held.y;
            safe.y = h - safe.y;
            line.y = h - line.y;
            slamY = h - slamY;
            fallFrom = h - fallFrom;
        }

        /// <summary>Called when a run begins so that every attempt meets the same course.</summary>
        public void ResetCourse()
        {
            runT = 0;
            time = 0;
            pulls = 0;
            pullT = 0;
            coffees = 0;
            looseA = 0;
            looseB = 0;
            grace = 0;
            safe = pos;
            safeInv = inv;
            safeT = 0;
            if (pillow >= 0)
            {
                pillow = -1;
                footing = Footing.None;
            }
        }
    }

    /// <summary>
    /// Oi's movement. Pure, deterministic, allocation free: same state + same input = same result,
    /// which is what makes Reflexes, the route solver and the self-playing title screen possible.
    /// </summary>
    public static class Motor
    {
        public const float Dt = 1f / 120f;
        public const byte LooseGoneAt = 13,
            LooseBackAt = 110,
            RipAt = 112,
            RipBackAt = 250; // in 1/30 s
        const float Eps = .0005f;

        public static void Step(ref MotorState s, in MotorInput i, in Kit kit, Grid g, IPast past, Tuning t)
        {
            if (s.inv)
            { // upside down is the same game in a mirrored world, so every rule holds without a second copy of it
                var m = i;
                m.y = (sbyte)-i.y;
                s.Mirror(g.H);
                StepCore(ref s, m, kit, g.Mirror, past, t, g.H);
                s.Mirror(g.H);
            }
            else
                StepCore(ref s, i, kit, g, past, t, 0);
            if (s.turn)
            {
                s.turn = false;
                if (s.low)
                    s.pos.y += (s.inv ? 1 : -1) * (2 * t.hh - t.lowH); // whoever lies down turns over on the spot
                s.inv = !s.inv;
                s.fallFrom = s.pos.y;
            }
            if ((s.ev & Ev.Respawn) != 0)
                s.inv = s.safeInv;
        }

        static void StepCore(ref MotorState s, in MotorInput i, in Kit kit, Grid g, IPast past, Tuning t, float mirrorH)
        {
            const float dt = Dt;
            bool inv = mirrorH > 0;
            s.ev = Ev.None;
            s.tick++;
            s.runT += dt;
            s.time += dt;
            Tick(ref s.coyote, dt);
            Tick(ref s.jumpBuf, dt);
            Tick(ref s.leanBuf, dt);
            Tick(ref s.boldBuf, dt);
            Tick(ref s.leanCd, dt);
            Tick(ref s.nerveCd, dt);
            Tick(ref s.rewindCd, dt);
            Tick(ref s.lineT, dt);
            if (i.jump && (!s.jumpHeld || i.jumpNew))
                s.jumpBuf = t.jumpBuffer;
            if (i.lean && !s.leanHeld)
                s.leanBuf = t.actBuffer;
            if (i.bold && !s.boldHeld)
                s.boldBuf = t.actBuffer;
            bool rewindPressed = i.rewind && !s.rewindHeld;
            s.jumpHeld = i.jump;
            s.leanHeld = i.lean;
            s.boldHeld = i.bold;
            s.rewindHeld = i.rewind;
            if ((s.tick & 3) == 0 && (s.looseA | s.looseB) != 0)
                TickLoose(ref s, g, t);
            if (s.pullT > 0)
            {
                s.pullT -= dt;
                if (s.pullT <= 0)
                {
                    s.pullT = 0;
                    s.pulls = 0;
                    s.ev |= Ev.ZipShut;
                    if (Touches(s, t, g, Tile.Zip))
                        s.grace |= MotorState.GraceZip;
                }
            }
            if ((s.grace & MotorState.GraceZip) != 0 && !Touches(s, t, g, Tile.Zip))
                s.grace &= unchecked((byte)~MotorState.GraceZip);
            if ((s.grace & MotorState.GraceLoose) != 0 && !Touches(s, t, g, Tile.Loose) && !Touches(s, t, g, Tile.Seam))
                s.grace &= unchecked((byte)~MotorState.GraceLoose);

            switch (s.mode)
            {
                case Mode.Dead:
                    s.modeT -= dt;
                    if (s.modeT <= 0)
                    {
                        s.mode = Mode.Normal;
                        s.pos = s.safe;
                        s.vel = default;
                        s.coyote = 0;
                        s.jumpBuf = 0;
                        s.leanBuf = 0;
                        s.boldBuf = 0;
                        s.low = false;
                        s.footing = Footing.None;
                        s.pillow = -1;
                        s.grace = 3;
                        s.lineT = 0;
                        s.fallFrom = s.pos.y;
                        Refill(ref s);
                        s.ev |= Ev.Respawn;
                    }
                    return;
                case Mode.Nerve:
                    StepNerve(ref s, g, t, dt);
                    return;
                case Mode.Rewind:
                {
                    s.modeT -= dt;
                    s.runT -= dt; // on the way back the clock of the run stands still, like the list of places
                    float k = 1f - Math.Max(0, s.modeT) / t.rewindTime;
                    if (past != null && past.At(Math.Min(t.rewindSpan, s.heldT) * k, out V2 p))
                    {
                        if (inv)
                            p.y = mirrorH - p.y;
                        s.pos = p;
                    }
                    if (s.modeT <= 0)
                    {
                        s.mode = Mode.Normal;
                        s.vel = s.held;
                        s.footing = Footing.None;
                        s.pillow = -1;
                        s.grace = 0;
                        s.rising = false;
                        s.low = false;
                        s.fallFrom = s.pos.y;
                        s.rewindCd = t.rewindCd;
                        s.lineReady = s.leanReady = s.boldReady = true;
                        s.ev |= Ev.RewindEnd;
                        if (
                            !Fits(s, s.pos.x, s.pos.y - t.hh, false, g, t)
                            && !RideOn(ref s, g)
                            && !(s.low = Fits(s, s.pos.x, s.pos.y - t.hh, true, g, t))
                        ) // we were leaning back then: stay low until there is room
                        { // not even room to lie down: only now may it be something that has closed there in the meantime
                            s.grace = 3;
                            if (!Fits(s, s.pos.x, s.pos.y - t.hh, false, g, t) && !(s.low = Fits(s, s.pos.x, s.pos.y - t.hh, true, g, t)))
                                s.pos = s.safe;
                        }
                    }
                    return;
                }
            }

            if (rewindPressed && kit.rewind)
            {
                if (s.rewindReady && s.rewindCd <= 0 && s.runT > .2f && past != null && past.At(.15f, out _))
                {
                    s.heldT = s.runT - .02f;
                    s.mode = Mode.Rewind;
                    s.modeT = t.rewindTime;
                    s.rewindReady = false;
                    s.pillow = -1;
                    s.lineT = 0;
                    s.held = new V2(Clamp(s.vel.x, -t.rewindKeep, t.rewindKeep), Clamp(s.vel.y, -t.rewindKeep, t.rewindKeep));
                    s.ev |= Ev.RewindStart;
                    return;
                }
                s.ev |= Ev.NoCharge;
            }
            if (s.pillow >= 0)
                RidePillow(ref s, g, t, dt);

            switch (s.mode)
            {
                case Mode.Lean:
                    StepLean(ref s, i, kit, g, t, dt, inv);
                    break;
                case Mode.Slam:
                    StepSlam(ref s, i, g, t, dt);
                    break;
                default:
                    StepNormal(ref s, i, kit, g, t, dt, inv);
                    break;
            }
            if (s.mode != Mode.Dead)
                Triggers(ref s, kit, g, t);
        }

        static void StepNormal(ref MotorState s, in MotorInput i, in Kit kit, Grid g, Tuning t, float dt, bool inv)
        {
            int ix = i.x;
            bool satin = s.footing == Footing.Firm && OnSatin(s, t, g);
            if (s.low && Fits(s, s.pos.x, s.pos.y - t.hh, false, g, t))
                s.low = false;

            // --- horizontal
            float v = s.vel.x;
            if (ix != 0)
            {
                s.facing = (sbyte)ix;
                if (Math.Abs(v) > t.run && Math.Sign(v) == ix)
                    v = Toward(v, ix * t.run, (s.Grounded ? (satin ? t.overA * .4f : t.overG) : t.overA) * dt);
                else
                {
                    bool turn = v * ix < 0;
                    float a = s.Grounded ? (turn ? t.turnG : t.accG) : (turn ? t.turnA : t.accA);
                    if (satin)
                        a *= .22f;
                    v = Toward(v, ix * t.run, a * dt);
                }
            }
            else
                v = Toward(v, 0, (s.Grounded ? (satin ? t.fricG * .035f : t.fricG) : t.fricA) * dt);
            s.vel.x = v;

            // --- vertical
            int air = Air(s, g, t, inv);
            if (air > 0)
            {
                s.vel.y = s.vel.y < t.breathMax ? Math.Min(t.breathMax, s.vel.y + (t.breath - t.gUp) * dt) : s.vel.y - t.gUp * .4f * dt;
                s.fallFrom = s.pos.y;
            }
            else
            {
                if (s.rising && !i.jump && s.vel.y > 0)
                {
                    s.vel.y *= t.cut;
                    s.rising = false;
                }
                if (s.vel.y <= 0)
                    s.rising = false;
                float gr = s.vel.y > 0 ? t.gUp : t.gDown;
                if (Math.Abs(s.vel.y) < t.hangV && i.jump)
                    gr *= t.hang;
                if (air < 0)
                    gr += t.inhale;
                float cap =
                    air < 0 ? t.inhaleMax
                    : i.y < 0 ? t.fastFall
                    : t.maxFall;
                s.vel.y = s.vel.y < -cap ? Toward(s.vel.y, -cap, 90f * dt) : Math.Max(-cap, s.vel.y - gr * dt);
            }

            // --- jump, or in mid-air: Underline / Upside Down
            bool slant = s.leanBuf > 0 && kit.lean && s.leanReady && s.leanCd <= 0;
            if (slant && s.jumpBuf > 0 && (s.Grounded || s.coyote > 0))
            {
                StartLean(ref s, i, t);
                return;
            } // both at once is the long leap, whichever key was first
            if (s.jumpBuf > 0)
            {
                if (s.Grounded || s.coyote > 0)
                {
                    if (i.y < 0 && s.footing == Footing.Ribbon && OnRibbonOnly(s, t, g))
                    {
                        s.pos.y -= .06f;
                        s.vel.y = -2f;
                        s.ev |= Ev.Drop;
                    }
                    else
                        TakeOff(ref s, g, t, ix * t.jumpPush);
                    s.footing = Footing.None;
                    s.coyote = 0;
                    s.jumpBuf = 0;
                    s.pillow = -1;
                }
                else
                    MidAir(ref s, kit, g, t);
            }
            if (slant)
            {
                if (s.rising && s.airT < t.both)
                    Leap(ref s, i, t);
                else
                {
                    StartLean(ref s, i, t);
                    return;
                }
            }
            if (s.boldBuf > 0 && kit.bold && s.boldReady && !s.low && !s.Grounded && s.coyote <= 0)
            {
                StartSlam(ref s);
                return;
            } // never while lying under something: there is no room to stand up
            Move(ref s, i, g, t, dt, inv, false);
        }

        static void TakeOff(ref MotorState s, Grid g, Tuning t, float push)
        {
            s.vel.y = t.jump;
            s.vel.x += push;
            s.rising = true;
            s.ev |= Ev.Jump;
            if (s.pillow < 0)
                return;
            V2 lv = g.pillows[s.pillow].Velocity(s.time);
            s.vel.x += lv.x * t.pillowX;
            s.vel.y += Math.Max(0, lv.y) * t.pillowY; // a moving pillow lends its speed
        }

        static void MidAir(ref MotorState s, in Kit kit, Grid g, Tuning t)
        {
            if (!(kit.line || kit.turn) || !s.lineReady)
                return;
            // about to touch down anyway: keep the press for the jump instead of wasting the line
            if (s.vel.y < 0 && GroundBelow(s, t, g, Math.Min(1.4f, -s.vel.y * t.lineNear)))
                return;
            s.jumpBuf = 0;
            s.lineReady = false;
            s.rising = false;
            if (kit.turn)
            {
                s.turn = true;
                s.vel.y *= .25f;
                s.pillow = -1;
                s.ev |= Ev.Turn;
                return;
            }
            s.line = new V2(s.pos.x + s.facing * t.lineAhead, s.pos.y - t.hh);
            s.lineT = t.lineTime;
            s.vel.y = 0;
            s.footing = Footing.Line;
            s.airT = 0;
            s.fallFrom = s.pos.y;
            s.ev |= Ev.Line;
        }

        // ---------------------------------------------------------------- Italic: lean in, slide low, leap long

        static void StartLean(ref MotorState s, in MotorInput i, Tuning t)
        {
            int d = i.x != 0 ? i.x : s.facing;
            s.facing = (sbyte)d;
            s.leanReady = false;
            s.leanBuf = 0;
            s.mode = Mode.Lean;
            s.low = true;
            s.rising = false;
            float keep = Math.Sign(s.vel.x) == d ? Math.Abs(s.vel.x) : 0;
            if (s.Grounded || s.coyote > 0)
            {
                s.vel.x = d * Math.Max(keep, t.leanSpeed);
                s.vel.y = 0;
                s.modeT = t.leanTime;
            }
            else
            {
                s.vel.x = d * Math.Max(keep, t.diveX);
                s.vel.y = Math.Max(0, s.vel.y) * .3f + t.diveUp;
                s.modeT = t.diveTime;
            }
            s.ev |= Ev.LeanStart;
        }

        /// <summary>The jump came a blink before Italic, but it was meant to be a leap: the same arc as if it had been the other way round.</summary>
        static void Leap(ref MotorState s, in MotorInput i, Tuning t)
        {
            int d = i.x != 0 ? i.x : s.facing;
            s.facing = (sbyte)d;
            s.leanReady = false;
            s.leanBuf = 0;
            s.leanCd = t.leanCd;
            float a = s.airT,
                up = t.jump * a - .5f * t.gUp * a * a,
                lent = Math.Max(0, s.vel.y - (t.jump - t.gUp * a));
            s.vel.x = d * Math.Max(Math.Sign(s.vel.x) == d ? Math.Abs(s.vel.x) : 0, t.leapX);
            s.vel.y = (float)Math.Sqrt(Math.Max(1, t.leapY * t.leapY - 2 * t.gUp * up)) + lent;
            s.ev |= Ev.LeanStart | Ev.LongJump | Ev.LeanEnd;
        }

        static void StepLean(ref MotorState s, in MotorInput i, in Kit kit, Grid g, Tuning t, float dt, bool inv)
        {
            int d = s.facing;
            s.modeT -= dt;
            bool room = Fits(s, s.pos.x, s.pos.y - t.hh, false, g, t);
            if (s.Grounded || s.coyote > 0)
            {
                float v = Math.Abs(s.vel.x);
                s.vel.x = d * Toward(v, t.leanExit, 9f * dt);
                s.vel.y = 0;
                if (s.jumpBuf > 0 && room)
                {
                    TakeOff(ref s, g, t, 0);
                    s.vel.x = d * Math.Max(Math.Abs(s.vel.x) * .92f, t.leapX);
                    s.vel.y = Math.Max(t.leapY, s.vel.y - t.jump + t.leapY);
                    s.mode = Mode.Normal;
                    s.low = false;
                    s.footing = Footing.None;
                    s.pillow = -1;
                    s.coyote = 0;
                    s.jumpBuf = 0;
                    s.leanCd = t.leanCd;
                    s.ev |= Ev.LongJump | Ev.LeanEnd;
                    Move(ref s, i, g, t, dt, inv, false);
                    return;
                }
            }
            else
            {
                if (i.x == -d)
                    s.vel.x = Toward(s.vel.x, 0, 34f * dt);
                int air = Air(s, g, t, inv);
                if (air > 0)
                    s.vel.y = Math.Min(t.breathMax, s.vel.y + (t.breath - t.gUp) * dt);
                else
                    s.vel.y = Math.Max(
                        -(air < 0 ? t.inhaleMax : t.maxFall),
                        s.vel.y - ((s.vel.y > 0 ? t.gUp : t.gDown) * t.diveG + (air < 0 ? t.inhale : 0)) * dt
                    );
                if (s.jumpBuf > 0 && room && (kit.line || kit.turn) && s.lineReady)
                {
                    s.mode = Mode.Normal;
                    s.low = false;
                    MidAir(ref s, kit, g, t);
                    if (s.mode == Mode.Normal && s.jumpBuf <= 0)
                    {
                        s.ev |= Ev.LeanEnd;
                        return;
                    }
                    s.mode = Mode.Lean;
                    s.low = true;
                }
                if (s.boldBuf > 0 && kit.bold && s.boldReady && room)
                {
                    s.low = false;
                    s.ev |= Ev.LeanEnd;
                    StartSlam(ref s);
                    return;
                }
            }
            bool was = s.Grounded;
            float x0 = s.pos.x;
            Move(ref s, i, g, t, dt, inv, true);
            if (!was && s.Grounded)
                s.modeT = Math.Max(s.modeT, t.slideOn);
            bool stuck = Math.Abs(s.pos.x - x0) < .2f * Math.Abs(s.vel.x) * dt || s.vel.x == 0;
            if (stuck || s.modeT <= 0)
            {
                room = Fits(s, s.pos.x, s.pos.y - t.hh, false, g, t);
                if (room)
                {
                    s.mode = Mode.Normal;
                    s.low = false;
                    s.leanCd = t.leanCd;
                    s.vel.x = stuck ? 0 : d * Math.Min(Math.Abs(s.vel.x), s.Grounded ? t.leanExit : t.diveX);
                    s.ev |= Ev.LeanEnd;
                    if (s.Grounded && s.footing != Footing.Line)
                        Refill(ref s);
                } // a line is not ground: nobody climbs on thin air for ever
                else if (stuck)
                {
                    s.facing = (sbyte)-d;
                    s.vel.x = -d * t.leanCrawl;
                } // a tunnel with a dead end turns you round
                else
                    s.vel.x = d * Math.Max(Math.Abs(s.vel.x), t.leanCrawl);
            }
        }

        // ---------------------------------------------------------------- Bold: drop like a full stop, come back higher

        static void StartSlam(ref MotorState s)
        {
            s.mode = Mode.Slam;
            s.modeT = Tuning.Default.slamHang;
            s.boldReady = false;
            s.boldBuf = 0;
            s.rising = false;
            s.low = false;
            s.held = new V2(s.vel.x, 0);
            s.vel = default;
            s.slamY = s.pos.y;
            s.ev |= Ev.SlamStart;
        }

        static void StepSlam(ref MotorState s, in MotorInput i, Grid g, Tuning t, float dt)
        {
            if (s.modeT > 0)
            {
                s.modeT -= dt;
                return;
            }
            s.vel = new V2(s.held.x * .3f + i.x * t.slamSteer, -t.slamSpeed);
            MoveX(ref s, s.vel.x * dt, g, t, false);
            float vx = s.vel.x;
            int row = Floor(s.pos.y - t.hh - Math.Max(.1f, t.slamSpeed * dt + .002f)), // as far as this step goes: a seam has to be open before Oi gets there
                xa = Floor(s.pos.x - t.hw + Eps),
                xb = Floor(s.pos.x + t.hw - Eps);
            bool ripped = false;
            for (int x = xa; x <= xb; x++)
                if (g.At(x, row) == Tile.Seam && g.Solid(x, row, s))
                {
                    s.SetCr(g.arg[g.Idx(x, row)] & 15, RipAt);
                    ripped = true;
                }
            if (ripped)
                s.ev |= Ev.Rip;
            int hit = MoveY(ref s, s.vel.y * dt, g, t, true);
            s.vel.x = vx;
            if (hit != (int)Footing.Firm && hit != (int)Footing.Loose)
                return;
            if (hit == (int)Footing.Loose)
                TouchLoose(ref s, g, t);
            float h = Math.Min(t.slamMax, t.slamGain + Math.Max(0, s.slamY - s.pos.y));
            s.mode = Mode.Normal;
            Refill(ref s);
            s.fallFrom = s.pos.y;
            s.ev |= Ev.SlamHit;
            if (i.y < 0)
            {
                s.footing = Footing.Firm;
                s.vel = new V2(s.held.x * .5f, 0);
                s.airT = 0;
                return;
            }
            float keep = Math.Abs(s.held.x);
            s.vel = new V2(
                i.x != 0 ? i.x * Math.Max(Math.Sign(s.held.x) == i.x ? keep : 0, t.run) : s.held.x * .5f,
                (float)Math.Sqrt(2 * t.gUp * h)
            );
            s.footing = Footing.None;
            s.ev |= Ev.Bounce;
        }

        // ---------------------------------------------------------------- moving and landing

        static void Move(ref MotorState s, in MotorInput i, Grid g, Tuning t, float dt, bool inv, bool lean)
        {
            bool was = s.Grounded;
            float vy0 = s.vel.y;
            if (was && s.vel.y <= 0)
                s.vel.y = -1f;
            if (MoveX(ref s, s.vel.x * dt, g, t, !lean) && Math.Abs(s.vel.x) > 5f)
                s.ev |= Ev.Bump;
            int hit = MoveY(ref s, s.vel.y * dt, g, t, false);
            if (hit > 0)
            {
                if (!was)
                {
                    s.ev |= Ev.Land;
                    if (vy0 < -18.5f)
                        s.ev |= Ev.HardLand;
                }
                s.footing = (Footing)hit;
                s.vel.y = 0;
                s.airT = 0;
                s.fallFrom = s.pos.y;
                if (s.footing != Footing.Pillow)
                    s.pillow = -1;
                if (s.footing != Footing.Line && s.leanCd <= 0 && (s.mode != Mode.Lean || !was))
                    Refill(ref s);
                if (s.footing == Footing.Loose)
                    TouchLoose(ref s, g, t);
                MarkSafe(ref s, g, t, dt, inv);
            }
            else
            {
                if (hit < 0)
                {
                    if (s.vel.y > 6f)
                        s.ev |= Ev.Bonk;
                    s.vel.y = 0;
                    s.rising = false;
                }
                if (was)
                {
                    s.footing = Footing.None;
                    s.pillow = -1;
                    if (s.vel.y <= 0)
                    {
                        s.vel.y = 0;
                        s.coyote = t.coyote;
                        s.fallFrom = s.pos.y;
                    }
                }
                if (s.pos.y > s.fallFrom)
                    s.fallFrom = s.pos.y;
                s.airT += dt;
                s.safeT = 0;
            }
        }

        /// <summary>Carried by a moving pillow: first go where it went, then move as usual.</summary>
        static void RidePillow(ref MotorState s, Grid g, Tuning t, float dt)
        {
            if (s.footing != Footing.Pillow || s.mode != Mode.Normal && s.mode != Mode.Lean)
            {
                s.pillow = -1;
                return;
            }
            Pillow l = g.pillows[s.pillow];
            V2 a = l.At(s.time - dt),
                b = l.At(s.time);
            float vx = s.vel.x;
            MoveX(ref s, b.x - a.x, g, t, false);
            s.vel.x = vx;
            float feet = b.y + Pillow.HalfThick;
            if (Math.Abs(s.pos.x - b.x) > l.width * .5f + t.hw || l.gone || !Fits(s, s.pos.x, feet, s.low, g, t))
            {
                s.pillow = -1;
                s.footing = Footing.None;
                s.coyote = t.coyote;
                return;
            }
            s.pos.y = feet + t.hh;
        }

        static void StepNerve(ref MotorState s, Grid g, Tuning t, float dt)
        {
            Nerve n = g.nerves[s.nerve];
            s.nerveD += s.nerveDir * t.nerveSpeed * dt;
            bool end = s.nerveD <= 0 || s.nerveD >= n.Length;
            s.pos = n.At(Math.Max(0, Math.Min(n.Length, s.nerveD)), out V2 d);
            d = d * s.nerveDir;
            s.vel = d * t.nerveSpeed;
            if (!end)
                return;
            s.mode = Mode.Normal;
            s.vel = d * t.nerveExit;
            s.nerveCd = t.nerveCd;
            s.nerve = -1;
            s.footing = Footing.None;
            s.rising = false;
            s.low = false;
            s.fallFrom = s.pos.y;
            if (d.y > .5f)
                s.vel.y = t.nerveExit * 1.1f;
            Refill(ref s);
            s.ev |= Ev.NerveOut;
            Settle(ref s, g, t);
        }

        /// <summary>Two seconds ago we were on a nerve, right in the middle of the giant: ride on.</summary>
        static bool RideOn(ref MotorState s, Grid g)
        {
            for (int k = 0; k < g.nerves.Count; k++)
            {
                Nerve n = g.nerves[k];
                if (n.tag.Length != 0 && !g.tagOn.Contains(n.tag))
                    continue;
                for (int i = 1; i < n.path.Length; i++)
                {
                    V2 a = n.path[i - 1],
                        d = n.path[i] - a;
                    float l = n.cum[i] - n.cum[i - 1],
                        at = l > 0 ? ((s.pos.x - a.x) * d.x + (s.pos.y - a.y) * d.y) / (l * l) : -1;
                    if (at < 0 || at > 1 || (a + d * at - s.pos).Length > .05f)
                        continue;
                    EnterNerve(ref s, k, n.twoWay && s.vel.x * d.x + s.vel.y * d.y < 0 ? -1 : 1, n.cum[i - 1] + at * l);
                    return true;
                }
            }
            return false;
        }

        /// <summary>A nerve ends in the middle of a tile, and Oi is a little taller than a tile: make room.</summary>
        static void Settle(ref MotorState s, Grid g, Tuning t)
        {
            float feet = s.pos.y - t.hh;
            if (Fits(s, s.pos.x, feet, false, g, t))
                return;
            for (int n = 1; n <= 6; n++)
            for (int k = 0; k < 4; k++)
            {
                float d = n * .1f + Eps,
                    x = k == 2 ? d
                    : k == 3 ? -d
                    : 0,
                    y = k == 0 ? d
                    : k == 1 ? -d
                    : 0;
                if (Fits(s, s.pos.x + x, feet + y, false, g, t))
                {
                    s.pos = new V2(s.pos.x + x, s.pos.y + y);
                    return;
                }
            }
            for (int n = 0; n <= 6; n++)
                if (Fits(s, s.pos.x, feet + n * .1f + Eps, true, g, t))
                {
                    s.low = true;
                    s.pos.y += n * .1f + Eps;
                    return;
                }
        }

        static void Triggers(ref MotorState s, in Kit kit, Grid g, Tuning t)
        {
            float feet = s.pos.y - t.hh,
                top = feet + Height(s, t);
            float bx0 = s.pos.x - t.hw,
                bx1 = s.pos.x + t.hw;
            float hx = t.hw * .72f,
                py0 = feet + .06f,
                py1 = top - .12f; // pins are judged against a smaller, kinder box
            int x0 = Floor(bx0),
                x1 = Floor(bx1),
                y0 = Floor(feet - .02f),
                y1 = Floor(top);
            for (int y = y0; y <= y1; y++)
            for (int x = x0; x <= x1; x++)
            {
                if (!g.In(x, y))
                    continue;
                int k = g.Idx(x, y);
                Tile c = g.tile[k];
                if (c == Tile.Air || c == Tile.Solid || g.IsRisen(x, y))
                    continue;
                switch (c)
                {
                    case Tile.PinUp:
                        if (s.vel.y <= .01f && Box(s.pos.x - hx, py0, s.pos.x + hx, py1, x + .14f, y, x + .86f, y + .42f))
                        {
                            Die(ref s, t);
                            return;
                        }
                        break;
                    case Tile.PinDown:
                        if (s.vel.y >= -.01f && Box(s.pos.x - hx, py0, s.pos.x + hx, py1, x + .14f, y + .58f, x + .86f, y + 1))
                        {
                            Die(ref s, t);
                            return;
                        }
                        break;
                    case Tile.PinLeft:
                        if (s.vel.x >= -.01f && Box(s.pos.x - hx, py0, s.pos.x + hx, py1, x + .58f, y + .14f, x + 1, y + .86f))
                        {
                            Die(ref s, t);
                            return;
                        }
                        break;
                    case Tile.PinRight:
                        if (s.vel.x <= .01f && Box(s.pos.x - hx, py0, s.pos.x + hx, py1, x, y + .14f, x + .42f, y + .86f))
                        {
                            Die(ref s, t);
                            return;
                        }
                        break;
                    case Tile.SpringUp:
                        if (s.vel.y <= .01f && Box(bx0, feet, bx1, top, x + .05f, y, x + .95f, y + .6f))
                        {
                            bool slam = s.mode == Mode.Slam;
                            if (slam)
                                s.vel.x = s.held.x;
                            EndMoves(ref s, g, t);
                            s.vel.y = slam ? t.spring * 1.28f : t.spring;
                            s.vel.x = Clamp(s.vel.x, -t.leanExit, t.leanExit);
                            s.pos.y = Math.Max(s.pos.y, y + .6f + t.hh);
                            s.fallFrom = s.pos.y;
                            Refill(ref s);
                            s.ev |= slam ? Ev.Bounce | Ev.SlamHit : Ev.Bounce;
                            return;
                        }
                        break;
                    case Tile.SpringLeft:
                    case Tile.SpringRight:
                    {
                        int d = c == Tile.SpringLeft ? -1 : 1;
                        if (
                            s.vel.x * d <= .01f
                            && Box(bx0, feet, bx1, top, d < 0 ? x + .4f : x, y + .05f, d < 0 ? x + 1 : x + .6f, y + .95f)
                        )
                        {
                            EndMoves(ref s, g, t);
                            s.vel = new V2(d * t.springSideX, Math.Max(s.vel.y, t.springSideY));
                            s.facing = (sbyte)d;
                            Refill(ref s);
                            s.ev |= Ev.Bounce;
                            return;
                        }
                        break;
                    }
                    case Tile.Coffee:
                    {
                        uint b = 1u << (g.arg[k] & 31);
                        if (
                            (s.coffees & b) == 0
                            && ((kit.line || kit.turn) && !s.lineReady || kit.lean && !s.leanReady || kit.bold && !s.boldReady)
                            && Box(bx0, feet, bx1, top, x - .05f, y - .05f, x + 1.05f, y + 1.05f)
                        )
                        {
                            s.coffees |= b;
                            s.lineReady = s.leanReady = s.boldReady = true;
                            s.leanCd = 0;
                            s.ev |= Ev.Coffee;
                        }
                        break;
                    }
                    case Tile.Pull:
                    {
                        uint b = 1u << (g.arg[k] & 31);
                        int z = g.zone[k];
                        if ((s.pulls & b) == 0 && Box(bx0, feet, bx1, top, x, y, x + 1, y + 1))
                        {
                            s.pulls |= b;
                            s.ev |= Ev.Pull;
                            if (g.pullHold[z] > 0)
                                s.pullT = g.pullHold[z];
                            uint m = g.pullMask[z];
                            if ((s.pulls & m) == m)
                                s.ev |= Ev.ZipOpen;
                        }
                        break;
                    }
                }
            }
            for (int r = 0; r < g.zeds.Count; r++)
            {
                Zed w = g.zeds[r];
                V2 c = w.At(s.time);
                if (Math.Abs(c.x - s.pos.x) > 4)
                    continue;
                float q = w.radius * .86f,
                    size = w.Size(s.time);
                if (size < .5f)
                    continue;
                float dx = Math.Max(0, Math.Abs(c.x - s.pos.x) - hx),
                    dy = Math.Max(
                        0,
                        c.y > py1 ? c.y - py1
                            : c.y < py0 ? py0 - c.y
                            : 0
                    );
                if (dx * dx + dy * dy < q * q)
                {
                    Die(ref s, t);
                    return;
                }
            }
            if (s.nerveCd <= 0)
                for (int k = 0; k < g.nerves.Count; k++)
                {
                    Nerve n = g.nerves[k];
                    if (n.tag.Length != 0 && !g.tagOn.Contains(n.tag))
                        continue;
                    if (Near(s.pos, n.path[0], .62f))
                    {
                        EnterNerve(ref s, k, 1, 0);
                        return;
                    }
                    if (n.twoWay && Near(s.pos, n.path[n.path.Length - 1], .62f))
                    {
                        EnterNerve(ref s, k, -1, n.Length);
                        return;
                    }
                }
            if (s.pos.y < -4f)
                Die(ref s, t);
        }

        static void EndMoves(ref MotorState s, Grid g, Tuning t)
        {
            s.mode = Mode.Normal;
            s.low = s.low && !Fits(s, s.pos.x, s.pos.y - t.hh, false, g, t);
            s.rising = false;
            s.footing = Footing.None;
            s.pillow = -1;
            s.coyote = 0;
        }

        static void EnterNerve(ref MotorState s, int k, int dir, float d)
        {
            s.mode = Mode.Nerve;
            s.nerve = (short)k;
            s.nerveDir = (sbyte)dir;
            s.nerveD = d;
            s.rising = false;
            s.low = false;
            s.pillow = -1;
            s.ev |= Ev.NerveIn;
        }

        public static void Die(ref MotorState s, Tuning t)
        {
            s.mode = Mode.Dead;
            s.modeT = t.deadTime;
            s.ev |= Ev.Death;
            s.vel = default;
            s.pillow = -1;
            s.footing = Footing.None;
        }

        static void Refill(ref MotorState s)
        {
            s.lineReady = s.leanReady = s.boldReady = s.rewindReady = true;
            s.coffees = 0;
        }

        // ---------------------------------------------------------------- collision

        static float Height(in MotorState s, Tuning t) => s.low ? t.lowH : 2 * t.hh;

        static bool Fits(in MotorState s, float x, float feet, bool low, Grid g, Tuning t)
        {
            int x0 = Floor(x - t.hw + Eps),
                x1 = Floor(x + t.hw - Eps),
                y0 = Floor(feet + Eps),
                y1 = Floor(feet + (low ? t.lowH : 2 * t.hh) - Eps);
            for (int y = y0; y <= y1; y++)
            for (int c = x0; c <= x1; c++)
                if (g.Solid(c, y, s))
                    return false;
            return true;
        }

        static bool MoveX(ref MotorState s, float dx, Grid g, Tuning t, bool gentle)
        {
            if (dx == 0)
                return false;
            float nx = s.pos.x + dx,
                feet = s.pos.y - t.hh,
                h = Height(s, t);
            int dir = dx > 0 ? 1 : -1;
            int col = dir > 0 ? Floor(nx + t.hw - Eps) : Floor(nx - t.hw + Eps),
                y0 = Floor(feet + Eps),
                y1 = Floor(feet + h - Eps);
            bool blocked = false;
            for (int y = y0; y <= y1; y++)
                if (g.Solid(col, y, s))
                {
                    blocked = true;
                    break;
                }
            if (!blocked)
            {
                s.pos.x = nx;
                return false;
            }

            // be kind at corners: nudge over a lip we almost cleared
            if (!s.Grounded && (s.vel.y > -9f || !gentle))
            {
                float up = Floor(feet) + 1 - feet,
                    lim = gentle ? t.lip : t.corner;
                if (up > 0 && up <= lim && Fits(s, nx, feet + up + Eps, s.low, g, t))
                {
                    s.pos.y += up + Eps;
                    s.pos.x = nx;
                    if (s.vel.y < 0)
                        s.vel.y = 0;
                    return false;
                }
                if (!gentle)
                {
                    float dn = feet + h - Floor(feet + h);
                    if (dn > 0 && dn <= lim && Fits(s, nx, feet - dn - Eps, s.low, g, t))
                    {
                        s.pos.y -= dn + Eps;
                        s.pos.x = nx;
                        return false;
                    }
                }
            }
            s.pos.x = dir > 0 ? col - t.hw - Eps : col + 1 + t.hw + Eps;
            s.vel.x = 0;
            return true;
        }

        /// <returns>a <see cref="Footing"/> when we landed, -1 when we hit a ceiling, 0 when free</returns>
        static int MoveY(ref MotorState s, float dy, Grid g, Tuning t, bool slam)
        {
            if (dy == 0)
                return 0;
            float feet0 = s.pos.y - t.hh,
                feet1 = feet0 + dy,
                h = Height(s, t);
            int x0 = Floor(s.pos.x - t.hw + Eps),
                x1 = Floor(s.pos.x + t.hw - Eps);
            if (dy > 0)
            {
                int row = Floor(feet1 + h - Eps);
                for (int x = x0; x <= x1; x++)
                    if (g.Solid(x, row, s))
                    { // slide around the corner of a ceiling we only just clipped
                        float r = s.pos.x + t.hw - Floor(s.pos.x + t.hw),
                            l = Floor(s.pos.x - t.hw) + 1 - (s.pos.x - t.hw);
                        if (r > 0 && r <= t.corner && Fits(s, s.pos.x - r - Eps, feet1, s.low, g, t))
                        {
                            s.pos.x -= r + Eps;
                            s.pos.y += dy;
                            return 0;
                        }
                        if (l > 0 && l <= t.corner && Fits(s, s.pos.x + l + Eps, feet1, s.low, g, t))
                        {
                            s.pos.x += l + Eps;
                            s.pos.y += dy;
                            return 0;
                        }
                        s.pos.y = row - h + t.hh - Eps;
                        return -1;
                    }
                s.pos.y += dy;
                return 0;
            }
            int below = Floor(feet1 + Eps);
            bool solid = false,
                loose = true;
            for (int x = x0; x <= x1; x++)
                if (g.Solid(x, below, s))
                {
                    solid = true;
                    if (g.At(x, below) != Tile.Loose || g.IsRisen(x, below))
                        loose = false;
                }
            if (solid)
            {
                s.pos.y = below + 1 + t.hh;
                return (int)(loose ? Footing.Loose : Footing.Firm);
            }

            // everything below is one-way: only counts when the feet came from above
            float best = float.NegativeInfinity;
            Footing foot = Footing.None;
            int pillow = -1;
            float rowTop = Floor(feet1) + 1;
            if (!slam)
            {
                if (feet0 >= rowTop - .02f && feet1 < rowTop)
                    for (int x = x0; x <= x1; x++)
                        if (g.At(x, Floor(feet1)) == Tile.Ribbon)
                        {
                            best = rowTop;
                            foot = Footing.Ribbon;
                        }
                if (
                    s.lineT > 0
                    && Math.Abs(s.pos.x - s.line.x) < t.lineHalf + t.hw - .02f
                    && feet0 >= s.line.y - .03f
                    && feet1 <= s.line.y
                    && s.line.y > best
                )
                {
                    best = s.line.y;
                    foot = Footing.Line;
                }
                for (int k = 0; k < g.lines.Count; k++)
                { // underlines drawn by Reflexes
                    Line l = g.lines[k];
                    if (
                        l.y <= best
                        || Math.Abs(s.pos.x - l.x) >= t.lineHalf + t.hw - .02f
                        || feet0 < l.y - .03f
                        || feet1 > l.y
                        || !l.On(s.time, t.lineTime)
                    )
                        continue;
                    best = l.y;
                    foot = Footing.Line;
                }
            }
            for (int k = 0; k < g.pillows.Count; k++)
            {
                Pillow l = g.pillows[k];
                if (l.gone)
                    continue;
                V2 c = l.At(s.time);
                if (Math.Abs(s.pos.x - c.x) >= l.width * .5f + t.hw - .02f)
                    continue;
                float now = c.y + Pillow.HalfThick,
                    before = l.At(s.time - Dt).y + Pillow.HalfThick;
                if ((k == s.pillow || feet0 >= before - .03f) && feet1 <= now + .001f && now > best) // whoever rides it stays on it, however fast it sinks
                {
                    best = now;
                    foot = Footing.Pillow;
                    pillow = k;
                }
            }
            if (foot == Footing.None)
            {
                s.pos.y += dy;
                return 0;
            }
            if (best > feet0 && !Fits(s, s.pos.x, best, s.low, g, t))
                best = feet0; // it lies a hair higher than the feet, but there is a ceiling
            s.pos.y = best + t.hh;
            if (foot == Footing.Pillow)
            {
                if (slam)
                    return (int)Footing.Firm;
                if (s.pillow != pillow)
                {
                    s.pillow = (short)pillow;
                    s.ev |= Ev.Ride;
                }
            }
            return (int)foot;
        }

        static bool GroundBelow(in MotorState s, Tuning t, Grid g, float dist)
        {
            float feet = s.pos.y - t.hh;
            int x0 = Floor(s.pos.x - t.hw + Eps),
                x1 = Floor(s.pos.x + t.hw - Eps);
            for (int y = Floor(feet - .01f); y >= Floor(feet - dist); y--)
            for (int x = x0; x <= x1; x++)
                if (g.Solid(x, y, s) || g.At(x, y) == Tile.Ribbon && feet >= y + 1)
                    return true;
            foreach (var p in g.pillows)
            {
                if (p.gone)
                    continue;
                V2 c = p.At(s.time);
                float top = c.y + Pillow.HalfThick;
                if (top <= feet + .03f && top >= feet - dist && Math.Abs(s.pos.x - c.x) < p.width * .5f + t.hw - .02f)
                    return true;
            }
            foreach (var l in g.lines)
                if (
                    l.y <= feet + .03f
                    && l.y >= feet - dist
                    && Math.Abs(s.pos.x - l.x) < t.lineHalf + t.hw - .02f
                    && l.On(s.time, t.lineTime)
                )
                    return true;
            return false;
        }

        /// <returns>1 rising breath, -1 pulled down, 0 still air. In a mirrored world the two trade places.</returns>
        static int Air(in MotorState s, Grid g, Tuning t, bool inv)
        {
            int x = Floor(s.pos.x),
                y = Floor(s.pos.y),
                a = 0;
            Tile c = g.At(x, y);
            if (c == Tile.Ribbon && g.At(x, inv ? y + 1 : y - 1) == Tile.Breath)
                c = Tile.Breath; // breath goes through a ribbon: it carries one up onto it
            if (c == Tile.Breath)
                a = 1;
            else if (c == Tile.Inhale)
                a = -1;
            else if (c == Tile.Snore)
                a = SnoreUp(s.time, t) ? 1 : -1;
            return inv ? -a : a;
        }

        public static bool SnoreUp(float time, Tuning t) => (int)(time / t.snoreHalf) % 2 == 0;

        static bool OnSatin(in MotorState s, Tuning t, Grid g)
        {
            int y = Floor(s.pos.y - t.hh - .05f),
                x = Floor(s.pos.x);
            return g.At(x, y) == Tile.Satin && !g.IsRisen(x, y);
        }

        static bool OnRibbonOnly(in MotorState s, Tuning t, Grid g)
        {
            int y = Floor(s.pos.y - t.hh - .05f),
                x0 = Floor(s.pos.x - t.hw + Eps),
                x1 = Floor(s.pos.x + t.hw - Eps);
            bool any = false;
            for (int x = x0; x <= x1; x++)
            {
                if (g.Solid(x, y, s))
                    return false;
                if (g.At(x, y) == Tile.Ribbon)
                    any = true;
            }
            return any;
        }

        static void TouchLoose(ref MotorState s, Grid g, Tuning t)
        {
            int y = Floor(s.pos.y - t.hh - .05f),
                x0 = Floor(s.pos.x - t.hw + Eps),
                x1 = Floor(s.pos.x + t.hw - Eps);
            for (int x = x0; x <= x1; x++)
                if (g.At(x, y) == Tile.Loose)
                {
                    int k = g.arg[g.Idx(x, y)] & 15;
                    if (s.Cr(k) == 0)
                    {
                        s.SetCr(k, 1);
                        s.ev |= Ev.Loose;
                    }
                }
        }

        static void TickLoose(ref MotorState s, Grid g, Tuning t)
        {
            bool inside = Touches(s, t, g, Tile.Loose) || Touches(s, t, g, Tile.Seam);
            for (int k = 0; k < 16; k++)
            {
                byte v = s.Cr(k);
                if (v == 0)
                    continue;
                bool last = v == LooseBackAt || v >= RipBackAt;
                if (!last)
                    s.SetCr(k, (byte)(v + 1));
                else if (!inside)
                    s.SetCr(k, 0);
            }
        }

        static void MarkSafe(ref MotorState s, Grid g, Tuning t, float dt, bool inv)
        {
            if (s.footing != Footing.Firm && s.footing != Footing.Ribbon)
            {
                s.safeT = 0;
                return;
            }
            int y = Floor(s.pos.y - t.hh - .05f),
                xa = Floor(s.pos.x - t.hw * .8f),
                xb = Floor(s.pos.x + t.hw * .8f),
                yy = Floor(s.pos.y - t.hh + .3f);
            if (!Steady(xa, y, g) || !Steady(xb, y, g))
            {
                s.safeT = 0;
                return;
            }
            for (int x = xa - 1; x <= xb + 1; x++)
                if (Sharp(g.At(x, yy)) && !g.IsRisen(x, yy))
                {
                    s.safeT = 0;
                    return;
                }
            s.safeT += dt;
            if (s.safeT > .06f && !s.low)
            {
                s.safe = s.pos;
                s.safeInv = inv;
            }
        }

        static bool Steady(int x, int y, Grid g)
        {
            Tile c = g.At(x, y);
            return c == Tile.Solid || c == Tile.Satin || c == Tile.Ribbon || g.IsRisen(x, y);
        }

        static bool Sharp(Tile c) => c == Tile.PinUp || c == Tile.PinDown || c == Tile.PinLeft || c == Tile.PinRight;

        static bool Touches(in MotorState s, Tuning t, Grid g, Tile a)
        {
            float feet = s.pos.y - t.hh;
            int x0 = Floor(s.pos.x - t.hw + Eps),
                x1 = Floor(s.pos.x + t.hw - Eps),
                y0 = Floor(feet + Eps),
                y1 = Floor(feet + Height(s, t) - Eps);
            for (int y = y0; y <= y1; y++)
            for (int x = x0; x <= x1; x++)
                if (g.At(x, y) == a)
                    return true;
            return false;
        }

        static bool Box(float ax0, float ay0, float ax1, float ay1, float bx0, float by0, float bx1, float by1) =>
            ax0 < bx1 && ax1 > bx0 && ay0 < by1 && ay1 > by0;

        static bool Near(V2 a, V2 b, float r) => Math.Abs(a.x - b.x) < r && Math.Abs(a.y - b.y) < r;

        static void Tick(ref float v, float dt)
        {
            if (v > 0)
            {
                v -= dt;
                if (v < 0)
                    v = 0;
            }
        }

        static float Toward(float v, float to, float d) => v < to ? Math.Min(to, v + d) : Math.Max(to, v - d);

        static float Clamp(float v, float a, float b) =>
            v < a ? a
            : v > b ? b
            : v;

        internal static int Floor(float v)
        {
            int i = (int)v;
            return v < i ? i - 1 : i;
        }
    }
}

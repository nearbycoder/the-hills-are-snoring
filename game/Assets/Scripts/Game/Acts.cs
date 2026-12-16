using System.Collections.Generic;
using Hills.Core;
using UnityEngine;
using Grid = Hills.Core.Grid;

namespace Hills.Game
{
    /// <summary>The turns of the story: the quilt comes down, the dream, the eye opens, the Wake-Up Call, the ear.</summary>
    public sealed partial class Main
    {
        Veil curtain;
        Material lidM;
        MeshRenderer lidR;
        float shut,
            shutTo,
            shutV = 1.6f;
        Theatre theatre;
        bool staged;
        readonly List<Ent> doors = new List<Ent>(),
            spots = new List<Ent>();
        public Room ear;

        void Hangings()
        {
            curtain = new Veil(stage, "curtain", 90, 1 / 58f, 3.4f) { lift = 1, to = 1 };
            curtain.Show();
            lidM = Look.Mat("Lids");
            lidM.SetVector("_Tint", Look.Hex("2A1230").linear);
            var g = new GameObject("lids");
            g.transform.SetParent(stage, false);
            g.AddComponent<MeshFilter>().sharedMesh = RoomView.Quad(-.5f, -.5f, .5f, .5f);
            lidR = g.AddComponent<MeshRenderer>();
            lidR.sharedMaterial = lidM;
            lidR.sortingOrder = 95;
            RoomView.Plain(lidR);
            lidR.enabled = false;
        }

        void Drape(float dt)
        {
            float hw = cam.Hw,
                hh = cam.Hh;
            curtain.Place(cam.at.x - hw - 1.5f, cam.at.y - hh - 1.5f, hw * 2 + 3, hh * 2 + 3);
            curtain.Tick(dt);
            shut = Mathf.MoveTowards(shut, shutTo, dt * shutV);
            lidR.enabled = shut > 0;
            if (shut > 0)
            {
                float k = shut * shut * (3 - 2 * shut);
                lidM.SetFloat("_Close", k);
                lidM.SetFloat("_Aspect", hw / hh);
                lidR.transform.position = cam.at;
                lidR.transform.localScale = new Vector3(hw * 2.05f, hh * 2.05f, 1);
            }
            theatre.Tick(dt);
        }

        /// <summary>Drops everything and plays a scene at once. Nobody can move until it is over.</summary>
        void Cut(System.Func<IEnumerator<float>> s)
        {
            hud.Hush();
            running = armed = false;
            staged = true;
            Inp.locked = true;
            scene = s();
            wait = 0;
        }

        void Over()
        {
            if (!staged)
                return;
            staged = false;
            Inp.locked = title || menu.Open;
        }

        int Newest()
        {
            int z = Mathf.Min(
                p.open,
                p.act == 1 ? 5
                    : p.act == 2 ? 10
                    : Econ.Courses
            );
            while (z > 1 && world.runs[z] == null)
                z--;
            return z;
        }

        void Enter(Room r)
        {
            Put(r.spawn);
            cam.Snap();
        }

        // ---------------------------------------------------------------- act 1 ends

        /// <summary>The number on the plate at part k of its way from something enormous to less than nothing.</summary>
        static double Fall(double from, double to, float k)
        {
            if (k < .76f)
            {
                double e = 1 - System.Math.Pow(k / .76, 1.7);
                return System.Math.Pow(10, System.Math.Log10(System.Math.Max(1, from)) * e);
            }
            return -System.Math.Pow(10, System.Math.Log10(System.Math.Max(1, to)) * ((k - .76) / .24));
        }

        IEnumerator<float> Twist()
        {
            var sky = world.RoomAt(oi.pos) ?? world.runs[5].room;
            backdrop.Ready();
            Sfx.Play("click");
            hud.Grand("WAKE UP", "", 1.5f);
            hud.plain = true;
            yield return .9f;
            cam.holdTime = 2;
            cam.holdSize = 12;
            cam.hold = new Vector2(cam.at.x, Mathf.Max(Street + 14, sky.oy + sky.h + 10.5f));
            cam.holdTo = 1;
            backdrop.rung = 1;
            Audio.Hold(true);
            yield return .7f;
            // the first three notes of the tune look up at the moon, the fourth one is struck again and again: it has been an alarm clock all the time. The hand comes down on the beat
            float wait = Audio.Cue("st_twist");
            for (float t = 0; t < wait + 1.6f; t += sd)
            {
                backdrop.stare = Mathf.Clamp01((t + .4f) / 1.7f);
                yield return 0;
            }
            for (float t = 0; t < 2.7f; t += sd)
            {
                backdrop.ring = Mathf.Clamp01(t * 5);
                if (Mathf.Floor(t * 4.2f) != Mathf.Floor((t - sd) * 4.2f))
                {
                    cam.Shake(.2f);
                    fx.Ring(backdrop.moonAt, 1.4f, 10, .8f, Look.Gold.A(.42f), .07f);
                }
                yield return 0;
            }
            for (float t = 0; t < .5f; t += sd)
            {
                backdrop.handAt = Mathf.Pow(Mathf.Clamp01(t / .5f), 2.6f);
                yield return 0;
            }
            backdrop.handAt = 1;
            backdrop.ring = 0;
            Sfx.Play("shudder", 1, .8f);
            cam.Shake(1);
            backdrop.Jolt(1.6f);
            fx.Flash(backdrop.moonAt, 15, .5f, Look.Cream, 1);
            fx.Sparks(backdrop.moonAt, 40, 24, Look.Cream, 14, .9f);
            yield return 1.9f;
            hud.Mumble("five more minutes");
            Sfx.Play("mumble");
            yield return 2.3f;
            // the arm goes home, then the hand comes up behind the hills and takes hold of them
            Sfx.Play("wind");
            for (float t = 0; t < .8f; t += sd)
            {
                backdrop.handAt = 1 - Mathf.Pow(t / .8f, 2);
                yield return 0;
            }
            backdrop.handAt = -1;
            for (float t = 0; t < 1.5f; t += sd)
            {
                float was0 = backdrop.grip;
                backdrop.grip = t / 1.5f * .5f;
                if (was0 < .4f && backdrop.grip >= .4f)
                {
                    Sfx.Play("thud", .9f);
                    cam.Shake(.5f);
                }
                yield return 0;
            }
            // it rolls over, and with every tug more of the countryside comes along
            double from = p.bank,
                debt = 3 * Econ.UnderCovers * econ.Global();
            hud.rateText = "tingles";
            int tick = 0,
                tugs = 0;
            const float tug = 1.5f;
            for (float t = 0; t < tug * 3 + .5f; t += sd)
            {
                int i = Mathf.Min(2, (int)(t / tug));
                float u = t - i * tug,
                    pull = 1 - Mathf.Pow(1 - Mathf.Clamp01((u - .16f) / .62f), 3),
                    far = (i + pull) / 3;
                if (i >= tugs && u > .16f)
                {
                    tugs = i + 1;
                    Sfx.Play("quilt", 1.08f - i * .08f);
                    cam.Shake(.45f);
                    hud.Bump(.7f);
                }
                curtain.lift = curtain.to = 1 - far;
                backdrop.grip = .5f + .5f * far;
                backdrop.tug = Mathf.Sin(Mathf.Clamp01(u / .16f) * 1.5708f) * (1 - pull);
                double v = Fall(from, debt, Mathf.Clamp01(far * .72f + t / (tug * 3) * .28f));
                hud.force = v;
                hud.Snap(v);
                int n = (int)((far + t * .12f) * 34);
                if (n != tick)
                {
                    tick = n;
                    Sfx.Play("count", 1.5f - far * .8f, .5f);
                }
                yield return 0;
            }
            curtain.lift = curtain.to = 0;
            hud.force = -debt;
            hud.Bump(2);
            Sfx.Play("thud", .8f);
            cam.Shake(.5f);
            yield return 1.4f;
            int was = p.act;
            econ.Cover();
            here = 1;
            Rebuild(was);
            Learn();
            backdrop.handAt = backdrop.grip = -1;
            backdrop.tug = 0;
            backdrop.rung = backdrop.stare = 0;
            hud.plain = false;
            cam.holdTo = cam.holdK = 0;
            cam.Snap();
            hud.force = null;
            hud.rateText = null;
            hud.Snap();
            Store();
            yield return .5f;
            Audio.Hold(false);
            Sfx.Play("tent");
            curtain.speed = .55f;
            curtain.to = 1;
            yield return 1.3f;
            hud.Grand("UNDER THE COVERS", "left is right now, and you owe it some sleep", 3.8f);
            Sfx.Play("st_size");
            yield return .9f;
            Over();
            yield return 3.1f;
            hud.Hint("your crowds have nodded off. finish a course once to wake them", 7);
        }

        // ---------------------------------------------------------------- the dream

        bool InDream => dream != null && world.RoomAt(oi.pos) == dream;
        public bool InEar => ear != null && world.RoomAt(oi.pos) == ear;

        static string Times(double g) =>
            g == 3 ? "three times"
            : g == 5 ? "five times"
            : g == 10 ? "ten times"
            : g == 25 ? "twenty-five times"
            : g == 30 ? "thirty times"
            : Num.Text(g) + " times";

        IEnumerator<float> Doze()
        {
            bool first = p.naps == 0;
            cam.Shake(.3f);
            Sfx.Play("st_snooze");
            hud.Grand("SNOOZE", first ? "just this once" : "five more minutes", 2.1f);
            shutV = 1.5f;
            shutTo = .6f;
            yield return .65f;
            shutTo = .3f;
            yield return .4f;
            shutV = 1.1f;
            shutTo = 1;
            yield return 1.5f;
            econ.Buy(econ.Find("snooze"));
            double g = Econ.NapGain[Mathf.Min(p.naps, Econ.NapGain.Length) - 1];
            Muster();
            if (dream != null)
                Enter(dream);
            else
                Put(world.runs[Newest()].spawn);
            cam.Snap();
            hud.Snap();
            Store();
            yield return .4f;
            shutV = .8f;
            shutTo = 0;
            yield return 1;
            hud.Grand("×" + g.ToString("0"), "from now on everything pays " + Times(g) + " as much", 3.4f, Look.Gold);
            Sfx.Play("record");
            yield return .6f;
            Over();
            yield return 3;
            if (first)
                hud.Hint("breakfast is paid for in winks. they gather while the giant sleeps", 8);
        }

        /// <summary>Out of the dream and into the newest hall.</summary>
        IEnumerator<float> Surface()
        {
            Sfx.Play("toast");
            shutV = 2.4f;
            shutTo = 1;
            yield return .5f;
            Put(world.runs[Newest()].spawn);
            cam.Snap();
            yield return .12f;
            shutTo = 0;
            yield return .25f;
        }

        /// <summary>The spine knows every part of the body.</summary>
        IEnumerator<float> Trip(int z)
        {
            Sfx.Play("nerve");
            shutV = 5;
            shutTo = 1;
            yield return .24f;
            hud.visible = 1;
            if (z == 0)
                Enter(dream);
            else
            {
                Put(world.runs[z].spawn);
                here = z;
            }
            cam.Snap();
            yield return .08f;
            shutTo = 0;
            yield return .16f;
        }

        public bool CanTravel => p.act >= 2 && p.clears[6] > 0 && !calling && !InScene && !(InEar && !p.flags.Contains("end"));
        public bool CanDream => CanTravel && dream != null && p.naps > 0;

        public IEnumerable<int> Places()
        {
            for (int z = 1; z <= Econ.Courses; z++)
                if (world.runs[z] != null && z <= p.open)
                    yield return z;
        }

        public void Travel(int z) => Cut(() => Trip(z));

        // ---------------------------------------------------------------- act 2 ends

        const string Credits =
            "a platformer about not getting up\n\n\n<color=#B32F1C>rules, maps, cloth, tunes and typing</color>\nnearbycoder, with a great deal of help from Claude\n\n\n<color=#B32F1C>sewn together in</color>\nUnity 7 and Blender\n\n\n<color=#B32F1C>lettering</color>\nBaloo 2, Nunito and Caprasimo,\nby the authors of those projects\n\n\n<color=#B32F1C>with a bow to</color>\nIGTAP by Pepper Tango Games,\nwhich showed how well running and counting go together\n\n\n<color=#B32F1C>asleep throughout</color>\nthe giant\n\n\nno sheep were counted twice";

        /// <summary>The first line of the real credits is whoever did the running.</summary>
        string Mine()
        {
            int runs = 0,
                crowd = 0;
            for (int z = 1; z <= Econ.Courses; z++)
            {
                runs += p.clears[z];
                crowd += econ.Reflexes(z);
            }
            int min = (int)(p.played / 60);
            string s =
                "<color=#B32F1C>wide awake the whole time</color>\nyou\n\n\n"
                + (min >= 60 ? min / 60 + " h " : "")
                + min % 60
                + " min on your feet\n"
                + runs
                + " courses finished\n"
                + crowd
                + " Reflexes\n"
                + p.naps
                + (p.naps == 1 ? " nap\n" : " naps\n")
                + p.tickles.Count
                + (p.tickles.Count == 1 ? " ticklish spot\n" : " ticklish spots\n");
            return s + (p.call > 0 ? "from toe to ear in " + Num.Clock(p.call) + "\n" : "") + "\n\n\n";
        }

        IEnumerator<float> Eye()
        {
            hud.visible = 0;
            hud.Mumble("mmh");
            Sfx.Play("mumble");
            shutV = 1.2f;
            shutTo = 1;
            yield return 1.6f;
            Audio.Hold(true);
            int was = p.act;
            econ.Rise();
            here = world.runs[11] != null ? 11 : 1;
            Rebuild(was);
            Learn();
            if (world.runs[11] != null)
                Put(world.runs[11].spawn);
            place.gameObject.SetActive(false);
            view.hidden = true;
            cam.holdK = cam.holdTo = 1;
            cam.holdSize = 11;
            cam.hold = new Vector2(oi.pos.x, Street + 15);
            cam.Snap();
            Store();
            yield return 1.2f;
            Audio.Hold(false);
            Audio.Once("credits");
            shutV = .3f;
            shutTo = 0;
            yield return 3.8f;
            float left = theatre.Roll(Credits, 92);
            float sway = 0;
            for (float t = 0; t < left * .86f; t += sd * (Inp.any || Inp.jump ? 5 : 1))
            {
                sway += sd;
                cam.hold.x += sd * .5f;
                if (Inp.jump)
                    theatre.Tick(sd * 4);
                yield return 0;
            }
            // and that would have been it
            Audio.Hold(true);
            Sfx.Play("shudder");
            cam.Shake(1);
            theatre.Cut();
            yield return 1.4f;
            Sfx.Play("thud", .6f);
            cam.Shake(.8f);
            var g = theatre.Show("giant_standing", new Vector2(0, -980), 1180, .2f, 0);
            for (float t = 0; t < 3.6f; t += sd)
            {
                g.at.y = Mathf.Lerp(-980, -70, 1 - Mathf.Pow(1 - t / 3.6f, 3));
                yield return 0;
            }
            yield return .8f;
            Audio.EndOnce();
            Audio.Hold(false);
            Sfx.Play("st_size");
            theatre.Say("SLEEPWALKING", "it has got up. nobody has told its head", 4.6f);
            yield return 4.4f;
            theatre.Clear(1.2f);
            place.gameObject.SetActive(true);
            view.hidden = false;
            cam.holdTime = 1.6f;
            cam.holdTo = 0;
            yield return 1.4f;
            hud.visible = 1;
            hud.Snap();
            Over();
            yield return 1.5f;
            hud.Hint(Toe, 9, true);
        }

        // ---------------------------------------------------------------- the Wake-Up Call

        const string Toe = "the head is still asleep. there is an alarm clock on the little toe";

        public bool calling,
            late;
        float callT,
            callUsed,
            tipT;
        int callAt;
        readonly HashSet<string> regained = new HashSet<string>();

        void Ring()
        {
            calling = true;
            late = false;
            callT = (float)econ.CallTime;
            callUsed = 0;
            callAt = 1;
            regained.Clear();
            Learn();
            foreach (var w in ways)
                Set(w, false);
            Put(world.runs[1].spawn);
            Audio.Call(true);
            Sfx.Play("ring", 1, .7f);
            cam.Shake(.6f);
            fx.Flash(oi.pos.U(), 12, .6f, Look.Cream, 1);
            hud.Grand("THE WAKE-UP CALL", "from toe to ear, starting with nothing", 2.8f);
        }

        /// <summary>Whether it has to be picked up again before this Call can use it, and whether that is possible by now.</summary>
        public bool Lost(Item i) =>
            calling && i.ability.Length > 0 && i.ability != "line" && i.ability != "turn" && !regained.Contains(i.ability);

        public bool Ready(Item i) => callAt > i.zone;

        public void HangUp()
        {
            if (!calling)
                return;
            calling = false;
            Audio.Call(false);
            Learn();
            foreach (var w in ways)
                Set(w, p.open > w.z);
            hud.call = null;
        }

        void Calling(float dt)
        {
            if (!calling)
            {
                hud.call = null;
                return;
            }
            if (!InScene && !title)
            {
                callUsed += dt;
                float was = callT;
                callT -= dt;
                if (!late && callT <= 10 && Mathf.Floor(was) != Mathf.Floor(callT) && callT > 0)
                    Sfx.Play("count", 1, .9f);
                if (!late && callT <= 0)
                {
                    late = true;
                    Sfx.Play("hand", 1, .8f);
                    Sfx.Play("thud", 1, .8f);
                    cam.Shake(.9f);
                    hud.Grand("TOO LATE", "its hand has found the clock. you may carry on for practice", 3.6f, Look.Pink);
                    hud.Mumble("five more minutes");
                    Audio.Call(false);
                    tipT = 4.2f;
                }
                if (tipT > 0 && (tipT -= dt) <= 0)
                    hud.Hint(
                        econ.Lv("five") > 0
                            ? "all of you together can do it"
                            : "every Reflex hangs on that hand. the more there are, the later it comes down",
                        8,
                        true
                    );
            }
            hud.call = Num.Clock(late ? callUsed : Mathf.Max(0, callT));
            hud.callLow = !late && callT < 10;
            hud.callNote =
                late ? "for practice"
                : callAt <= 10 ? Econ.Roman[callAt] + " of X"
                : "";
        }

        /// <summary>A course has been finished while the clock was ringing.</summary>
        void Reach(int z, Vector2 at)
        {
            if (!calling || z != callAt)
                return;
            callAt++;
            foreach (var w in ways)
                if (w.z == z)
                    Set(w, true);
            bool first = !late && z > p.waking;
            if (first)
            {
                p.waking = z;
                callT += (float)Econ.CallPerWaking;
                Store();
            }
            if (z >= 10)
            {
                if (late)
                {
                    double used = callUsed;
                    HangUp();
                    hud.Then("TOE TO EAR", "in " + Num.Clock(used) + ". now do it before the hand comes down", 4);
                }
                else
                {
                    if (p.call <= 0 || callUsed < p.call)
                        p.call = callUsed;
                    Store();
                    Cut(Arrive);
                }
                return;
            }
            hud.Then(
                first ? "×5" : Num.Clock(late ? callUsed : callT),
                first ? "the Call has never come this far. everything pays five times as much"
                    : late ? "so far"
                    : "left on the clock",
                first ? 2.4f : 1.4f,
                first ? Look.Gold : Look.Cream,
                first
            );
        }

        IEnumerator<float> Arrive()
        {
            hud.Grand("TOE TO EAR", "in " + Num.Clock(callUsed), 3);
            Sfx.Play("st_record");
            cam.Shake(.6f);
            fx.Sparks(oi.pos.U(), 60, 18, Look.Gold, 6, 1);
            yield return 2.4f;
            float used = callUsed;
            HangUp();
            Audio.Hold(true);
            shutV = 1.4f;
            shutTo = 1;
            yield return 1;
            if (ear != null)
                Enter(ear);
            hud.visible = 0;
            yield return .6f;
            Audio.Hold(false);
            shutV = .7f;
            shutTo = 0;
            yield return 1.2f;
        }

        IEnumerator<float> GetUp()
        { // the gap behind the words is exactly Oi's size
            Ent gap = null;
            foreach (var d in doors)
                if (d.id == "end")
                    gap = d;
            hud.visible = 0;
            var a = oi.pos.U();
            var b = gap.pos.U();
            Audio.Hold(true);
            for (float t = 0; t < .5f; t += sd)
            {
                float k = Mathf.Clamp01(t / .5f);
                k = k * k * (3 - 2 * k);
                oi.pos = Vector2.Lerp(a, b, k).S();
                before = oi.pos;
                oi.vel = default;
                yield return 0;
            }
            oi.pos = before = gap.pos;
            Sfx.Play("thud");
            cam.Shake(.5f);
            fx.Ring(b, .5f, 9, 1, Look.Cream, .06f);
            foreach (var r in rooms)
                if (r.room == ear)
                    r.Wake(b, 60, 1);
            // the words have always been one character short
            cam.holdTime = 1.5f;
            cam.holdSize = Mathf.Max(11.2f, 20f / cam.cam.aspect);
            cam.hold = new Vector2(ear.ox + 26.2f, ear.oy + 14);
            cam.holdTo = 1;
            yield return 1.3f;
            Sfx.Play("tent");
            for (float t = 0; t < 1.1f; t += sd)
            {
                float k = Mathf.Clamp01(t / 1.1f);
                view.grow = 1 + 2.15f * (1 - Mathf.Pow(1 - k, 3) * Mathf.Cos(k * 11));
                yield return 0;
            }
            view.grow = 3.15f;
            Sfx.Play("thud");
            Sfx.Play("st_end");
            cam.Shake(1);
            b += new Vector2(0, 2);
            fx.Ring(b, 1, 16, 1.1f, Look.Cream, .06f);
            fx.Sparks(b, 80, 22, Look.Gold, 4, 1.4f);
            yield return 1.7f;
            fx.Flash(b, 34, 1.4f, Look.Cream, 1);
            p.flags.Add("end");
            Store();
            theatre.Back(Look.Hex("FFF2D8"), 1.4f);
            yield return 1.5f;
            var blank = theatre.Show("face_blank", new Vector2(0, -20), 1150, 1.2f, .012f);
            yield return 3.2f;
            var awake = theatre.Show("face_awake", new Vector2(0, -20), 1150, 1.4f, .012f);
            awake.zoom = blank.zoom;
            Audio.Hold(false);
            Audio.Once("credits");
            Sfx.Play("bump");
            yield return 1.5f;
            theatre.Hide(blank, .1f);
            theatre.Say("OH", "", 2.4f, 945);
            yield return 3.4f;
            theatre.Hide(awake, 1);
            var hand = theatre.Show("hand_open", new Vector2(0, -120), 980, 1.2f, .008f);
            theatre.Stand(hand, new Vector2(-.17f, .03f), 112);
            yield return 1.7f;
            for (int i = 0; i < 2; i++)
            {
                Sfx.Play("jump", 1 + i * .12f);
                for (float t = 0; t < .44f; t += sd)
                {
                    float k = Mathf.Clamp01(t / .44f);
                    theatre.oiUp = Mathf.Sin(k * Mathf.PI) * 96;
                    theatre.oiTall = 1 + Mathf.Cos(k * Mathf.PI) * .14f;
                    yield return 0;
                }
                theatre.oiUp = 0;
                Sfx.Play("land", 1, .5f);
                for (float t = 0; t < .34f; t += sd)
                {
                    theatre.oiTall = 1 - .26f * Mathf.Exp(-t * 11) * Mathf.Cos(t * 26);
                    yield return 0;
                }
            }
            yield return .5f;
            var smile = theatre.Show("face_smile", new Vector2(0, -20), 1150, 1.1f, .012f);
            hand.cover = smile;
            Sfx.Play("mumble");
            yield return 1.3f;
            theatre.Say("", "“five more minutes,” it says", 3.4f, 870);
            yield return 3.6f;
            theatre.Hide(smile, 1);
            yield return 1.5f;
            // and Oi, which has been awake since it was typed
            for (float t = 0; t < 1.5f; t += sd)
            {
                float k = Mathf.Clamp01(t / 1.5f);
                theatre.oiEyes = Mathf.Lerp(.8f, .16f, k) + Mathf.Max(0, Mathf.Sin(t * 9)) * .3f * (1 - k);
                theatre.oiTall = 1 + Mathf.Sin(k * Mathf.PI) * .12f;
                yield return 0;
            }
            for (float t = 0; t < .9f; t += sd)
            {
                float k = Mathf.Clamp01(t / .42f),
                    b1 = t > .42f ? Mathf.Abs(Mathf.Sin((t - .42f) * 13)) * Mathf.Exp(-(t - .42f) * 8) * .22f : 0;
                theatre.oiTurn = Mathf.PI * .47f * (k * k - b1);
                theatre.oiEyes = .04f;
                yield return 0;
            }
            Sfx.Play("land", .8f, .5f);
            for (float t = 0; t < 1; t += sd)
            {
                theatre.oiDoze = t;
                yield return 0;
            }
            theatre.oiDoze = 1;
            theatre.Say("", "all right. five", 3.2f, 870);
            yield return 4;
            // everything around has been lying there the whole time
            theatre.Hide(hand, 1.2f);
            here = 1;
            Put(world.runs[1].spawn);
            place.gameObject.SetActive(false);
            view.hidden = true;
            view.grow = 1;
            cam.holdK = cam.holdTo = 1;
            cam.holdSize = 10;
            cam.hold = new Vector2(oi.pos.x + 16, Street + 13);
            cam.Snap();
            theatre.Back(Color.clear, 2.4f);
            yield return 2.6f;
            theatre.Say("", "and the mountains? look again", 4.4f, 870);
            for (float t = 0; t < 6.5f; t += sd)
            {
                float k = Mathf.Clamp01(t / 4.5f);
                backdrop.gaze = k * k * (3 - 2 * k);
                cam.holdSize = 10 - 2.2f * backdrop.gaze;
                float w = t - sd;
                if (w < 2.2f && t >= 2.2f || w < 5.4f && t >= 5.4f)
                    Sfx.Play("snore_in");
                if (w < 3.8f && t >= 3.8f)
                    Sfx.Play("snore_out");
                yield return 0;
            }
            Sfx.Play("snore_out");
            float left = theatre.Roll(Mine() + Credits, 92);
            for (float t = 0; t < left; t += sd * (Inp.jump ? 5 : 1))
            {
                if (Inp.jump)
                    theatre.Tick(sd * 4);
                yield return 0;
            }
            backdrop.gaze = 0;
            place.gameObject.SetActive(true);
            view.hidden = false;
            cam.holdTo = cam.holdK = 0;
            cam.Snap();
            hud.visible = 1;
            hud.Snap();
            Over();
            yield return .5f;
            hud.Grand("GOOD MORNING", "the body will run on by itself for as long as you like", 4.5f);
        }

        // ---------------------------------------------------------------- things that are served or sewn on

        sealed class Dish
        {
            public string tag,
                pic;
            public SpriteRenderer r;
            public float a;
            public Vector3 size;
        }

        readonly List<Dish> dishes = new List<Dish>();

        /// <summary>Pictures that appear together with a tag: breakfast on the table of the dream, haberdashery on old courses.</summary>
        void Lay()
        {
            dishes.Clear();
            foreach (var e in world.All("serve"))
            {
                string pic = e.kv.TryGetValue("pic", out var q) ? q : e.id;
                var r = Art.Put(place, pic, e.pos.U() - new Vector2(0, .5f), Look.Props - 2);
                bool on = e.id == "always" || world.grid.tagOn.Contains(e.id);
                if (e.kv.TryGetValue("w", out var w))
                    r.transform.localScale =
                        Vector3.one * (float.Parse(w, System.Globalization.CultureInfo.InvariantCulture) / Art.Cut(pic).cw);
                dishes.Add(
                    new Dish
                    {
                        tag = e.id,
                        pic = pic,
                        r = r,
                        a = on ? 1 : 0,
                        size = r.transform.localScale,
                    }
                );
                r.enabled = on;
            }
        }

        void Dishes(float dt)
        {
            foreach (var d in dishes)
            {
                bool on = d.tag == "always" || world.grid.tagOn.Contains(d.tag);
                d.a = Mathf.MoveTowards(d.a, on ? 1 : 0, dt * 2.6f);
                d.r.enabled = d.a > 0;
                if (d.a > 0 && d.a < 1)
                {
                    float k = 1 - Mathf.Pow(1 - d.a, 3);
                    d.r.transform.localScale = Vector3.Scale(
                        d.size,
                        new Vector3(1 + Mathf.Sin(k * 9) * .1f * (1 - k), k * (1 + Mathf.Sin(k * 9) * .16f * (1 - k)), 1)
                    );
                }
                else if (d.a >= 1)
                    d.r.transform.localScale = d.size;
            }
            Toss(dt);
        }

        void Served(Item i)
        {
            int n = econ.Lv(i.id);
            if (i.id == "toast")
                Pop();
            string tag = i.id + (n > 1 && i.stat == Stat.Dream ? n.ToString() : "");
            bool changed = world.SetTag(tag, true).Count > 0;
            Sfx.Play(i.stat == Stat.Tin ? "click" : "spoon");
            cam.Shake(.25f);
            Muster();
            Store();
            if (i.stat == Stat.Tin)
            {
                hud.Grand(
                    i.name.ToUpperInvariant(),
                    "sewn onto "
                        + (world.runs[i.zone]?.title ?? "the body")
                        + ". a finish there pays "
                        + Num.Text(econ.Pay(i.zone))
                        + " now",
                    3.2f,
                    Look.Gold
                );
                Sfx.Play("toast");
            }
            if (!changed)
                return;
            for (int k = 0; k < rooms.Count; k++)
                if (Mentions(rooms[k].room, tag))
                {
                    var old = rooms[k];
                    rooms[k] = new RoomView(world, old.room, place, p.act);
                    rooms[k].Wake(oi.pos.U(), 30, 1);
                    old.Remove();
                }
        }

        SpriteRenderer slice;
        Vector2 sliceAt,
            sliceV;
        float sliceT,
            popped;

        /// <summary>Every slice jumps out of the toaster, also when there is no room left on the table.</summary>
        void Pop()
        {
            foreach (var e in world.All("serve"))
                if (e.kv.TryGetValue("pic", out var q) && q == "toaster")
                {
                    if (slice == null)
                    {
                        slice = Art.Put(place, "toast", Vector2.zero, Look.Props - 3);
                        slice.transform.localScale = Vector3.one * (1.9f / Art.Cut("toast").cw);
                    }
                    slice.enabled = true;
                    sliceAt = e.pos.U() + new Vector2(0, 1.4f);
                    sliceV = new Vector2(fx.R(-2.4f, 2.4f), 15);
                    sliceT = 0;
                    popped = 1;
                    var up = sliceAt + new Vector2(0, 1.4f);
                    fx.Sparks(up, 14, 9, Look.Gold, 7, .5f);
                    fx.Ring(up, .3f, 1.9f, .35f, Look.Cream.A(.8f));
                    Sfx.Play("toast");
                    return;
                }
        }

        void Toss(float dt)
        {
            if (popped > 0)
            {
                popped = Mathf.MoveTowards(popped, 0, dt * 2.2f);
                foreach (var d in dishes)
                    if (d.pic == "toaster" && d.a >= 1)
                    {
                        float k = 1 - popped,
                            s = Mathf.Sin(k * 15) * .10f * popped;
                        d.r.transform.localScale = Vector3.Scale(d.size, new Vector3(1 - s * .6f, 1 + s, 1));
                    }
            }
            if (slice == null || !slice.enabled)
                return;
            sliceT += dt;
            sliceV.y -= 30 * dt;
            sliceAt += sliceV * dt;
            slice.transform.position = sliceAt;
            slice.transform.rotation = Quaternion.Euler(0, 0, sliceV.x * sliceT * -70);
            if (sliceV.y < 0)
                slice.sortingOrder = Look.Props + 3;
            slice.color = new Color(1, 1, 1, Mathf.Clamp01((1.15f - sliceT) * 5));
            if (sliceT > 1.15f)
            {
                slice.enabled = false;
                slice.sortingOrder = Look.Props - 3;
            }
        }

        static bool Mentions(Room r, string tag)
        {
            foreach (var l in r.lines)
                if (l.Length > 2 && l[0] == "when" && l[2] == tag)
                    return true;
            return false;
        }

        /// <summary>The last button: nobody stays at home.</summary>
        void Everybody()
        {
            p.bank = 0;
            hud.Snap();
            hud.Grand("FIVE MORE MINUTES", "and everybody runs with you", 4.4f, Look.Gold);
            cam.Shake(1);
            Sfx.Play("st_record");
            foreach (var r in rooms)
                r.Wake(oi.pos.U(), 80, 1);
            Store();
        }

        // ---------------------------------------------------------------- doors, ticklish spots

        void Touching()
        {
            if (scene != null && staged)
                return;
            float dx(V2 q) => Mathf.Abs(q.x - oi.pos.x);
            float dy(V2 q) => Mathf.Abs(q.y - oi.pos.y);
            foreach (var d in doors)
                if (dx(d.pos) < .9f && dy(d.pos) < 1.3f)
                {
                    if (d.id == "wake")
                        Cut(Surface);
                    else if (d.id == "end")
                        Cut(GetUp);
                    return;
                }
            if (p.act == 2)
                foreach (var w in ways)
                    if (w.z == 10 && w.open && Mathf.Abs(w.at.x - oi.pos.x) < 1 && oi.pos.y < Street + 4 && oi.pos.y > Street)
                    {
                        Cut(Eye);
                        return;
                    }
            foreach (var t in spots)
                if (dx(t.pos) < 1 && dy(t.pos) < 1.1f && !p.tickles.Contains(t.id))
                {
                    double was = econ.Global();
                    p.tickles.Add(t.id);
                    Tickle(t, econ.Global() / was - 1);
                    break;
                }
        }

        void Tickle(Ent t, double more)
        {
            var at = t.pos.U();
            cam.Shake(.7f);
            backdrop.Jolt(.7f);
            foreach (var r in rooms)
                if (r.room == t.room)
                    r.Wake(at, 60, 1);
            fx.Sparks(at, 40, 13, Look.Cream, 5, .9f);
            fx.Ring(at, .4f, 7, .8f, Look.Cream, .07f);
            hud.Grand("TICKLISH", "everything, everywhere, pays " + Mathf.RoundToInt((float)more * 100) + "% more", 2.8f, Look.Cream);
            hud.Mumble("hee hee");
            Sfx.Play("giggle");
            Store();
        }
    }
}

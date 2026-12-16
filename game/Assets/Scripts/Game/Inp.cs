using System;
using System.Collections.Generic;
using Hills.Core;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace Hills.Game
{
    /// <summary>Everything somebody can ask for.</summary>
    public enum Act
    {
        Left,
        Right,
        Down,
        Jump,
        Lean,
        Bold,
        Rewind,
        Restart,
        Spend,
        Map,
        Swap,
        Pause,
    }

    /// <summary>The buttons of a controller, called what is printed on them.</summary>
    public enum Btn
    {
        A,
        B,
        X,
        Y,
        LB,
        RB,
        LT,
        RT,
        LS,
        RS,
        View,
        Menu,
        Up,
        Down,
        Left,
        Right,
    }

    /// <summary>What the player has in hand at the moment. Every prompt in the game follows it at once.</summary>
    public enum Device
    {
        Keys,
        Pad,
        Touch,
    }

    /// <summary>Which key and which button does what. The first one of a list is the one that is shown. All of it can be changed in the settings, except for the way into the menu.</summary>
    public static class Binds
    {
        static readonly Key[][] usualKeys =
        {
            new[] { Key.LeftArrow, Key.A },
            new[] { Key.RightArrow, Key.D },
            new[] { Key.DownArrow, Key.S },
            new[] { Key.Space, Key.Z, Key.UpArrow, Key.W },
            new[] { Key.LeftShift, Key.X, Key.RightShift, Key.J, Key.I },
            new[] { Key.C, Key.K, Key.B },
            new[] { Key.V, Key.L, Key.Backspace },
            new[] { Key.R },
            new[] { Key.E },
            new[] { Key.M, Key.T },
            new[] { Key.Q, Key.Tab },
            new[] { Key.Escape, Key.P },
        };
        static readonly Btn[][] usualButtons =
        {
            new[] { Btn.Left },
            new[] { Btn.Right },
            new[] { Btn.Down },
            new[] { Btn.A },
            new[] { Btn.X, Btn.RB, Btn.RT },
            new[] { Btn.B },
            new[] { Btn.Y, Btn.LB, Btn.LT },
            new[] { Btn.View },
            new[] { Btn.Down },
            new[] { Btn.LS },
            new[] { Btn.RS },
            new[] { Btn.Menu },
        };
        static List<Key>[] keys;
        static List<Btn>[] buttons;

        public static List<Key> Keys(Act a)
        {
            if (keys == null)
                Load();
            return keys[(int)a];
        }

        public static List<Btn> Buttons(Act a)
        {
            if (buttons == null)
                Load();
            return buttons[(int)a];
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Forget()
        {
            keys = null;
            buttons = null;
        }

        static List<T>[] Copy<T>(T[][] usual)
        {
            var l = new List<T>[usual.Length];
            for (int i = 0; i < l.Length; i++)
                l[i] = new List<T>(usual[i]);
            return l;
        }

        static void Load()
        {
            keys = Read("hills.keys", usualKeys);
            buttons = Read("hills.buttons", usualButtons);
        }

        /// <summary>One entry per action, the codes in it separated by commas. Whatever cannot be read stays as usual.</summary>
        static List<T>[] Read<T>(string name, T[][] usual)
            where T : struct, Enum
        {
            var l = Copy(usual);
            var all = PlayerPrefs.GetString(name, "").Split(';');
            if (all.Length != l.Length)
                return l;
            for (int i = 0; i < l.Length; i++)
            {
                var q = new List<T>();
                foreach (string w in all[i].Split(','))
                    if (Enum.TryParse(w, out T x))
                        q.Add(x);
                if (q.Count > 0)
                    l[i] = q;
            }
            return l;
        }

        static string Write<T>(List<T>[] l)
        {
            var s = new string[l.Length];
            for (int i = 0; i < l.Length; i++)
                s[i] = string.Join(",", l[i]);
            return string.Join(";", s);
        }

        static void Store()
        {
            PlayerPrefs.SetString("hills.keys", Write(keys));
            PlayerPrefs.SetString("hills.buttons", Write(buttons));
            PlayerPrefs.Save();
            Inp.Turn();
        }

        public static void Give(Act a, Key k)
        {
            Keys(a);
            Give(keys, a, k);
            Store();
        }

        public static void Give(Act a, Btn b)
        {
            Buttons(a);
            Give(buttons, a, b, (int)Act.Jump);
            Store();
        }

        /// <summary>Puts it first in the list of an action and takes it away from all others. Nobody is left with nothing: whoever loses the last one gets what the other had.</summary>
        static void Give<T>(
            List<T>[] all,
            Act a,
            T x,
            int first = 0 // the directions of a controller are nobody's to give
        )
        {
            var mine = all[(int)a];
            for (int i = first; i < all.Length; i++)
            {
                var l = all[i];
                if (l == mine || !l.Remove(x) || l.Count > 0)
                    continue;
                if (mine.Count > 0)
                {
                    l.Add(mine[0]);
                    mine.RemoveAt(0);
                }
                else
                    l.Add(x);
            }
            mine.Remove(x);
            mine.Insert(0, x);
            if (mine.Count > 4)
                mine.RemoveRange(4, mine.Count - 4);
        }

        public static void Usual(bool pad)
        {
            if (pad)
                buttons = Copy(usualButtons);
            else
                keys = Copy(usualKeys);
            if (keys == null || buttons == null)
                Load();
            Store();
        }

        /// <summary>What is printed on a key, on the keyboard of whoever is playing.</summary>
        public static string Name(Key k)
        {
            switch (k)
            {
                case Key.Space:
                    return "SPACE";
                case Key.LeftShift:
                case Key.RightShift:
                    return "SHIFT";
                case Key.LeftCtrl:
                case Key.RightCtrl:
                    return "CTRL";
                case Key.LeftAlt:
                case Key.RightAlt:
                    return "ALT";
                case Key.LeftMeta:
                case Key.RightMeta:
                    return "CMD";
                case Key.Enter:
                case Key.NumpadEnter:
                    return "ENTER";
                case Key.Escape:
                    return "ESC";
                case Key.Backspace:
                    return "BACK";
                case Key.Tab:
                    return "TAB";
                case Key.CapsLock:
                    return "CAPS";
                case Key.Delete:
                    return "DEL";
                case Key.Insert:
                    return "INS";
                case Key.PageUp:
                    return "PG UP";
                case Key.PageDown:
                    return "PG DN";
                case Key.Home:
                    return "HOME";
                case Key.End:
                    return "END";
                case Key.LeftArrow:
                    return "←";
                case Key.RightArrow:
                    return "→";
                case Key.UpArrow:
                    return "↑";
                case Key.DownArrow:
                    return "↓";
            }
            string s = Keyboard.current != null ? Keyboard.current[k].displayName : null;
            if (string.IsNullOrEmpty(s))
                s = k.ToString();
            s = s.ToUpperInvariant();
            if (s.StartsWith("NUMPAD "))
                s = s.Substring(7);
            return s.Length > 6 ? s.Substring(0, 6) : s;
        }

        /// <summary>The picture of a button on the sheet "keys".</summary>
        public static string Picture(Btn b)
        {
            switch (b)
            {
                case Btn.Up:
                    return "pad_up";
                case Btn.Down:
                    return "pad_down";
                case Btn.Left:
                case Btn.Right:
                    return "pad_side";
                default:
                    return "pad_" + b.ToString().ToLowerInvariant();
            }
        }
    }

    /// <summary>Keyboard, mouse, controller and touch, boiled down to what Oi understands.</summary>
    public static class Inp
    {
        // what Oi is told
        public static float x,
            y;
        public static bool jump,
            lean,
            bold,
            rewind,
            locked;
        static bool jl,
            ll,
            bl,
            rl,
            wasJ,
            wasL,
            wasB,
            wasR; // l = pressed and released between two steps

        // what the game is told
        public static bool restart,
            pause,
            any,
            buyAll,
            swap,
            travel,
            ok,
            back;
        public static int navX,
            navY,
            page; // turns the pages of the settings
        static float navT;
        static int navWas;

        /// <summary>A finger on the glass. fresh: it has come down since the last frame. down: it is still there.</summary>
        public struct Finger
        {
            public int id;
            public Vector2 at;
            public bool fresh,
                down;
        }

        /// <summary>The fingers of this frame. A slow phone may see a quick tap come and go within one frame: it counts all the same.</summary>
        public static readonly List<Finger> fingers = new List<Finger>();
        static readonly int[] known = new int[10];

        /// <summary>The buttons on the glass read the fingers when this is called, so that what they say counts in the same frame.</summary>
        public static Action thumbs;

        // what they say
        public static float tx,
            ty;
        public static bool tRestart,
            tPause,
            tSwap;
        static bool tJump,
            tLean,
            tBold,
            tRewind;

        /// <summary>A thumb is on the button of this move. fresh: it has just come down, which is a new press even if there was one a moment ago.</summary>
        public static void Thumb(Act a, bool fresh)
        {
            if (a == Act.Jump)
            {
                tJump = true;
                wasJ &= !fresh;
            }
            else if (a == Act.Lean)
            {
                tLean = true;
                wasL &= !fresh;
            }
            else if (a == Act.Bold)
            {
                tBold = true;
                wasB &= !fresh;
            }
            else
            {
                tRewind = true;
                wasR &= !fresh;
            }
        }

        static void Feel(Touchscreen t)
        {
            fingers.Clear();
            var pen = Window.Phone ? Pen.current : null;
            if (pen != null && (pen.tip.isPressed || pen.tip.wasPressedThisFrame)) // a pen is a thin finger
                fingers.Add(
                    new Finger
                    {
                        id = -1,
                        at = pen.position.ReadValue(),
                        fresh = pen.tip.wasPressedThisFrame,
                        down = pen.tip.isPressed,
                    }
                );
            if (t == null)
                return;
            for (int i = 0; i < t.touches.Count && i < known.Length; i++)
            {
                var f = t.touches[i];
                int id = f.touchId.ReadValue();
                bool down = f.press.isPressed,
                    fresh = f.press.wasPressedThisFrame || id != 0 && id != known[i]; // a new number is a new finger, even if it was too quick to be seen
                known[i] = id;
                if (down || fresh)
                    fingers.Add(
                        new Finger
                        {
                            id = id,
                            at = f.position.ReadValue(),
                            fresh = fresh,
                            down = down,
                        }
                    );
            }
        }

        /// <summary>What was used last.</summary>
        public static Device device { get; private set; }
        public static bool touchUsed
        {
            get => device == Device.Touch;
            set =>
                Use(
                    value ? Device.Touch
                    : device == Device.Touch ? Device.Keys
                    : device
                );
        }
        public static bool padUsed
        {
            get => device == Device.Pad;
            set =>
                Use(
                    value ? Device.Pad
                    : device == Device.Pad ? Device.Keys
                    : device
                );
        }

        /// <summary>Goes up whenever a prompt might have to look different.</summary>
        public static int turns;

        public static void Turn() => turns++;

        static void Use(Device d)
        {
            if (device == d)
                return;
            device = d;
            turns++;
        }

        /// <summary>1: a controller has just come, -1: the one in use has gone. Whoever deals with it sets it back.</summary>
        public static int news;
        public static bool HasPad => Gamepad.all.Count > 0;
        static bool hooked;

        /// <summary>Seconds since the mouse was touched.</summary>
        public static float mouseIdle = 99;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Forget()
        {
            if (hooked)
                InputSystem.onDeviceChange -= Changed;
            hooked = false;
            news = 0;
            device = Application.isMobilePlatform ? Device.Touch : Device.Keys;
            turns = 0;
            mouseIdle = 99;
            listening = null;
            mine = null;
            finger = 0;
            locked = mute = hush = false;
            thumbs = null;
            Array.Clear(known, 0, known.Length);
        }

        static void Changed(InputDevice d, InputDeviceChange c)
        {
            if (c == InputDeviceChange.Added)
                Watch(d);
            if (!(d is Gamepad))
                return;
            if (c == InputDeviceChange.Added || c == InputDeviceChange.Reconnected)
                news = 1;
            else if ((c == InputDeviceChange.Removed || c == InputDeviceChange.Disconnected) && d == mine && device == Device.Pad)
            {
                news = -1;
                Use(Window.Phone ? Device.Touch : Device.Keys);
            }
        }

        /// <summary>
        /// A press that is over within one frame is only remembered for keys that have been asked for before. An Android phone has half a dozen keyboards,
        /// and the one that swiping back belongs to only becomes the current one with that first press, which is as short as can be.
        /// </summary>
        static void Watch(InputDevice d)
        {
            if (d is Keyboard k)
                _ = k.escapeKey.wasPressedThisFrame || k.anyKey.wasPressedThisFrame;
            else if (d is Touchscreen t)
                foreach (var f in t.touches)
                    _ = f.press.wasPressedThisFrame;
            else if (d is Pen p)
                _ = p.tip.wasPressedThisFrame;
        }

        // ---------------------------------------------------------------- reading

        static ButtonControl Of(Gamepad g, Btn b)
        {
            switch (b)
            {
                case Btn.A:
                    return g.buttonSouth;
                case Btn.B:
                    return g.buttonEast;
                case Btn.X:
                    return g.buttonWest;
                case Btn.Y:
                    return g.buttonNorth;
                case Btn.LB:
                    return g.leftShoulder;
                case Btn.RB:
                    return g.rightShoulder;
                case Btn.LT:
                    return g.leftTrigger;
                case Btn.RT:
                    return g.rightTrigger;
                case Btn.LS:
                    return g.leftStickButton;
                case Btn.RS:
                    return g.rightStickButton;
                case Btn.View:
                    return g.selectButton;
                case Btn.Menu:
                    return g.startButton;
                case Btn.Up:
                    return g.dpad.up;
                case Btn.Down:
                    return g.dpad.down;
                case Btn.Left:
                    return g.dpad.left;
                default:
                    return g.dpad.right;
            }
        }

        static bool Is(Keyboard k, Act a)
        {
            var l = Binds.Keys(a);
            for (int i = 0; i < l.Count; i++)
                if (k[l[i]].isPressed)
                    return true;
            return false;
        }

        static bool Hit(Keyboard k, Act a)
        {
            var l = Binds.Keys(a);
            for (int i = 0; i < l.Count; i++)
                if (k[l[i]].wasPressedThisFrame)
                    return true;
            return false;
        }

        static bool Is(Gamepad g, Act a)
        {
            var l = Binds.Buttons(a);
            for (int i = 0; i < l.Count; i++)
                if (Of(g, l[i]).isPressed)
                    return true;
            return false;
        }

        static bool Hit(Gamepad g, Act a)
        {
            var l = Binds.Buttons(a);
            for (int i = 0; i < l.Count; i++)
                if (Of(g, l[i]).wasPressedThisFrame)
                    return true;
            return false;
        }

        /// <summary>Held, or pressed and let go again within this frame: on a slow machine a frame is longer than a quick tap.</summary>
        static bool Touched(ButtonControl c) => c.isPressed || c.wasPressedThisFrame;

        /// <summary>Alt and Enter, or the keys for a screenshot, are meant for the computer and not for the game.</summary>
        static bool Chord(Keyboard k) => k.altKey.isPressed || k.ctrlKey.isPressed || k.leftMetaKey.isPressed || k.rightMetaKey.isPressed;

        static Gamepad mine;

        static bool Fresh(Gamepad g)
        {
            for (var b = Btn.A; b <= Btn.Right; b++)
                if (Of(g, b).wasPressedThisFrame)
                    return true;
            var s = g.leftStick;
            return s.left.wasPressedThisFrame || s.right.wasPressedThisFrame || s.up.wasPressedThisFrame || s.down.wasPressedThisFrame;
        }

        /// <summary>The controller in use: the last one on which something was pressed. One that only trembles or has just been plugged in does not take over.</summary>
        public static Gamepad Mine()
        {
            if (mine == null || !mine.added)
                mine = Gamepad.current;
            if (mine == null || !Fresh(mine))
                foreach (var q in Gamepad.all)
                    if (q != mine && Fresh(q))
                    {
                        mine?.ResetHaptics();
                        mine = q;
                        break;
                    }
            return mine;
        }

        /// <summary>How far a button is pressed on the controller in use, for the picture of it.</summary>
        public static float Pressed(Btn b)
        {
            var g = Mine();
            return g == null ? 0 : Of(g, b).ReadValue();
        }

        public static Vector2 Stick(bool right)
        {
            var g = Mine();
            return g == null ? Vector2.zero : (right ? g.rightStick : g.leftStick).ReadValue();
        }

        public static void Poll(float dt)
        {
            if (!hooked)
            {
                hooked = true;
                InputSystem.onDeviceChange += Changed;
                foreach (var d in InputSystem.devices)
                    Watch(d);
            }
            x = y = 0;
            bool j = false,
                l = false,
                b = false,
                r = false;
            restart = pause = any = buyAll = swap = travel = ok = back = false;
            page = 0;
            var k = Keyboard.current;
            var g = Mine();
            var m = Mouse.current;
            var t = Touchscreen.current;
            if (k != null && k.anyKey.wasPressedThisFrame)
            {
                any = !Chord(k) && !k.shiftKey.isPressed;
                if (!(Window.Phone && k.escapeKey.wasPressedThisFrame))
                    Use(Device.Keys);
            } // the back button of a phone comes as Esc
            if (m != null)
            {
                bool click = m.leftButton.wasPressedThisFrame || m.rightButton.wasPressedThisFrame;
                mouseIdle = click || m.delta.ReadValue().sqrMagnitude > 1 ? 0 : mouseIdle + dt;
                if (click)
                {
                    any |= m.leftButton.wasPressedThisFrame;
                    Use(Device.Keys);
                }
            }
            Feel(t);
            foreach (var f in fingers)
                if (f.fresh)
                {
                    any = true;
                    Use(Device.Touch);
                    mouseIdle = 99;
                    break;
                }
            tx = ty = 0;
            tJump = tLean = tBold = tRewind = false;
            thumbs?.Invoke();
            if (g != null)
            {
                bool hit = false;
                for (var q = Btn.A; q <= Btn.Right; q++)
                    hit |= Of(g, q).wasPressedThisFrame;
                any |= hit;
                if (hit || g.leftStick.ReadValue().sqrMagnitude > .3f)
                {
                    Use(Device.Pad);
                    mouseIdle = 99;
                }
            }
            if (listening != null)
            {
                Hear(k, g);
                jump = lean = bold = rewind = jl = ll = bl = rl = false;
                any = false;
                navX = navY = 0;
                return;
            }
            if (k != null)
            {
                if (Is(k, Act.Left) || Hit(k, Act.Left))
                    x -= 1;
                if (Is(k, Act.Right) || Hit(k, Act.Right))
                    x += 1;
                if (Is(k, Act.Down) || Hit(k, Act.Down))
                    y -= 1;
                if (Touched(k.upArrowKey) || Touched(k.wKey))
                    y += 1;
                j |= Is(k, Act.Jump);
                l |= Is(k, Act.Lean);
                b |= Is(k, Act.Bold);
                r |= Is(k, Act.Rewind);
                jl |= Hit(k, Act.Jump);
                ll |= Hit(k, Act.Lean);
                bl |= Hit(k, Act.Bold);
                rl |= Hit(k, Act.Rewind);
                restart |= Hit(k, Act.Restart);
                pause |= Hit(k, Act.Pause);
                buyAll |= Is(k, Act.Spend);
                swap |= Hit(k, Act.Swap);
                travel |= Hit(k, Act.Map);
                ok |=
                    !Chord(k) && (k.enterKey.wasPressedThisFrame || k.numpadEnterKey.wasPressedThisFrame) || k.spaceKey.wasPressedThisFrame;
                back |= k.escapeKey.wasPressedThisFrame || k.backspaceKey.wasPressedThisFrame;
                if (k.qKey.wasPressedThisFrame || k.pageUpKey.wasPressedThisFrame || k.leftBracketKey.wasPressedThisFrame)
                    page = -1;
                if (
                    k.eKey.wasPressedThisFrame
                    || k.pageDownKey.wasPressedThisFrame
                    || k.rightBracketKey.wasPressedThisFrame
                    || k.tabKey.wasPressedThisFrame
                )
                    page = 1;
            }
            if (g != null)
            {
                var s = g.leftStick.ReadValue() + g.dpad.ReadValue();
                if (Mathf.Abs(s.x) > .35f)
                    x = Mathf.Sign(s.x);
                if (Mathf.Abs(s.y) > .55f)
                    y = Mathf.Sign(s.y);
                if (g.dpad.left.wasPressedThisFrame || g.dpad.right.wasPressedThisFrame)
                    x = g.dpad.left.wasPressedThisFrame ? -1 : 1;
                if (g.dpad.up.wasPressedThisFrame || g.dpad.down.wasPressedThisFrame)
                    y = g.dpad.up.wasPressedThisFrame ? 1 : -1;
                j |= Is(g, Act.Jump);
                l |= Is(g, Act.Lean);
                b |= Is(g, Act.Bold);
                r |= Is(g, Act.Rewind);
                jl |= Hit(g, Act.Jump);
                ll |= Hit(g, Act.Lean);
                bl |= Hit(g, Act.Bold);
                rl |= Hit(g, Act.Rewind);
                restart |= Hit(g, Act.Restart);
                pause |= Hit(g, Act.Pause);
                swap |= Hit(g, Act.Swap);
                travel |= Hit(g, Act.Map);
                buyAll |= Is(g, Act.Spend);
                ok |= g.buttonSouth.wasPressedThisFrame;
                back |= g.buttonEast.wasPressedThisFrame;
                if (g.leftShoulder.wasPressedThisFrame || g.leftTrigger.wasPressedThisFrame)
                    page = -1;
                if (g.rightShoulder.wasPressedThisFrame || g.rightTrigger.wasPressedThisFrame)
                    page = 1;
            }
            if (tx != 0)
                x = tx;
            if (ty != 0)
                y = ty;
            jl |= tJump && !wasJ;
            ll |= tLean && !wasL;
            bl |= tBold && !wasB;
            rl |= tRewind && !wasR;
            wasJ = tJump;
            wasL = tLean;
            wasB = tBold;
            wasR = tRewind;
            j |= tJump;
            l |= tLean;
            b |= tBold;
            r |= tRewind;
            restart |= tRestart;
            pause |= tPause;
            swap |= tSwap;
            tRestart = tPause = tSwap = false;
            x = Mathf.Clamp(x, -1, 1);
            y = Mathf.Clamp(y, -1, 1);
            float mx = x,
                my = y;
            if (k != null)
            {
                if (Touched(k.leftArrowKey))
                    mx = -1;
                if (Touched(k.rightArrowKey))
                    mx = 1;
                if (Touched(k.downArrowKey))
                    my = -1;
                if (Touched(k.upArrowKey))
                    my = 1;
            }
            Nav(dt, mx, my);
            if (hush)
            {
                hush = j | l | b | r;
                j = l = b = r = jl = ll = bl = rl = false;
            }
            jump = j;
            lean = l;
            bold = b;
            rewind = r;
        }

        /// <summary>Arrow keys or stick as single steps that repeat when held, for menus. The arrow keys work there whatever else they have been given to.</summary>
        static void Nav(float dt, float x, float y)
        {
            navX = navY = 0;
            int d =
                y > .5f ? 1
                : y < -.5f ? 2
                : x < -.5f ? 3
                : x > .5f ? 4
                : 0;
            if (mute)
            {
                mute = d != 0;
                navWas = d;
                return;
            } // the key that has just been given away is still held
            if (d != navWas)
            {
                navWas = d;
                navT = .34f;
            }
            else if (d == 0 || (navT -= dt) > 0)
                return;
            else
                navT = .1f;
            if (d == 1)
                navY = 1;
            else if (d == 2)
                navY = -1;
            else if (d == 3)
                navX = -1;
            else if (d == 4)
                navX = 1;
        }

        static bool hush;

        /// <summary>Whatever is held now has been meant for a menu: Oi does not hear it until it is let go.</summary>
        public static void Hush()
        {
            hush = true;
            pause = back = ok = restart = false;
            jump = lean = bold = rewind = jl = ll = bl = rl = false;
        }

        static int finger;

        /// <summary>A click or a tap, by whichever finger: the others may go on resting on the glass.</summary>
        public static bool Click(out Vector2 at)
        {
            at = default;
            foreach (var f in fingers)
                if (f.fresh)
                {
                    finger = f.id;
                    at = f.at;
                    return true;
                }
            if (Mouse.current != null && Mouse.current.leftButton.wasPressedThisFrame)
            {
                at = Mouse.current.position.ReadValue();
                return true;
            }
            return false;
        }

        public static bool Held(out Vector2 at)
        {
            at = default;
            foreach (var f in fingers)
                if (f.down && f.id == finger)
                {
                    at = f.at;
                    return true;
                }
            if (Mouse.current != null && Mouse.current.leftButton.isPressed)
            {
                at = Mouse.current.position.ReadValue();
                return true;
            }
            return false;
        }

        public static bool Pointer(out Vector2 at, out bool moved)
        {
            at = default;
            moved = false;
            if (Mouse.current == null)
                return false;
            at = Mouse.current.position.ReadValue();
            moved = Mouse.current.delta.ReadValue().sqrMagnitude > .5f;
            return true;
        }

        /// <summary>Input for one step of the motor.</summary>
        public static MotorInput Take()
        {
            if (locked)
            {
                jl = ll = bl = rl = false;
                return default;
            }
            var i = new MotorInput
            {
                x = (sbyte)x,
                y = (sbyte)y,
                jump = jump || jl,
                jumpNew = jl,
                lean = lean || ll,
                bold = bold || bl,
                rewind = rewind || rl,
            };
            jl = ll = bl = rl = false;
            return i;
        }

        // ---------------------------------------------------------------- giving an action another key

        static Act? listening;
        static bool forPad,
            mute;
        public static Act? Listening => listening;

        /// <summary>The next key or button that is pressed belongs to this action. Esc and the Menu button call it off.</summary>
        public static void Listen(Act a, bool pad)
        {
            listening = a;
            forPad = pad;
            mute = true;
        }

        public static void Deaf() => listening = null;

        static void Hear(Keyboard k, Gamepad g)
        {
            if (k != null && k.escapeKey.wasPressedThisFrame || g != null && g.startButton.wasPressedThisFrame)
            {
                listening = null;
                return;
            }
            var a = listening.Value;
            if (forPad)
            {
                if (g != null)
                    for (var q = Btn.A; q <= Btn.Right; q++)
                        if (q != Btn.Menu && q != Btn.Left && q != Btn.Right && Of(g, q).wasPressedThisFrame)
                        {
                            listening = null;
                            Binds.Give(a, q);
                            return;
                        }
                return;
            }
            if (k != null)
                foreach (var c in k.allKeys)
                    if (c != null && c.wasPressedThisFrame && c.keyCode != Key.None)
                    {
                        listening = null;
                        Binds.Give(a, c.keyCode);
                        return;
                    }
        }
    }

    /// <summary>What the hands feel: the motors of a controller. Whatever shakes the picture shakes them, too.</summary>
    public static class Buzz
    {
        static float low,
            high,
            life,
            sentL,
            sentH;
        static bool on;

#if UNITY_WEBGL && !UNITY_EDITOR
        [System.Runtime.InteropServices.DllImport("__Internal")]
        static extern void PadBuzz(float low, float high, float ms);
#endif

        /// <summary>low: the heavy motor, high: the light one, both 0 to 1.</summary>
        public static void Go(float l, float h, float seconds)
        {
            if (Inp.device != Device.Pad || Prefs.Buzz <= 0)
                return;
            low = Mathf.Max(low, l);
            high = Mathf.Max(high, h);
            life = Mathf.Max(life, seconds);
        }

        public static void Tick(float dt)
        {
            if (life <= 0 && !on)
                return;
            life -= dt;
            float k = life > 0 ? Prefs.Buzz * Mathf.Clamp01(life * 12) : 0;
            Send(low * k, high * k);
            if (life <= 0)
            {
                low = high = life = 0;
            }
        }

        public static void Off()
        {
            life = low = high = 0;
            if (on)
                Send(0, 0);
        }

        static void Send(float l, float h)
        {
            if (Mathf.Abs(l - sentL) < .04f && Mathf.Abs(h - sentH) < .04f && l + h > 0)
                return;
            sentL = l;
            sentH = h;
            on = l + h > 0;
#if UNITY_WEBGL && !UNITY_EDITOR
            PadBuzz(Mathf.Clamp01(l), Mathf.Clamp01(h), on ? Mathf.Max(60, life * 1000) : 0);
#else
            var g = Inp.Mine();
            if (g != null)
                g.SetMotorSpeeds(Mathf.Clamp01(l), Mathf.Clamp01(h));
#endif
        }
    }

    /// <summary>Sounds by name. Silent until the recordings exist.</summary>
    public static class Sfx
    {
        public static System.Action<string, float, float> player;

        public static void Play(string id, float pitch = 1, float vol = 1) => player?.Invoke(id, pitch, vol);
    }
}

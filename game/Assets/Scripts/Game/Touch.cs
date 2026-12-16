using System.Collections.Generic;
using Hills.Core;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>
    /// Buttons for thumbs: covered buttons like the ones on the start, with arrows sewn on, and the same badges that hang on the ribbon of a computer.
    /// The left thumb runs, the right thumb does the rest. They only appear when somebody touches the screen.
    /// </summary>
    public sealed class TouchPads
    {
        /// <summary>at: how far it is away from its corner, in pixels of a picture that is 1080 high. r: how large it is, size: pixels per tile of its picture.</summary>
        sealed class Pad
        {
            public string pic;
            public bool badge;
            public Vector2 corner,
                at,
                mid;
            public float r,
                size,
                press,
                pressV,
                dim,
                seen;
            public bool down,
                on = true;
        }

        readonly Canvas canvas;
        readonly CanvasGroup all;
        readonly RectTransform root;
        readonly Cloth buttons,
            badges;
        readonly Camera cam;
        readonly Pad left,
            right,
            jump,
            lean,
            bold,
            rewind,
            again,
            pause,
            swap;
        readonly Pad[] pads,
            thumb;
        float vis;
        bool want,
            swaps;
        public float scale = 1,
            fit = 1; // scale: what the player wants, fit: on a tablet they would be far larger than a thumb
        readonly Dictionary<int, Vector2> start = new Dictionary<int, Vector2>();
        readonly HashSet<int> live = new HashSet<int>();
        readonly List<int> gone = new List<int>();

        public TouchPads(Transform parent, Camera cam)
        {
            this.cam = cam;
            canvas = Ui.Canvas(parent, "touch", cam, 110);
            root = (RectTransform)canvas.transform;
            all = canvas.GetComponent<CanvasGroup>();
            buttons = Ui.Cloth(root, "buttons", Sheet.Get("menu"));
            badges = Ui.Cloth(root, "badges", Sheet.Kit);
            Vector2 bl = new Vector2(0, 1),
                br = Vector2.one,
                tr = new Vector2(1, 0);
            Pad Make(string pic, Vector2 corner, float x, float y, float r, float size) =>
                new Pad
                {
                    pic = pic,
                    corner = corner,
                    at = new Vector2(x, y),
                    r = r,
                    size = size,
                    badge = pic.StartsWith("badge"),
                };
            left = Make("thumb_left", bl, 222, 176, 106, 84);
            right = Make("thumb_right", bl, 480, 176, 106, 84);
            jump = Make("thumb_jump", br, 232, 206, 136, 96);
            lean = Make("badge_lean", br, 500, 162, 94, 108);
            bold = Make("badge_bold", br, 206, 470, 94, 108);
            rewind = Make("badge_back", br, 440, 396, 88, 100);
            swap = Make("badge_turn", br, 354, 300, 48, 54);
            pause = Make("thumb_pause", tr, 148, 112, 82, 82);
            again = Make("thumb_start", tr, 340, 112, 82, 82);
            pads = new[] { left, right, jump, lean, bold, rewind, again, pause, swap };
            thumb = new[] { jump, lean, bold, rewind };
            all.alpha = 0;
            canvas.gameObject.SetActive(false);
            Inp.thumbs = Read;
        }

        public void Tick(float dt, in Kit kit, in MotorState oi, bool playing, bool canRestart, bool canSwap)
        {
            want = Inp.touchUsed && playing;
            swaps = canSwap;
            vis = Mathf.MoveTowards(vis, want ? 1 : 0, dt * 5);
            if (canvas.gameObject.activeSelf != vis > 0)
                canvas.gameObject.SetActive(vis > 0);
            all.alpha = vis;
            if (vis <= 0)
                return;
            lean.on = kit.lean;
            bold.on = kit.bold;
            rewind.on = kit.rewind;
            again.on = canRestart;
            swap.on = kit.line || kit.turn;
            swap.pic = kit.turn ? "badge_turn" : "badge_line";
            var safe = Ui.Safe();
            float wide = 1080 * cam.aspect,
                low = Ui.Sill();
            foreach (var p in pads)
            { // for the left-handed the lower ones change sides, but left stays left of right
                bool head = p.corner.y < .5f,
                    turned = Prefs.Lefty && !head,
                    atLeft = p.corner.x < .5f != turned;
                float s = Much(p),
                    x = turned && (p == left || p == right) ? left.at.x + right.at.x - p.at.x : p.at.x;
                p.mid = new Vector2(
                    atLeft ? x * s + safe.x : wide - x * s - safe.y,
                    head
                        ? p.at.y * s
                        : 1080
                            - p.at.y * s
                            - (1 - s) * 64 // below them is room for a line of text
                            - low
                );
            }
            buttons.Begin();
            badges.Begin();
            foreach (var p in pads)
            {
                p.seen = Mathf.MoveTowards(p.seen, p.on ? 1 : 0, dt * 4);
                if (p.seen <= 0)
                    continue;
                Ui.Spring(ref p.press, ref p.pressV, dt, p.down ? 1 : 0, 620, 30);
                bool spent =
                    p == lean && !oi.leanReady
                    || p == bold && !oi.boldReady
                    || p == rewind && !oi.rewindReady
                    || p == swap && !oi.lineReady;
                p.dim = Mathf.MoveTowards(p.dim, spent ? 1 : 0, dt * 12);
                float pop = 1 - Mathf.Pow(1 - p.seen, 3) * Mathf.Cos(p.seen * 7),
                    k = p.size * Much(p) * (1 - p.press * .09f) * pop;
                var at = p.mid + new Vector2(0, p.press * 5);
                var tint = Color.Lerp(Color.white, new Color(.80f, .78f, .92f), p.press);
                if (!p.badge)
                {
                    buttons.Drop(p.pic, at, k, 0, tint);
                    continue;
                }
                badges.Drop(p.pic, at, k, 0, tint);
                if (p.dim > 0)
                    badges.Put(p.pic + "_spent", at, k, 0, tint.A(p.dim));
            }
            buttons.End();
            badges.End();
        }

        /// <summary>What the fingers mean. It is asked before anything else happens in a frame; the buttons are where the last picture showed them.</summary>
        void Read()
        {
            foreach (var p in pads)
                p.down = false;
            if (!want || vis <= 0)
            {
                start.Clear();
                return;
            }
            live.Clear();
            foreach (var f in Inp.fingers)
            {
                var q = Ui.Local(root, f.at);
                if (f.down)
                    live.Add(f.id);
                bool fresh = f.fresh || !start.ContainsKey(f.id);
                if (fresh)
                    start[f.id] = q;
                var s = start[f.id];
                float half = 540 * cam.aspect;
                if (s.y < 230 && s.x > half)
                {
                    if (fresh)
                    {
                        if (Near(pause, q, 1.4f))
                        {
                            pause.down = true;
                            Inp.tPause = true;
                        }
                        else if (again.on && Near(again, q, 1.4f))
                        {
                            again.down = true;
                            Inp.tRestart = true;
                        }
                    }
                    continue;
                }
                if (Prefs.Lefty ? s.x > half * 1.08f : s.x < half * .92f)
                { // anywhere on the side that runs: which half of the pair the thumb is on decides
                    bool r = q.x > (left.mid.x + right.mid.x) * .5f;
                    (r ? right : left).down = true;
                    Inp.tx = r ? 1 : -1;
                    if (q.y - s.y > 97)
                        Inp.ty = -1;
                    else if (s.y - q.y > 173)
                        Inp.ty = 1;
                }
                else
                { // on the other side the nearest button wins, so nobody has to aim
                    if (fresh && swaps && Near(swap, q, 1))
                    {
                        swap.down = true;
                        Inp.tSwap = true;
                        continue;
                    }
                    Pad best = null;
                    float d = float.MaxValue;
                    foreach (var p in thumb)
                    {
                        if (!p.on)
                            continue;
                        float e = (p.mid - q).magnitude / p.r;
                        if (e < d)
                        {
                            d = e;
                            best = p;
                        }
                    }
                    if (best == null)
                        continue;
                    best.down = true;
                    Inp.Thumb(
                        best == jump ? Act.Jump
                            : best == lean ? Act.Lean
                            : best == bold ? Act.Bold
                            : Act.Rewind,
                        f.fresh
                    );
                }
            }
            if (start.Count > live.Count)
            {
                gone.Clear();
                foreach (int k in start.Keys)
                    if (!live.Contains(k))
                        gone.Add(k);
                foreach (int k in gone)
                    start.Remove(k);
            }
        }

        float Much(Pad p) => (p.corner.y < .5f ? 1 : scale) * fit;

        bool Near(Pad p, Vector2 q, float k) => (p.mid - q).magnitude < p.r * k * Much(p);
    }
}

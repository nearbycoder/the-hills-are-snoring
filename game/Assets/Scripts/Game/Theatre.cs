using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Hills.Game
{
    /// <summary>Full-screen pictures, plain colours and slow lines of text for the few moments in which nobody has to jump.</summary>
    public sealed class Theatre
    {
        readonly Canvas canvas;
        readonly Image back;
        readonly CanvasGroup words;
        readonly Puffs big;
        readonly TextMeshProUGUI small,
            rollText;
        readonly Cloth ribbon,
            logo;
        readonly List<Picture> pics = new List<Picture>();
        readonly RectTransform root,
            roll;
        float backTo,
            backV = 1,
            wordT = 99,
            wordLife,
            wordY = 800,
            rollT = -1,
            rollSpeed,
            time;
        const float Logo = 560;

        public sealed class Picture
        {
            public Image i;
            public float a,
                to,
                v = 1,
                zoom = 1,
                zoomV,
                turn,
                height;
            public Vector2 at,
                drift,
                mid; // of what is left of the canvas, seen from the middle of the whole
            public Picture cover; // while this one is there, the picture steps back
            public float Seen => a * a * (3 - 2 * a) * (1 - (cover?.a ?? 0));
        }

        public Theatre(Transform parent, Camera cam)
        {
            canvas = Ui.Canvas(parent, "theatre", cam, 140);
            root = (RectTransform)canvas.transform;
            back = new GameObject("back", typeof(RectTransform)).AddComponent<Image>();
            Fill(back.rectTransform, root);
            back.raycastTarget = false;
            back.color = Color.clear;
            roll = Ui.Box(root, "roll", new Vector2(.5f, 0), Vector2.zero, new Vector2(1400, 10), new Vector2(.5f, 1));
            logo = Ui.Cloth(roll, "logo", Sheet.Get("menu"));
            rollText = Ui.Text(roll, Type.Round, 42, Vector2.zero, Look.Ink);
            Ui.Anchor(rollText.rectTransform, new Vector2(.5f, 1), new Vector2(0, -Logo), new Vector2(1400, 10), new Vector2(.5f, 1));
            rollText.alignment = TextAlignmentOptions.Top;
            rollText.lineSpacing = 18;
            Type.Outline(rollText, .20f, Look.Hex("FFEBD2"));
            hero = Ui.Cloth(Ui.Box(root, "oi", Vector2.one * .5f, Vector2.zero, new Vector2(1920, 1080)), "oi", Figure.Sheet);
            var w = Ui.Box(root, "words", Vector2.one * .5f, Vector2.zero, new Vector2(1920, 1080));
            words = w.gameObject.AddComponent<CanvasGroup>();
            ribbon = Ui.Cloth(w, "ribbon", Sheet.Kit);
            big = Ui.Puffs(w, Sheet.Get("letters"), "let_", "letb_", 170, 2, .76f, .5f);
            small = Ui.Line(w, Type.Black, 36, Look.Cream);
            words.alpha = 0;
            canvas.enabled = false;
        }

        static void Fill(RectTransform t, Transform p)
        {
            t.SetParent(p, false);
            t.anchorMin = Vector2.zero;
            t.anchorMax = Vector2.one;
            t.offsetMin = t.offsetMax = Vector2.zero;
        }

        // Oi, standing on one of the pictures: where on it (in heights of the picture, from its middle), how large, and everything it can do there
        readonly Cloth hero;
        Picture floor;
        Vector2 spot;
        float oiSize;
        public float oiUp,
            oiTall = 1,
            oiTurn,
            oiEyes = .8f,
            oiDoze;

        public void Stand(Picture on, Vector2 where, float size)
        {
            floor = on;
            spot = where;
            oiSize = size;
            oiUp = oiTurn = oiDoze = 0;
            oiTall = 1;
            oiEyes = .8f;
        }

        void Hero(float dt)
        {
            if (floor == null)
                return;
            hero.Begin();
            float fade = floor.Seen;
            if (floor.a <= 0 && floor.to <= 0)
            {
                floor = null;
                hero.End();
                return;
            }
            float h = floor.height * floor.zoom,
                k = oiSize * floor.zoom;
            var feet = new Vector2(960 + floor.at.x + spot.x * h, 540 - floor.at.y - spot.y * h);
            float breath = Mathf.Sin(time * 1.9f) * .02f;
            Figure.Oi(hero, feet - new Vector2(0, oiUp * floor.zoom), k, oiTall * (1 + breath), oiTurn, 0, oiEyes, fade);
            if (oiDoze > 0)
                for (int i = 0; i < 3; i++)
                {
                    float a = Mathf.Repeat(time * .22f + i / 3f, 1),
                        s = Mathf.Lerp(.25f, .62f, a);
                    hero.Put(
                        "zed_gold",
                        feet + new Vector2(-1.55f * k + (a * .8f + Mathf.Sin(a * 8 + i) * .08f) * k, -(.45f + a * 1.7f) * k),
                        k * s,
                        .2f * Mathf.Sin(a * 7 + i),
                        new Color(1, 1, 1, fade * oiDoze * Mathf.Clamp01(a * 6) * Mathf.Clamp01((1 - a) * 2.4f))
                    );
                }
            hero.End();
        }

        /// <summary>Fades to a colour. Alpha 0 fades away.</summary>
        public void Back(Color c, float seconds)
        {
            if (back.color.a < .004f)
                back.color = c.A(0);
            else if (c.a > 0)
                back.color = c.A(back.color.a);
            backTo = c.a;
            backV = 1 / Mathf.Max(.01f, seconds);
        }

        /// <summary>Shows a picture. Height in pixels of a 1080 pixel high screen.</summary>
        public Picture Show(string name, Vector2 at, float height, float seconds = 1, float zoomV = .01f)
        {
            var c = Art.Cut(name);
            float k = height / c.ch;
            var i = Ui.Picture(root, Art.Get(name), Vector2.one * .5f, at, new Vector2(c.box.z - c.box.x, c.box.w - c.box.y) * k);
            i.color = new Color(1, 1, 1, 0);
            i.transform.SetSiblingIndex(pics.Count == 0 ? 1 : pics[pics.Count - 1].i.transform.GetSiblingIndex() + 1);
            var p = new Picture
            {
                i = i,
                to = 1,
                v = 1 / Mathf.Max(.01f, seconds),
                at = at,
                zoomV = zoomV,
                height = height,
                mid = new Vector2(c.box.x + c.box.z, c.box.y + c.box.w - c.ch) * .5f * k,
            };
            pics.Add(p);
            return p;
        }

        public void Hide(Picture p, float seconds = .6f)
        {
            p.to = 0;
            p.v = 1 / Mathf.Max(.01f, seconds);
        }

        public void Clear(float seconds = .6f)
        {
            foreach (var p in pics)
                Hide(p, seconds);
            Back(Color.clear, seconds);
            wordLife = Mathf.Min(wordLife, wordT + .4f);
        }

        public void Say(string a, string b, float life, float y = 800)
        {
            wordY = y;
            big.Text(a);
            big.Size = 170;
            if (big.Width > 1500)
                big.Size = 170 * 1500 / big.Width;
            big.age = 0;
            small.text = b;
            wordT = 0;
            wordLife = life;
        }

        /// <summary>Lines of text that travel up the screen. Returns how long that takes.</summary>
        public float Roll(string text, float speed)
        {
            rollText.text = text;
            rollT = 0;
            rollSpeed = speed;
            return (Logo + rollText.GetPreferredValues(text, 1400, 0).y + root.rect.height) / speed;
        }

        public void Cut()
        {
            rollT = -1;
            rollText.text = "";
            logo.Begin();
            logo.End();
        }

        public bool Rolling => rollT >= 0;

        public void Tick(float dt)
        {
            bool on = false;
            back.color = back.color.A(Mathf.MoveTowards(back.color.a, backTo, dt * backV));
            on |= back.color.a > 0;
            wordT += dt;
            words.alpha = Mathf.Clamp01(wordT * 2) * Mathf.Clamp01((wordLife - wordT) * 2);
            on |= words.alpha > 0;
            time += dt;
            if (words.alpha > 0)
            {
                big.Tick(dt);
                Ui.At(big.rectTransform, 960, wordY);
                bool line = small.text.Length > 0;
                small.enabled = line;
                ribbon.Begin();
                float y = wordY + (big.Width > 0 ? 130 : 80);
                if (line)
                    ribbon.Slice("ribbon", new Vector2(960, y), (small.preferredWidth + 96) * (1 - Mathf.Exp(-wordT * 9)), 69);
                ribbon.End();
                small.alpha = Mathf.Clamp01((wordT - .2f) * 4);
                Ui.At(small.rectTransform, 960, y);
            }
            for (int k = pics.Count - 1; k >= 0; k--)
            {
                var p = pics[k];
                p.a = Mathf.MoveTowards(p.a, p.to, dt * p.v);
                if (p.a <= 0 && p.to <= 0)
                {
                    Object.Destroy(p.i.gameObject);
                    pics.RemoveAt(k);
                    continue;
                }
                p.zoom += p.zoomV * dt;
                p.at += p.drift * dt;
                p.i.color = new Color(1, 1, 1, p.Seen);
                p.i.rectTransform.anchoredPosition = p.at + p.mid * p.zoom;
                p.i.transform.localScale = Vector3.one * p.zoom;
                p.i.transform.localRotation = Quaternion.Euler(0, 0, p.turn);
                on = true;
            }
            Hero(dt);
            if (rollT >= 0)
            {
                rollT += dt;
                float h = Logo + rollText.preferredHeight;
                logo.Begin();
                Sign.Draw(logo, new Vector2(250, 400), 900, time);
                logo.End();
                roll.anchoredPosition = new Vector2(0, rollT * rollSpeed);
                on = true;
                if (rollT * rollSpeed > h + root.rect.height)
                    Cut();
            }
            canvas.enabled = on;
        }
    }
}

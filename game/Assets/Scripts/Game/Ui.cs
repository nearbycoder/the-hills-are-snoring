using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Hills.Game
{
    /// <summary>The few building blocks all screens are made of. Positions are in pixels of a 1920 x 1080 picture.</summary>
    public static class Ui
    {
        public static readonly Color Indigo = new Color(.105f, .085f, .235f, .93f),
            Soft = new Color(.86f, .82f, .98f, .92f);

        static readonly List<Canvas> glass = new List<Canvas>();
        public const int Layer = 5;

        /// <summary>The camera that draws the canvases. There is none in the game, where they are laid over the finished picture, so that no shading at the corners touches them.</summary>
        public static Camera Eye { get; private set; }

        public static Canvas Canvas(Transform parent, string name, Camera cam, int order)
        {
            var go = new GameObject(name, typeof(Canvas), typeof(CanvasScaler), typeof(CanvasGroup)) { layer = Layer };
            go.transform.SetParent(parent, false);
            var c = go.GetComponent<Canvas>();
            c.renderMode = RenderMode.ScreenSpaceOverlay;
            c.sortingOrder = order;
            glass.RemoveAll(q => q == null);
            glass.Add(c);
            Film(c);
            var s = go.GetComponent<CanvasScaler>();
            s.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            s.referenceResolution = new Vector2(1920, 1080);
            s.matchWidthOrHeight = 1;
            return c;
        }

        static void Film(Canvas c)
        {
            if (Eye == null)
                return;
            c.renderMode = RenderMode.ScreenSpaceCamera;
            c.worldCamera = Eye;
            c.planeDistance = 5;
        }

        /// <summary>For pictures taken by tests: from now on this camera draws the canvases, too.</summary>
        public static void Film(Camera main)
        {
            if (Eye == main)
                return;
            Eye = main;
            glass.RemoveAll(q => q == null);
            foreach (var c in glass)
                Film(c);
        }

        public static void Anchor(RectTransform t, Vector2 a, Vector2 pos, Vector2 size, Vector2 pivot)
        {
            t.anchorMin = t.anchorMax = a;
            t.pivot = pivot;
            t.anchoredPosition = pos;
            t.sizeDelta = size;
        }

        public static RectTransform Box(Transform p, string n, Vector2 a, Vector2 pos, Vector2 size, Vector2? pivot = null)
        {
            var g = new GameObject(n, typeof(RectTransform));
            var t = (RectTransform)g.transform;
            t.SetParent(p, false);
            Anchor(t, a, pos, size, pivot ?? Vector2.one * .5f);
            return t;
        }

        public static TextMeshProUGUI Text(
            Transform p,
            TMP_FontAsset f,
            float size,
            Vector2 pos,
            Color c,
            TextAlignmentOptions al = TextAlignmentOptions.Center
        )
        {
            var g = new GameObject("text", typeof(RectTransform));
            g.transform.SetParent(p, false);
            var t = g.AddComponent<TextMeshProUGUI>();
            t.font = f;
            t.fontSize = size;
            t.color = c;
            t.alignment = al;
            t.textWrappingMode = TextWrappingModes.NoWrap;
            t.raycastTarget = false;
            Anchor(t.rectTransform, Vector2.one * .5f, pos, new Vector2(1200, size * 1.5f), Vector2.one * .5f);
            return t;
        }

        public static Image Picture(Transform p, Sprite s, Vector2 a, Vector2 pos, Vector2 size)
        {
            var t = Box(p, s != null ? s.name : "picture", a, pos, size);
            var i = t.gameObject.AddComponent<Image>();
            i.sprite = s;
            i.raycastTarget = false;
            i.preserveAspect = true;
            return i;
        }

        /// <summary>A layer of photographs that fills its parent.</summary>
        public static Cloth Cloth(Transform p, string n, Sheet s)
        {
            var t = Box(p, n, new Vector2(0, 1), Vector2.zero, Vector2.zero);
            Fill(t);
            var c = t.gameObject.AddComponent<Cloth>();
            c.sheet = s;
            c.raycastTarget = false;
            return c;
        }

        /// <summary>Stuffed numerals or letters. align 0: they start at their place, .5: they are centred on it.</summary>
        public static Puffs Puffs(
            Transform p,
            Sheet s,
            string face,
            string back,
            float size,
            float em = 2.44f,
            float cap = .70f,
            float align = 0
        )
        {
            var t = Box(p, "stuffed", new Vector2(0, 1), Vector2.zero, new Vector2(1600, 10), new Vector2(align, .5f));
            var f = t.gameObject.AddComponent<Puffs>();
            f.raycastTarget = false;
            f.align = align;
            f.Size = size;
            f.Use(s, face, back, em, cap);
            return f;
        }

        /// <summary>One line of print. Its place is the middle of its capitals; align 0: it starts there, .5: it is centred, 1: it ends there.</summary>
        public static TextMeshProUGUI Line(Transform p, TMP_FontAsset f, float size, Color c, float align = .5f)
        {
            var t = Box(p, "text", new Vector2(0, 1), Vector2.zero, new Vector2(1600, size * 1.6f), new Vector2(align, .5f))
                .gameObject.AddComponent<TextMeshProUGUI>();
            t.font = f;
            t.fontSize = size;
            t.color = c;
            t.textWrappingMode = TextWrappingModes.NoWrap;
            t.overflowMode = TextOverflowModes.Overflow;
            t.raycastTarget = false;
            t.alignment =
                align < .25f ? TextAlignmentOptions.CaplineLeft
                : align > .75f ? TextAlignmentOptions.CaplineRight
                : TextAlignmentOptions.Capline;
            return t;
        }

        /// <summary>Puts something at a place counted from the upper left corner of its parent, downwards.</summary>
        public static void At(RectTransform t, float x, float y) => t.anchoredPosition = new Vector2(x, -y);

        public static void Fill(RectTransform t)
        {
            t.anchorMin = Vector2.zero;
            t.anchorMax = Vector2.one;
            t.offsetMin = t.offsetMax = Vector2.zero;
        }

        /// <summary>How far things stay away from the lower edge, where some phones have a bar of their own.</summary>
        public static float Sill() => Screen.safeArea.yMin * 1080f / Mathf.Max(1, Screen.height) * .5f;

        /// <summary>What rounded corners and cameras take away at the left and at the right, in pixels of a picture that is 1080 high.</summary>
        public static Vector2 Safe()
        {
            var r = Screen.safeArea;
            float k = 1080f / Mathf.Max(1, Screen.height);
            return new Vector2(r.xMin, Screen.width - r.xMax) * k;
        }

        /// <summary>A damped spring in steps of a 120th of a second, so that it feels the same at any frame rate.</summary>
        public static void Spring(ref float x, ref float v, float dt, float to, float pull, float brake)
        {
            for (float q = dt; q > 0; q -= 1 / 120f)
            {
                float h = Mathf.Min(q, 1 / 120f);
                v += ((to - x) * pull - v * brake) * h;
                x += v * h;
            }
        }

        /// <summary>A point on the screen, counted in pixels from the upper left corner of a rectangle, downwards.</summary>
        public static Vector2 Local(RectTransform t, Vector2 screen)
        {
            RectTransformUtility.ScreenPointToLocalPointInRectangle(t, screen, Eye, out var l);
            var r = t.rect;
            return new Vector2(l.x - r.xMin, r.yMax - l.y);
        }

        /// <summary>Whether a point on the screen lies inside a rectangle.</summary>
        public static bool Hit(RectTransform t, Vector2 screen, float grow = 0)
        {
            if (!RectTransformUtility.ScreenPointToLocalPointInRectangle(t, screen, Eye, out var l))
                return false;
            var r = t.rect;
            return l.x > r.xMin - grow && l.x < r.xMax + grow && l.y > r.yMin - grow && l.y < r.yMax + grow;
        }
    }
}

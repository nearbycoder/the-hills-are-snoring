using System.Collections.Generic;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>The countryside behind the courses: sky, the thing everybody takes for the moon, clouds, the sleeper and three rows of hills.</summary>
    public sealed class Backdrop
    {
        sealed class Layer
        {
            public Transform t;
            public Material m;
            public MeshRenderer r;
            public float depth,
                w,
                h,
                y,
                x;
            public bool tile;
        }

        readonly Transform root;
        readonly Material sky;
        readonly MeshRenderer skyView;
        readonly List<Layer> layers = new List<Layer>();
        readonly Layer giant,
            peaks;
        readonly SpriteRenderer moon,
            bells,
            hour,
            minute;
        readonly List<SpriteRenderer> clouds = new List<SpriteRenderer>();
        readonly List<Vector4> drift = new List<Vector4>();
        public float street,
            awake,
            breath,
            air; // the clock the giant breathes by: the band's
        public Vector2 moonAt;
        public float clockTime = 4.2f;
        Color top,
            mid,
            low,
            haze,
            sun,
            fill,
            ground;
        bool first = true;
        readonly Material covers;
        readonly SpriteRenderer[] arms = new SpriteRenderer[4];
        float peakX,
            peakY;
        Scenery now = Scenery.Outside;
        readonly List<SpriteRenderer> flock = new List<SpriteRenderer>();
        public float close, // 1 = the title: the face fills half the sky
            stare, // 1 = everybody looks at the moon: it stands in the middle and is larger
            gaze, // 1 = the hills sink away and the mountains stand in the middle
            ring,
            rung,
            handAt = -1,
            grip = -1, // the hand that pulls the quilt: up to .3 it comes, at .4 it has closed, from .5 to 1 it pulls
            lamp = 1,
            hops,
            tug; // 0 to 1: it winds up for the next pull
        public Vector2 source;
        float jolt;

        public void Jolt(float k) => jolt = Mathf.Max(jolt, Mathf.Min(1.6f, k));

        readonly InkMesh snore;
        Vector2 mouth;
        float giantW;

        public Backdrop(Transform parent, Material ink)
        {
            root = new GameObject("backdrop").transform;
            root.SetParent(parent, false);
            snore = new InkMesh(root, "snore", Look.Giant + 1, ink);
            sky = Look.Mat("Sky");
            covers = Look.Mat("Covers");
            covers.SetTexture("_Shape", Art.Tex("fabric/quilt_shape"));
            covers.SetTexture("_Patch", Art.Tex("fabric/quilt_patch"));
            covers.SetTexture("_Folds", Art.Tex("fabric/flannel_shape"));
            covers.SetTexture("_Stripes", Art.Tex("fabric/flannel_patch"));
            var s = new GameObject("sky");
            s.transform.SetParent(root, false);
            s.AddComponent<MeshFilter>().sharedMesh = RoomView.Quad(-.5f, -.5f, .5f, .5f);
            skyView = s.AddComponent<MeshRenderer>();
            skyView.sharedMaterial = sky;
            skyView.sortingOrder = Look.Sky;
            RoomView.Plain(skyView);
            giant = Add("giant", "giant/giant_numb", "giant/giant_awake", Look.Giant, .93f, 35, 35 * 1280f / 4096, 4.2f, false);
            giant.x = 2;
            peaks = Add("peaks", "giant/mountains_asleep", "giant/mountains_asleep", Look.Peaks, .95f, 60, 15, 1.5f, true);
            Add("far", "land/hills_far_numb", "land/hills_far_awake", Look.Far, .86f, 46, 11.5f, -3.6f, true);
            Add("mid", "land/hills_mid_numb", "land/hills_mid_awake", Look.Mid, .74f, 52, 13, -6.6f, true);
            Add("near", "land/hills_near_numb", "land/hills_near_awake", Look.Near, .58f, 58, 14.5f, -10.2f, true);
            moon = Art.Put(root, "clock_moon", Vector2.zero, Look.Moon);
            bells = Art.Put(root, "clock_bells", Vector2.zero, Look.Moon - 1);
            hour = Art.Put(root, "clock_hour", Vector2.zero, Look.Moon + 1);
            minute = Art.Put(root, "clock_minute", Vector2.zero, Look.Moon + 1);
            bells.enabled = false;
            for (int i = 0; i < 4; i++)
            {
                var q = Art.Put(root, "sheep_jump", Vector2.zero, Look.Near);
                q.enabled = false;
                flock.Add(q);
            }
            for (int i = 0; i < 6; i++)
            {
                var c = Art.Put(root, "cloud_" + "abcd"[i % 4], Vector2.zero, Look.Clouds);
                clouds.Add(c);
                drift.Add(new Vector4(i * 13.7f, 9.5f + (i * 5 % 7) * 1.1f, .12f + (i % 3) * .05f, .7f + (i * 3 % 5) * .13f));
            }
        }

        Layer Add(string name, string numb, string lit, int order, float depth, float w, float h, float y, bool tile)
        {
            var l = new Layer
            {
                depth = depth,
                w = w,
                h = h,
                y = y,
                tile = tile,
                m = Look.Mat("Layer"),
            };
            var go = new GameObject(name);
            l.t = go.transform;
            l.t.SetParent(root, false);
            go.AddComponent<MeshFilter>().sharedMesh = tile ? Deep() : RoomView.Quad(-.5f, 0, .5f, 1);
            l.r = go.AddComponent<MeshRenderer>();
            l.r.sharedMaterial = l.m;
            l.r.sortingOrder = order;
            RoomView.Plain(l.r);
            var a = Art.Tex(numb);
            var b = Art.Tex(lit);
            if (tile)
                foreach (var q in new[] { a, b })
                    if (q != null)
                        q.wrapModeU = TextureWrapMode.Repeat;
            l.m.SetTexture("_Numb", a);
            l.m.SetTexture("_Awake", b != null ? b : a);
            l.m.SetVector("_Wake", new Vector4(-1, .1f, .25f, .25f));
            l.m.SetVector("_St", new Vector4(1, 1, 0, 0));
            l.m.SetVector("_Haze", Color.clear);
            l.m.SetVector("_Tint", Color.white);
            go.SetActive(a != null);
            layers.Add(l);
            return l;
        }

        /// <summary>The arm of the sleeper, in one of four positions. Its pictures are large, so they are only fetched for the scene they are needed in.</summary>
        SpriteRenderer Arm(int i, bool on)
        {
            if (arms[i] == null)
            {
                if (!on)
                    return null;
                arms[i] = Art.Put(root, i == 3 ? "hand_slam" : "hand_grip_" + (i + 1), Vector2.zero, i == 3 ? Look.Far + 1 : Look.Mid + 1);
            }
            arms[i].enabled = on;
            return on ? arms[i] : null;
        }

        /// <summary>For pictures of single layers.</summary>
        public bool Owns(Transform t) => t.IsChildOf(root);

        public void Ready()
        {
            for (int i = 0; i < 4; i++)
                Arm(i, true).enabled = false;
        }

        /// <summary>A row of hills that goes on far below its picture: some courses lie deep.</summary>
        static Mesh Deep()
        {
            const float d = -6;
            var m = RoomView.Quad(-.5f, d, .5f, 1);
            m.uv = new[] { new Vector2(0, d), new Vector2(0, 1), new Vector2(1, 1), new Vector2(1, d) };
            return m;
        }

        public void Tick(Vector2 cam, float hw, float hh, Palette p, float dt, float clock)
        {
            float k = first ? 1 : 1 - Mathf.Exp(-dt * 1.6f);
            first = false;
            top = Color.Lerp(top, p.skyTop, k);
            mid = Color.Lerp(mid, p.skyMid, k);
            low = Color.Lerp(low, p.skyLow, k);
            haze = Color.Lerp(haze, p.haze, k);
            sun = Color.Lerp(sun, p.sun, k);
            fill = Color.Lerp(fill, p.fill, k);
            ground = Color.Lerp(ground, p.ground, k);
            Shader.SetGlobalColor("_SunCol", sun);
            Shader.SetGlobalColor("_SkyCol", fill);
            Shader.SetGlobalColor("_GroundCol", ground);
            Shader.SetGlobalVector("_SunDir", new Vector4(.62f, .5f, .6f).normalized);
            Shader.SetGlobalFloat("_Clock", clock);
            if (p.scenery != now)
            {
                now = p.scenery;
                skyView.sharedMaterial = now == Scenery.Covers ? covers : sky;
            }
            bool land = now == Scenery.Outside || now == Scenery.Morning;
            foreach (var l in layers)
            {
                bool on =
                    land
                    && l.m.GetTexture("_Numb") != null
                    && (l != peaks || now == Scenery.Morning)
                    && (l != giant || now == Scenery.Outside);
                if (l.r.enabled != on)
                    l.r.enabled = on;
            }
            foreach (var c in clouds)
                c.enabled = now != Scenery.Covers && now != Scenery.Ear;
            moon.enabled = hour.enabled = minute.enabled = now == Scenery.Outside;
            bells.enabled = now == Scenery.Outside && (ring > 0 || rung > 0);
            if (now == Scenery.Covers)
            {
                covers.SetVector("_C0", top);
                covers.SetVector("_C1", mid);
                covers.SetVector("_C2", low);
                covers.SetVector("_Skin0", Look.Hex("2C2856").linear);
                covers.SetVector("_Skin1", Look.Hex("8671A8").linear);
                covers.SetVector("_Haze", Look.Hex("5C3058").linear);
                covers.SetVector("_Eye", new Vector4(cam.x, cam.y, hw, hh));
                covers.SetFloat("_Street", street);
                covers.SetFloat("_Lamp", lamp * (1 + Mathf.Sin(clock * 9.1f) * Mathf.Sin(clock * 2.3f) * .02f));
                covers.SetFloat("_Breath", breath);
            }
            skyView.transform.position = cam;
            skyView.transform.localScale = new Vector3(hw * 2.1f, hh * 2.1f, 1);
            sky.SetVector("_Top", top);
            sky.SetVector("_Mid", mid);
            sky.SetVector("_Low", low);
            sky.SetFloat("_Stars", now == Scenery.Outside ? 1 : 0);
            sky.SetFloat("_Horizon", .28f);
            jolt = Mathf.MoveTowards(jolt, 0, dt * .55f);
            air = Audio.Pulse - .8f;
            breath = Mathf.Sin(air * Mathf.PI / 1.6f) + Mathf.Sin(clock * 31) * jolt * jolt * 1.4f;
            float Y(float y, float depth) => cam.y + (street + y - cam.y) * (1 - depth * .8f);
            foreach (var l in layers)
            {
                float w = l.w,
                    h = l.h,
                    x;
                l.m.SetVector("_Wake", new Vector4(Mathf.Lerp(-.4f, 1.5f, awake), .12f, .3f, .22f));
                if (l.tile)
                {
                    float span = hw * 2 + 4;
                    x = cam.x;
                    float u0 = (cam.x * (1 - l.depth) - span * .5f + l.x) / w;
                    l.m.SetVector("_St", new Vector4(span / w, 1, u0, 0));
                    w = span;
                }
                else
                {
                    x = cam.x + (l.x - cam.x) * (1 - l.depth) + w * .5f - hw * .97f;
                    if (l == giant && close > 0)
                    {
                        float kk = close * close * (3 - 2 * close),
                            big = Mathf.Min(hw * 2.02f, hh * 4.8f);
                        h = Mathf.Lerp(h, big * l.h / l.w, kk);
                        w = Mathf.Lerp(w, big, kk);
                        x = Mathf.Lerp(x, cam.x + hw * .10f, kk);
                    }
                    h *= 1 + breath * .012f;
                }
                float ly = Y(l.y, l.depth);
                if (l == giant)
                {
                    if (close > 0)
                        ly = Mathf.Lerp(ly, cam.y - hh * .46f, close * close * (3 - 2 * close));
                    mouth = new Vector2(x + (.672f - .5f) * w, ly + .80f * h);
                    giantW = w;
                }
                else if (close > 0 && l != peaks)
                    ly -= close * (1 - l.depth) * 7 + close * 1.2f;
                if (gaze > 0)
                    ly -= gaze * (l == peaks ? 5.5f : 8 + (1 - l.depth) * 9);
                if (l == peaks)
                {
                    peakX = x - w * .5f - l.m.GetVector("_St").z * l.w;
                    peakY = ly;
                }
                l.t.position = new Vector3(
                    x + Mathf.Sin(clock * 23 + l.depth * 9) * jolt * jolt * .16f,
                    ly + Mathf.Sin(clock * 37 + l.depth * 5) * jolt * jolt * .12f,
                    0
                );
                l.t.localScale = new Vector3(w, h, 1);
                // the three rows lie in the same warm air: the ground Oi runs on is dark blue, and in front of dark blue hills nobody would find it
                float far = l == giant || l == peaks ? 1 : .816f;
                l.m.SetVector("_Haze", Color.Lerp(top, Color.Lerp(mid, low, .35f), far).A(l == giant ? .12f : .10f + .13f * far));
                l.m.SetVector("_Tint", now == Scenery.Morning ? Color.white : Color.Lerp(new Color(.60f, .64f, .86f), Color.white, far));
            }
            float look = stare * stare * (3 - 2 * stare);
            moonAt = Vector2.Lerp(
                new Vector2(cam.x - hw * Mathf.Lerp(-.03f, .12f, close), cam.y + hh * .76f + (street + 7.5f - cam.y) * .05f), // clear of the figures in the corner
                new Vector2(cam.x - hw * .10f, cam.y + hh * .44f),
                look
            );
            float ms = 3.7f / 8f * (1 + look * .75f);
            foreach (var m in new[] { moon, bells, hour, minute })
            {
                m.transform.position = moonAt - new Vector2(0, m == moon || m == bells || m == hour || m == minute ? 4 * ms : 0);
                m.transform.localScale = Vector3.one * ms;
            }
            if (ring > 0)
            {
                float j = Mathf.Sin(clock * 88) * .13f * ring;
                moonAt.x += j;
                foreach (var m in new[] { moon, bells })
                {
                    m.transform.position += new Vector3(j, Mathf.Abs(Mathf.Sin(clock * 61)) * .12f * ring);
                    m.transform.rotation = Quaternion.Euler(0, 0, j * 34);
                }
            }
            else
            {
                moon.transform.rotation = bells.transform.rotation = Quaternion.identity;
            }
            if (Arm(3, handAt >= 0 && now == Scenery.Outside) is SpriteRenderer hand)
            {
                float big = 1 + look * .62f;
                hand.transform.localScale = Vector3.one * 1.15f * big;
                hand.transform.position = moonAt + new Vector2(1.2f * big, Mathf.Lerp(26, -2.6f * big, handAt));
            }
            for (int i = 0; i < 3; i++)
            {
                if (
                    !(
                        Arm(
                            i,
                            grip >= 0
                                && now == Scenery.Outside
                                && i
                                    == (
                                        grip < .30f ? 0
                                        : grip < .40f ? 1
                                        : 2
                                    )
                        )
                        is SpriteRenderer arm
                    )
                )
                    continue;
                float come = 1 - Mathf.Pow(1 - Mathf.Clamp01(grip / .30f), 3),
                    drag = Mathf.Clamp01((grip - .5f) * 2);
                float s = hh * 2.05f / Art.Cut(arm.name).ch;
                arm.transform.localScale = new Vector3(s * (1 - tug * .05f), s * (1 + tug * .07f), 1);
                arm.transform.position = cam + new Vector2(hw * (.40f - drag * .34f + tug * .05f), hh * Mathf.Lerp(-3.1f, -1.56f, come));
                arm.transform.rotation = Quaternion.Euler(0, 0, drag * 5 - tug * 4);
                arm.color = Color.Lerp(new Color(.74f, .62f, .80f), Color.white, .5f); // the lower part of the picture is thin air, so it stays below the edge
            }
            Hand(hour, clockTime / 12 * -360, ms);
            Hand(minute, clockTime % 1 * -360, ms);
            sky.SetVector("_Moon", new Vector4(moonAt.x, moonAt.y, now == Scenery.Morning ? 6 : 3.2f * (1 + look * .6f), 1));
            sky.SetVector("_MoonCol", new Color(1, .86f, .66f));
            camX = cam.x;
            Snore(clock);
            for (int i = 0; i < clouds.Count; i++)
            {
                var d = drift[i];
                float span = hw * 2 + 14;
                d.x = Mathf.Repeat(d.x + dt * d.z, span);
                drift[i] = d;
                float x = cam.x - span * .5f + Mathf.Repeat(d.x - cam.x * .07f, span);
                clouds[i].transform.position = new Vector3(x, cam.y + hh * ((d.y - 9.5f) * .085f + .34f) + (street + 7.5f - cam.y) * .07f);
                clouds[i].transform.localScale = Vector3.one * d.w;
                clouds[i].color =
                    now == Scenery.Outside
                        ? Color.Lerp(new Color(.86f, .62f, .74f, .62f), new Color(1, .86f, .74f, .7f), awake)
                        : new Color(1, .98f, .97f, now == Scenery.Dream ? .55f : .9f);
            }
        }

        /// <summary>Counting sheep: one jumps across the dream for every wink that has been gathered.</summary>
        public void Flock(Vector2 cam, float hw, float clock)
        {
            for (int i = 0; i < flock.Count; i++)
            {
                var q = flock[i];
                q.enabled = now == Scenery.Dream;
                if (!q.enabled)
                    continue;
                float t = Mathf.Repeat(hops / flock.Count + i / (float)flock.Count, 1),
                    x = Mathf.Lerp(-hw - 3, hw + 3, t),
                    hop = Mathf.Repeat(t * 7, 1),
                    up = Mathf.Sin(hop * Mathf.PI);
                q.transform.position = new Vector3(cam.x + x, street + 5.4f + (cam.y - street) * .5f + up * 2.1f);
                q.transform.rotation = Quaternion.Euler(0, 0, (.5f - hop) * 26);
                q.transform.localScale = new Vector3(.62f, .62f * (1 + (up - .5f) * .12f), 1);
            }
        }

        /// <summary>What the giant has to say: a Z with every breath out.</summary>
        static readonly Vector3[] mouths =
        {
            new Vector3(437, 240, 1),
            new Vector3(1200, 512, -1),
            new Vector3(2006, 345, 1),
            new Vector3(2728, 465, 1),
            new Vector3(3418, 235, -1),
        };
        float camX;

        void Snore(float clock)
        {
            snore.Begin();
            if (now == Scenery.Ear)
                for (int i = 0; i < 7; i++)
                {
                    float a = Mathf.Repeat(clock * .09f + i / 7f, 1),
                        r = 2 + a * 40;
                    snore.Put(Shape.Ring, source, r, r, 0, new Color(1, .84f, .70f, .17f * Mathf.Sin(a * Mathf.PI) * (1 - a * .5f)), .030f);
                } // every sound ends up here
            if (now == Scenery.Morning)
                for (int f = 0; f < mouths.Length; f++)
                { // nobody out there is a mountain
                    float w = peaks.w,
                        x = peakX + mouths[f].x / 4096 * w;
                    x = camX + Mathf.Repeat(x - camX + w * .5f, w) - w * .5f;
                    var m = new Vector2(x, peakY + (1 - mouths[f].y / 1024) * peaks.h);
                    float to = mouths[f].z;
                    for (int j = 0; j < 3; j++)
                    {
                        float a = Mathf.Repeat(clock / 5.2f + f * .23f + j / 3f, 1),
                            s = Mathf.Lerp(.12f, .46f, a) * (1 + gaze * .45f);
                        snore.Put(
                            Shape.Zed,
                            m + new Vector2((a * 1.5f + Mathf.Sin(a * 8 + f) * .12f) * to, .15f + a * 2.5f),
                            s,
                            s,
                            .16f * Mathf.Sin(a * 9 + j * 2),
                            new Color(1, .97f, .92f, Mathf.Clamp01(a * 8) * Mathf.Clamp01((1 - a) * 2.4f) * Mathf.Lerp(.6f, .95f, gaze)),
                            .17f
                        );
                    }
                }
            if (now == Scenery.Outside && giant.r.enabled)
                for (int i = 0; i < 6; i++)
                {
                    float t = air / 3.2f - .25f + i * .5f,
                        born = Mathf.Floor(t / 3),
                        a = (t - born * 3) / 3;
                    float s = giantW * Mathf.Lerp(.010f, .034f, a),
                        fade = Mathf.Clamp01(a * 9) * Mathf.Clamp01((1 - a) * 2.2f);
                    var q = mouth + new Vector2(-(a * .9f + Mathf.Sin(a * 8 + i) * .07f) * giantW * .10f, a * giantW * .17f);
                    snore.Put(
                        Shape.Zed,
                        q,
                        s,
                        s,
                        .16f * Mathf.Sin(a * 9 + i * 2),
                        new Color(1, .93f, .88f, fade * Mathf.Lerp(.42f, .95f, close)),
                        .17f
                    );
                }
            snore.End();
        }

        void Hand(SpriteRenderer h, float deg, float s)
        {
            h.transform.rotation = Quaternion.Euler(0, 0, deg);
            var c = (Vector2)(h.transform.rotation * new Vector3(0, 4 * s, 0));
            h.transform.position = moonAt - c;
        }
    }

    /// <summary>The eye. Keeps Oi a little below the middle, looks where it is going and never shows what is outside a room.</summary>
    public sealed class Cam
    {
        public readonly Camera cam;
        public Vector2 pos,
            at,
            vel,
            hold;
        public float size = 10,
            shake,
            want = 10,
            punch,
            holdK,
            holdTo,
            holdSize = 12,
            holdTime = 1.5f,
            shown = 10;
        Vector4 box;
        bool first = true;
        float lead,
            fall,
            tilt;
        float seed;
        public bool over,
            thumbs; // over: Oi stands on its head. thumbs: the lower edge is covered by buttons

        public Cam(Camera c)
        {
            cam = c;
        }

        public float Hw => shown * cam.aspect;
        public float Hh => shown;

        /// <summary>The picture shakes, and whoever holds a controller feels it.</summary>
        public void Shake(float k)
        {
            shake = Mathf.Min(1, shake + k);
            Buzz.Go(k * .8f, k * .6f, .08f + k * .34f);
        }

        public void Snap() => first = true;

        public void Tick(float dt, Vector2 hero, Vector2 v, int facing, float x0, float y0, float x1, float y1)
        {
            float aspect = cam.aspect;
            float s = want;
            if (s * aspect < 15.5f)
                s = 15.5f / aspect;
            s = Mathf.Min(s, Mathf.Max(9, (y1 - y0) * .5f));
            size = first ? s : Mathf.Lerp(size, s, 1 - Mathf.Exp(-dt * 3));
            var b = new Vector4(x0, y0, x1, y1);
            box = first ? b : Vector4.Lerp(box, b, 1 - Mathf.Exp(-dt * 5.5f));
            lead = Mathf.Lerp(lead, facing * 2.4f + Mathf.Clamp(v.x * .22f, -4.4f, 4.4f), first ? 1 : 1 - Mathf.Exp(-dt * 2.6f));
            float way = over ? -1 : 1,
                down = v.y * way;
            fall = Mathf.Lerp(fall, down < -10 ? (down + 10) * .34f * way : 0, 1 - Mathf.Exp(-dt * (down < -10 ? 5 : 3)));
            tilt = Mathf.Lerp(tilt, .17f * way - (thumbs ? .22f : 0), first ? 1 : 1 - Mathf.Exp(-dt * 4));
            var to = hero + new Vector2(lead, size * tilt + fall);
            float hw = size * cam.aspect,
                hh = size;
            to.x = box.z - box.x <= hw * 2 ? (box.x + box.z) * .5f : Mathf.Clamp(to.x, box.x + hw, box.z - hw);
            to.y = box.w - box.y <= hh * 2 ? (box.y + box.w) * .5f : Mathf.Clamp(to.y, box.y + hh, box.w - hh);
            if (first)
                pos = to;
            else
            {
                float kx = 1 - Mathf.Exp(-dt / .2f),
                    ky = 1 - Mathf.Exp(-dt / (down < -12 ? .11f : .19f));
                pos = new Vector2(Mathf.Lerp(pos.x, to.x, kx), Mathf.Lerp(pos.y, to.y, ky));
            }
            first = false;
            shake = Mathf.MoveTowards(shake, 0, dt * 2.2f);
            punch = Mathf.Lerp(punch, 0, 1 - Mathf.Exp(-dt * 9));
            seed += dt * 31;
            holdK = Mathf.MoveTowards(holdK, holdTo, dt / holdTime);
            float h = holdK * holdK * (3 - 2 * holdK);
            shown = Mathf.Lerp(size, holdSize, h);
            float q = shake * shake * .55f * Prefs.Shake;
            at = Vector2.Lerp(pos, hold, h) + new Vector2(Mathf.PerlinNoise(seed, 1) - .5f, Mathf.PerlinNoise(2, seed) - .5f) * 2 * q;
            cam.transform.position = new Vector3(at.x, at.y, -10);
            cam.orthographicSize = shown * (1 - punch);
        }
    }
}

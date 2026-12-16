using System.Collections.Generic;
using Hills.Core;
using UnityEngine;
using Grid = Hills.Core.Grid;

namespace Hills.Game
{
    /// <summary>Building the world: which rooms stand where, which ways are open, who lies asleep. Runs again whenever the story turns.</summary>
    public sealed partial class Main
    {
        Transform place;
        readonly List<Way> ways = new List<Way>();
        public int here = 1;
        readonly Queue<RoomView> toDraw = new Queue<RoomView>();

        sealed class Way
        {
            public int z;
            public Veil veil;
            public readonly List<int> cells = new List<int>();
            public bool open;
            public Vector2 at;
        }

        public Room dream;
        readonly Item bell = new Item
        {
            id = "clock",
            name = "Wake-Up Call",
            zone = 1,
            stat = Stat.Call,
            cap = int.MaxValue,
            from = 3,
        };

        static Room Map(string name)
        {
            var t = Resources.Load<TextAsset>("Maps/" + name);
            return t == null ? null : MapText.Parse(t.text)[0];
        }

        /// <summary>Courses stand side by side along one street. Under the quilt left is right, so there they stand the other way round.</summary>
        void LoadWorld()
        {
            int last =
                p.act == 1 ? 5
                : p.act == 2 ? 10
                : 15;
            bool flip = p.act == 2;
            var all = new List<Room>();
            for (int n = 1; n <= last; n++)
            {
                var r = Map("r" + n.ToString("00"));
                if (r != null)
                    all.Add(flip ? r.Flipped() : r);
            }
            if (flip)
                all.Reverse();
            int x = 2;
            foreach (var r in all)
            {
                r.ox = x;
                r.oy = Street - int.Parse(r.Prop("street", "3"));
                x += r.w;
            }
            int edge = x;
            dream = p.act >= 2 ? Map("dream") : null;
            if (dream != null)
            {
                dream.ox = x + 60;
                dream.oy = Street - int.Parse(dream.Prop("street", "3"));
                all.Add(dream);
            }
            ear = p.act >= 3 ? Map("ear") : null;
            if (ear != null)
            {
                ear.ox = (dream != null ? dream.ox + dream.w : x) + 60;
                ear.oy = Street - int.Parse(ear.Prop("street", "3"));
                all.Add(ear);
            }
            world = MapText.Build(all);
            grid = world.grid;
            var covered = new bool[grid.tile.Length];
            foreach (var r in all)
                for (int j = 0; j < r.h; j++)
                for (int i = 0; i < r.w; i++)
                    covered[grid.Idx(r.ox + i, r.oy + j)] = true;
            for (int i = 0; i < covered.Length; i++)
                if (!covered[i] && i / grid.W >= Street)
                    grid.tile[i] = Tile.Sky;
            foreach (var r in all)
                if (r.zone > 0)
                    Opening(r, flip);
            grid.Touch();
        }

        /// <summary>The way out of a hall, three tiles high on the street. Where it is still closed a piece of quilt hangs in it.</summary>
        void Opening(Room r, bool flip)
        {
            int z = r.zone;
            if (world.runs[z] == null)
                return;
            var w = new Way { z = z };
            int dir = flip ? -1 : 1,
                x = flip ? r.ox : r.ox + r.w - 1;
            bool gate = p.act > 1 || z == 5;
            for (int i = 0; i < 4; i++)
            for (int y = Street; y < Street + 3; y++)
            { // cut through whatever the map has put there: the border itself and a wall just inside it
                int k = grid.Idx(x - dir * i, y);
                if (grid.tile[k] == Tile.Solid && (i == 0 || Walled(x - dir * i)))
                    grid.tile[k] = Tile.Air;
                if (i == 0)
                    w.cells.Add(k);
            }
            bool Walled(int c) => grid.tile[grid.Idx(c, Street)] == Tile.Solid && grid.tile[grid.Idx(c, Street + 1)] == Tile.Solid;
            w.at = new Vector2(x + .5f, Street);
            w.open = !gate || p.open > z;
            if (gate)
                ways.Add(w);
            Set(w, w.open);
        }

        void Set(Way w, bool open)
        {
            w.open = open;
            foreach (int k in w.cells)
                grid.tile[k] = open ? Tile.Air : Tile.Sky;
            grid.Touch();
            if (w.veil != null)
                w.veil.to = open ? 1 : 0;
        }

        /// <summary>The crowd lifts the quilt off every way that has been earned.</summary>
        void OpenWays(bool loud)
        {
            foreach (var w in ways)
                if (!w.open && p.open > w.z)
                {
                    Set(w, true);
                    if (!loud)
                        continue;
                    Sfx.Play("tent");
                    fx.Threads(w.at + new Vector2(0, 1.5f), 16, 9, Look.Cream);
                }
        }

        void Raise()
        {
            place = new GameObject("world").transform;
            place.SetParent(stage, false);
            ways.Clear();
            rooms.Clear();
            buttons.Clear();
            byPillow.Clear();
            words.Clear();
            LoadWorld();
            RaiseAll();
            foreach (var r in world.rooms)
                rooms.Add(new RoomView(world, r, place, p.act));
            foreach (var w in ways)
            {
                w.veil = new Veil(place, "way " + w.z, Look.Ground + 3, 1 / 20f, .8f)
                {
                    zone = w.z,
                    lift = w.open ? 1 : 0,
                    to = w.open ? 1 : 0,
                };
                w.veil.Place(w.at.x - 1.5f, Street, 3, 3.5f);
            }
            for (int z = 1; z < Grid.Zones; z++)
            {
                gates[z] = world.runs[z] != null && world.runs[z].Valid ? new Gate(place, world.runs[z]) : null;
                crowds[z] = null;
                if (world.runs[z] == null)
                    continue;
                crowds[z] = new Crowd(z);
                if (tracks.TryGetValue(z, out var t))
                {
                    t.Move(RoomOrigin(z));
                    crowds[z].track = t;
                }
            }
            foreach (var e in world.All("button"))
            {
                var i = econ.Find(e.id);
                if (i == null)
                {
                    Debug.LogWarning("no item " + e.id);
                    continue;
                }
                if (p.act < i.from || i.stat == Stat.Alarm && p.act > 1)
                {
                    grid.pillows[e.pillow].gone = true;
                    continue;
                }
                if (p.act == 3 && i.id == "line")
                    i = bell;
                var b = new ShopButton(place, econ, i, e);
                buttons.Add(b);
                byPillow[e.pillow] = b;
            }
            doors.Clear();
            spots.Clear();
            foreach (var e in world.ents)
                if (e.kind == "door")
                {
                    doors.Add(e);
                    if (e.id == "end")
                        backdrop.source = e.pos.U() + new Vector2(0, 2);
                }
                else if (e.kind == "tickle")
                    spots.Add(e);
            foreach (var i in econ.items)
                if (i.stat == Stat.Tin && econ.Lv(i.id) > 0)
                    world.SetTag(i.id, true);
                else if (i.stat == Stat.Dream)
                    for (int n = 1; n <= econ.Lv(i.id); n++)
                        world.SetTag(i.id + (n > 1 ? n.ToString() : ""), true);
            PlaceWords();
            Lay();
            Learn();
            Muster();
        }

        void Raze()
        {
            foreach (var r in rooms)
                r.Remove();
            if (place != null)
            {
                place.gameObject.SetActive(false);
                Destroy(place.gameObject);
            }
            place = null;
            standing = null;
            oi.pillow = -1;
        }

        /// <summary>Tears the world down and puts it up again for the act we are in now.</summary>
        void Rebuild(int from)
        {
            bool was = from == 2,
                now = p.act == 2;
            if (was != now)
                foreach (var t in tracks)
                    if (world.runs[t.Key] != null)
                        t.Value.Flip(world.runs[t.Key].room.w);
            guide.Gone();
            Raze();
            Raise();
            int z = Mathf.Max(1, here);
            if (world.runs[z] == null)
                z = 1;
            Put(world.runs[z].spawn);
            cam.Snap();
        }

        // ---------------------------------------------------------------- sleepers

        readonly Dictionary<int, float> rousing = new Dictionary<int, float>();

        /// <summary>Under the quilt the crowds lie asleep where they used to run, until somebody finishes the course once.</summary>
        void Sleepers(RoomView r, float hw, float hh)
        {
            int z = r.room.zone;
            if (z == 0 || !econ.Asleep(z) || !tracks.TryGetValue(z, out var t))
                return;
            int n = Mathf.Max(3, econ.Lv("reflex" + z));
            var eye = cam.at;
            for (int i = 0; i < n; i++)
            {
                var q = t.At(t.Firm((i + .37f) / n * t.time));
                if (Mathf.Abs(q.p.x - eye.x) > hw + 1)
                    continue;
                float b = Mathf.Sin(clock * Mathf.PI / 1.6f + i * .7f),
                    s = .34f + b * .035f;
                Figure.Zed(
                    crowdCut,
                    "zed_gold",
                    q.p + new Vector2(0, -.26f),
                    .70f + b * .05f,
                    .12f * Mathf.Sin(i * 2.4f) - .1f,
                    new Color(1, 1, 1, .96f)
                );
                if (i % 3 == 0)
                {
                    float u = Mathf.Repeat(clock * .31f + i * .37f, 1);
                    crowdInk.Put(
                        Shape.Zed,
                        q.p + new Vector2(.35f + u * .5f, .2f + u * 1.1f),
                        .07f + u * .1f,
                        .07f + u * .1f,
                        .2f,
                        new Color(1, .86f, .6f, (1 - u) * .7f),
                        .16f
                    );
                }
            }
        }

        bool Wake(int z, Vector2 at)
        {
            if (!econ.Rouse(z))
                return false;
            if (tracks.TryGetValue(z, out var t))
            {
                int n = Mathf.Max(3, econ.Lv("reflex" + z));
                for (int i = 0; i < n; i++)
                {
                    var q = t.At(t.Firm((i + .37f) / n * t.time)).p;
                    fx.Sparks(q, 4, 8, Look.Gold, 8);
                    fx.Ring(q, .2f, 1.3f, .4f, Look.Gold.A(.7f));
                }
            }
            foreach (var r in rooms)
                if (r.room.zone == z)
                    r.Wake(at, 60, 1);
            cam.Shake(.6f);
            Muster();
            OpenWays(true);
            return true;
        }
    }
}

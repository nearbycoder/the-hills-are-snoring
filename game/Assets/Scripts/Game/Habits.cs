using Hills.Core;
using UnityEngine;

namespace Hills.Game
{
    /// <summary>Small habits of the body: daydreams, changing over between Underline and Upside Down, travelling, and the whole crowd at your heels at the very end.</summary>
    public sealed partial class Main
    {
        static readonly Color idea = new Color(.80f, .93f, 1);

        void Habits(float dt)
        {
            if (Inp.locked || running || InScene)
                return;
            if (Inp.swap)
                Swap();
            if (Inp.travel && CanTravel)
            {
                menu.Show(Menu.Page.Map);
                Inp.locked = true;
                Sfx.Play("open");
            }
        }

        public bool CanSwap => econ.Has("turn") && econ.Has("line") && !calling;

        /// <summary>The mid-air jump can either draw a line or turn the world over, never both.</summary>
        public void Swap()
        {
            if (!CanSwap || running)
                return;
            if (!p.flags.Remove("turned"))
                p.flags.Add("turned");
            if (oi.inv)
            {
                if (world.runs[zone] != null)
                    Restart();
                else
                    Enter(InEar ? ear : dream);
            }
            Learn();
            bool on = kit.turn;
            fx.Ring(oi.pos.U(), .3f, 2, .35f, Look.Cream);
            Sfx.Play("turn", on ? 1 : .75f);
            hud.Say(on ? "UPSIDE DOWN" : "UNDERLINE", on ? "jump in mid-air: up is down" : "jump in mid-air: land on nothing", 1.3f);
        }

        bool breathesOut;

        /// <summary>In The Nose the wind turns over with every breath, and that can be heard.</summary>
        void Breathing()
        {
            if (zone != 9 || title || staged)
                return;
            bool up = Motor.SnoreUp(oi.time, tune);
            if (up == breathesOut)
                return;
            breathesOut = up;
            Sfx.Play(up ? "snore_out" : "snore_in", 1, .5f);
        }

        /// <summary>Daydreamers have come home. They bring an idea instead of tingles.</summary>
        void Ideas(RunDef rd, int n)
        {
            econ.p.notions += n;
            var at = rd.finish.Center.U() + new Vector2(fx.R(-1, 1), 1.2f);
            fx.Say(at, n == 1 ? "a notion" : n + " notions", idea, .46f, 1.1f, 2.2f);
            fx.Sparks(at, 4, 4, idea, 3, .4f);
            Sfx.Play("pull", 1.26f, .35f);
            if (Once("notion"))
                hud.Then("A NOTION", "daydreamers bring ideas. the tin on the breakfast table takes them", 4, idea);
        }

        /// <summary>Five more minutes: nobody earns any more, everybody runs with you.</summary>
        void Followers(float hw)
        {
            if (!calling || econ.Lv("five") == 0)
                return;
            int n = Mathf.Min(64, econ.Crowd());
            var prev = oi.pos;
            for (int i = n; i >= 1; i--)
            {
                float ago = .07f + i * .062f;
                if (!past.At(ago, out var q))
                    continue;
                past.At(ago + .03f, out var b);
                var v = (q - b).U() / .03f;
                if (Mathf.Abs(q.x - cam.at.x) > hw + 1 || v.sqrMagnitude > 2500)
                    continue;
                bool air = Mathf.Abs(v.y) > .5f;
                float hop = air ? 0 : Mathf.Abs(Mathf.Sin(clock * 11 + i * 1.7f)) * .16f,
                    sy = air ? 1.1f : 1;
                var feet = q.U() + new Vector2(Mathf.Sin(i * 12.9f) * .34f, -.6f + hop + (oi.inv ? 0 : 0));
                Figure.One(
                    crowdCut,
                    "re",
                    feet,
                    .74f + .08f * Mathf.Sin(i * 3.1f),
                    1 / sy,
                    sy,
                    Mathf.Clamp(v.x / 9.2f, -1.6f, 1.6f) * .16f,
                    1,
                    new Color(1, 1, 1, .97f)
                );
            }
        }
    }
}

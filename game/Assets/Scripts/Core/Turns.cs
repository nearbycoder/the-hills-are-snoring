using System;

namespace Hills.Core
{
    /// <summary>The last turn of the story.</summary>
    public static class Turns
    {
        /// <summary>The eye has opened and the body is on its feet: the quilt is off, everybody is awake, the five upright courses stand at the end of the street.</summary>
        public static void Rise(this Econ e)
        {
            var p = e.p;
            p.act = 3;
            p.asleep.Clear();
            p.open = Math.Max(p.open, 11);
            e.warm = 0;
        }
    }
}

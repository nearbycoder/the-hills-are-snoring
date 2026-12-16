namespace Hills.Core
{
    /// <summary>Every kind of cell a level map can contain. The map characters are in <see cref="MapText"/>.</summary>
    public enum Tile : byte
    {
        Air = 0,
        Solid, // '#'  quilt
        Satin, // '~'  solid, almost frictionless
        Ribbon, // '='  one-way, land from above
        Loose, // '%'  loose patch: falls shortly after you stand on it, comes back
        Seam, // 'X'  solid until Bold lands on it, then stitches itself up again
        Zip, // 'D'  solid until every zip pull of its zone has been touched
        Pull, // 'k'  zip pull
        PinUp, // '^'  hazard, points up (sits on a floor)
        PinDown, // 'v'
        PinLeft, // '<'  points left (grows out of a wall on its right)
        PinRight, // '>'
        SpringUp, // 'C'  bed spring
        SpringDown, // 'c'  bed spring hanging from a ceiling; only throws somebody who is upside down
        SpringLeft, // '('  throws you left
        SpringRight, // ')'  throws you right
        Breath, // 'U'  rising breath
        Inhale, // 'u'  breath drawn in, pulls you down
        Snore, // 'W'  both, in turn
        Coffee, // 'o'  refills everything once until you land
        Sky, // '-'  solid but drawn as open air: the lid of an outdoor course
    }
}

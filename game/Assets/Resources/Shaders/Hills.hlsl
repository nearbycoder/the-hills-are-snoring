// Shared bits for every shader in the game.
#ifndef HILLS_INCLUDED
#define HILLS_INCLUDED
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

float _Clock;                 // seconds, set by the game so that a recorded session always looks the same
float4 _Oi;                   // xy position, z radius, w strength of the light Oi carries
float4 _SunDir;               // xyz
half4 _SunCol, _SkyCol, _GroundCol;

float Hash1(float2 p) { p = frac(p * float2(123.34, 456.21)); p += dot(p, p + 45.32); return frac(p.x * p.y); }
float2 Hash2(float2 p) { return frac(sin(float2(dot(p, float2(127.1, 311.7)), dot(p, float2(269.5, 183.3)))) * 43758.5453); }
float Noise(float2 p)
{
    float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
    return lerp(lerp(Hash1(i), Hash1(i + float2(1, 0)), f.x), lerp(Hash1(i + float2(0, 1)), Hash1(i + float2(1, 1)), f.x), f.y);
}
float Fbm(float2 p) { return Noise(p) * .5 + Noise(p * 2.03 + 7.1) * .25 + Noise(p * 4.1 + 3.7) * .125 + .0625; }
float2 Turn(float2 p, float a) { float s = sin(a), c = cos(a); return float2(c * p.x - s * p.y, s * p.x + c * p.y); }
float Seg(float2 p, float2 a, float2 b) { float2 pa = p - a, ba = b - a; return length(pa - ba * saturate(dot(pa, ba) / dot(ba, ba))); }
// Patches are numbered, and the average of two numbers is the number of some third patch. So the four nearest texels are looked up one by one, and what each number leads to is blended by its weight.
void Nearest(TEXTURE2D_PARAM(t, s), float4 size, float2 uv, out float4 id, out float4 weight)
{
    float2 p = uv * size.zw - .5, f = frac(p), q = (floor(p) + .5) * size.xy;
    id = float4(SAMPLE_TEXTURE2D_LOD(t, s, q, 0).a, SAMPLE_TEXTURE2D_LOD(t, s, q + float2(size.x, 0), 0).a, SAMPLE_TEXTURE2D_LOD(t, s, q + float2(0, size.y), 0).a, SAMPLE_TEXTURE2D_LOD(t, s, q + size.xy, 0).a);
    id = floor(id * 15 + .5) / 15; weight = float4((1 - f.x) * (1 - f.y), f.x * (1 - f.y), (1 - f.x) * f.y, f.x * f.y);
}
float Cover(float d) { return saturate(.5 - d / max(fwidth(d), 1e-5)); }     // anti-aliased inside of a distance field
#endif

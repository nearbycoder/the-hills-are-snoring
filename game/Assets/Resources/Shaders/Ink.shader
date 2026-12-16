// Everything that is type or drawn by hand: Oi, the crowd, underlines, chalk, sparks. All shapes are distance fields on little quads.
Shader "Hills/Ink"
{
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent" "RenderType" = "Transparent" }
        Pass
        {
            Blend One OneMinusSrcAlpha ZWrite Off ZTest Always Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Hills.hlsl"
            struct A { float3 p : POSITION; float4 uv : TEXCOORD0; float4 k : TEXCOORD1; half4 c : COLOR; };
            struct V { float4 p : SV_POSITION; float4 uv : TEXCOORD0; nointerpolation float4 k : TEXCOORD1; half4 c : COLOR; };
            V vert(A i) { V o; o.p = TransformWorldToHClip(i.p); o.uv = i.uv; o.k = i.k; o.c = i.c; return o; }

            // a wedge with round corners around its own middle: half as wide as r1 at the foot and as r2 at the head, half as high as h
            float Wedge(float2 p, float r1, float r2, float h, float soft)
            {
                r1 -= soft; r2 -= soft; h -= soft; float2 k1 = float2(r2, h), k2 = float2(r2 - r1, 2 * h); p.x = abs(p.x); float2 ca = float2(p.x - min(p.x, p.y < 0 ? r1 : r2), abs(p.y) - h), cb = p - k1 + k2 * saturate(dot(k1 - p, k2) / dot(k2, k2));
                return (cb.x < 0 && ca.y < 0 ? -1 : 1) * sqrt(min(dot(ca, ca), dot(cb, cb))) - soft;
            }
            float ZShape(float2 p, float t) { return min(min(Seg(p, float2(-.42, .42), float2(.42, .42)), Seg(p, float2(.42, .42), float2(-.42, -.42))), Seg(p, float2(-.42, -.42), float2(.42, -.42))) - t; }
            float Query(float2 p)
            {   // "?"
                float2 q = p - float2(0, .95); float a = atan2(q.y, q.x); float arc = abs(length(q) - .2) - .075; if (a < -.9 || a > 2.9) arc = min(length(q - .2 * float2(cos(2.9), sin(2.9))), length(q - .2 * float2(cos(-.9), sin(-.9)))) - .075;
                return min(arc, min(Seg(p, float2(.1, .8), float2(0, .52)) - .075, length(p - float2(0, .17)) - .12));
            }
            half4 Over(half4 a, half4 b) { return a + b * (1 - a.a); }

            half4 frag(V i) : SV_Target
            {
                float2 p = i.uv.xy; int kind = (int)(i.k.x + .5); half4 c = i.c;
                if (kind == 0)
                {   // "!", what stays behind for a moment when Oi is fast.  k: kind, weight   uv.z: lift of the dot
                    float g = i.k.y, r = .262 * (1 + .16 * g); return half4(c.rgb, 1) * Cover(min(length(p - float2(0, r + i.uv.z)) - r, Wedge(p - float2(0, 1.03), .19 * (1 + .5 * g), .44 * (1 + .3 * g), .47, .16))) * c.a;
                }
                if (kind == 1) { float d = ZShape(p, i.k.y); half4 o = half4(c.rgb, 1) * Cover(d); if (i.k.z > 0) o = Over(o, half4(.2, .02, .1, 1) * Cover(d - i.k.z)); return o * c.a; }
                if (kind == 2) { float d = Query(p); half4 o = half4(c.rgb, 1) * Cover(d); return o * c.a; }
                if (kind == 3)
                {   // an underline: one quick stroke of a soft pencil.  k: kind, half length, how much is drawn, age 0..1
                    float w = i.k.y, grow = i.k.z, u = (p.x / w + 1) * .5; float wob = (Noise(float2(p.x * 2.1, c.r * 9 + 3)) - .5) * .05; float thick = .052 + .02 * Noise(float2(p.x * 5, 1)) + .02 * smoothstep(1, .8, u);
                    float d = Seg(p - float2(0, wob), float2(-w, 0), float2(-w + 2 * w * grow, 0)) - thick * (1 - .75 * smoothstep(.72, 1, i.k.w));
                    float rough = smoothstep(.75, 1, i.k.w) * Noise(p * 14); float a = Cover(d) * (1 - rough); return half4(c.rgb, 1) * a * c.a;
                }
                if (kind == 4) { float r = length(p); float g = saturate(1 - r); g = g * g * (3 - 2 * g) * g; return half4(c.rgb * g * c.a, 0); }                  // light, added
                if (kind == 5) { float2 q = abs(p); float s = q.x * q.y * 26 + (q.x + q.y) * 1.02; float a = saturate((1 - s) * 3); return half4(c.rgb, 1) * a * c.a; }  // spark
                if (kind == 6) { float r = length(p) + (Noise(p * 3.2 + i.k.y * 17) - .5) * .5; float a = smoothstep(1, .45, r); float s = saturate(.75 + p.y * .4); return half4(c.rgb * s, 1) * a * c.a; } // lint
                if (kind == 7) { float a = i.k.y; float2 q = p; q.y += a * (q.x * q.x - .4) + .22 * sin(q.x * 4 + a * 9) * .6; float d = max(abs(q.y) - .09, abs(q.x) - .9); return half4(c.rgb, 1) * Cover(d) * c.a; }  // a bit of thread
                if (kind == 8) { float r = length(p), t = i.k.y; float d = abs(r - .92) - t; float a = Cover(d); return half4(c.rgb, 1) * a * c.a; }                // ring
                if (kind == 9)
                {   // chalk arrow
                    float d = min(Seg(p, float2(-.8, 0), float2(.75, 0)), min(Seg(p, float2(.8, 0), float2(.32, .42)), Seg(p, float2(.8, 0), float2(.32, -.42)))) - .085;
                    d += (Noise(p * 9 + i.k.y * 31) - .5) * .06; float grain = smoothstep(.25, .6, Noise(p * 22 + i.k.y * 13) + .25); return half4(c.rgb, 1) * Cover(d) * grain * c.a;
                }
                if (kind == 10) { float2 q = abs(p) - float2(1, 1) + i.k.y; float d = length(max(q, 0)) + min(max(q.x, q.y), 0) - i.k.y; return half4(c.rgb, 1) * saturate(.5 - d / max(fwidth(d), 1e-4)) * c.a; } // rounded box in its own unit square
                if (kind == 11)
                {   // a wavy breath line
                    float y = p.y * 3 - i.k.y; float d = abs(p.x - .22 * sin(y * 2.1)) - .07; float a = smoothstep(1, .55, abs(p.y)) * Cover(d) * smoothstep(.1, .5, sin(y * 1.05 + 1) * .5 + .5); return half4(c.rgb, 1) * a * c.a;
                }
                if (kind == 12) return half4(c.rgb, 1) * Cover(length(p) - .9) * c.a;                                                                        // dot
                return half4(1, 0, 1, 1) * .5;
            }
            ENDHLSL
        }
    }
}

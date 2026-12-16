// The stuffed patchwork everything is played on. One quad per room; the level's shape comes from a distance texture.
Shader "Hills/Terrain"
{
    Properties
    {
        _Sdf ("Distance to the surface, in tiles, positive inside", 2D) = "black" {}
        _Sdf2 ("The same before the last change", 2D) = "black" {}
        _State ("Per tile: awake, satin, goosebump, shade", 2D) = "black" {}
        _Shape ("Normal xy, height, thread", 2D) = "bump" {}
        _Patch ("Patch id, print, occlusion, seam", 2D) = "gray" {}
        _SdfRect ("What the distance covers: origin xy, 1 / size zw", Vector) = (0,0,1,1)
        _StateRect ("What the state covers", Vector) = (0,0,1,1)
        _Numb0 ("Numb0", Vector) = (1,1,1,1) _Numb1 ("Numb1", Vector) = (1,1,1,1) _Numb2 ("Numb2", Vector) = (1,1,1,1) _Wake0 ("Wake0", Vector) = (1,1,1,1) _Wake1 ("Wake1", Vector) = (1,1,1,1) _Wake2 ("Wake2", Vector) = (1,1,1,1)
        _Thread ("Thread", Vector) = (1,1,1,1) _CordNumb ("CordNumb", Vector) = (1,1,1,1) _CordWake ("CordWake", Vector) = (1,1,1,1) _Deep ("Deep", Vector) = (1,1,1,1)
        _Morph ("From the shape before to this one", Float) = 1 _Scale ("Scale", Float) = 1 _Flat ("Without light", Float) = 0 _Soft ("Soft", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent" "RenderType" = "Transparent" }
        Pass
        {
            Blend One OneMinusSrcAlpha ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Hills.hlsl"
            TEXTURE2D(_Sdf); SAMPLER(sampler_Sdf); TEXTURE2D(_Sdf2); SAMPLER(sampler_Sdf2); TEXTURE2D(_State); SAMPLER(sampler_State); TEXTURE2D(_Shape); SAMPLER(sampler_Shape); TEXTURE2D(_Patch); SAMPLER(sampler_Patch);
            CBUFFER_START(UnityPerMaterial)
                float4 _SdfRect, _StateRect, _Patch_TexelSize, _Numb0, _Numb1, _Numb2, _Wake0, _Wake1, _Wake2, _Thread, _CordNumb, _CordWake, _Deep; float _Morph, _Scale, _Flat, _Soft;
            CBUFFER_END
            struct A { float3 p : POSITION; };
            struct V { float4 p : SV_POSITION; float2 w : TEXCOORD0; };
            V vert(A i) { V o; float3 w = TransformObjectToWorld(i.p); o.p = TransformWorldToHClip(w); o.w = w.xy; return o; }

            float Dist(float2 u) { float a = SAMPLE_TEXTURE2D_LOD(_Sdf, sampler_Sdf, u, 0).r; if (_Morph < 1) a = lerp(SAMPLE_TEXTURE2D_LOD(_Sdf2, sampler_Sdf2, u, 0).r, a, _Morph); return a; }
            half3 Pick(float r, half3 a, half3 b, half3 c) { return r < .42 ? a : r < .76 ? b : c; }

            half4 frag(V i) : SV_Target
            {
                float2 w = i.w, su = (w - _SdfRect.xy) * _SdfRect.zw; float e = 1.6 / 8;
                float d = Dist(su);
                float px = max(fwidth(w.x), 1e-4);
                // a soft shadow on the air right next to the cloth keeps the playable shape readable on any background
                float shade = saturate(1 + d / .55); shade = shade * shade * .42;
                if (d < -.6) return 0;
                float2 g = float2(Dist(su + float2(e, 0) * _SdfRect.zw) - Dist(su - float2(e, 0) * _SdfRect.zw), Dist(su + float2(0, e) * _SdfRect.zw) - Dist(su - float2(0, e) * _SdfRect.zw)) / (2 * e);
                float2 outward = -g / max(length(g), .35);
                float2 sw = (w - _StateRect.xy) * _StateRect.zw, so = _StateRect.zw * .55; half4 st = (SAMPLE_TEXTURE2D(_State, sampler_State, sw + so * float2(1, .4)) + SAMPLE_TEXTURE2D(_State, sampler_State, sw + so * float2(-.4, 1)) + SAMPLE_TEXTURE2D(_State, sampler_State, sw + so * float2(-1, -.4)) + SAMPLE_TEXTURE2D(_State, sampler_State, sw + so * float2(.4, -1))) * .25;
                float2 uv = w * _Scale; half4 sh = SAMPLE_TEXTURE2D(_Shape, sampler_Shape, uv), pa = SAMPLE_TEXTURE2D(_Patch, sampler_Patch, uv);
                float satin = smoothstep(.4, .6, st.g), id = 0, r3 = 0, wake = 0; half3 col = 0; float4 near4, part; Nearest(TEXTURE2D_ARGS(_Patch, sampler_PointRepeat), _Patch_TexelSize, uv, near4, part);

                // awake or numb, patch by patch: each square of cloth makes up its own mind
                for (int k = 0; k < 4; k++)
                {
                    float me = near4[k], a1 = frac(me * 7.31 + .13), a2 = frac(me * 13.7 + .57), a3 = frac(me * 29.3), up1 = lerp(smoothstep(.12 + a2 * .5, .3 + a2 * .5, st.r), smoothstep(.04, .8, st.r + (sh.b - .5) * .3 * step(.02, st.r)), _Soft);
                    half3 q = lerp(Pick(a1, _Numb0.rgb, _Numb1.rgb, _Numb2.rgb), Pick(a1, _Wake0.rgb, _Wake1.rgb, _Wake2.rgb), up1) * (.86 + .3 * a3), ink = a2 < .5 ? q * .66 : lerp(q, half3(1, .96, .88), lerp(.22, .5, up1));
                    q = lerp(q, ink, pa.g * .75); q = lerp(q, lerp(half3(.45, .52, .78), half3(1, .82, .62), up1) * (.9 + .1 * a3), satin); col += q * part[k]; id += me * part[k]; r3 += a3 * part[k]; wake += up1 * part[k];
                }

                // stuffing: the surface falls away towards the edge
                float edge = max(0, d - .17), puff = exp(-edge * 1.9);
                float3 n = float3((sh.rg * 2 - 1) * lerp(1.15, .25, satin) + outward * puff * 1.05, 1); n = normalize(n);
                float cord = saturate(1 - abs(d - .09) / .09);
                float lit = saturate(dot(n, _SunDir.xyz)), up = n.y * .5 + .5;
                half3 light = lerp(_GroundCol.rgb, _SkyCol.rgb, up) + _SunCol.rgb * (lit * lit * .55 + lit * .6);
                float2 to = _Oi.xy - w; float od = length(to), glow = saturate(1 - od / _Oi.z); glow *= glow; float3 ol = normalize(float3(to, .9));
                light += half3(1.0, .78, .46) * glow * _Oi.w * (.35 + saturate(dot(n, ol)));
                light *= lerp(.5, 1, pa.b);
                // far from any edge the cloth goes quiet, so that the eye stays on the level
                float deep = saturate((d - 1.1) / 4.5); col = lerp(col, _Deep.rgb * (.8 + .4 * r3), deep * .62 * (1 - wake * .5)); light *= lerp(1, .72, deep);
                half3 c = col * light;
                c += satin * pow(saturate(dot(n, normalize(_SunDir.xyz + float3(0, 0, 1)))), 24) * .55 * _SunCol.rgb;

                // thread: cream by day, and light leaks out of it where the giant is awake
                half3 thread = _Thread.rgb * (light * .8 + .1); float leak = wake * (.55 + .45 * sin(_Clock * 2.6 - w.x * .35 + id * 6.3)); thread += half3(1.0, .62, .24) * leak * 1.5;
                c = lerp(c, thread, sh.a * lerp(.5, .95, wake) * (1 - deep * .6) * (1 - satin));
                c += half3(1.0, .5, .16) * pa.r * wake * .34 * (1 - deep * .5);
                // goosebumps have a blush of their own
                c = lerp(c, c * half3(1.12, .98, .98) + .02, st.b);

                // piping along the edge: a twisted cord
                float tw = sin((w.x * g.y - w.y * g.x + (w.x + w.y) * .0) * 15 + (d - .09) * 22); float3 cn = normalize(float3(outward * ((.09 - d) / .09), .75));
                half3 cc = lerp(_CordNumb.rgb, _CordWake.rgb, wake) * (.82 + .18 * tw) * (lerp(_GroundCol.rgb, _SkyCol.rgb, cn.y * .5 + .5) + _SunCol.rgb * saturate(dot(cn, _SunDir.xyz)) * 1.15 + half3(1, .78, .46) * glow * _Oi.w * .6);
                float inCord = smoothstep(.185 + px, .185 - px, d); c = lerp(c, c * .62, smoothstep(.34, .18, d) * (1 - inCord)); c = lerp(c, cc, inCord);
                c = lerp(c, col, _Flat);
                float a = smoothstep(-px * .75, px * .75, d);
                return half4(c * a, lerp(shade, 1, a));
            }
            ENDHLSL
        }
    }
}

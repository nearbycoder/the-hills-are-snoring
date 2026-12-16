// Hanging quilt: in front of a way that is still closed, and, very large, coming down over the whole countryside.
Shader "Hills/Veil"
{
    Properties
    {
        _Shape ("Normal xy, height, thread", 2D) = "bump" {} _Patch ("Patch id, print, occlusion, seam", 2D) = "gray" {}
        _Box ("Lower left corner and size, in tiles", Vector) = (0,0,1,1) _C0 ("Cloth", Vector) = (1,1,1,1) _C1 ("Cloth", Vector) = (1,1,1,1) _C2 ("Cloth", Vector) = (1,1,1,1) _Cord ("Cord", Vector) = (1,1,1,1)
        _Lift ("Lift", Float) = 0 _Scale ("Scale", Float) = 1 _Fold ("Fold", Float) = 1 _Sway ("Sway", Float) = 0 _Lamp ("Lamp", Float) = 0
    }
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
            TEXTURE2D(_Shape); SAMPLER(sampler_Shape); TEXTURE2D(_Patch); SAMPLER(sampler_Patch);
            CBUFFER_START(UnityPerMaterial)
                float4 _Patch_TexelSize, _Box, _C0, _C1, _C2, _Cord; float _Lift, _Scale, _Fold, _Sway, _Lamp;
            CBUFFER_END
            struct A { float3 p : POSITION; float2 uv : TEXCOORD0; };
            struct V { float4 p : SV_POSITION; float2 w : TEXCOORD0; };
            V vert(A i) { V o; float3 w = TransformObjectToWorld(i.p); o.p = TransformWorldToHClip(w); o.w = w.xy; return o; }
            half4 frag(V i) : SV_Target
            {
                float2 q = i.w - _Box.xy; float H = _Box.w, f = _Fold; float hang = saturate(1 - q.y / H);
                float wave = sin(q.x * 6.2832 / f + sin(_Clock * 1.3 + q.x) * _Sway) , wide = sin(q.x * 2.1 / f + 1.7);
                float hem = _Lift * (H + .6) - .05 + (wave * .10 + wide * .16) * f * .55 + sin(_Clock * 1.9 + q.x * .8) * _Sway * .1;
                float d = q.y - hem, px = max(fwidth(q.y), 1e-4); float a = saturate(d / px + .5);
                float shade = saturate(1 + d / (.5 * f + .25)); shade = shade * shade * .5; if (d < -2 * f - .5) return 0;
                float2 uv = float2(q.x + wave * .12 * f * hang, q.y - _Lift * H) * _Scale + _Box.xy * .013; half4 sh = SAMPLE_TEXTURE2D(_Shape, sampler_Shape, uv), pa = SAMPLE_TEXTURE2D(_Patch, sampler_Patch, uv);
                half3 col = 0; float4 near4, part; Nearest(TEXTURE2D_ARGS(_Patch, sampler_PointRepeat), _Patch_TexelSize, uv, near4, part);
                for (int k = 0; k < 4; k++) { float me = near4[k], r1 = frac(me * 7.31 + .13), r2 = frac(me * 13.7 + .57), r3 = frac(me * 29.3); half3 one = (r1 < .4 ? _C0.rgb : r1 < .74 ? _C1.rgb : _C2.rgb) * (.84 + .34 * r3), ink = r2 < .5 ? one * .64 : lerp(one, half3(1, .95, .86), .34); col += lerp(one, ink, pa.g * .75) * part[k]; }
                float3 n = normalize(float3((sh.rg * 2 - 1) * 1.1 + float2(-cos(q.x * 6.2832 / f) * lerp(.35, 1.0, hang) - cos(q.x * 2.1 / f + 1.7) * .25, 0), 1));
                float lit = saturate(dot(n, _SunDir.xyz)); half3 light = lerp(_GroundCol.rgb, _SkyCol.rgb, n.y * .5 + .5) + _SunCol.rgb * (lit * lit * .55 + lit * .6); light *= lerp(.5, 1, pa.b);
                half3 c = col * light + col * _Lamp * half3(1, .62, .3); c = lerp(c, half3(1, .92, .8) * (light * .75 + .1), sh.a * .6);
                float cord = saturate(1 - abs(d - .11) / .11); float tw = sin(q.x * 22 + d * 26); half3 cc = _Cord.rgb * (.8 + .2 * tw) * (light * .9 + .15); c = lerp(c * lerp(1, .6, smoothstep(.5, .2, d)), cc, smoothstep(.0, .3, cord));
                return half4(c * a, lerp(shade, 1, a) * (d < 0 ? saturate((d + 2 * f + .5) * 4) : 1));
            }
            ENDHLSL
        }
    }
}

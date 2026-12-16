// The evening behind everything: gradient, stars, haze around the moon.
Shader "Hills/Sky"
{
    Properties
    {
        _Top ("Above", Vector) = (0,0,0,1) _Mid ("Between", Vector) = (0,0,0,1) _Low ("At the horizon", Vector) = (0,0,0,1) _Moon ("Where the moon is xy, its size z", Vector) = (0,0,3,1) _MoonCol ("Its light", Vector) = (1,1,1,1)
        _Stars ("Stars", Float) = 0 _Horizon ("Horizon", Float) = .28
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
            CBUFFER_START(UnityPerMaterial)
                float4 _Top, _Mid, _Low, _Moon, _MoonCol; float _Stars, _Horizon;
            CBUFFER_END
            struct A { float3 p : POSITION; float2 uv : TEXCOORD0; };
            struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; float2 w : TEXCOORD1; };
            V vert(A i) { V o; float3 w = TransformObjectToWorld(i.p); o.p = TransformWorldToHClip(w); o.uv = i.uv; o.w = w.xy; return o; }
            half4 frag(V i) : SV_Target
            {
                float y = i.uv.y, h = _Horizon; float wob = (Fbm(i.uv * float2(3, 6) + _Clock * .004) - .5) * .1; float t = saturate((y + wob - h) / (1 - h));
                half3 c = lerp(_Low.rgb, _Mid.rgb, smoothstep(0, .48, t)); c = lerp(c, _Top.rgb, smoothstep(.3, 1, t)); c = lerp(c, _Low.rgb * 1.12, smoothstep(h + .1, h - .25, y) * .6);
                // long brush strokes of thin cloud near the horizon
                float st = Fbm(float2(i.uv.x * 2.2 + _Clock * .003, y * 17)); c = lerp(c, lerp(_Low.rgb, half3(1, .86, .74), .35), smoothstep(.52, .78, st) * (1 - t) * .4 * smoothstep(0, .2, t));
                // stars, few and quiet
                float2 sp = i.uv * float2(64, 36), id = floor(sp); float2 o = Hash2(id) * .7 + .15; float s = Hash1(id + 3.1); float tw = .6 + .4 * sin(_Clock * (1 + s * 2) + s * 40);
                float star = smoothstep(.085, 0, length(frac(sp) - o)) * step(.86, s) * tw; c += half3(1, .95, .85) * star * _Stars * smoothstep(.25, .9, t);
                float2 m = (i.w - _Moon.xy) / _Moon.z; float r = length(m); c += _MoonCol.rgb * (.32 * exp(-r * 1.1) + .16 * exp(-r * .35)) * _Moon.w;
                return half4(c, 1);
            }
            ENDHLSL
        }
    }
}

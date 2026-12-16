// A painted layer of the diorama with a numb and an awake version. Waking sweeps across it from the toes.
Shader "Hills/Layer"
{
    Properties
    {
        _Numb ("Numb", 2D) = "black" {} _Awake ("Awake", 2D) = "black" {}
        _Haze ("Air in front of it, w how much", Vector) = (0,0,0,0) _Tint ("Tint", Vector) = (1,1,1,1) _Wake ("Front 0..1 along the layer, softness, noise, glow", Vector) = (-1,.1,.25,.25) _St ("Scale and offset of the picture", Vector) = (1,1,0,0)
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
            TEXTURE2D(_Numb); SAMPLER(sampler_Numb); TEXTURE2D(_Awake); SAMPLER(sampler_Awake);
            CBUFFER_START(UnityPerMaterial)
                float4 _Haze, _Tint, _Wake, _St;
            CBUFFER_END
            struct A { float3 p : POSITION; float2 uv : TEXCOORD0; };
            struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; float2 q : TEXCOORD1; };
            V vert(A i) { V o; o.p = TransformObjectToHClip(i.p); o.uv = i.uv * _St.xy + _St.zw; o.q = i.uv; return o; }
            half4 frag(V i) : SV_Target
            {
                float2 uv = float2(i.uv.x, clamp(i.uv.y, .008, .996)); float under = saturate(-i.uv.y * 2.2); half4 a = SAMPLE_TEXTURE2D(_Numb, sampler_Numb, uv), b = SAMPLE_TEXTURE2D(_Awake, sampler_Awake, uv);
                float2 at = i.uv * float2(13, 4); at += float2(Noise(at * 1.7 + 5.3), Noise(at * 1.7 + 19.1)) * 1.1; /* warped, or the squares of the noise would show */ float n = (Noise(at) * .62 + Noise(at * 2.3 + 8.7) * .27 + Noise(at * 5.1 + 3.1) * .11) * _Wake.z; float k = smoothstep(_Wake.x + _Wake.y, _Wake.x - _Wake.y, i.q.x + n - _Wake.z * .5);
                half4 c = lerp(a, b, k); c.rgb *= 1 + k * _Wake.w; c.rgb = lerp(c.rgb, _Haze.rgb, _Haze.a) * _Tint.rgb * (1 - under * .55); c.a *= _Tint.a; return half4(c.rgb * c.a, c.a);
            }
            ENDHLSL
        }
    }
}

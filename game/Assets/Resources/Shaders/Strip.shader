// Ribbons: a strip of satin that gives a little where somebody lands on it.
Shader "Hills/Strip"
{
    Properties { _MainTex ("Ribbon", 2D) = "white" {} _Grade ("Tint", Color) = (1,1,1,1) _Dip ("Where somebody stands xy, how deep z", Vector) = (0,0,0,0) }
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
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            CBUFFER_START(UnityPerMaterial)
                half4 _Grade; float4 _Dip;
            CBUFFER_END
            struct A { float3 p : POSITION; float2 uv : TEXCOORD0; half4 c : COLOR; };
            struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; half4 c : COLOR; float2 w : TEXCOORD1; };
            V vert(A i)
            {
                V o; float3 w = TransformObjectToWorld(i.p); float d = abs(w.x - _Dip.x); if (abs(w.y - _Dip.y) < 1.2) w.y -= _Dip.z * exp(-d * d * .7) * i.c.a; w.y += sin(_Clock * 1.6 + w.x * .9) * .018 * i.c.a;
                o.p = TransformWorldToHClip(w); o.w = w.xy; o.uv = i.uv; o.c = i.c; return o;
            }
            // the lace itself: nothing above, below or beyond the ends of the strip, which lie .06 tiles inside of the mesh
            half Lace(float2 uv, float2 ends) { float2 k = saturate((ends - .06) * 50); return SAMPLE_TEXTURE2D_LOD(_MainTex, sampler_MainTex, uv, 0).a * step(0, uv.y) * step(uv.y, 1) * k.x * k.y; }
            half4 frag(V i) : SV_Target
            {
                half4 t = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv); t.rgb = lerp(1, t.rgb, .72); t.a = Lace(i.uv, i.c.rg); half rim = t.a; [unroll] for (int k = 0; k < 8; k++) { float2 q; sincos(k * .7854, q.y, q.x); q *= .042; rim = max(rim, Lace(i.uv + q / float2(4, .52), i.c.rg + float2(q.x, -q.x))); }
                float glow = saturate(1 - length(_Oi.xy - i.w) / max(_Oi.z, .01)); half sheen = pow(saturate(.5 + .5 * sin(i.w.x * 1.1 + _Clock * .5 + i.uv.y * 2)), 8) * .22;
                half3 c = t.rgb * _Grade.rgb * (1 + sheen + half3(1, .78, .46) * glow * glow * _Oi.w * .7); rim = (rim - t.a) * .9; return half4(c * t.a + half3(.020, .012, .062) * rim, t.a + rim);
            }
            ENDHLSL
        }
    }
}

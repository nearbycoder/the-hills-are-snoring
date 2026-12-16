// Puts a picture of the world to sleep: out of focus, darker, less colour. Two passes, the second one also takes the light away.
Shader "Hills/Sleep"
{
    Properties { _MainTex ("Picture", 2D) = "black" {} }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" }
        Cull Off ZWrite Off ZTest Always
        HLSLINCLUDE
        #include "Hills.hlsl"
        #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
        TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex); float4 _MainTex_TexelSize;
        struct A { float3 p : POSITION; float2 uv : TEXCOORD0; };
        struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; };
        V vert(A i)
        {   // every row goes to the same row, whatever the graphics interface calls up and down
            V o; o.uv = i.uv; float2 q = i.uv * 2 - 1;
            #if UNITY_UV_STARTS_AT_TOP
            q.y = -q.y;
            #endif
            o.p = float4(q, .5, 1); return o;
        }
        half3 Soft(float2 uv, float2 d)
        {
            half3 c = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, uv).rgb * .2270270270;
            c += (SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, uv + d * 1.3846153846).rgb + SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, uv - d * 1.3846153846).rgb) * .3162162162;
            c += (SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, uv + d * 3.2307692308).rgb + SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, uv - d * 3.2307692308).rgb) * .0702702703;
            return c;
        }
        ENDHLSL
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            half4 frag(V i) : SV_Target { return half4(Soft(i.uv, float2(_MainTex_TexelSize.x * 1.15, 0)), 1); }
            ENDHLSL
        }
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            half4 frag(V i) : SV_Target { return half4(Soft(i.uv, float2(0, _MainTex_TexelSize.y * 1.15)), 1); }
            ENDHLSL
        }
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            half4 frag(V i) : SV_Target { half3 c = LinearToSRGB(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).rgb); half g = dot(c, half3(.30, .59, .11)); c = lerp(g.xxx, c, .62) * half3(.36, .33, .48) + half3(.028, .018, .066); return half4(SRGBToLinear(c), 1); }
            ENDHLSL
        }
    }
}

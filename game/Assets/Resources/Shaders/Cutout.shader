// Photographs from a sheet on a mesh that is filled every frame. Colours above one make them glow, the light that Oi carries warms them.
Shader "Hills/Cutout"
{
    Properties { _MainTex ("Sheet", 2D) = "white" {} }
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
            struct A { float3 p : POSITION; half4 c : COLOR; float2 uv : TEXCOORD0; };
            struct V { float4 p : SV_POSITION; half4 c : COLOR; float2 uv : TEXCOORD0; };
            V vert(A i) { V o; o.p = TransformWorldToHClip(i.p); o.c = i.c; o.uv = i.uv; return o; }
            half4 frag(V i) : SV_Target { half4 t = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv); float a = t.a * i.c.a; return half4(t.rgb * i.c.rgb * a, a); }
            ENDHLSL
        }
    }
}

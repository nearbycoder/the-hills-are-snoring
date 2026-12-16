// A photographed object on a SpriteRenderer: tint and a little of the light that Oi carries.
Shader "Hills/Prop"
{
    Properties { _MainTex ("Sprite", 2D) = "white" {} [HideInInspector] _Color ("Tint", Color) = (1,1,1,1) }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent" "RenderType" = "Transparent" }
        Pass
        {
            Blend One OneMinusSrcAlpha ZWrite Off ZTest Always Cull Off
            HLSLPROGRAM
            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/Core2D.hlsl"
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex); float4 _Oi;
            CBUFFER_START(UnityPerMaterial)
                half4 _Color;
            CBUFFER_END
            struct A { float3 p : POSITION; float2 uv : TEXCOORD0; half4 c : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; half4 c : COLOR; float2 w : TEXCOORD1; UNITY_VERTEX_OUTPUT_STEREO };
            V vert(A i)
            {
                V o = (V)0; UNITY_SETUP_INSTANCE_ID(i); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o); SetUpSpriteInstanceProperties();
                float3 w = TransformObjectToWorld(UnityFlipSprite(i.p, unity_SpriteProps.xy)); o.p = TransformWorldToHClip(w); o.w = w.xy; o.uv = i.uv; o.c = i.c * _Color * unity_SpriteColor; return o;
            }
            half4 frag(V i) : SV_Target
            {
                half4 t = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv); float glow = saturate(1 - length(_Oi.xy - i.w) / max(_Oi.z, .01));
                half3 c = t.rgb * i.c.rgb * (1 + half3(1, .78, .46) * glow * glow * _Oi.w * .8); float a = t.a * i.c.a; return half4(c * a, a);
            }
            ENDHLSL
        }
    }
}

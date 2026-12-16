// Two eyelids, seen from inside. _Close 0 = wide open, 1 = shut.
Shader "Hills/Lids"
{
    Properties { _Close ("Shut", Float) = 0 _Aspect ("Aspect", Float) = 1.78 _Tint ("Skin", Vector) = (.1,.05,.1,1) }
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
                float4 _Tint; float _Close, _Aspect;
            CBUFFER_END
            struct A { float3 p : POSITION; float2 uv : TEXCOORD0; };
            struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; };
            V vert(A i) { V o; o.p = TransformObjectToHClip(i.p); o.uv = i.uv; return o; }
            half4 frag(V i) : SV_Target
            {
                float2 q = float2((i.uv.x * 2 - 1) * _Aspect, i.uv.y * 2 - 1); float open = 1 - _Close; float bow = 1 - q.x * q.x * .16;
                float up = lerp(-.18 * bow + (bow - 1) * .5, 1.75, open), dn = lerp(-.162 * bow - (bow - 1) * .2, -1.35, open); float px = fwidth(q.y);       // bent where they meet, and right out of the picture when they are open, however wide it is
                // lashes hang from the upper lid
                float ax = q.x * 5.5 + (q.y - up) * q.x * .9, id = floor(ax), f = frac(ax) - .5; float len = .20 + .10 * Hash1(float2(id, 2)); float l = (up - q.y) / len; float bend = f + l * l * .25 * sign(q.x); float lash = saturate((.16 * (1 - l) - abs(bend)) / fwidth(ax)) * step(0, l) * step(l, 1);
                float a = max(max(saturate((q.y - up) / px + .5), saturate((dn - q.y) / px + .5)), lash); float edge = min(abs(q.y - up), abs(q.y - dn)); half3 c = lerp(_Tint.rgb, _Tint.rgb * 2.6 + half3(.10, .03, .02), exp(-edge * 7) * .6); c = lerp(c, half3(.05, .03, .09), lash * step(q.y, up));
                float soft = saturate(exp(-max(0, min(up - q.y, q.y - dn)) * 3.2)) * _Close * .8; a = saturate(a); return half4(c * a, max(a, soft));
            }
            ENDHLSL
        }
    }
}

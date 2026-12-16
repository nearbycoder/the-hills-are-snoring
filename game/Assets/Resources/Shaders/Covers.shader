// Under the quilt: lamplight through coloured cloth, held up here and there by the crowd, and soft hills of somebody sleeping.
Shader "Hills/Covers"
{
    Properties
    {
        _Shape ("", 2D) = "bump" {} _Patch ("", 2D) = "gray" {} _Folds ("", 2D) = "bump" {} _Stripes ("", 2D) = "gray" {}
        _C0 ("Cloth", Vector) = (1,1,1,1) _C1 ("Cloth", Vector) = (1,1,1,1) _C2 ("Cloth", Vector) = (1,1,1,1) _Skin0 ("Flannel", Vector) = (1,1,1,1) _Skin1 ("Flannel", Vector) = (1,1,1,1) _Haze ("Air", Vector) = (0,0,0,0)
        _Eye ("Camera xy, half its size zw", Vector) = (0,0,10,6) _Street ("Height of the street", Float) = 0 _Lamp ("Lamp", Float) = 1 _Breath ("Breath", Float) = 0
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
            TEXTURE2D(_Shape); SAMPLER(sampler_Shape); TEXTURE2D(_Patch); SAMPLER(sampler_Patch); TEXTURE2D(_Folds); SAMPLER(sampler_Folds); TEXTURE2D(_Stripes); SAMPLER(sampler_Stripes);
            CBUFFER_START(UnityPerMaterial)
                float4 _Patch_TexelSize, _C0, _C1, _C2, _Skin0, _Skin1, _Haze, _Eye; float _Street, _Lamp, _Breath;
            CBUFFER_END
            struct A { float3 p : POSITION; };
            struct V { float4 p : SV_POSITION; float2 w : TEXCOORD0; };
            V vert(A i) { V o; float3 w = TransformObjectToWorld(i.p); o.p = TransformWorldToHClip(w); o.w = w.xy; return o; }

            // a row of rounded hills, as far away as `depth` says
            half4 Mound(float2 w, float depth, float seed, float base, float high, half3 a, half3 b, float2 lamp)
            {
                float x = w.x - _Eye.x * depth; float s = seed * 17.3, y = _Street + base + (_Eye.y - _Street) * depth * .8;
                float h = (sin(x * .113 + s) * .5 + sin(x * .071 + s * 2.1) * .6 + sin(x * .29 + s * 1.3) * .16 + .9) * high + _Breath * .10 * (1 - depth); float dh = (cos(x * .113 + s) * .0565 + cos(x * .071 + s * 2.1) * .0426 + cos(x * .29 + s * 1.3) * .0464) * high;
                float d = (y + h - w.y) / sqrt(1 + dh * dh); float px = max(fwidth(w.y), 1e-4); float in01 = saturate(d / px + .5); if (in01 <= 0) return 0;
                float2 uv = float2(x, w.y - h * .6) / lerp(40, 26, depth) + seed; half4 sh = SAMPLE_TEXTURE2D(_Folds, sampler_Folds, uv), st = SAMPLE_TEXTURE2D(_Stripes, sampler_Stripes, uv); float dark = 1 - smoothstep(.56, .78, st.a), white = smoothstep(.84, .97, st.a);     // pyjamas
                float round = exp(-max(d, 0) * .42); float3 n = normalize(float3(-dh * 1.4 + (sh.r * 2 - 1) * .55, .35 + round * 1.3 + (sh.g * 2 - 1) * .55, .9));
                float3 l = normalize(float3(lamp - float2(w.x, y + h), 5)); float k = saturate(dot(n, l)); float fall = 1 / (1 + dot(lamp - float2(w.x, y + h * .5), lamp - float2(w.x, y + h * .5)) * .0028);
                half3 c = lerp(a, b, saturate(round * .9 + k * .3)) * (1 - dark * .34) + white * .10 * b; c *= (half3(.36, .34, .40) + k * .95 * fall * half3(1.12, .95, .84) + round * .28) * lerp(.72, 1, st.b); c = lerp(c, _Haze.rgb, depth * .34); return half4(c, in01);
            }

            half4 frag(V i) : SV_Target
            {
                float2 w = i.w, c0 = w - _Eye.xy; float depth = .86; float2 q = float2(w.x - _Eye.x * depth, w.y - (_Eye.y - _Street) * depth * .8 - _Street);     // where we are on the quilt
                float2 lamp = float2(_Eye.x + _Eye.z * .34 - _Eye.x * .06 + sin(_Clock * .21) * .6 + frac(_Eye.x * .004) * 0, _Street + 6.5 + (_Eye.y - _Street) * .72);
                // tent poles every 17 tiles; between them the cloth sags and folds run from pole to pole
                float span = 17, cell = floor(q.x / span), u = q.x / span - cell, mix01 = smoothstep(.15, .85, u); float2 bend = 0; float fold = 0, bright = 0;
                for (int k = 0; k < 2; k++)
                {
                    float id = cell + k, h = Hash1(float2(id, 3.1)); float2 to = float2((u - k) * span, q.y - 15.5 - h * 2.4); float ang = atan2(to.x, -to.y), far = length(to), part = k == 0 ? 1 - mix01 : mix01;
                    float f = sin(ang * 17 + sin(far * .33 + id * 2) * .8) * .55 + sin(ang * 29 + id * 4) * .28; f *= smoothstep(1.2, 7, far) * exp(-far * .03); fold += f * part; bend += float2(f * .34, f * .12 - exp(-dot(to, to) * .02) * 1.1) * part; bright += cos(ang * 17) * .5 * part;
                }
                float sway = sin(_Clock * .42 + q.x * .13) * .12 + _Breath * .05; float2 uv = (q + bend + float2(0, sway)) / 58 + .21;
                half4 sh = SAMPLE_TEXTURE2D(_Shape, sampler_Shape, uv), pa = SAMPLE_TEXTURE2D(_Patch, sampler_Patch, uv); half3 col = 0; float4 near4, part; Nearest(TEXTURE2D_ARGS(_Patch, sampler_PointRepeat), _Patch_TexelSize, uv, near4, part);
                for (int j = 0; j < 4; j++) { float me = near4[j], r1 = frac(me * 7.31 + .13), r2 = frac(me * 13.7 + .57), r3 = frac(me * 29.3); half3 one = (r1 < .4 ? _C0.rgb : r1 < .74 ? _C1.rgb : _C2.rgb) * (.72 + .5 * r3), ink = r2 < .5 ? one * .6 : lerp(one, half3(1, .93, .8), .4); col += lerp(one, ink, pa.g * .7) * part[j]; }
                float2 dl = lamp - w; float near = 1 / (1 + dot(dl, dl) * .0095), glow = 1 / (1 + dot(dl, dl) * .09);
                float3 n = normalize(float3((sh.rg * 2 - 1) * .8 + float2(bright, 0), 1)); float graze = saturate(dot(n, normalize(float3(dl, 7))));
                half3 light = half3(1.0, .70, .42) * near * (1.15 + .5 * fold) * (.55 + graze * .75) * _Lamp + half3(.26, .16, .34) * (.5 + .3 * fold);
                half3 c = col * light * lerp(.42, 1, pa.b) + half3(1, .66, .32) * (glow * .5 + near * .05) * _Lamp; c += sh.a * half3(1, .72, .42) * near * .55 * _Lamp; c += pa.r * pa.r * half3(1, .6, .3) * near * .10;     // light in the stitches
                // where the sleeper lies
                half4 m = Mound(w, .80, 1.7, 1.5, 3.4, _Skin0.rgb * .72, _Skin1.rgb * .8, lamp); c = lerp(c, m.rgb, m.a); m = Mound(w, .62, 4.2, -2.2, 3.0, _Skin0.rgb, _Skin1.rgb, lamp); c = lerp(c, m.rgb, m.a); m = Mound(w, .44, 8.9, -5.6, 2.6, _Skin0.rgb * .8, _Skin1.rgb * .86, lamp); c = lerp(c, m.rgb, m.a);
                // dust in the lamplight
                float2 dp = w * .8 + float2(_Clock * .11, -_Clock * .07), di = floor(dp); float2 o = Hash2(di) * .8 + .1; float dust = smoothstep(.05, 0, length(frac(dp) - o)) * step(.8, Hash1(di + 5.5)); c += half3(1, .8, .5) * dust * near * .9;
                return half4(c, 1);
            }
            ENDHLSL
        }
    }
}

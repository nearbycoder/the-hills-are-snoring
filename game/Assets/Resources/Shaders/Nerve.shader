// A nerve: two plies of luminous yarn, sewn on with a stitch now and then. It frays where one can get in, the loose ends reach for Oi, and sparks show which way it goes.
Shader "Hills/Nerve"
{
    Properties
    {
        _Ply0 ("One ply", Color) = (.2,.8,.7,1) _Ply1 ("The other", Color) = (.8,1,.9,1) _Spark ("Spark", Color) = (1,.8,.4,1) _Stitch ("Thread", Color) = (1,.95,.85,1)
        _Len ("Length in tiles", Float) = 1 _Two ("Leads both ways", Float) = 0 _On ("Awake", Float) = 1 _Hot ("Somebody came through", Float) = 0 _Ride ("How far along somebody is, and how much", Vector) = (0,0,0,0)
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
                half4 _Ply0, _Ply1, _Spark, _Stitch; float4 _Ride; float _Len, _Two, _On, _Hot;
            CBUFFER_END
            struct A { float3 p : POSITION; float4 uv : TEXCOORD0; float4 k : TEXCOORD1; float2 side : TEXCOORD2; };      // uv: along, across (both in tiles), how far out on a loose end 0..1, how thick.  k: root of the loose end xy, its number, 1 = loose end.  side: the direction across
            struct V { float4 p : SV_POSITION; float4 uv : TEXCOORD0; float2 w : TEXCOORD1; float4 k : TEXCOORD2; };
            V vert(A i)
            {
                V o; float3 w = TransformObjectToWorld(i.p); float t = i.uv.z;
                if (i.k.w > .5)
                {
                    float2 to = _Oi.xy - i.k.xy; float l = length(to); float want = saturate(1 - (l - 1) / 4) * _On; float s = _Clock * (2 + frac(i.k.z * .37)) + i.k.z * 2.4;
                    w.xy += (float2(sin(s), cos(s * .83)) * .07 + to / max(l, .4) * want * .3 + (float2(sin(s * 7), cos(s * 6.1))) * .03 * want) * t * t;
                }
                o.p = TransformWorldToHClip(w); o.uv = i.uv; o.w = w.xy; o.k = float4(i.k.zw, i.side); return o;
            }
            half4 frag(V i) : SV_Target
            {
                float x = i.uv.x, y = i.uv.y, half0 = i.uv.w; bool loose = i.k.y > .5;
                float head = _Clock * 8, tail = frac((head - x) / 6) * 6, pulse = exp(-tail * 1.5) + exp(-(6 - tail) * 7); if (_Two > .5) { float t2 = frac((head + x) / 6) * 6; pulse = max(pulse, exp(-t2 * 1.5) + exp(-(6 - t2) * 7)); }
                float ride = exp(-abs(x - _Ride.x) * .8) * _Ride.y; pulse = saturate(pulse) * _On; float hot = saturate(_Hot + ride);
                float R = half0 * (1 + pulse * .22 + ride * .5), over = loose ? 0 : max(0, max(-x, x - _Len)); if (loose) R *= lerp(1, .42, i.uv.z) + smoothstep(.80, .93, i.uv.z) * .55;
                float tip = loose ? max(0, i.uv.z - .93) * 1.2 : over, r = length(float2(y, tip)), d = r - R, px = max(fwidth(r), 1e-4);
                float ny = clamp(y / max(R, 1e-3), -1, 1), nz = sqrt(saturate(1 - ny * ny)), twist = x * (loose ? 3.4 : 2.5) + asin(ny) * .42, q = frac(twist) * 2 - 1, w = max(fwidth(x) * 2.5 + fwidth(ny) * .5, 1e-3), odd = step(.5, frac(floor(twist) * .5)), groove = smoothstep(1, .62, abs(q)), side = lerp(odd, 1 - odd, saturate((abs(q) - 1 + 2 * w) / (2 * w)) * .5);
                float2 across = normalize(i.k.zw + 1e-5), along = float2(across.y, -across.x); float3 n = normalize(float3(across * ny * 1.15 + (along + across * .4) * q * .62, nz * .8 + .22));
                half3 light = lerp(_GroundCol.rgb, _SkyCol.rgb, n.y * .5 + .5) + _SunCol.rgb * saturate(dot(n, _SunDir.xyz)) * 1.15; float glow = saturate(1 - length(_Oi.xy - i.w) / max(_Oi.z, .01)); light += half3(1, .78, .46) * glow * glow * _Oi.w * .7;
                half3 yarn = lerp(_Ply0.rgb, _Ply1.rgb, side); yarn = lerp(dot(yarn, half3(.3, .6, .1)) * half3(.62, .6, .78), yarn, _On); float hair = sin((x * 1.4 - ny * 2.2) * (loose ? 22 : 15) + q * 3); half3 c = yarn * light * (.42 + .58 * groove) * (.90 + .10 * hair) * (.66 + .34 * nz);
                c += yarn * (.12 + .4 * hot) * groove * _On + _Spark.rgb * (pulse * 1.3 + hot * 1.4) * (.35 + .65 * nz) * (.45 + .55 * groove);
                // a stitch every now and then holds it down
                float st = loose ? 1 : abs(frac(x / 1.7 + .5) - .5) * 1.7, band = smoothstep(.075 + px, .075 - px, abs(st - .0) ) * step(.5, x) * step(x, _Len - .5); float ds = abs(y) - (half0 + .07); half3 thread = _Stitch.rgb * (light * .8 + .12) * (.8 + .2 * sin(y * 60 + st * 40));
                float body = smoothstep(px, -px, d), sew = band * smoothstep(px, -px, ds); c = lerp(c, thread, sew); body = max(body, sew);
                float rim = smoothstep(px, -px, min(d, loose || band < .5 ? 9 : ds) - .05) * .85, halo = exp(-max(d, 0) * 6) * saturate((.42 - abs(y)) * 6) * (loose ? .10 : .16) * _On;
                half3 air = lerp(_Ply0.rgb, _Spark.rgb, saturate(pulse + hot)) * halo * (1 + 2.6 * pulse + 3.2 * hot);
                float a = max(body, rim); return half4(lerp(half3(.020, .012, .062) * rim, c, body) + air * (1 - body), a);
            }
            ENDHLSL
        }
    }
}

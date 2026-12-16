using System.Collections.Generic;
using System.IO;
using TMPro;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.TextCore.LowLevel;

namespace Hills.EditorTools
{
    /// <summary>Everything about the project that would otherwise be clicked together by hand. Safe to run again at any time.</summary>
    public static class Setup
    {
        public const string Id = "com.nearbycoder.hillsaresnoring",
            Version = "1.0.1";

        [MenuItem("Hills/Set up project")]
        public static void All()
        {
            Player();
            Pipeline();
            Grade();
            Fonts();
            Edge();
            Scene();
            AssetDatabase.SaveAssets();
            Debug.Log("Hills: project set up");
        }

        public static void Player()
        {
            PlayerSettings.companyName = "Nearbycoder";
            PlayerSettings.productName = "The Hills Are Snoring";
            PlayerSettings.bundleVersion = Version;
            foreach (var t in new[] { NamedBuildTarget.Standalone, NamedBuildTarget.Android, NamedBuildTarget.iOS, NamedBuildTarget.WebGL })
            {
                if (t != NamedBuildTarget.WebGL)
                    PlayerSettings.SetApplicationIdentifier(t, Id);
                PlayerSettings.SetManagedStrippingLevel(
                    t,
                    t == NamedBuildTarget.Standalone ? ManagedStrippingLevel.Minimal
                        : t == NamedBuildTarget.WebGL ? ManagedStrippingLevel.High
                        : ManagedStrippingLevel.Medium
                );
            }
            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.runInBackground = true;
            PlayerSettings.defaultScreenWidth = 1600;
            PlayerSettings.defaultScreenHeight = 900;
            PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
            PlayerSettings.resizableWindow = true;
            PlayerSettings.forceSingleInstance = true; // two at once would overwrite each other's night
            PlayerSettings.allowFullscreenSwitch = true;
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.AutoRotation;
            PlayerSettings.allowedAutorotateToPortrait = false;
            PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;
            PlayerSettings.allowedAutorotateToLandscapeLeft = true;
            PlayerSettings.allowedAutorotateToLandscapeRight = true;
            PlayerSettings.SplashScreen.showUnityLogo = false;
            PlayerSettings.SplashScreen.show = false;
            PlayerSettings.SplashScreen.backgroundColor = new Color(.08f, .09f, .2f);
            PlayerSettings.Android.bundleVersionCode = 2;
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64 | AndroidArchitecture.ARMv7;
            var all = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/ProjectSettings.asset")[0]);
            all.FindProperty("appleEnableProMotion").boolValue = true;
            all.ApplyModifiedPropertiesWithoutUndo(); // 120 pictures a second, where the glass can do it
            PlayerSettings.iOS.buildNumber = "2";
            PlayerSettings.iOS.requiresFullScreen = true;
            PlayerSettings.iOS.hideHomeButton = true;
            // GitHub Pages sends no Content-Encoding and no headers for threads. So the files stay packed, the page (tools/web/page) unpacks them itself, and keeps them, too
            PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Gzip;
            PlayerSettings.WebGL.decompressionFallback = false;
            PlayerSettings.WebGL.threadsSupport = false;
            PlayerSettings.WebGL.dataCaching = false;
            PlayerSettings.SetIl2CppCodeGeneration(NamedBuildTarget.WebGL, Il2CppCodeGeneration.OptimizeSize);
            Small();
            PlayerSettings.WebGL.initialMemorySize = 128;
            PlayerSettings.WebGL.exceptionSupport = WebGLExceptionSupport.ExplicitlyThrownExceptionsOnly;
            PlayerSettings.WebGL.nameFilesAsHashes = false;
            PlayerSettings.defaultWebScreenWidth = 1280;
            PlayerSettings.defaultWebScreenHeight = 720;
        }

        /// <summary>The smallest program the compiler for browsers can make. Its settings live in an assembly that only exists where that platform is installed.</summary>
        static void Small()
        {
            foreach (var a in System.AppDomain.CurrentDomain.GetAssemblies())
            {
                var p = a.GetType("UnityEditor.WebGL.UserBuildSettings")?.GetProperty("codeOptimization");
                if (p != null)
                {
                    p.SetValue(null, System.Enum.Parse(p.PropertyType, "DiskSizeLTO"));
                    return;
                }
            }
        }

        /// <summary>The icons for the platform that is about to be built: each has its own idea of a shape. Made by tools/art/ui/kit/icons.py.</summary>
        public static void Icons(BuildTarget target)
        {
            Texture2D T(string n) => AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Icons/" + n + ".png");
            PlayerSettings.SetIcons(NamedBuildTarget.Unknown, new[] { T("icon") }, IconKind.Any);
            var own = T(target == BuildTarget.StandaloneOSX ? "mac" : "windows");
            var many = new Texture2D[PlayerSettings.GetIconSizes(NamedBuildTarget.Standalone, IconKind.Application).Length];
            System.Array.Fill(many, own);
            PlayerSettings.SetIcons(NamedBuildTarget.Standalone, many, IconKind.Application);
            if (target != BuildTarget.Android)
                return;
            foreach (var kind in PlayerSettings.GetSupportedIconKinds(NamedBuildTarget.Android))
            {
                if (kind.ToString().Contains("Banner"))
                    continue;
                var all = PlayerSettings.GetPlatformIcons(NamedBuildTarget.Android, kind);
                foreach (var i in all)
                    if (i.maxLayerCount == 3)
                        i.SetTextures(T("android_back"), T("android_fore"), T("android_one"));
                    else
                        i.SetTextures(T("windows"));
                PlayerSettings.SetPlatformIcons(NamedBuildTarget.Android, kind, all);
            }
        }

        public static void Pipeline()
        {
            foreach (string path in new[] { "Assets/Settings/PC_RPAsset.asset", "Assets/Settings/Mobile_RPAsset.asset" })
            {
                var a = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(path);
                if (a == null)
                    continue;
                var so = new SerializedObject(a);
                void B(string n, bool v)
                {
                    var p = so.FindProperty(n);
                    if (p != null)
                        p.boolValue = v;
                }
                void I(string n, int v)
                {
                    var p = so.FindProperty(n);
                    if (p != null)
                        p.intValue = v;
                }
                void F(string n, float v)
                {
                    var p = so.FindProperty(n);
                    if (p != null)
                        p.floatValue = v;
                }
                B("m_RequireDepthTexture", false);
                B("m_RequireOpaqueTexture", false);
                B("m_SupportsHDR", true);
                I("m_MSAA", 1);
                F("m_RenderScale", 1);
                I("m_MainLightRenderingMode", 0);
                B("m_MainLightShadowsSupported", false);
                I("m_AdditionalLightsRenderingMode", 0);
                B("m_AdditionalLightShadowsSupported", false);
                B("m_SoftShadowsSupported", false);
                B("m_SupportsLightCookies", false);
                B("m_SupportsLightLayers", false);
                B("m_SupportDataDrivenLensFlare", false);
                B("m_SupportScreenSpaceLensFlare", false);
                B("m_MixedLightingSupported", false);
                B("m_EnableLODCrossFade", false);
                B("m_SupportsTerrainHoles", false);
                so.ApplyModifiedPropertiesWithoutUndo();
                EditorUtility.SetDirty(a);
            }
        }

        /// <summary>The effects of the finished picture as a file. The game makes its own copy while it runs, this one is there for the build to see which shaders are needed.</summary>
        public static void Grade()
        {
            const string path = "Assets/Settings/Grade.asset";
            AssetDatabase.DeleteAsset(path);
            var p = Hills.Game.Look.Grade();
            AssetDatabase.CreateAsset(p, path);
            foreach (var c in p.components)
            {
                c.name = c.GetType().Name;
                c.hideFlags = HideFlags.HideInInspector | HideFlags.HideInHierarchy;
                AssetDatabase.AddObjectToAsset(c, p);
            }
            EditorUtility.SetDirty(p);
            AssetDatabase.SaveAssetIfDirty(p);
        }

        public const string Glyphs =
            " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~«»−×∞…“”‘’–—•¡·½°¿©ÄÖÜäöüßéèêàâçñóíáú";

        public static void Fonts()
        {
            Directory.CreateDirectory("Assets/Resources/Fonts");
            Font("Baloo2-ExtraBold", "Baloo", 88, 10, 1024, 1.12f);
            Font("Nunito-Black", "NunitoBlack", 72, 8, 1024);
            TMP_FontAsset L(string n) => AssetDatabase.LoadAssetAtPath<TMP_FontAsset>("Assets/Resources/Fonts/" + n + ".asset");
            var round = L("Baloo");
            round.fallbackFontAssetTable = new List<TMP_FontAsset> { L("NunitoBlack") };
            EditorUtility.SetDirty(round);
        }

        /// <summary>Letters with an edge are made while the game runs (Type.Edge). A build only keeps what some file uses, so here is a file that uses it.</summary>
        public static void Edge()
        {
            const string path = "Assets/Resources/Fonts/Edge.mat";
            AssetDatabase.DeleteAsset(path);
            var m = new Material(AssetDatabase.LoadAssetAtPath<TMP_FontAsset>("Assets/Resources/Fonts/Baloo.asset").material)
            {
                name = "Edge",
            };
            m.EnableKeyword("OUTLINE_ON");
            m.SetTexture(ShaderUtilities.ID_MainTex, null);
            AssetDatabase.CreateAsset(m, path);
        }

        /// <summary>scale: its small letters and capitals are drawn this much larger, so that all typefaces look equally large at the same size.</summary>
        static void Font(string ttf, string name, int size, int pad, int atlas, float scale = 1)
        {
            string path = "Assets/Resources/Fonts/" + name + ".asset";
            var font = AssetDatabase.LoadAssetAtPath<Font>("Assets/Fonts/" + ttf + ".ttf");
            if (font == null)
            {
                Debug.LogError("no font " + ttf);
                return;
            }
            AssetDatabase.DeleteAsset(path);
            var fa = TMP_FontAsset.CreateFontAsset(font, size, pad, GlyphRenderMode.SDFAA, atlas, atlas, AtlasPopulationMode.Dynamic, true);
            fa.TryAddCharacters(Glyphs, out string missing);
            fa.name = name;
            var face = fa.faceInfo;
            face.scale = scale;
            fa.faceInfo = face;
            fa.atlasPopulationMode = AtlasPopulationMode.Static;
            // the pictures and the material have to be in the file before the font is written, otherwise the font forgets them
            var tex = fa.atlasTextures;
            var mat = fa.material;
            AssetDatabase.CreateAsset(fa, path);
            mat.name = name + " Material";
            mat.hideFlags = HideFlags.None;
            for (int i = 0; i < tex.Length; i++)
            {
                tex[i].name = name + " Atlas " + i;
                tex[i].hideFlags = HideFlags.None;
                AssetDatabase.AddObjectToAsset(tex[i], fa);
            }
            AssetDatabase.AddObjectToAsset(mat, fa);
            mat.SetTexture(ShaderUtilities.ID_MainTex, tex[0]);
            fa.atlasTextures = tex;
            fa.material = mat;
            EditorUtility.SetDirty(mat);
            EditorUtility.SetDirty(fa);
            AssetDatabase.SaveAssetIfDirty(fa);
            AssetDatabase.SaveAssets();
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
            var back = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(path);
            if (
                back == null
                || back.material == null
                || back.atlasTextures == null
                || back.atlasTextures.Length == 0
                || back.atlasTextures[0] == null
            )
                Debug.LogError("font " + name + " has lost its pictures");
            fa = back;
            Debug.Log(
                "font "
                    + name
                    + ": "
                    + fa.characterTable.Count
                    + " characters, "
                    + fa.atlasTextures.Length
                    + " atlas, missing '"
                    + missing
                    + "'"
            );
        }

        public static void Scene()
        {
            Directory.CreateDirectory("Assets/Scenes");
            var s = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var go = new GameObject("Game");
            go.AddComponent<Hills.Game.Main>();
            EditorSceneManager.SaveScene(s, "Assets/Scenes/Main.unity");
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene("Assets/Scenes/Main.unity", true) };
        }
    }

    /// <summary>Import settings by folder, so that pictures can be rendered again without touching anything in the editor.</summary>
    public sealed class ArtImport : AssetPostprocessor
    {
        /// <summary>The browser version for phones: tools/build.sh turns this on in its copy of the project.</summary>
        const bool Phones = false;

        public override uint GetVersion() => Phones ? 107u : 7u;

        void OnPreprocessTexture()
        {
            string p = assetPath.Replace('\\', '/');
            if (p.StartsWith("Assets/Icons/"))
            {
                var i = (TextureImporter)assetImporter;
                i.mipmapEnabled = false;
                i.alphaIsTransparency = true;
                i.npotScale = TextureImporterNPOTScale.None;
                i.textureCompression = TextureImporterCompression.Uncompressed;
                return;
            }
            if (!p.StartsWith("Assets/Resources/Art/"))
                return;
            var t = (TextureImporter)assetImporter;
            string name = Path.GetFileNameWithoutExtension(p);
            bool fabric = p.Contains("/fabric/"),
                data = fabric && (name.EndsWith("_shape") || name.EndsWith("_patch"));
            t.textureType = TextureImporterType.Default;
            t.sRGBTexture = !data;
            t.alphaIsTransparency = !data && !p.Contains("_awake") && !p.Contains("_numb");
            t.alphaSource = TextureImporterAlphaSource.FromInput;
            t.wrapMode = fabric || name.StartsWith("hills_") ? TextureWrapMode.Repeat : TextureWrapMode.Clamp;
            t.filterMode = FilterMode.Bilinear;
            t.mipmapEnabled = true;
            t.streamingMipmaps = false;
            t.npotScale = TextureImporterNPOTScale.None;
            t.mipMapBias = data ? -.35f : -.5f;
            t.anisoLevel = 1;
            t.maxTextureSize = 4096;
            t.textureCompression = TextureImporterCompression.CompressedHQ;
            foreach (string platform in new[] { "Android", "iPhone", "WebGL" })
            {
                var s = t.GetPlatformTextureSettings(platform);
                s.overridden = true;
                s.maxTextureSize = data ? 2048 : 4096;
                s.format = data ? TextureImporterFormat.ASTC_5x5 : TextureImporterFormat.ASTC_6x6;
                if (platform == "WebGL")
                {
                    s.format =
                        !Phones ? TextureImporterFormat.DXT5Crunched
                        : name.EndsWith("_patch") ? TextureImporterFormat.ETC2_RGBA8
                        : TextureImporterFormat.ETC2_RGBA8Crunched;
                    s.compressionQuality = 100;
                    if (Phones && !p.Contains("/ui/"))
                        s.maxTextureSize = 2048;
                }
                t.SetPlatformTextureSettings(s);
            }
            var d = t.GetPlatformTextureSettings("Standalone");
            d.overridden = true;
            d.maxTextureSize = 4096;
            d.format = TextureImporterFormat.BC7;
            t.SetPlatformTextureSettings(d);
        }

        void OnPreprocessAudio()
        {
            string p = assetPath.Replace('\\', '/');
            if (!p.StartsWith("Assets/Resources/Audio/"))
                return;
            var a = (AudioImporter)assetImporter;
            bool music = p.Contains("/music/"),
                piece = Path.GetFileName(p).StartsWith("st_");
            a.loadInBackground = music && !piece;
            a.forceToMono = false;
            a.ambisonic = false;
            var s = a.defaultSampleSettings;
            s.preloadAudioData = !music || piece;
            s.loadType = music && !piece ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
            s.compressionFormat = AudioCompressionFormat.Vorbis;
            s.quality = music ? .62f : .8f;
            s.sampleRateSetting = AudioSampleRateSetting.PreserveSampleRate;
            a.defaultSampleSettings = s;
        }
    }
}

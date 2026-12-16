using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.Rendering;

namespace Hills.EditorTools
{
    /// <summary>Players for every platform, from the command line: Unity -batchmode -quit -projectPath game -buildTarget WebGL -executeMethod Hills.EditorTools.Build.Web. HILLS_OUT says where they go.</summary>
    public static class Build
    {
        static string Out(string name)
        {
            string d = System.Environment.GetEnvironmentVariable("HILLS_OUT");
            if (string.IsNullOrEmpty(d))
                d = Path.GetFullPath(Path.Combine(Application.dataPath, "../../build"));
            return Path.Combine(d, name);
        }

        static void Make(BuildTarget target, string name, BuildOptions options = BuildOptions.None)
        {
            string path = Out(name);
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            Setup.Player();
            Setup.Icons(target);
            PlayerSettings.SplashScreen.showUnityLogo = false;
            bool web = target == BuildTarget.WebGL;
            BuildSummary r;
            Mute(web);
            try
            {
                r = BuildPipeline
                    .BuildPlayer(
                        new BuildPlayerOptions
                        {
                            scenes = new[] { "Assets/Scenes/Main.unity" },
                            locationPathName = path,
                            target = target,
                            options = options | BuildOptions.StrictMode,
                        }
                    )
                    .summary;
            }
            finally
            {
                if (web)
                {
                    Mute(false);
                    AssetDatabase.SaveAssets();
                }
            }
            Debug.Log(
                "HILLSBUILD "
                    + name
                    + " "
                    + r.result
                    + " "
                    + (r.totalSize >> 20)
                    + " MB "
                    + r.totalTime.TotalSeconds.ToString("0")
                    + " s, errors "
                    + r.totalErrors
            );
            if (r.result != BuildResult.Succeeded)
                throw new BuildFailedException("build of " + name + " " + r.result);
        }

        /// <summary>The browser version for computers: desktop texture formats. Sound comes from files beside the page, see Deck.cs: tools/build.sh takes it out of its copy of the project.</summary>
        public static void Web()
        {
            EditorUserBuildSettings.webGLBuildSubtarget = WebGLTextureSubtarget.DXT;
            Make(BuildTarget.WebGL, "web");
        }

        /// <summary>The same for phones and tablets, which cannot read desktop textures.</summary>
        public static void WebPhone()
        {
            EditorUserBuildSettings.webGLBuildSubtarget = WebGLTextureSubtarget.ETC2;
            Make(BuildTarget.WebGL, "web-phone");
        }

        /// <summary>Unity's own mixer stays out of the browser version.</summary>
        static void Mute(bool on)
        {
            var m = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/AudioManager.asset")[0]);
            m.FindProperty("m_DisableAudio").boolValue = on;
            m.ApplyModifiedPropertiesWithoutUndo();
        }

        public static void Mac() => Make(BuildTarget.StandaloneOSX, "mac/The Hills Are Snoring.app");

        /// <summary>Direct3D 11 first: every computer that can run the game has it, and it is the one that has been tried out.</summary>
        public static void Windows()
        {
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.StandaloneWindows64, false);
            PlayerSettings.SetGraphicsAPIs(
                BuildTarget.StandaloneWindows64,
                new[] { GraphicsDeviceType.Direct3D11, GraphicsDeviceType.Direct3D12 }
            );
            Make(BuildTarget.StandaloneWindows64, "windows/The Hills Are Snoring.exe");
        }

        public static void Linux() => Make(BuildTarget.StandaloneLinux64, "linux/TheHillsAreSnoring.x86_64");

        /// <summary>Android only takes an update that carries the same signature. HILLS_KEYSTORE, HILLS_KEYSTORE_PASS, HILLS_KEY and HILLS_KEY_PASS name the key; without them the build carries the debug key of this computer and is good for trying out, not for giving away.</summary>
        public static void Android()
        {
            string E(string n) => System.Environment.GetEnvironmentVariable(n) ?? "";
            bool own = E("HILLS_KEYSTORE").Length > 0;
            PlayerSettings.Android.useCustomKeystore = own;
            if (!own)
                Debug.LogWarning("signed with the debug key of this computer");
            else
            {
                PlayerSettings.Android.keystoreName = E("HILLS_KEYSTORE");
                PlayerSettings.Android.keystorePass = E("HILLS_KEYSTORE_PASS");
                PlayerSettings.Android.keyaliasName = E("HILLS_KEY");
                PlayerSettings.Android.keyaliasPass = E("HILLS_KEY_PASS");
            }
            EditorUserBuildSettings.buildAppBundle = false;
            Make(BuildTarget.Android, "android/TheHillsAreSnoring.apk");
        }

        public static void Phone()
        {
            PlayerSettings.iOS.sdkVersion = iOSSdkVersion.DeviceSDK;
            Make(BuildTarget.iOS, "ios");
        }

        public static void Simulator()
        {
            PlayerSettings.iOS.sdkVersion = iOSSdkVersion.SimulatorSDK;
            Make(BuildTarget.iOS, "ios-simulator");
        }
    }
}

#!/bin/zsh
# Downloads for a release out of what tools/build.sh has built: tools/pack.sh [Windows Mac Linux Android Phone Simulator]
# Reads $HILLS_OUT (or build/), writes $HILLS_OUT/release/. The iOS projects are compiled here with Xcode, without a signature: whoever installs the .ipa signs it (AltStore, Sideloadly, Xcode).
set -eu; R=${0:A:h:h}; O=${HILLS_OUT:-$R/build}; D=$O/release; N=The-Hills-Are-Snoring; A="The Hills Are Snoring"; mkdir -p $D
[ $# -eq 0 ] && set -- Windows Mac Linux Android Phone Simulator
# what the player needs to know before the first start, and who made the letters
notes() {
  mkdir -p "$1/licences"; cp $R/tools/release/README.txt "$1/README.txt"; cp $R/tools/release/licences/* "$1/licences/"
}
# compilers write into the files where on this computer they worked: that is nobody's business
forget() { python3 $R/tools/release/forget.py "$1"; }
stage() { T=$O/stage/$1; rm -rf "$O/stage/$1"; mkdir -p "$T"; }
xcode() { # project, sdk, where the derived data goes
  xcodebuild -project "$1/Unity-iPhone.xcodeproj" -scheme Unity-iPhone -configuration Release -sdk $2 -derivedDataPath "$3" \
    CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY= ENABLE_BITCODE=NO -quiet build > "$3.log" 2>&1 || { tail -30 "$3.log"; return 1; }
}
mkdir -p $O/stage; for b in "$@"; do
  t0=$SECONDS
  case $b in
    Windows) stage windows; rsync -a --exclude '*DoNotShip*' --exclude '*DontShipItWithYourGame*' $O/windows/ "$T/$A/"; forget "$T/$A"; notes "$T/$A"; rm -f $D/$N-Windows.zip; (cd $T && zip -qr9 $D/$N-Windows.zip "$A"); f=$N-Windows.zip;;
    Linux) stage linux; rsync -a --exclude '*DoNotShip*' --exclude '*DontShipItWithYourGame*' $O/linux/ "$T/$A/"; forget "$T/$A"; notes "$T/$A"; find "$T/$A" -maxdepth 1 -name '*.x86_64' -exec chmod +x {} +; tar --uid 0 --gid 0 --uname '' --gname '' -czf $D/$N-Linux.tar.gz -C $T "$A"; f=$N-Linux.tar.gz;;
    Mac) stage mac; mkdir -p "$T/$A"; app=$(find $O/mac -maxdepth 1 -name '*.app' | head -1); ditto "$app" "$T/$A/$A.app"; forget "$T/$A/$A.app"; codesign --force --deep -s - "$T/$A/$A.app"; codesign --verify --deep --strict "$T/$A/$A.app"; notes "$T/$A"; rm -f $D/$N-macOS.zip; ditto -c -k --norsrc --keepParent "$T/$A" $D/$N-macOS.zip; f=$N-macOS.zip;;
    Android) apk=$(find $O/android -maxdepth 1 -name '*.apk' | head -1)
      # whoever installs a version with this computer's debug key could never update it
      K=$(ls -d /Applications/Unity/Hub/Editor/*/PlaybackEngines/AndroidPlayer | tail -1); V=$(ls $K/SDK/build-tools/*/apksigner | tail -1)
      JAVA_HOME=$K/OpenJDK $V verify --print-certs "$apk" > $O/stage/apk.txt || { cat $O/stage/apk.txt; exit 1; }; grep -q 'CN=Android Debug' $O/stage/apk.txt && { echo "Android: signed with a debug key, not for giving away"; exit 1; }
      cp "$apk" $D/$N-Android.apk; f=$N-Android.apk;;
    Phone) stage ios; xcode $O/ios iphoneos $O/stage/ios/dd; app=$(find $O/stage/ios/dd/Build/Products -maxdepth 2 -name '*.app' -path '*iphoneos*' | head -1); mkdir -p $T/Payload; ditto "$app" "$T/Payload/${app:t}"; xcrun strip -S "$T/Payload/${app:t}/${app:t:r}"; forget "$T/Payload"; rm -f $D/$N-iOS-unsigned.ipa; (cd $T && zip -qr9 $D/$N-iOS-unsigned.ipa Payload); f=$N-iOS-unsigned.ipa;;
    Simulator) stage sim; xcode $O/ios-simulator iphonesimulator $O/stage/sim/dd; app=$(find $O/stage/sim/dd/Build/Products -maxdepth 2 -name '*.app' -path '*iphonesimulator*' | head -1); ditto "$app" "$T/$A.app"; xcrun strip -S "$T/$A.app/${app:t:r}"; forget "$T/$A.app"; codesign --force --deep -s - "$T/$A.app" 2>/dev/null || true; rm -f $D/$N-iOS-Simulator.zip; ditto -c -k --norsrc --keepParent "$T/$A.app" $D/$N-iOS-Simulator.zip; f=$N-iOS-Simulator.zip;;
    *) echo "no such download: $b"; exit 2;;
  esac
  echo "$b $((SECONDS-t0))s $(du -h $D/$f | cut -f1) $f"
done
cd $D; rm -f SHA256SUMS; shasum -a 256 $N-* > SHA256SUMS; cat SHA256SUMS

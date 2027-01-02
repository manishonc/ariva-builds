#!/bin/bash
# Builds the app as it goes on the iPhone, only without a signature:
# release-build.sh <out-dir>, in the checkout of the app. Like ci.sh it only
# prints step names, because these logs are public.
set -uo pipefail
OUT="$(mkdir -p "${1:?usage: release-build.sh <out-dir>}/logs" && cd "$1" && pwd)"
cd apps/ios
sudo xcode-select -s /Applications/Xcode_27.2.app
command -v xcodegen > /dev/null || brew install xcodegen > "$OUT/logs/install-xcodegen.log" 2>&1
xcodegen generate --spec xcode/project.yml > "$OUT/logs/xcodegen.log" 2>&1
CODE=0
echo "== release-build"
xcodebuild build -project xcode/Ariva.xcodeproj -scheme Ariva -configuration Release \
  -destination "generic/platform=iOS" -derivedDataPath build/DerivedData-device \
  -skipPackagePluginValidation -skipMacroValidation CODE_SIGNING_ALLOWED=NO COMPILER_INDEX_STORE_ENABLE=NO \
  > "$OUT/logs/release-build.log" 2>&1 || CODE=1
if [ "$CODE" = 0 ]; then echo "   ok"; else echo "   FAILED"; fi
APP=build/DerivedData-device/Build/Products/Release-iphoneos/Ariva.app
{
  du -sh "$APP" "$APP/PlugIns/ArivaWidgets.appex"
  for part in "$APP" "$APP/PlugIns/ArivaWidgets.appex"; do
    echo "== $part"
    ls -la "$part"
    plutil -p "$part/Info.plist"
  done
} > "$OUT/logs/release-product.log" 2>&1
{
  if [ "$CODE" = 0 ]; then echo "failed steps: none"; else echo "failed steps: release-build"; fi
  grep -E "error:|warning:" "$OUT/logs/release-build.log" | sort -u | head -80
} > "$OUT/summary.txt"
exit "$CODE"

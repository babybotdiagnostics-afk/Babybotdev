#!/usr/bin/env bash
# Publish an exact, owner-tested FRIEND APK to the public update feed.
# Do not use the unlicensed owner DEV APK, or publish on normal CI pushes.
set -euo pipefail
PRIVATE_REPO="Bubblepep/STYXY-Bot-"
PUBLIC_REPO="Bubblepep/STYXYBOT-Updates"
PACKAGE="com.styxy.bot.friendbeta"

: "${GITHUB_TOKEN:?Missing private repository GitHub token}"
: "${STYXY_PUBLIC_UPDATES_TOKEN:?Configure the STYXY_PUBLIC_UPDATES_TOKEN secret with Contents write access to the public updates repository}"
: "${SOURCE_TAG:?Specify the exact private friend-owner-test-NNN release tag}"
: "${EXPECTED_SHA256:?Specify the SHA-256 of the exact phone-tested APK}"

if [[ ! "$SOURCE_TAG" =~ ^friend-owner-test-([0-9]+)$ ]]; then
  echo "::error::Only exact private FRIEND owner-test release tags are accepted."
  exit 1
fi
TAG_VERSION="${BASH_REMATCH[1]}"
if [[ ! "$EXPECTED_SHA256" =~ ^[0-9a-f]{64}$ ]]; then
  echo "::error::Expected APK SHA-256 must contain exactly 64 lowercase hex characters."
  exit 1
fi

mkdir -p tested previous
GH_TOKEN="$GITHUB_TOKEN" gh release download "$SOURCE_TAG" \
  --repo "$PRIVATE_REPO" --pattern 'app-debug.apk' --dir tested
APK="tested/app-debug.apk"
test -s "$APK"
echo "$EXPECTED_SHA256  $APK" | sha256sum --check --status || {
  echo "::error::The downloaded APK does not match the exact phone-tested SHA-256."
  exit 1
}

SDK_TOOLS="$(find "${ANDROID_HOME:?Missing Android SDK}/build-tools" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)"
AAPT="$SDK_TOOLS/aapt"
APKSIGNER="$SDK_TOOLS/apksigner"
test -x "$AAPT" && test -x "$APKSIGNER"

apk_package() {
  "$AAPT" dump badging "$1" | sed -n "s/^package: name='\([^']*\)'.*/\1/p" | head -1
}
apk_version() {
  "$AAPT" dump badging "$1" | sed -n "s/^package: name='[^']*' versionCode='\([0-9]*\)'.*/\1/p" | head -1
}
apk_signer() {
  "$APKSIGNER" verify --print-certs "$1" |
    sed -n 's/^Signer #1 certificate SHA-256 digest: //p' | head -1
}

test "$(apk_package "$APK")" = "$PACKAGE" || {
  echo "::error::Wrong Android package: this is not the FRIEND edition."
  exit 1
}
VERSION="$(apk_version "$APK")"
# The release tag is the workflow run number (847), while Android uses
# versionCode=100000+run_number (100847). Keep the private release and
# actual APK bound by that exact deterministic relationship.
EXPECTED_VERSION="$((100000 + TAG_VERSION))"
test -n "$VERSION" && test "$VERSION" = "$EXPECTED_VERSION" || {
  echo "::error::FRIEND APK versionCode $VERSION does not match release $SOURCE_TAG (expected $EXPECTED_VERSION)."
  exit 1
}
SIGNER="$(apk_signer "$APK")"
test -n "$SIGNER" || {
  echo "::error::Cannot verify incoming APK signing certificate."
  exit 1
}

# Compare with the actual APK already served to Marija. Android refuses
# updates with a different package name or signing certificate.
GH_TOKEN="$GITHUB_TOKEN" gh release download \
  --repo "$PUBLIC_REPO" --pattern "STYXYBOT-${PACKAGE}-v*.apk" --dir previous
shopt -s nullglob
previous_apks=(previous/*.apk)
test "${#previous_apks[@]}" -eq 1 || {
  echo "::error::Expected exactly one matching APK in the latest public release."
  exit 1
}
PREVIOUS="${previous_apks[0]}"
test "$(apk_package "$PREVIOUS")" = "$PACKAGE" || {
  echo "::error::Current public release has a different package name."
  exit 1
}
PREVIOUS_VERSION="$(apk_version "$PREVIOUS")"
PREVIOUS_SIGNER="$(apk_signer "$PREVIOUS")"
test -n "$PREVIOUS_VERSION" && test -n "$PREVIOUS_SIGNER"
if [ "$SIGNER" != "$PREVIOUS_SIGNER" ]; then
  echo "::error::Signing certificate differs from the current public FRIEND APK. In-place update is impossible."
  exit 1
fi
if [ "$VERSION" -le "$PREVIOUS_VERSION" ]; then
  echo "::error::Version $VERSION must be newer than public version $PREVIOUS_VERSION."
  exit 1
fi

PUBLIC_TAG="v0.92-build${VERSION}"
PUBLIC_ASSET="STYXYBOT-${PACKAGE}-v${VERSION}.apk"
if GH_TOKEN="$GITHUB_TOKEN" gh release view "$PUBLIC_TAG" --repo "$PUBLIC_REPO" >/dev/null 2>&1; then
  echo "::error::Public release $PUBLIC_TAG already exists. Refusing to overwrite it."
  exit 1
fi

# The public token must be a fine-grained PAT (or equivalent installation
# token) with Contents: write on Bubblepep/STYXYBOT-Updates.
GH_TOKEN="$STYXY_PUBLIC_UPDATES_TOKEN" gh release create "$PUBLIC_TAG" \
  "$APK#$PUBLIC_ASSET" --repo "$PUBLIC_REPO" --target main \
  --title "STYXYBOT FRIEND update, build $VERSION" \
  --notes "FRIEND licensed beta update from the exact owner phone-tested APK. Android verifies the SHA-256 checksum and existing signing certificate before requesting installation approval. The owner's phone test does not guarantee every game automation action works on other devices. Keep paid-energy purchases disabled unless intentionally enabled."

echo "Published https://github.com/$PUBLIC_REPO/releases/tag/$PUBLIC_TAG"
echo "SHA-256: $EXPECTED_SHA256"

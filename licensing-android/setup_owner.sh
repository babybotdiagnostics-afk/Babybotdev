#!/usr/bin/env bash
# One-time owner-only key setup. Run locally, never on a friend's device or in GitHub Actions.
set -euo pipefail
umask 077

ROOT="$(cd -- "$(dirname -- "$0")" && pwd)"
OUT="$HOME/STYXYBOT-OWNER-PRIVATE"
if [[ $# -gt 0 ]]; then OUT="$1"; fi
for command in python3 keytool openssl base64; do
  if ! command -v "$command" >/dev/null 2>&1; then
    echo "Missing $command. Install python3-venv, OpenJDK, and openssl first." >&2
    exit 2
  fi
done

mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
if [[ -e "$OUT/STYXYBOT-private-license-key.pem" || -e "$OUT/STYXYBOT-license-public-key.b64" || -e "$OUT/styxy-release.jks" || -e "$OUT/GITHUB-SETTINGS-PRIVATE.txt" ]]; then
  echo "Existing owner keys or setup file found; refusing to overwrite. Use your original keys for updates." >&2
  exit 3
fi

python3 -m venv "$OUT/.venv"
"$OUT/.venv/bin/python" -m pip --disable-pip-version-check install cryptography
"$OUT/.venv/bin/python" "$ROOT/owner_license.py" init --output-dir "$OUT"
PASS="$(openssl rand -hex 24)"
keytool -genkeypair -noprompt \
  -storetype JKS \
  -alias styxyrelease \
  -keyalg RSA -keysize 3072 -validity 10000 \
  -keystore "$OUT/styxy-release.jks" \
  -storepass "$PASS" -keypass "$PASS" \
  -dname "CN=STYXYBOT Private Beta,O=STYXYBOT,C=US"

{
  echo "DO NOT COMMIT OR SHARE THIS FILE. Keep it offline and back it up privately."
  echo
  echo "In GitHub repository Settings > Secrets and variables > Actions:"
  echo "REPOSITORY SECRETS:"
  printf 'STYXY_RELEASE_KEYSTORE_B64=%s\n' "$(base64 -w0 "$OUT/styxy-release.jks")"
  printf 'STYXY_RELEASE_STORE_PASSWORD=%s\n' "$PASS"
  printf 'STYXY_RELEASE_KEY_PASSWORD=%s\n' "$PASS"
  echo "STYXY_RELEASE_KEY_ALIAS=styxyrelease"
  echo
  echo "REPOSITORY VARIABLE (not a secret; public key):"
  printf 'STYXY_LICENSE_PUBLIC_KEY_B64=%s\n' "$(cat "$OUT/STYXYBOT-license-public-key.b64")"
} > "$OUT/GITHUB-SETTINGS-PRIVATE.txt"
chmod 600 "$OUT/GITHUB-SETTINGS-PRIVATE.txt"
unset PASS
echo
echo "Owner credentials created in: $OUT"
echo "Enter the 4 secrets and 1 variable from GITHUB-SETTINGS-PRIVATE.txt in GitHub."
echo "Keep the entire folder PRIVATE and backed up. Never give it to a friend."
echo "The release workflow can then build STYXYBOT-PRIVATE without exposing owner keys."

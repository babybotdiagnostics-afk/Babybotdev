# STYXYBOT private release: owner setup and friend activation

**Never send the DEBUG APK to friends.** DEBUG intentionally bypasses licensing when unconfigured. The separately signed **PRIVATE BETA** release enforces licenses.

## Owner: one-time setup (Chromebook Linux terminal, Linux, or similar)

1. Keep the working branch `feature/private-licensing-updates` checked out or download its ZIP. Make sure `licensing-android/setup_owner.sh` and `licensing-android/owner_license.py` are present.
2. On Chromebook Linux install tools: `sudo apt update && sudo apt install -y python3 python3-venv python3-pip default-jdk openssl`.
3. Run from the repository folder: `bash licensing-android/setup_owner.sh`.
4. The script creates **$HOME/STYXYBOT-OWNER-PRIVATE/** containing your permanent private certificate-issuing key, Android APK signing keystore, and `GITHUB-SETTINGS-PRIVATE.txt`. **Do not upload this folder to GitHub or share it with anyone.** Back up the private signing key and keystore securely. Losing the Android signing key prevents in-place updates of the same private APK.
5. Open GitHub repository **Settings → Secrets and variables → Actions**. From `GITHUB-SETTINGS-PRIVATE.txt`, create the four **repository secrets** with exact names `STYXY_RELEASE_KEYSTORE_B64`, `STYXY_RELEASE_STORE_PASSWORD`, `STYXY_RELEASE_KEY_PASSWORD`, and `STYXY_RELEASE_KEY_ALIAS`. Also create one **repository variable** `STYXY_LICENSE_PUBLIC_KEY_B64`. Enter the values without the `NAME=` prefixes. Never paste their values into a chat.
6. Open **Actions → Build STYXY Bot APK → Run workflow**. Select branch `feature/private-licensing-updates` and check `build_protected_release`. When all checks pass, download the **STYXYBOT-PRIVATE...Release-APK** artifact. APK artifacts download as ZIP archives: extract `app-release.apk`. It is intentionally separate from `STYXYBOT DEV` installs.

## Issue a permanent, device-specific activation for a friend

1. Give the friend **only** the protected release APK. They install and open it. Before activation, it shows a selectable **Device ID** (64 hexadecimal characters). Have them send you this Device ID.
2. In your owner environment, issue a certificate:
   ```bash
   "$HOME/STYXYBOT-OWNER-PRIVATE/.venv/bin/python" licensing-android/owner_license.py issue \
     --key "$HOME/STYXYBOT-OWNER-PRIVATE/STYXYBOT-private-license-key.pem" \
     --device-id DEVICE_ID_FROM_FRIEND
   ```
3. Privately send the printed long activation certificate to your friend. They paste it into the PRIVATE BETA activation field and press **ACTIVATE THIS DEVICE**. The certificate is permanent for that Android Keystore device identity, but it will not activate another device.
4. Test the protected APK on the first device before wider distribution, including verifying a wrong-device certificate and a tampered certificate are rejected, and that the bot cannot execute Mercenary or Street Wars without activation.

**Limitations:** Completely offline perpetual certificates cannot be remotely revoked from an already-activated installation. Reinstalling or resetting the device's app-owned Keystore identity may require issuing a new certificate. This is casual-redistribution protection, not crack-proof DRM.

## Owner command checks
```bash
"$HOME/STYXYBOT-OWNER-PRIVATE/.venv/bin/python" licensing-android/owner_license.py selftest
bash -n licensing-android/setup_owner.sh
```

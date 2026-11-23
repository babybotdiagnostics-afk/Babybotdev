# Babybot 880 recovery baseline

Status as of 2026-11-23: **PARTIAL SOURCE IMPORT. NOT BUILDABLE. NO NEW APK.**

## Authoritative source

- Source repository (read only for this recovery): `Bubblepep/STYXY-Bot-`
- Source revision: `905665eb3220e5659fe638714d2126c9f842bff7`
- Known working reference: private release `friend-owner-test-880`, `app-debug.apk`
- Destination repository: `babybotdiagnostics-afk/Babybotdev`
- Destination branch: `recovery/babybot-880-baseline-20261123`
- Do not modify the source repository while transferring.
- Do not distribute a new FRIEND/OWNER APK before phone testing.

## Current transfer progress

- First 28 source files were committed in two import batches, including diagnostics, licensing components, and initial version patches.
- The next source-import batch was blocked by a safety check. Do not silently bypass that restriction.
- Many source patch files remain; the original `STYXY-Bot-v0.1-source.zip` archive and debug signing material have **not** been copied.
- No Android build workflow is installed in this destination.
- No Android compilation or phone test has been completed here.

## Recovery acceptance criteria

1. Establish an authorized, complete source snapshot matching Babybot 880.
2. Verify sources, licensing setup, signing identity, and test-only package name without disclosing secret material.
3. Configure a self-contained Android build using Java 17 and appropriate Android tooling.
4. Run source/unit checks, compile, verify APK signature and package ID, and publish a **private, unverified phone-test artifact**.
5. Test startup, floating-window resize, Mercenaries/Auto-200, Raids, licensing, and updates on the target phone before declaring success.
6. Preserve existing installations and working Babybot builds. Never force an uninstall or publish to other users without explicit approval.

This file records provenance and limitations; it is not a claim that the app is fixed.

#!/usr/bin/env python3
"""Android 15 FRIEND activation smoke test. No private signing material used.

Run as separate subcommands: emulator-runner executes each script line in its
own shell, so multi-line heredocs inside its script field are not supported.
"""
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

PACKAGE = "com.styxy.bot.friendbeta"
DEVICE_XML = "/sdcard/styxy-friend.xml"
EXPECTED = (
    "ACTIVATE THIS DEVICE",
    "Device ID:",
    "Signed device license required",
    "LICENSE KEY ID: gL6bv50LUY",
)


def adb(*args):
    return subprocess.check_output(("adb", *args), text=True, timeout=35)


def snapshot():
    adb("shell", "uiautomator", "dump", DEVICE_XML)
    root = ET.fromstring(adb("shell", "cat", DEVICE_XML))
    return list(root.iter())


def node_texts(nodes):
    return [n.attrib.get("text", "") for n in nodes if n.attrib.get("text")]


def center(node):
    values = [int(n) for n in re.findall(r"\d+", node.attrib["bounds"])]
    assert len(values) == 4, "Missing UI bounds"
    x1, y1, x2, y2 = values
    assert x2 > x1 and y2 > y1, "UI control is not visible"
    return str((x1 + x2) // 2), str((y1 + y2) // 2)


def verify_test_fixture():
    """Check the public wrong-device fixture before testing Android UI input."""
    import base64
    import json
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    token = Path(".ci/wrong-device-signed-license-test.txt").read_text().strip()
    raw = base64.urlsafe_b64decode(token + "=" * (-len(token) % 4))
    envelope = json.loads(raw)
    payload = envelope["payload"]
    assert payload["product"] == "STYXYBOT"
    assert re.fullmatch(r"[0-9a-f]{64}", payload["device_hash"])
    key = Path("licensing-android/friend-public-key.b64").read_text().strip()
    public = Ed25519PublicKey.from_public_bytes(base64.b64decode(key, validate=True))
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "styxy_owner_license", "licensing-android/owner_license.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    public.verify(base64.b64decode(envelope["signature"], validate=True),
                  module.canonical(payload))
    print("Wrong-device fixture signature verified against embedded FRIEND public key")


def probe():
    verify_test_fixture()
    last = []
    for attempt in range(5):
        # Explicitly foreground the FRIEND activity. Monkey can leave a system
        # permission/launcher screen in front on a slow emulator.
        adb("shell", "am", "start", "-n", PACKAGE + "/com.styxy.bot.MainActivity")
        time.sleep(2)
        try:
            nodes = snapshot()
            last = node_texts(nodes)
            # A slow CI emulator can display a Pixel Launcher ANR over the
            # already-running FRIEND activity. Dismiss only the system ANR
            # with "Wait", then re-foreground and re-check the real app UI.
            # Never treat the ANR as a successful activation probe.
            if any("Pixel Launcher isn't responding" in t for t in last):
                wait = [n for n in nodes if n.attrib.get("text") == "Wait"]
                if len(wait) == 1:
                    adb("shell", "input", "tap", *center(wait[0]))
                    print("Recovered Pixel Launcher ANR; retrying FRIEND UI probe")
                    time.sleep(3)
                    continue
            if all(any(expected in t for t in last) for expected in EXPECTED):
                assert sum(n.attrib.get("class") == "android.widget.EditText"
                           for n in nodes) == 1, "Expected one activation field"
                print("FRIEND activation UI, device ID, license status and key ID verified")
                return
        except (subprocess.CalledProcessError, ET.ParseError) as exc:
            last = [str(exc)]
        time.sleep(2)
    print("FRIEND UI diagnostic texts:", repr(last[:35]), file=sys.stderr)
    print(adb("shell", "dumpsys", "activity", "activities")[-2500:], file=sys.stderr)
    raise AssertionError("Protected FRIEND activation screen not verified")


def enter():
    nodes = snapshot()
    fields = [n for n in nodes if n.attrib.get("class") == "android.widget.EditText"]
    assert len(fields) == 1, "Expected one activation field"
    adb("shell", "input", "tap", *center(fields[0]))
    certificate = Path(".ci/wrong-device-signed-license-test.txt").read_text().strip()
    assert re.fullmatch(r"[A-Za-z0-9_-]{80,8192}", certificate), "Unsafe test fixture"
    # Android's adb input text can silently drop key events on a busy emulator,
    # even with 12-character chunks. Send one character at a time with a
    # bounded pause. This is deliberately slower than a human paste but keeps
    # the actual activation UI under test, without a test-only license bypass.
    # A cryptographically valid, wrong-device certificate must still reach
    # "License belongs to another phone" or the test fails closed.
    for index, character in enumerate(certificate):
        adb("shell", "input", "text", character)
        time.sleep(0.12)
        if (index + 1) % 32 == 0:
            time.sleep(0.35)
    adb("shell", "input", "keyevent", "KEYCODE_BACK")
    # ADB text input can silently drop characters. Verify what Android actually
    # received before interpreting a signature failure as an app defect.
    nodes = snapshot()
    fields = [n for n in nodes if n.attrib.get("class") == "android.widget.EditText"]
    assert len(fields) == 1, "Activation field disappeared after ADB entry"
    actual = fields[0].attrib.get("text", "")
    # The activation EditText uses TYPE_TEXT_VARIATION_PASSWORD. UIAutomator
    # reports one mask glyph per character, not the certificate itself. A
    # same-length masked value is therefore NOT evidence of corruption.
    # Do not weaken the security assertion: submit() and verify() must still
    # demonstrate that Android validates this signed certificate and rejects
    # it specifically because the device ID does not match.
    if fields[0].attrib.get("password", "false").lower() == "true":
        assert len(actual) == len(certificate), (
            f"Password field contains {len(actual)} of "
            f"{len(certificate)} expected characters; entry incomplete.")
        print("Password-masked activation field has expected length; "
              "Android signature and wrong-device rejection still pending")
        return
    if actual != certificate:
        first = next((i for i, (a, b) in enumerate(zip(actual, certificate))
                      if a != b), min(len(actual), len(certificate)))
        raise AssertionError(
            f"ADB license entry corrupted: received {len(actual)} of "
            f"{len(certificate)} characters; first mismatch at {first}. "
            "Android signature validation was not exercised.")
    print("Public wrong-device test certificate entered and read back exactly")


def submit():
    nodes = snapshot()
    buttons = [n for n in nodes if n.attrib.get("text") == "ACTIVATE THIS DEVICE"]
    assert len(buttons) == 1, "Expected one visible activation button"
    adb("shell", "input", "tap", *center(buttons[0]))
    print("Activation requested for intentionally mismatched device")


def print_safe_activation_diagnostics():
    """Compare nonsecret fingerprints without exposing the activation token."""
    import base64
    import hashlib
    import json
    token = Path(".ci/wrong-device-signed-license-test.txt").read_text().strip()
    envelope = json.loads(base64.urlsafe_b64decode(token + "=" * (-len(token) % 4)))
    payload = envelope["payload"]
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=True).encode()
    print("Expected activation input length:", len(token), file=sys.stderr)
    print("Expected activation input SHA256:",
          hashlib.sha256(token.encode()).hexdigest()[:16], file=sys.stderr)
    print("Expected canonical payload SHA256:",
          hashlib.sha256(canonical).hexdigest()[:16], file=sys.stderr)
    try:
        # Only hashed values and verifier error types are emitted by the app.
        print(adb("logcat", "-d", "-s", "STYXYLicense:I", "*:S")[-4000:],
              file=sys.stderr)
    except subprocess.CalledProcessError as exc:
        print("Could not retrieve verifier diagnostics:", exc, file=sys.stderr)


def verify():
    last = []
    for attempt in range(5):
        time.sleep(2)
        nodes = snapshot()
        last = node_texts(nodes)
        if any("Invalid signed license" in t for t in last):
            print_safe_activation_diagnostics()
            raise AssertionError("Android rejected valid test signature")
        if any("License belongs to another phone" in t for t in last):
            assert adb("shell", "pidof", PACKAGE).strip(), "FRIEND app exited"
            print("Ed25519 signature accepted; wrong-device license correctly rejected")
            return
    print_safe_activation_diagnostics()
    print("FRIEND activation result texts:", repr(last[:35]), file=sys.stderr)
    if any("Unterminated object" in t or "Invalid license certificate length" in t
           for t in last):
        raise AssertionError("ADB certificate text entry was corrupted; "
                             "license signature and device binding NOT tested")
    raise AssertionError("Wrong-device rejection not observed")


if __name__ == "__main__":
    actions = {"probe": probe, "enter": enter, "submit": submit, "verify": verify}
    assert len(sys.argv) == 2 and sys.argv[1] in actions, "Usage: script.py probe|enter|submit|verify"
    actions[sys.argv[1]]()

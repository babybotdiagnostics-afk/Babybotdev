#!/usr/bin/env python3
"""Owner-side permanent STYXYBOT license issuer. Never commit private keys."""
import argparse, base64, json, re, secrets, time
from pathlib import Path
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization

def canonical(payload):
    if not isinstance(payload, dict) or not payload:
        raise ValueError("Invalid payload")
    def enc(v): return json.dumps(v, ensure_ascii=True, separators=(",", ":"))
    for k, v in payload.items():
        if not isinstance(k, str) or not isinstance(v, (str, int, bool)):
            raise ValueError("Unsupported license value")
    return ("{" + ",".join(enc(k)+":"+enc(payload[k]) for k in sorted(payload)) + "}").encode()

def encode(b): return base64.urlsafe_b64encode(b).decode().rstrip("=")
def decode(s): return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

def init(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    private = folder / "STYXYBOT-private-license-key.pem"
    public = folder / "STYXYBOT-license-public-key.b64"
    if private.exists() or public.exists():
        raise ValueError("Refusing to replace existing owner keys")
    pair = Ed25519PrivateKey.generate()
    data = pair.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    with private.open("xb") as output:
        private.chmod(0o600)
        output.write(data)
    raw = pair.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    public.write_text(base64.b64encode(raw).decode()+"\n")
    return private, public

def issue(private, device):
    device = device.strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", device):
        raise ValueError("Device ID must be 64 hex digits")
    key = serialization.load_pem_private_key(Path(private).read_bytes(), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("Not an Ed25519 private key")
    payload = {"product":"STYXYBOT", "device_hash":device,
               "license_id":secrets.token_hex(16), "issued_at":int(time.time())}
    envelope = {"payload":payload, "signature":base64.b64encode(key.sign(canonical(payload))).decode()}
    return encode(json.dumps(envelope,separators=(",",":")).encode())

def verify(public, token, device=None):
    if len(token) < 80 or len(token) > 8192: raise ValueError("Invalid certificate length")
    obj = json.loads(decode(token))
    raw = base64.b64decode(Path(public).read_text().strip(), validate=True)
    if len(raw)!=32: raise ValueError("Invalid public key")
    payload = obj["payload"]
    Ed25519PublicKey.from_public_bytes(raw).verify(
        base64.b64decode(obj["signature"], validate=True), canonical(payload))
    if (payload.get("product")!="STYXYBOT" or
        not re.fullmatch(r"[0-9a-f]{64}",payload.get("device_hash","")) or
        not payload.get("license_id") or
        type(payload.get("issued_at")) is not int or
        payload["issued_at"] > int(time.time())+300):
        raise ValueError("Invalid license payload")
    if device and payload["device_hash"] != device.strip().lower():
        raise ValueError("Certificate belongs to another device")
    return payload

def selftest():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as folder:
        private, public = init(folder)
        first, other = "a"*64, "b"*64
        token = issue(private, first)
        assert verify(public, token, first)["device_hash"] == first
        try: verify(public, token, other)
        except ValueError: pass
        else: raise AssertionError("Wrong-device token accepted")
        altered = json.loads(decode(token))
        altered["payload"]["device_hash"]=other
        try: verify(public, encode(json.dumps(altered,separators=(",",":")).encode()))
        except InvalidSignature: pass
        else: raise AssertionError("Tampered token accepted")
        try: init(folder)
        except ValueError: pass
        else: raise AssertionError("Private key overwritten")
    print("PASS: permanent cert, device lock, signature tampering, key preservation")

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("init"); a.add_argument("--output-dir",required=True)
    a=sub.add_parser("issue"); a.add_argument("--key",required=True); a.add_argument("--device-id",required=True)
    a=sub.add_parser("verify"); a.add_argument("--public-key",required=True); a.add_argument("--token",required=True); a.add_argument("--device-id")
    sub.add_parser("selftest")
    args=cli.parse_args()
    try:
        if args.cmd=="init":
            private,public=init(args.output_dir)
            print("PRIVATE owner key:",private)
            print("PUBLIC key:",public)
        elif args.cmd=="issue": print(issue(args.key,args.device_id))
        elif args.cmd=="verify": print(json.dumps(verify(args.public_key,args.token,args.device_id),indent=2))
        else:selftest()
    except (ValueError, InvalidSignature, OSError, KeyError, TypeError) as e:
        cli.exit(2, "ERROR: "+str(e)+"\n")
if __name__=="__main__": main()

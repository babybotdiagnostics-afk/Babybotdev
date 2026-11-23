#!/usr/bin/env python3
"""Issue perpetual STYXYBOT device licenses. Keep the private key OFF GitHub."""
import argparse,base64,hashlib,json,time
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization

def b64(b): return base64.urlsafe_b64encode(b).decode().rstrip("=")
p=argparse.ArgumentParser()
p.add_argument("--generate-key",action="store_true")
p.add_argument("--private-key",default="styxy-private.key")
p.add_argument("--device-id")
p.add_argument("--friend")
a=p.parse_args()
if a.generate_key:
 import os
 if os.path.exists(a.private_key): p.error("Key already exists; refusing overwrite")
 key=Ed25519PrivateKey.generate()
 raw=key.private_bytes(serialization.Encoding.Raw,serialization.PrivateFormat.Raw,serialization.NoEncryption())
 with open(a.private_key,"xb") as f: f.write(raw)
 os.chmod(a.private_key,0o600)
 print("Public key (set STYXY_LICENSE_PUBLIC_KEY_B64 GitHub variable):",
       base64.b64encode(key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)).decode())
 print("Keep",a.private_key,"private and backed up securely.")
else:
 if not a.device_id or not a.friend: p.error("--device-id and --friend required")
 if len(a.device_id)!=64 or any(c not in "0123456789abcdef" for c in a.device_id):
  p.error("Device ID must be 64 lowercase hexadecimal characters")
 key=Ed25519PrivateKey.from_private_bytes(open(a.private_key,"rb").read())
 payload={"device_hash":a.device_id,"issued_at":int(time.time()),
          "license_id":hashlib.sha256(a.friend.encode()).hexdigest(),
          "product":"STYXYBOT"}
 data=json.dumps(payload,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
 envelope={"payload":payload,"signature":base64.b64encode(key.sign(data)).decode()}
 print("Activation code:",b64(json.dumps(envelope,separators=(",",":")).encode()))

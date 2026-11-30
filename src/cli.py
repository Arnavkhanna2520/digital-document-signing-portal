#!/usr/bin/env python3
"""
cli.py - command line front end for the Digital Document Signing Portal.

Activity 19 - Cryptography and Network Security

Subcommands
-----------
  keygen    generate an RSA-2048 key pair (PEM)
  hash      print the SHA-256 digest of a file
  sign      hash a document and sign the digest with a private key
  verify    recompute the digest and verify the signature with a public key
  inspect   show a key's fingerprint / a signature manifest
  avalanche demonstrate the avalanche effect of SHA-256
  compare   demonstrate the difference between signing and encrypting

Examples
--------
  python src/cli.py keygen --name sana
  python src/cli.py sign   sample_docs/contract.txt --key keys/sana_private.pem
  python src/cli.py verify sample_docs/contract.txt --key keys/sana_public.pem
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import crypto_core as cc  # noqa: E402

BANNER = r"""
+--------------------------------------------------------------------+
|   Digital Document Signing and Verification Portal                 |
|   SHA-256  +  RSA-2048     (hash-then-sign)                         |
|   Activity 19 - Cryptography and Network Security                   |
+--------------------------------------------------------------------+
""".strip("\n")


# --------------------------------------------------------------------------- #

def cmd_keygen(args) -> int:
    outdir = Path(args.outdir)
    priv = outdir / f"{args.name}_private.pem"
    pub = outdir / f"{args.name}_public.pem"
    if priv.exists() and not args.force:
        print(f"[!] {priv} already exists. Use --force to overwrite.")
        return 1
    p, q = cc.generate_keypair(priv, pub, key_size=args.bits,
                               passphrase=args.passphrase)
    fp = cc.key_fingerprint(cc.load_public_key(q))
    print(f"[+] RSA-{args.bits} key pair generated for '{args.name}'")
    print(f"    private key : {p}   (mode 0600 - never share this file)")
    print(f"    public  key : {q}   (distribute this freely)")
    print(f"    fingerprint : {fp}")
    if args.passphrase:
        print("    private key is passphrase-protected (PKCS#8 + AES)")
    return 0


def cmd_hash(args) -> int:
    for f in args.files:
        d = cc.sha256_file(f)
        print(f"{cc.hexdigest(d)}  {f}")
    return 0


def cmd_sign(args) -> int:
    res = cc.sign_document(
        args.document,
        args.key,
        signature_path=args.out,
        passphrase=args.passphrase,
        padding_scheme=args.padding,
        signer_name=args.signer,
    )
    print("[+] Document signed (hash-then-sign)")
    print(res.pretty())
    print("\n    Step 1  digest  = SHA-256(document)")
    print("    Step 2  signature = RSA_sign(private_key, digest)")
    print("    The document itself was NOT encrypted and is unchanged.")
    return 0


def cmd_verify(args) -> int:
    res = cc.verify_document(
        args.document,
        args.key,
        signature_path=args.signature,
        manifest_path=args.manifest,
        padding_scheme=args.padding,
    )
    print(res.pretty())
    return 0 if res.valid else 2


def cmd_inspect(args) -> int:
    t = Path(args.target)
    if not t.is_file():
        print(f"[!] No such file: {t}")
        return 1
    text = t.read_text(errors="replace") if t.stat().st_size < 1_000_000 else ""
    if "PUBLIC KEY" in text:
        k = cc.load_public_key(t)
        print(f"public key  : {t}")
        print(f"algorithm   : RSA-{k.key_size}")
        print(f"exponent e  : {k.public_numbers().e}")
        print(f"fingerprint : {cc.key_fingerprint(k)}")
    elif "PRIVATE KEY" in text:
        k = cc.load_private_key(t, args.passphrase)
        print(f"private key : {t}")
        print(f"algorithm   : RSA-{k.key_size}")
        print(f"fingerprint : {cc.key_fingerprint(k.public_key())}  (of its public half)")
    elif t.suffix == ".json":
        print(json.dumps(json.loads(t.read_text()), indent=2))
    else:
        sig = t.read_bytes()
        print(f"signature   : {t}")
        print(f"length      : {len(sig)} bytes ({len(sig)*8} bits)")
        print(f"first bytes : {sig[:16].hex()} ...")
    return 0


def cmd_avalanche(args) -> int:
    d = cc.avalanche_demo(args.text)
    print("Avalanche effect of SHA-256 - one input bit flipped:\n")
    print(f'  input  A : "{d["input_a"]}"')
    print(f"  SHA-256  : {d['digest_a']}")
    print(f'  input  B : "{d["input_b"]}"  (one bit of the first byte flipped)')
    print(f"  SHA-256  : {d['digest_b']}")
    print(f"\n  {d['bits_changed']} of {d['bits_total']} digest bits changed "
          f"({d['percent_changed']}%) - close to the ideal 50%.")
    print("  This is why signing a 32-byte digest is as binding as signing the "
          "whole file:\n  any edit, however small, produces an unrelated digest.")
    return 0


def cmd_compare(args) -> int:
    d = cc.signing_vs_encryption_demo(args.text)
    s, e = d["signing"], d["encryption"]
    print("Signing is NOT encryption. Same key pair, opposite directions:\n")
    rows = [
        ("", "DIGITAL SIGNATURE", "ENCRYPTION"),
        ("produced with", s["key_used_to_produce"], e["key_used_to_produce"]),
        ("checked with", s["key_used_to_check"], e["key_used_to_check"]),
        ("security goal", "integrity + authenticity", "confidentiality"),
        ("also provides", "non-repudiation", "nothing about sender"),
        ("output size", f"{s['output_size_bytes']} bytes",
         f"{e['output_size_bytes']} bytes"),
        ("hides content?", "no", "yes"),
    ]
    w = (16, 34, 30)
    for r in rows:
        print(f"  {r[0]:<{w[0]}}| {r[1]:<{w[1]}}| {r[2]}")
    print(f"\n  signature verified   : {s['verified']}")
    print(f"  decryption recovered : {e['decrypted_correctly']}")
    print(f"\n  {d['conclusion']}")
    return 0


# --------------------------------------------------------------------------- #

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="cli.py",
        description="Digital Document Signing and Verification Portal "
                    "(SHA-256 + RSA, hash-then-sign).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    k = sub.add_parser("keygen", help="generate an RSA key pair")
    k.add_argument("--name", default="signer", help="file-name prefix")
    k.add_argument("--outdir", default="keys")
    k.add_argument("--bits", type=int, default=cc.RSA_KEY_SIZE)
    k.add_argument("--passphrase", default=None,
                   help="encrypt the private key with this passphrase")
    k.add_argument("--force", action="store_true")
    k.set_defaults(func=cmd_keygen)

    h = sub.add_parser("hash", help="print SHA-256 digests")
    h.add_argument("files", nargs="+")
    h.set_defaults(func=cmd_hash)

    s = sub.add_parser("sign", help="sign a document")
    s.add_argument("document")
    s.add_argument("--key", required=True, help="private key PEM")
    s.add_argument("--out", default=None, help="signature output path")
    s.add_argument("--passphrase", default=None)
    s.add_argument("--padding", default=cc.PADDING_PKCS1V15,
                   choices=cc.SUPPORTED_PADDINGS)
    s.add_argument("--signer", default="", help="name recorded in the manifest")
    s.set_defaults(func=cmd_sign)

    v = sub.add_parser("verify", help="verify a document's signature")
    v.add_argument("document")
    v.add_argument("--key", required=True, help="public key PEM")
    v.add_argument("--signature", default=None)
    v.add_argument("--manifest", default=None)
    v.add_argument("--padding", default=cc.PADDING_PKCS1V15,
                   choices=cc.SUPPORTED_PADDINGS)
    v.set_defaults(func=cmd_verify)

    i = sub.add_parser("inspect", help="inspect a key, signature or manifest")
    i.add_argument("target")
    i.add_argument("--passphrase", default=None)
    i.set_defaults(func=cmd_inspect)

    a = sub.add_parser("avalanche", help="demonstrate SHA-256 avalanche effect")
    a.add_argument("--text", default="Transfer Rs 10,000 to account 4471")
    a.set_defaults(func=cmd_avalanche)

    c = sub.add_parser("compare", help="signing vs encryption")
    c.add_argument("--text", default="Confidential: exam paper on Friday")
    c.set_defaults(func=cmd_compare)

    return p


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    args = build_parser().parse_args(argv)
    if args.cmd in ("keygen", "sign", "verify"):
        print(BANNER)
        print()
    try:
        return args.func(args)
    except cc.SigningError as exc:
        print(f"[!] {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

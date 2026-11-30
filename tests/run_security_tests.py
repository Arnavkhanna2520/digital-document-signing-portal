#!/usr/bin/env python3
"""
run_security_tests.py
=====================
The independent-verification experiment required by Activity 19.

It builds a throw-away scenario directory, generates two unrelated key pairs
(the genuine signer "Sana" and an impostor "Ishan"), signs a document, and then
runs every combination the activity asks for:

    original / modified document      x
    correct / incorrect public key    x
    valid / damaged signature

Each test states what SHOULD happen and compares it with what the verifier
actually reports. The script exits non-zero if any expectation is violated, so
it doubles as a regression test.

Run:  python tests/run_security_tests.py          (add --keep to inspect the files)
"""

from __future__ import annotations

import base64
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import crypto_core as cc  # noqa: E402

DOC_TEXT = (
    "PROJECT COMPLETION CERTIFICATE\n"
    "------------------------------\n"
    "This certifies that the payment of Rs 50,000 is approved and\n"
    "released to the vendor on 30 November 2026.\n"
    "Authorised by: Sana (Finance)\n"
)
TAMPERED_TEXT = DOC_TEXT.replace("Rs 50,000", "Rs 95,000")

PASS, FAIL = "PASS", "FAIL"
results: list[tuple[str, str, str, str]] = []   # id, title, outcome, note


def hr(ch: str = "-", n: int = 76) -> str:
    return ch * n


def check(tid: str, title: str, expectation: str, got_valid: bool,
          want_valid: bool, reason: str) -> None:
    ok = (got_valid == want_valid)
    results.append((tid, title, PASS if ok else FAIL, reason))
    print(f"\n[{tid}] {title}")
    print(f"      expected : {expectation}")
    print(f"      verifier : {'VALID' if got_valid else 'INVALID'}")
    print(f"      reason   : {reason}")
    print(f"      result   : {PASS if ok else FAIL}")


def main() -> int:
    keep = "--keep" in sys.argv
    work = Path(tempfile.mkdtemp(prefix="activity19_"))
    print(hr("="))
    print("ACTIVITY 19 - INDEPENDENT VERIFICATION OF DIGITAL SIGNATURES")
    print("SHA-256 digest + RSA-2048 signature (PKCS#1 v1.5, hash-then-sign)")
    print(hr("="))
    print(f"scenario directory: {work}")

    # ---------------------------------------------------------------- setup
    print("\n" + hr())
    print("SETUP")
    print(hr())
    sana_priv, sana_pub = cc.generate_keypair(work / "sana_private.pem",
                                              work / "sana_public.pem")
    ishan_priv, ishan_pub = cc.generate_keypair(work / "ishan_private.pem",
                                                work / "ishan_public.pem")
    print(f"  Sana  (genuine signer) key fingerprint : "
          f"{cc.key_fingerprint(cc.load_public_key(sana_pub))}")
    print(f"  Ishan (unrelated party) key fingerprint: "
          f"{cc.key_fingerprint(cc.load_public_key(ishan_pub))}")

    doc = work / "certificate.txt"
    doc.write_text(DOC_TEXT)
    tampered = work / "certificate_modified.txt"
    tampered.write_text(TAMPERED_TEXT)

    d_orig = cc.sha256_file(doc)
    d_tamp = cc.sha256_file(tampered)
    diff_bits = sum(bin(a ^ b).count("1") for a, b in zip(d_orig, d_tamp))
    print(f"\n  original document SHA-256 : {cc.hexdigest(d_orig)}")
    print(f"  modified document SHA-256 : {cc.hexdigest(d_tamp)}")
    print(f"  the edit changed 9 characters of text but "
          f"{diff_bits}/256 digest bits ({round(100*diff_bits/256,1)}%)")

    signed = cc.sign_document(doc, sana_priv, signer_name="Sana")
    print(f"\n  Sana signed the ORIGINAL document")
    print(f"    signature file : {Path(signed.signature_path).name} "
          f"({len(base64.b64decode(signed.signature_b64))} bytes)")
    sig_path = Path(signed.signature_path)
    good_sig = sig_path.read_bytes()

    # A signature produced by Ishan over the same document, to show that a
    # structurally perfect signature still fails under Sana's public key.
    ishan_sig = work / "certificate.txt.ishan.sig"
    ishan_sig.write_bytes(
        cc.sign_digest(d_orig, cc.load_private_key(ishan_priv))
    )

    # Damaged signature: flip one bit in the middle of the signature blob.
    damaged = bytearray(good_sig)
    damaged[128] ^= 0b0000_0001
    damaged_sig = work / "certificate.txt.damaged.sig"
    damaged_sig.write_bytes(bytes(damaged))

    # Truncated signature: 200 of 256 bytes, as if a transfer was cut short.
    truncated_sig = work / "certificate.txt.truncated.sig"
    truncated_sig.write_bytes(good_sig[:200])

    # ------------------------------------------------------------ the tests
    print("\n" + hr())
    print("TEST MATRIX")
    print(hr())

    r = cc.verify_document(doc, sana_pub, sig_path)
    check("T1", "Original document + correct public key + valid signature",
          "VALID - nothing has changed and the right key is used",
          r.valid, True, r.reason)

    r = cc.verify_document(tampered, sana_pub, sig_path)
    check("T2", "MODIFIED document + correct public key + valid signature",
          "INVALID - integrity failure, the digest no longer matches",
          r.valid, False, r.reason)

    r = cc.verify_document(doc, ishan_pub, sig_path)
    check("T3", "Original document + WRONG public key + valid signature",
          "INVALID - authentication failure, this key did not sign it",
          r.valid, False, r.reason)

    r = cc.verify_document(doc, sana_pub, damaged_sig)
    check("T4", "Original document + correct public key + DAMAGED signature "
                "(1 bit flipped)",
          "INVALID - the signature blob itself is corrupt",
          r.valid, False, r.reason)

    r = cc.verify_document(doc, sana_pub, truncated_sig)
    check("T5", "Original document + correct public key + TRUNCATED signature "
                "(200/256 bytes)",
          "INVALID - rejected on length before any RSA maths is attempted",
          r.valid, False, r.reason)

    r = cc.verify_document(doc, sana_pub, ishan_sig)
    check("T6", "Original document + Sana's public key + signature made by "
                "ISHAN's private key",
          "INVALID - a well-formed signature from the wrong signer is still "
          "rejected",
          r.valid, False, r.reason)

    r = cc.verify_document(doc, ishan_pub, ishan_sig)
    check("T7", "Original document + Ishan's public key + Ishan's signature",
          "VALID - the maths is sound, but it proves ISHAN signed it, not Sana. "
          "Binding a key to a person needs a certificate / PKI",
          r.valid, True, r.reason)

    r = cc.verify_document(tampered, ishan_pub, ishan_sig)
    check("T8", "MODIFIED document + Ishan's public key + Ishan's signature",
          "INVALID - a tampered document fails under every key",
          r.valid, False, r.reason)

    # Whitespace-only edit: proves the digest covers every byte, not just words.
    ws = work / "certificate_whitespace.txt"
    ws.write_text(DOC_TEXT + " ")        # a single trailing space
    r = cc.verify_document(ws, sana_pub, sig_path)
    check("T9", "Document with ONE extra space appended + correct key + valid "
                "signature",
          "INVALID - even an invisible one-byte change breaks the digest",
          r.valid, False, r.reason)

    # PSS signature verified with PKCS#1 v1.5: wrong scheme, right key.
    pss_sig = work / "certificate.txt.pss.sig"
    pss_sig.write_bytes(
        cc.sign_digest(d_orig, cc.load_private_key(sana_priv),
                       padding_scheme=cc.PADDING_PSS)
    )
    r = cc.verify_document(doc, sana_pub, pss_sig, padding_scheme=cc.PADDING_PKCS1V15)
    check("T10", "Correct key and document, but signature made with RSA-PSS and "
                 "verified as PKCS#1 v1.5",
          "INVALID - the padding scheme is part of the agreement; a scheme "
          "mismatch is a verification failure",
          r.valid, False, r.reason)

    r = cc.verify_document(doc, sana_pub, pss_sig, padding_scheme=cc.PADDING_PSS)
    check("T11", "Same PSS signature verified with the matching PSS scheme",
          "VALID - correct scheme, correct key, unchanged document",
          r.valid, True, r.reason)

    # ----------------------------------------------------------- the summary
    print("\n" + hr("="))
    print("SUMMARY")
    print(hr("="))
    print(f"  {'ID':<5}{'OUTCOME':<9}TEST")
    for tid, title, outcome, _ in results:
        short = title if len(title) <= 58 else title[:55] + "..."
        print(f"  {tid:<5}{outcome:<9}{short}")
    failed = [r for r in results if r[2] == FAIL]
    print(hr())
    print(f"  {len(results) - len(failed)} passed, {len(failed)} failed, "
          f"{len(results)} total")

    print("\n" + hr())
    print("WHAT THE MATRIX SHOWS")
    print(hr())
    print("""  INTEGRITY       T2, T8 and T9 fail because verification recomputes the
                  digest from the document in front of it. Any change - even one
                  invisible space - yields a different digest, and the signature
                  no longer corresponds to it.

  AUTHENTICATION  T3 and T6 fail because only the private key paired with the
                  verifying public key can produce a signature that key accepts.
                  A valid signature from the wrong person is still a rejection.

  NON-REPUDIATION T1 succeeds, and only the holder of Sana's private key could
                  have produced that signature. Sana cannot later claim she did
                  not approve this text - provided the private key was genuinely
                  under her sole control.

  KEY BINDING     T7 is the important caveat: the mathematics proves "the holder
                  of THIS key signed it", not "Sana signed it". Linking a public
                  key to a real identity is the job of a certificate authority
                  and X.509 certificates, which this prototype does not implement.

  SCHEME AGREEMENT T10 shows that hash algorithm and padding scheme must be
                  agreed in advance; otherwise an honest signature is unverifiable.""")

    if keep:
        print(f"\n  files kept for inspection: {work}")
    else:
        shutil.rmtree(work, ignore_errors=True)
        print(f"\n  scenario directory removed (pass --keep to retain it)")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

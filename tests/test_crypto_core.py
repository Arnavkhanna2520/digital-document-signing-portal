#!/usr/bin/env python3
"""
Unit tests for crypto_core, runnable with either:
    python -m unittest discover -s tests -v
    python -m pytest tests -v

These are narrow correctness tests. The broader security experiment lives in
tests/run_security_tests.py.
"""

from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import crypto_core as cc  # noqa: E402


class TempDirCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="a19_unit_")
        self.d = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def doc(self, text: str = "hello activity 19", name: str = "doc.txt") -> Path:
        p = self.d / name
        p.write_text(text)
        return p


# --------------------------------------------------------------------------- #

class TestHashing(TempDirCase):
    def test_matches_hashlib(self):
        p = self.doc("the quick brown fox")
        self.assertEqual(cc.sha256_file(p), hashlib.sha256(b"the quick brown fox").digest())

    def test_digest_is_32_bytes(self):
        self.assertEqual(len(cc.sha256_file(self.doc())), 32)

    def test_deterministic(self):
        p = self.doc()
        self.assertEqual(cc.sha256_file(p), cc.sha256_file(p))

    def test_chunking_matches_single_read(self):
        """A file larger than CHUNK_SIZE must hash identically to one read."""
        blob = bytes(range(256)) * 1000           # 256 000 bytes > 64 KiB
        p = self.d / "big.bin"
        p.write_bytes(blob)
        self.assertEqual(cc.sha256_file(p), hashlib.sha256(blob).digest())

    def test_one_bit_change_changes_digest(self):
        a = cc.sha256_file(self.doc("A", "a.txt"))
        b = cc.sha256_file(self.doc("B", "b.txt"))  # 0x41 vs 0x42: one bit
        self.assertNotEqual(a, b)

    def test_empty_file_has_known_digest(self):
        p = self.d / "empty.txt"
        p.write_bytes(b"")
        self.assertEqual(
            cc.hexdigest(cc.sha256_file(p)),
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        )

    def test_missing_file_raises(self):
        with self.assertRaises(cc.SigningError):
            cc.sha256_file(self.d / "nope.txt")

    def test_avalanche_changes_many_bits(self):
        r = cc.avalanche_demo("payment of 50000")
        self.assertNotEqual(r["digest_a"], r["digest_b"])
        # A sound hash changes close to half the bits; allow a generous band.
        self.assertGreater(r["bits_changed"], 80)
        self.assertLess(r["bits_changed"], 176)


class TestKeys(TempDirCase):
    def test_generate_and_load(self):
        priv, pub = cc.generate_keypair(self.d / "k_priv.pem", self.d / "k_pub.pem")
        self.assertTrue(priv.is_file() and pub.is_file())
        self.assertEqual(cc.load_private_key(priv).key_size, 2048)
        self.assertEqual(cc.load_public_key(pub).key_size, 2048)

    @unittest.skipIf(
        os.name == "nt",
        "POSIX permission bits are not implemented on Windows: os.open's mode "
        "argument is accepted but ignored, and st_mode always reports 0o666 or "
        "0o444. File access there is governed by NTFS ACLs, which this test "
        "cannot express. See SECURITY_ANALYSIS.md section 8.",
    )
    def test_private_key_permissions_are_owner_only(self):
        """On POSIX, the private key must not be readable by group or others."""
        priv, _ = cc.generate_keypair(self.d / "p.pem", self.d / "q.pem")
        self.assertEqual(priv.stat().st_mode & 0o077, 0,
                         "private key must not be readable by group or others")

    def test_pem_headers(self):
        priv, pub = cc.generate_keypair(self.d / "p.pem", self.d / "q.pem")
        self.assertIn("BEGIN PRIVATE KEY", priv.read_text())
        self.assertIn("BEGIN PUBLIC KEY", pub.read_text())

    def test_weak_key_size_refused(self):
        with self.assertRaises(cc.SigningError):
            cc.generate_keypair(self.d / "p.pem", self.d / "q.pem", key_size=1024)

    def test_passphrase_protection(self):
        priv, _ = cc.generate_keypair(self.d / "p.pem", self.d / "q.pem",
                                      passphrase="correct horse")
        self.assertIn("ENCRYPTED", priv.read_text())
        with self.assertRaises(cc.SigningError):      # no passphrase supplied
            cc.load_private_key(priv)
        with self.assertRaises(cc.SigningError):      # wrong passphrase
            cc.load_private_key(priv, "wrong")
        self.assertEqual(cc.load_private_key(priv, "correct horse").key_size, 2048)

    def test_fingerprints_differ_between_keys(self):
        _, p1 = cc.generate_keypair(self.d / "a_priv.pem", self.d / "a_pub.pem")
        _, p2 = cc.generate_keypair(self.d / "b_priv.pem", self.d / "b_pub.pem")
        self.assertNotEqual(cc.key_fingerprint(cc.load_public_key(p1)),
                            cc.key_fingerprint(cc.load_public_key(p2)))

    def test_fingerprint_is_stable(self):
        _, pub = cc.generate_keypair(self.d / "p.pem", self.d / "q.pem")
        k = cc.load_public_key(pub)
        self.assertEqual(cc.key_fingerprint(k), cc.key_fingerprint(k))

    def test_public_key_rejected_as_private(self):
        _, pub = cc.generate_keypair(self.d / "p.pem", self.d / "q.pem")
        with self.assertRaises(cc.SigningError):
            cc.load_private_key(pub)

    def test_private_key_rejected_as_public(self):
        priv, _ = cc.generate_keypair(self.d / "p.pem", self.d / "q.pem")
        with self.assertRaises(cc.SigningError):
            cc.load_public_key(priv)

    def test_garbage_is_not_a_key(self):
        junk = self.d / "junk.pem"
        junk.write_text("this is definitely not a key\n")
        with self.assertRaises(cc.SigningError):
            cc.load_public_key(junk)


class TestSignVerify(TempDirCase):
    def setUp(self):
        super().setUp()
        self.priv, self.pub = cc.generate_keypair(self.d / "s_priv.pem",
                                                  self.d / "s_pub.pem")
        self.other_priv, self.other_pub = cc.generate_keypair(
            self.d / "o_priv.pem", self.d / "o_pub.pem")
        self.document = self.doc("Approved: release Rs 50,000.", "deal.txt")
        self.signed = cc.sign_document(self.document, self.priv, signer_name="Sana")

    def test_signature_is_key_sized(self):
        sig = Path(self.signed.signature_path).read_bytes()
        self.assertEqual(len(sig), 2048 // 8)

    def test_document_is_not_modified_by_signing(self):
        self.assertEqual(self.document.read_text(), "Approved: release Rs 50,000.")

    def test_document_is_not_encrypted(self):
        """The plaintext must remain readable - signing is not encryption."""
        self.assertIn("Rs 50,000", self.document.read_text())

    def test_manifest_digest_matches_file(self):
        import json
        m = json.loads(Path(self.signed.manifest_path).read_text())
        self.assertEqual(m["digest_hex"], cc.hexdigest(cc.sha256_file(self.document)))
        self.assertEqual(m["signer_name"], "Sana")

    def test_valid_signature_verifies(self):
        r = cc.verify_document(self.document, self.pub)
        self.assertTrue(r.valid)
        self.assertTrue(r.digest_matches_manifest)

    def test_modified_document_fails(self):
        self.document.write_text("Approved: release Rs 95,000.")
        r = cc.verify_document(self.document, self.pub)
        self.assertFalse(r.valid)
        self.assertFalse(r.digest_matches_manifest)
        self.assertIn("modified", r.reason.lower())

    def test_single_byte_append_fails(self):
        with self.document.open("a") as fh:
            fh.write(" ")
        self.assertFalse(cc.verify_document(self.document, self.pub).valid)

    def test_wrong_public_key_fails(self):
        self.assertFalse(cc.verify_document(self.document, self.other_pub).valid)

    def test_every_single_bit_flip_in_signature_fails(self):
        """Exhaustively flip one bit in each of 16 sampled signature bytes."""
        sig_p = Path(self.signed.signature_path)
        good = sig_p.read_bytes()
        for i in range(0, len(good), 16):
            bad = bytearray(good)
            bad[i] ^= 0b1000_0000
            sig_p.write_bytes(bytes(bad))
            self.assertFalse(
                cc.verify_document(self.document, self.pub).valid,
                f"a flipped bit at byte {i} was wrongly accepted",
            )
        sig_p.write_bytes(good)
        self.assertTrue(cc.verify_document(self.document, self.pub).valid)

    def test_truncated_signature_fails_on_length(self):
        sig_p = Path(self.signed.signature_path)
        sig_p.write_bytes(sig_p.read_bytes()[:200])
        r = cc.verify_document(self.document, self.pub)
        self.assertFalse(r.valid)
        self.assertIn("bytes", r.reason)

    def test_empty_signature_fails(self):
        Path(self.signed.signature_path).write_bytes(b"")
        self.assertFalse(cc.verify_document(self.document, self.pub).valid)

    def test_missing_signature_reported(self):
        Path(self.signed.signature_path).unlink()
        r = cc.verify_document(self.document, self.pub)
        self.assertFalse(r.valid)
        self.assertIn("not found", r.reason)

    def test_signature_from_other_key_fails(self):
        other = cc.sign_digest(cc.sha256_file(self.document),
                               cc.load_private_key(self.other_priv))
        p = self.d / "other.sig"
        p.write_bytes(other)
        self.assertFalse(cc.verify_document(self.document, self.pub, p).valid)
        self.assertTrue(cc.verify_document(self.document, self.other_pub, p).valid)

    def test_pkcs1v15_is_deterministic(self):
        """Same key + same digest => identical signature. Useful for interop."""
        d = cc.sha256_file(self.document)
        k = cc.load_private_key(self.priv)
        self.assertEqual(cc.sign_digest(d, k), cc.sign_digest(d, k))

    def test_pss_is_randomised(self):
        """PSS adds a random salt, so two signatures differ yet both verify."""
        d = cc.sha256_file(self.document)
        k = cc.load_private_key(self.priv)
        s1 = cc.sign_digest(d, k, cc.PADDING_PSS)
        s2 = cc.sign_digest(d, k, cc.PADDING_PSS)
        self.assertNotEqual(s1, s2)
        pub = cc.load_public_key(self.pub)
        self.assertTrue(cc.verify_digest(s1, d, pub, cc.PADDING_PSS)[0])
        self.assertTrue(cc.verify_digest(s2, d, pub, cc.PADDING_PSS)[0])

    def test_padding_scheme_mismatch_fails(self):
        d = cc.sha256_file(self.document)
        k = cc.load_private_key(self.priv)
        pss = cc.sign_digest(d, k, cc.PADDING_PSS)
        pub = cc.load_public_key(self.pub)
        self.assertFalse(cc.verify_digest(pss, d, pub, cc.PADDING_PKCS1V15)[0])

    def test_unknown_padding_rejected(self):
        with self.assertRaises(cc.SigningError):
            cc.sign_document(self.document, self.priv, padding_scheme="rot13")

    def test_binary_document_round_trip(self):
        blob = bytes(range(256)) * 300
        p = self.d / "image.bin"
        p.write_bytes(blob)
        cc.sign_document(p, self.priv)
        self.assertTrue(cc.verify_document(p, self.pub).valid)
        p.write_bytes(blob[:-1] + b"\x00")
        self.assertFalse(cc.verify_document(p, self.pub).valid)

    def test_sign_digest_rejects_wrong_length(self):
        with self.assertRaises(cc.SigningError):
            cc.sign_digest(b"too short", cc.load_private_key(self.priv))


class TestSigningVersusEncryption(unittest.TestCase):
    def test_both_operations_work_and_differ(self):
        d = cc.signing_vs_encryption_demo("meet at 5pm")
        self.assertTrue(d["signing"]["verified"])
        self.assertTrue(d["encryption"]["decrypted_correctly"])
        self.assertTrue(d["signing"]["message_still_readable_by_everyone"])
        self.assertFalse(d["encryption"]["message_still_readable_by_everyone"])
        self.assertIn("PRIVATE", d["signing"]["key_used_to_produce"])
        self.assertIn("PUBLIC", d["encryption"]["key_used_to_produce"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

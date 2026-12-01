"""
crypto_core.py
==============
Core cryptographic engine for the Digital Document Signing and Verification Portal.

Activity 19 - Cryptography and Network Security
Syllabus topic: Digital signatures and hash functions

This module implements the "hash-then-sign" paradigm:

        digest   = SHA-256(document)
        signature = RSA_PrivateKey( PKCS#1-v1.5-pad( DigestInfo(SHA-256, digest) ) )

Verification recomputes the digest from the document on hand and asks the
public key whether the signature could only have been produced by the matching
private key over *that exact* digest.

Design notes
------------
* RSA-2048 with SHA-256 is used by default (PKCS#1 v1.5 padding) because this is
  byte-for-byte compatible with:
        openssl dgst -sha256 -sign   private.pem -out doc.sig doc.txt
        openssl dgst -sha256 -verify public.pem  -signature doc.sig doc.txt
  That lets us verify our Python signatures with OpenSSL and vice-versa, which is
  the independent cross-check required by the activity.
* RSA-PSS (probabilistic, provably secure) is also offered via --padding pss so the
  randomised-vs-deterministic difference can be demonstrated in the presentation.
* Documents are hashed in 64 KiB chunks, so a 4 GB file costs the same memory as
  a 4 KB file. The signature is always computed over the 32-byte digest, never
  over the document itself - that is the whole point of hash-then-sign.

Only the Python standard library plus `cryptography` (which wraps OpenSSL) is used.
"""

from __future__ import annotations

import base64
import datetime as _dt
import hashlib
import json
import os
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional, Tuple

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #

CHUNK_SIZE = 64 * 1024          # 64 KiB streaming read
RSA_KEY_SIZE = 2048             # NIST-recommended minimum for new keys
RSA_PUBLIC_EXPONENT = 65537     # F4, the standard choice
HASH_NAME = "sha256"
SIGNATURE_SUFFIX = ".sig"       # raw signature bytes
MANIFEST_SUFFIX = ".sigmeta.json"   # human-readable metadata sidecar

PADDING_PKCS1V15 = "pkcs1v15"
PADDING_PSS = "pss"
SUPPORTED_PADDINGS = (PADDING_PKCS1V15, PADDING_PSS)


class SigningError(Exception):
    """Raised for recoverable, user-facing problems (bad key, missing file...)."""


# --------------------------------------------------------------------------- #
# 1. HASH FUNCTIONS
# --------------------------------------------------------------------------- #

def sha256_file(path: str | os.PathLike) -> bytes:
    """Return the raw 32-byte SHA-256 digest of a file, read in chunks."""
    p = Path(path)
    if not p.is_file():
        raise SigningError(f"Not a readable file: {p}")
    h = hashlib.sha256()
    with p.open("rb") as fh:
        while True:
            block = fh.read(CHUNK_SIZE)
            if not block:
                break
            h.update(block)
    return h.digest()


def sha256_bytes(data: bytes) -> bytes:
    """Return the raw 32-byte SHA-256 digest of an in-memory buffer."""
    return hashlib.sha256(data).digest()


def hexdigest(digest: bytes) -> str:
    """Lower-case hex rendering, the form OpenSSL and sha256sum print."""
    return digest.hex()


def avalanche_demo(text: str) -> dict:
    """
    Show the avalanche effect: flipping one bit of the input changes roughly
    half the bits of the digest. Used in the demo/presentation to motivate why
    a hash is a sound stand-in for the whole document.
    """
    original = text.encode()
    if not original:
        raise SigningError("Need at least one character for the avalanche demo.")
    tampered = bytearray(original)
    tampered[0] ^= 0b0000_0001          # flip exactly one bit
    d1 = sha256_bytes(bytes(original))
    d2 = sha256_bytes(bytes(tampered))
    differing_bits = sum(bin(a ^ b).count("1") for a, b in zip(d1, d2))
    return {
        "input_a": text,
        "input_b": bytes(tampered).decode(errors="replace"),
        "digest_a": hexdigest(d1),
        "digest_b": hexdigest(d2),
        "bits_changed": differing_bits,
        "bits_total": len(d1) * 8,
        "percent_changed": round(100 * differing_bits / (len(d1) * 8), 2),
    }


# --------------------------------------------------------------------------- #
# 2. KEY MANAGEMENT
# --------------------------------------------------------------------------- #

def generate_keypair(
    private_path: str | os.PathLike,
    public_path: str | os.PathLike,
    key_size: int = RSA_KEY_SIZE,
    passphrase: Optional[str] = None,
) -> Tuple[Path, Path]:
    """
    Generate an RSA key pair and write it as PEM.

    The private key is written with mode 0600 and may be wrapped with a
    passphrase (PKCS#8 + AES). The public key is PEM SubjectPublicKeyInfo,
    exactly what `openssl rsa -pubout` produces, so OpenSSL can consume it.
    """
    if key_size < 2048:
        raise SigningError("Refusing to generate a key smaller than 2048 bits.")

    private_key = rsa.generate_private_key(
        public_exponent=RSA_PUBLIC_EXPONENT, key_size=key_size
    )

    if passphrase:
        enc: serialization.KeySerializationEncryption = (
            serialization.BestAvailableEncryption(passphrase.encode())
        )
    else:
        enc = serialization.NoEncryption()

    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=enc,
    )
    pub_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    priv_p, pub_p = Path(private_path), Path(public_path)
    priv_p.parent.mkdir(parents=True, exist_ok=True)
    pub_p.parent.mkdir(parents=True, exist_ok=True)

    # Create the private key file with restrictive permissions from the start,
    # so there is no window where it is world-readable.
    #
    # PLATFORM NOTE: this is a POSIX guarantee only. Windows accepts the mode
    # argument and ignores it - file access there is governed by NTFS ACLs, and
    # the key inherits the permissions of the folder it is written into. On
    # Windows, keep key files inside your own user profile and rely on the
    # --passphrase option rather than on file permissions.
    fd = os.open(priv_p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(priv_pem)
    pub_p.write_bytes(pub_pem)
    return priv_p, pub_p


def load_private_key(path: str | os.PathLike, passphrase: Optional[str] = None):
    """Load a PEM/DER private key, raising a friendly error on failure."""
    p = Path(path)
    if not p.is_file():
        raise SigningError(f"Private key not found: {p}")
    data = p.read_bytes()
    pw = passphrase.encode() if passphrase else None
    try:
        key = serialization.load_pem_private_key(data, password=pw)
    except TypeError:
        raise SigningError(
            f"{p.name} is passphrase-protected. Re-run with --passphrase."
        )
    except ValueError as exc:
        raise SigningError(
            f"Could not load private key {p.name}: {exc}. "
            "Wrong passphrase, or the file is a public key / not a key at all."
        )
    if not isinstance(key, rsa.RSAPrivateKey):
        raise SigningError("Only RSA private keys are supported in this build.")
    return key


def load_public_key(path: str | os.PathLike):
    """Load a PEM public key, or extract one from a certificate-free PEM."""
    p = Path(path)
    if not p.is_file():
        raise SigningError(f"Public key not found: {p}")
    try:
        key = serialization.load_pem_public_key(p.read_bytes())
    except ValueError as exc:
        raise SigningError(f"Could not load public key {p.name}: {exc}")
    if not isinstance(key, rsa.RSAPublicKey):
        raise SigningError("Only RSA public keys are supported in this build.")
    return key


def key_fingerprint(public_key) -> str:
    """
    SHA-256 fingerprint of the DER SubjectPublicKeyInfo, printed in colon-separated
    hex. Lets a verifier state *which* key was used without shipping the key.
    """
    der = public_key.public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    fp = hashlib.sha256(der).hexdigest()
    return ":".join(fp[i : i + 2] for i in range(0, len(fp), 2))


# --------------------------------------------------------------------------- #
# 3. PADDING SELECTION
# --------------------------------------------------------------------------- #

def _padding_for(scheme: str, *, verifying: bool = False):
    scheme = scheme.lower()
    if scheme == PADDING_PKCS1V15:
        return padding.PKCS1v15()
    if scheme == PADDING_PSS:
        return padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.DIGEST_LENGTH
            if not verifying
            else padding.PSS.AUTO,
        )
    raise SigningError(
        f"Unknown padding '{scheme}'. Choose one of: {', '.join(SUPPORTED_PADDINGS)}"
    )


# --------------------------------------------------------------------------- #
# 4. SIGNING  (hash-then-sign)
# --------------------------------------------------------------------------- #

@dataclass
class SignResult:
    document: str
    document_bytes: int
    hash_algorithm: str
    digest_hex: str
    padding: str
    key_size_bits: int
    public_key_fingerprint: str
    signature_path: str
    manifest_path: str
    signature_b64: str
    signed_at_utc: str

    def pretty(self) -> str:
        return (
            f"  document     : {self.document} ({self.document_bytes} bytes)\n"
            f"  SHA-256      : {self.digest_hex}\n"
            f"  padding      : RSA {self.padding} / {self.key_size_bits}-bit key\n"
            f"  signer key fp: {self.public_key_fingerprint}\n"
            f"  signature    : {self.signature_path} "
            f"({len(base64.b64decode(self.signature_b64))} bytes)\n"
            f"  manifest     : {self.manifest_path}"
        )


def sign_document(
    document_path: str | os.PathLike,
    private_key_path: str | os.PathLike,
    signature_path: Optional[str | os.PathLike] = None,
    passphrase: Optional[str] = None,
    padding_scheme: str = PADDING_PKCS1V15,
    signer_name: str = "",
) -> SignResult:
    """
    Hash the document with SHA-256, sign the digest with the RSA private key and
    write a *detached* signature plus a JSON manifest.

    Detached signatures are used so that the original document is never altered -
    the file a recipient reads is bit-identical to the one that was signed.
    """
    doc = Path(document_path)
    digest = sha256_file(doc)
    private_key = load_private_key(private_key_path, passphrase)
    pad = _padding_for(padding_scheme)

    # The signature is computed over the 32-byte digest, declared as
    # "already hashed", which is literally the hash-then-sign construction.
    signature = private_key.sign(
        digest, pad, cryptography_prehashed(hashes.SHA256())
    )

    sig_p = Path(signature_path) if signature_path else doc.with_suffix(
        doc.suffix + SIGNATURE_SUFFIX
    )
    sig_p.parent.mkdir(parents=True, exist_ok=True)
    sig_p.write_bytes(signature)

    pub = private_key.public_key()
    manifest = {
        "activity": "Activity 19 - Digital Document Signing and Verification Portal",
        "document": doc.name,
        "document_bytes": doc.stat().st_size,
        "hash_algorithm": "SHA-256",
        "digest_hex": hexdigest(digest),
        "signature_algorithm": f"RSA-{padding_scheme.upper()} with SHA-256",
        "key_size_bits": private_key.key_size,
        "public_key_fingerprint_sha256": key_fingerprint(pub),
        "signature_base64": base64.b64encode(signature).decode(),
        "signer_name": signer_name,
        "signed_at_utc": _dt.datetime.now(_dt.timezone.utc).isoformat(
            timespec="seconds"
        ),
    }
    man_p = doc.with_suffix(doc.suffix + MANIFEST_SUFFIX)
    man_p.write_text(json.dumps(manifest, indent=2) + "\n")

    return SignResult(
        document=str(doc),
        document_bytes=manifest["document_bytes"],
        hash_algorithm="SHA-256",
        digest_hex=manifest["digest_hex"],
        padding=padding_scheme,
        key_size_bits=private_key.key_size,
        public_key_fingerprint=manifest["public_key_fingerprint_sha256"],
        signature_path=str(sig_p),
        manifest_path=str(man_p),
        signature_b64=manifest["signature_base64"],
        signed_at_utc=manifest["signed_at_utc"],
    )


def cryptography_prehashed(algo):
    """
    Small indirection so the import of Prehashed stays in one place.
    Prehashed tells the backend "this input is already a digest, do not hash it
    again" - without it we would be signing SHA-256(SHA-256(doc)).
    """
    from cryptography.hazmat.primitives.asymmetric.utils import Prehashed

    return Prehashed(algo)


# --------------------------------------------------------------------------- #
# 5. VERIFICATION
# --------------------------------------------------------------------------- #

@dataclass
class VerifyResult:
    valid: bool
    reason: str
    document: str
    recomputed_digest_hex: str
    expected_digest_hex: Optional[str]
    digest_matches_manifest: Optional[bool]
    public_key_fingerprint: str
    padding: str

    def pretty(self) -> str:
        banner = "SIGNATURE VALID" if self.valid else "SIGNATURE INVALID"
        mark = "[ OK ]" if self.valid else "[FAIL]"
        lines = [
            f"{mark} {banner}",
            f"  document          : {self.document}",
            f"  recomputed SHA-256: {self.recomputed_digest_hex}",
        ]
        if self.expected_digest_hex is not None:
            lines.append(f"  digest in manifest: {self.expected_digest_hex}")
            lines.append(
                f"  digest comparison : "
                f"{'match' if self.digest_matches_manifest else 'MISMATCH - document altered'}"
            )
        lines.append(f"  verifier key fp   : {self.public_key_fingerprint}")
        lines.append(f"  padding           : RSA {self.padding} / SHA-256")
        lines.append(f"  verdict           : {self.reason}")
        return "\n".join(lines)


def verify_document(
    document_path: str | os.PathLike,
    public_key_path: str | os.PathLike,
    signature_path: Optional[str | os.PathLike] = None,
    manifest_path: Optional[str | os.PathLike] = None,
    padding_scheme: str = PADDING_PKCS1V15,
) -> VerifyResult:
    """
    Recompute SHA-256 over the document as it exists *now* and ask the public key
    whether the supplied signature matches that digest.

    Returns a VerifyResult rather than raising, so every failure mode (tampered
    document, wrong key, corrupt signature) is reported uniformly.
    """
    doc = Path(document_path)
    sig_p = Path(signature_path) if signature_path else doc.with_suffix(
        doc.suffix + SIGNATURE_SUFFIX
    )
    man_p = Path(manifest_path) if manifest_path else doc.with_suffix(
        doc.suffix + MANIFEST_SUFFIX
    )

    digest = sha256_file(doc)
    digest_hex = hexdigest(digest)

    expected_hex = None
    digest_matches = None
    if man_p.is_file():
        try:
            expected_hex = json.loads(man_p.read_text()).get("digest_hex")
            if expected_hex:
                digest_matches = (expected_hex == digest_hex)
        except (json.JSONDecodeError, OSError):
            expected_hex = None

    public_key = load_public_key(public_key_path)
    fp = key_fingerprint(public_key)

    if not sig_p.is_file():
        return VerifyResult(
            False, f"Signature file not found: {sig_p}", str(doc), digest_hex,
            expected_hex, digest_matches, fp, padding_scheme,
        )

    signature = sig_p.read_bytes()
    expected_len = public_key.key_size // 8
    if padding_scheme == PADDING_PKCS1V15 and len(signature) != expected_len:
        return VerifyResult(
            False,
            f"Signature is {len(signature)} bytes but this {public_key.key_size}-bit "
            f"key produces {expected_len}-byte signatures - signature is truncated, "
            "padded or was made with a different key size.",
            str(doc), digest_hex, expected_hex, digest_matches, fp, padding_scheme,
        )

    try:
        public_key.verify(
            signature,
            digest,
            _padding_for(padding_scheme, verifying=True),
            cryptography_prehashed(hashes.SHA256()),
        )
    except InvalidSignature:
        if digest_matches is False:
            reason = (
                "Rejected. The document's digest no longer matches the digest that "
                "was signed - the document was modified after signing (integrity "
                "failure)."
            )
        else:
            reason = (
                "Rejected. The signature does not verify under this public key. "
                "Either the signature bytes are damaged, or it was produced by a "
                "different private key than the one paired with this public key "
                "(authentication failure)."
            )
        return VerifyResult(
            False, reason, str(doc), digest_hex, expected_hex, digest_matches,
            fp, padding_scheme,
        )

    return VerifyResult(
        True,
        "Accepted. The digest of this exact document was signed by the holder of "
        "the private key matching this public key: integrity and authenticity "
        "both hold, and the signer cannot later deny it (non-repudiation).",
        str(doc), digest_hex, expected_hex, digest_matches, fp, padding_scheme,
    )


# --------------------------------------------------------------------------- #
# 6. SIGNING  vs  ENCRYPTION  (conceptual demonstration)
# --------------------------------------------------------------------------- #

def signing_vs_encryption_demo(message: str, key_size: int = RSA_KEY_SIZE) -> dict:
    """
    Both operations use the same RSA key pair, but in opposite directions and for
    opposite goals. This routine performs all four operations on one message so the
    difference can be shown rather than merely asserted.

        SIGN    : private key -> anyone with the public key can check it   (authenticity)
        ENCRYPT : public  key -> only the private key holder can read it   (confidentiality)

    Note that the signature does NOT hide the message: the plaintext travels
    alongside it in the clear. That is the single most common misconception about
    digital signatures.
    """
    key = rsa.generate_private_key(
        public_exponent=RSA_PUBLIC_EXPONENT, key_size=key_size
    )
    pub = key.public_key()
    data = message.encode()

    # --- Signing: private key in, public key checks ---
    sig = key.sign(data, padding.PKCS1v15(), hashes.SHA256())
    signature_hides_message = message.encode() not in sig  # it is a digest, not the text
    try:
        pub.verify(sig, data, padding.PKCS1v15(), hashes.SHA256())
        sig_ok = True
    except InvalidSignature:
        sig_ok = False

    # --- Encryption: public key in, private key reads ---
    ct = pub.encrypt(
        data,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )
    pt = key.decrypt(
        ct,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )

    return {
        "message": message,
        "signing": {
            "key_used_to_produce": "PRIVATE key of the signer",
            "key_used_to_check": "PUBLIC key of the signer",
            "goal": "integrity + authentication + non-repudiation",
            "output_size_bytes": len(sig),
            "output_preview_b64": base64.b64encode(sig).decode()[:48] + "...",
            "verified": sig_ok,
            "message_still_readable_by_everyone": True,
            "message_bytes_absent_from_signature": signature_hides_message,
        },
        "encryption": {
            "key_used_to_produce": "PUBLIC key of the recipient",
            "key_used_to_check": "PRIVATE key of the recipient",
            "goal": "confidentiality",
            "output_size_bytes": len(ct),
            "output_preview_b64": base64.b64encode(ct).decode()[:48] + "...",
            "decrypted_correctly": pt == data,
            "message_still_readable_by_everyone": False,
        },
        "conclusion": (
            "Signing proves WHO sent it and that it was not changed; it does not "
            "conceal anything. Encryption conceals the content; on its own it proves "
            "nothing about the sender. Real protocols such as TLS and S/MIME apply "
            "both."
        ),
    }


# --------------------------------------------------------------------------- #
# 7. IN-MEMORY PRIMITIVES (used by the web portal, which never touches disk)
# --------------------------------------------------------------------------- #

def sign_digest(digest: bytes, private_key, padding_scheme: str = PADDING_PKCS1V15) -> bytes:
    """Sign a 32-byte SHA-256 digest that has already been computed."""
    if len(digest) != 32:
        raise SigningError("Expected a 32-byte SHA-256 digest.")
    return private_key.sign(
        digest, _padding_for(padding_scheme), cryptography_prehashed(hashes.SHA256())
    )


def verify_digest(
    signature: bytes, digest: bytes, public_key, padding_scheme: str = PADDING_PKCS1V15
) -> Tuple[bool, str]:
    """
    Verify a signature over a precomputed digest.
    Returns (valid, human-readable reason) instead of raising.
    """
    expected_len = public_key.key_size // 8
    if padding_scheme == PADDING_PKCS1V15 and len(signature) != expected_len:
        return False, (
            f"Signature is {len(signature)} bytes; a {public_key.key_size}-bit key "
            f"produces {expected_len}-byte signatures. The signature is damaged or "
            "truncated."
        )
    try:
        public_key.verify(
            signature,
            digest,
            _padding_for(padding_scheme, verifying=True),
            cryptography_prehashed(hashes.SHA256()),
        )
    except InvalidSignature:
        return False, (
            "The signature does not verify under this public key. The document was "
            "modified after signing, the signature bytes are damaged, or the "
            "signature was made by a different private key."
        )
    return True, (
        "This exact document was signed by the holder of the private key paired "
        "with this public key."
    )


def load_private_key_from_pem(pem: bytes, passphrase: Optional[str] = None):
    """Load a private key from PEM bytes already in memory."""
    pw = passphrase.encode() if passphrase else None
    try:
        key = serialization.load_pem_private_key(pem, password=pw)
    except TypeError:
        raise SigningError("That private key is passphrase-protected.")
    except ValueError as exc:
        raise SigningError(f"Not a usable private key: {exc}")
    if not isinstance(key, rsa.RSAPrivateKey):
        raise SigningError("Only RSA private keys are supported.")
    return key


def load_public_key_from_pem(pem: bytes):
    """Load a public key from PEM bytes already in memory."""
    try:
        key = serialization.load_pem_public_key(pem)
    except ValueError as exc:
        raise SigningError(
            f"Not a usable public key: {exc}. "
            "Did you upload a private key or the wrong file?"
        )
    if not isinstance(key, rsa.RSAPublicKey):
        raise SigningError("Only RSA public keys are supported.")
    return key

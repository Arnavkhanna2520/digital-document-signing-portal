# Digital Document Signing and Verification Portal

**Activity 19 — Cryptography and Network Security**
Syllabus topic: *Digital signatures and hash functions*

A local application that computes a **SHA-256** digest of a document, signs that
digest with an **RSA-2048 private key**, and verifies the signature with the
corresponding **public key**. It ships with a browser-based portal, a command
line tool, an 11-case security test matrix, and a cross-check against the OpenSSL
command line so the results are confirmed by a second, independent
implementation.

---

## Team

| Member | Role |
|---|---|
| Sana | Crypto core: hashing, key management, sign/verify |
| Ishan | Web portal UI and the CLI front end |
| Arnav | Test matrix, OpenSSL cross-verification, security analysis |

> Adjust the role split to match what each of you actually did before submitting.

---

## 1. What it does

```
          ┌────────────┐   SHA-256    ┌──────────┐   RSA private key   ┌───────────┐
document →│  hash it   │─ 32 bytes ──→│  sign it │──────────────────→ │ signature │
          └────────────┘              └──────────┘                     └───────────┘

          document + signature + public key
                      │
                      ▼
          ┌────────────────────────────────────────────┐
          │ recompute SHA-256 from the document on hand│
          │ RSA_verify(public key, signature, digest)  │ → VALID / INVALID
          └────────────────────────────────────────────┘
```

The construction is **hash-then-sign**:

```
digest    = SHA-256(document)
signature = RSA_sign( private_key, DigestInfo(SHA-256, digest) )     # PKCS#1 v1.5, RFC 8017
```

The private key operates on the 32-byte digest, never on the document. Step 6 of
the OpenSSL script proves this by recovering the signed `DigestInfo` structure
out of the signature and showing that the embedded digest equals the document's
own digest.

Signatures are **detached**: the document file is never altered or encrypted, so
what a recipient reads is bit-identical to what was signed.

---

## 2. Tools used

Only tools from the permitted list appear in this project.

| Tool | Used for |
|---|---|
| **Python 3.9+** | the application: hashing, key handling, sign, verify, the portal server, the tests |
| `cryptography` (Python) | RSA and SHA-256 primitives; a maintained binding over OpenSSL, so no home-made crypto |
| **OpenSSL** CLI | independent cross-verification, key generation, ASN.1 inspection of the signature |
| `sha256sum` (coreutils) | a third, unrelated confirmation of the digest |
| **Wireshark** | used in the analysis to observe that the portal's traffic stays on loopback and that a signature travels in the clear — see `docs/SECURITY_ANALYSIS.md` §7 |

No web framework is used: the portal runs on `http.server` from the Python
standard library.

---

## 3. Install and run

```bash
git clone <your-repo-url>
cd digital-document-signing-portal
python -m pip install -r requirements.txt       # only 'cryptography'
```

### The whole demonstration, one command

```bash
bash run_demo.sh            # PAUSE=1 bash run_demo.sh  to step through it
```

This generates keys, signs a document, then runs all four attacks, the 11-case
test matrix, the OpenSSL cross-check and the unit tests. **This is the script to
screen-record for the demo video.**

### The graphical portal

```bash
python src/portal.py        # then open http://127.0.0.1:8765
```

Three tabs: *Generate keys*, *Sign a document*, *Verify a document*. It binds to
the loopback interface only, so it is never reachable from the network.

### The command line tool

```bash
# 1. keys
python src/cli.py keygen --name sana
python src/cli.py keygen --name sana --passphrase "my secret"   # encrypted private key

# 2. hash
python src/cli.py hash sample_docs/project_agreement.txt

# 3. sign  (produces .sig and .sigmeta.json next to the document)
python src/cli.py sign sample_docs/project_agreement.txt \
       --key keys/sana_private.pem --signer "Sana"

# 4. verify  (exit status 0 = valid, 2 = invalid)
python src/cli.py verify sample_docs/project_agreement.txt \
       --key keys/sana_public.pem

# extras
python src/cli.py avalanche            # one input bit flipped -> ~50% of digest bits change
python src/cli.py compare              # signing vs encryption, side by side
python src/cli.py inspect keys/sana_public.pem
python src/cli.py sign doc.txt --key priv.pem --padding pss    # RSA-PSS instead of PKCS#1 v1.5
```

### The tests

```bash
python tests/run_security_tests.py     # the 11-scenario independent verification matrix
bash  openssl/cross_verify.sh          # 12 cross-implementation checks against OpenSSL
python -m unittest discover -s tests   # 38 unit tests
```

All three suites must report zero failures.

---

## 4. Independent verification

The activity asks for original and modified documents, correct and incorrect
public keys, and valid and damaged signatures. `tests/run_security_tests.py`
runs every combination and checks each outcome against a stated expectation.

| # | Document | Public key | Signature | Expected | What it proves |
|---|---|---|---|---|---|
| T1 | original | correct | valid | **VALID** | the honest path works |
| T2 | **modified** | correct | valid | INVALID | integrity |
| T3 | original | **wrong** | valid | INVALID | authentication |
| T4 | original | correct | **1 bit flipped** | INVALID | signature integrity |
| T5 | original | correct | **truncated (200/256 B)** | INVALID | rejected on length |
| T6 | original | correct | **made by another private key** | INVALID | a valid signature from the wrong signer still fails |
| T7 | original | the other signer's | that signer's | **VALID** | the maths proves *key ownership*, not identity |
| T8 | **modified** | the other signer's | that signer's | INVALID | tampering fails under every key |
| T9 | **one extra space** | correct | valid | INVALID | an invisible 1-byte edit breaks it |
| T10 | original | correct | **PSS verified as PKCS#1 v1.5** | INVALID | the padding scheme is part of the agreement |
| T11 | original | correct | PSS verified as PSS | **VALID** | correct scheme succeeds |

`openssl/cross_verify.sh` then does what no self-test can: it signs with OpenSSL
and verifies with our Python app, signs with our Python app and verifies with
OpenSSL, and confirms the digest with `openssl dgst`, `sha256sum` and our own
code. Three tools agreeing on the digest and two unrelated implementations
accepting each other's signatures means both follow RFC 8017 — the agreement is
on the standard, not on a shared bug.

T7 is the most interesting result: Ishan's signature verifies perfectly under
Ishan's public key. The mathematics only ever proves *"the holder of this private
key signed this document"*. Binding a key to a **person** requires an X.509
certificate issued by a certificate authority, which this prototype deliberately
does not implement. See `docs/SECURITY_ANALYSIS.md` §5.

---

## 5. Signing is not encryption

The same RSA key pair, used in opposite directions for opposite goals:

| | Digital signature | Encryption |
|---|---|---|
| produced with | **private** key of the signer | **public** key of the recipient |
| checked with | **public** key of the signer | **private** key of the recipient |
| goal | integrity, authentication, non-repudiation | confidentiality |
| hides the content? | **no** — the document stays readable by anyone | **yes** |
| output | 256 bytes, fixed, regardless of document size | grows with the message |

`python src/cli.py compare` performs all four operations on one message so the
difference can be seen rather than asserted. This is the single most common
misconception about digital signatures: a signed document is **not** a secret
document.

---

## 6. Repository layout

```
digital-document-signing-portal/
├── README.md
├── requirements.txt
├── run_demo.sh                   one-command demonstration (record this)
├── src/
│   ├── crypto_core.py            hashing, keys, sign, verify — the engine
│   ├── cli.py                    command line front end
│   └── portal.py                 local web portal (stdlib http.server only)
├── openssl/
│   └── cross_verify.sh           independent cross-check against OpenSSL
├── tests/
│   ├── run_security_tests.py     the 11-scenario verification matrix
│   └── test_crypto_core.py       38 unit tests
├── sample_docs/
│   └── project_agreement.txt     the document used in the demo
└── docs/
    ├── SECURITY_ANALYSIS.md      threat model, limitations, Wireshark notes
    ├── DEMO_VIDEO_SCRIPT.md      shot-by-shot script for the 5–7 min video
    ├── AI_USAGE.md               which AI tools were used and how (required)
    └── presentation.pptx         the slide deck
```

---

## 7. Design decisions

**RSA-2048 with SHA-256, PKCS#1 v1.5 padding by default.** PKCS#1 v1.5 is
deterministic and is exactly what `openssl dgst -sha256 -sign` produces, which is
what makes the cross-verification byte-for-byte comparable. RSA-PSS is available
via `--padding pss` and is the better choice for new systems; T10 and T11 show
what happens when the two are mixed up.

**Digests are streamed in 64 KiB chunks**, so a 4 GB file costs the same memory
as a 4 KB one.

**Private keys are created with mode 0600** using `os.open` with the mode set at
creation time, so there is no window in which the file is world-readable. A
passphrase wraps the key in PKCS#8 + AES.

**Public key fingerprints** (SHA-256 of the DER `SubjectPublicKeyInfo`, printed
colon-separated) let a verifier state *which* key it used without shipping the
key itself.

**Verification returns a result object, never an exception**, so that every
failure mode — tampered document, wrong key, damaged signature, wrong padding —
is reported through one uniform path with a plain-English reason.

**The portal writes nothing to disk.** Documents, keys and signatures are held in
memory and handed back to the browser for download.

---

## 8. Known limitations

These are deliberate, and are discussed fully in `docs/SECURITY_ANALYSIS.md`.

1. **No PKI.** A public key is not bound to a human identity. Anyone can generate
   a key pair and call themselves Sana. Real deployments need X.509 certificates
   and a certificate authority.
2. **No trusted timestamp.** The manifest records a timestamp taken from the
   signer's own clock, so it is a claim rather than evidence. Real
   non-repudiation needs an RFC 3161 timestamp authority.
3. **The private key is pasted into the portal.** Acceptable for a teaching
   prototype where every step must be visible; unacceptable in production, where
   signing happens inside a smart card, HSM or OS key store so the key never
   leaves it.
4. **No revocation.** If a private key leaks, there is no CRL or OCSP to say so,
   and every past signature becomes doubtful.
5. **HTTP on loopback, not HTTPS.** Safe only because the traffic never leaves
   the machine. §7 of the security analysis shows this in Wireshark.

---

## 9. AI tool usage

Required by the submission guidelines and documented in
**`docs/AI_USAGE.md`** — which AI tools were used, for what, how the output was
verified and changed, and what was learned. Each team member should read that
file and edit the "what I learned" section in their own words before submitting.

---

## 10. References

- RFC 8017 — PKCS #1 v2.2: RSA Cryptography Specifications
- FIPS 180-4 — Secure Hash Standard (SHA-256)
- FIPS 186-5 — Digital Signature Standard
- NIST SP 800-57 Part 1 Rev. 5 — key management and key-size recommendations
- W. Stallings, *Cryptography and Network Security*, chapters on hash functions
  and digital signatures

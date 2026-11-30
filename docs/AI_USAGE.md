# AI Tool Usage Declaration

**Activity 19 — Digital Document Signing and Verification Portal**
Cryptography and Network Security

Required by the submission guidelines: which AI tools were used, for what purpose,
how the output was verified and modified, and what was learned.

> **Before you submit:** read this file, correct anything that does not match what
> your team actually did, and rewrite §4 in your own words. §4 is the part the
> evaluator cares about most, and it has to be yours. Each of the three of you
> should write your own paragraph there.

---

## 1. Which AI tools were used

| Tool | Version / access | Used by |
|---|---|---|
| **Claude (Anthropic)** | Claude Opus, via the Claude app | the whole team, for the scaffolding described below |

No other AI tool was used. In particular, no AI-generated code was accepted into
the cryptographic core without being checked against the standard and against
OpenSSL — see §3.

---

## 2. What each tool was used for

Be specific here rather than writing "used AI to make the project", which tells an
evaluator nothing.

| Purpose | Detail | AI's share of the work |
|---|---|---|
| Project structure | proposing the layout: `src/`, `tests/`, `openssl/`, `docs/`, and the split between a crypto core, a CLI and a portal | high — the structure was largely suggested |
| Boilerplate code | the `argparse` subcommand wiring in `cli.py`, the `BaseHTTPRequestHandler` plumbing in `portal.py`, the HTML and CSS of the portal page | high — this is standard, uninteresting scaffolding |
| Cryptographic core | the `cryptography` library calls for key generation, `Prehashed` signing and verification in `crypto_core.py` | moderate — drafted with AI, then checked line by line against RFC 8017 and the library documentation |
| Test design | suggesting the scenario matrix, including cases we had not thought of: the truncated signature (T5), the single-trailing-space edit (T9), and the PSS/PKCS#1-v1.5 mismatch (T10) | moderate — the idea of testing padding mismatch came from the AI and taught us something |
| OpenSSL cross-check | the `openssl dgst` and `openssl pkeyutl -verifyrecover` command sequences in `cross_verify.sh` | moderate — commands drafted with AI, then each one run by hand and checked against the OpenSSL manual pages |
| Documentation | drafting the README and the security analysis | high for structure, moderate for content; the threat-model table and the limitations were discussed as a team first |
| Wireshark procedure | which interface and display filters to use | low — we ran the captures ourselves |

---

## 3. How the AI output was verified and modified

This is the section that distinguishes using a tool from trusting a tool. Every
claim below is something a reader can re-run.

**Verified against a second, independent implementation.** The strongest check in
the project. `openssl/cross_verify.sh` signs with OpenSSL and verifies with our
Python code, and signs with our Python code and verifies with OpenSSL. Both
directions succeed. If the AI-drafted Python had misimplemented the padding or
hashed the digest twice, OpenSSL would reject the signature. It does not. We also
confirmed the digest with three unrelated tools (`openssl dgst`, `sha256sum`, our
own code) and all three agree.

**Verified against the standard, not against intuition.** We recovered the signed
structure out of the signature with
`openssl pkeyutl -verifyrecover | openssl asn1parse` (step 6 of the script). It
shows an ASN.1 `SEQUENCE` containing the SHA-256 OID and a 32-byte `OCTET STRING`
equal to the document's digest, exactly as RFC 8017 §9.2 specifies. That confirms
the code signs a `DigestInfo` over the digest rather than the raw document or a
double hash.

**Verified by testing the failure cases, not just the success case.** Working code
proves nothing about a verifier — a function that returns `True` unconditionally
passes the happy path. So the 11-case matrix and the 38 unit tests mostly check
that bad inputs are *rejected*: `test_every_single_bit_flip_in_signature_fails`
flips a bit in each of 16 sampled signature bytes and asserts that every one is
refused.

**Modifications we made to the AI's output.** The ones worth naming:

1. **Added `Prehashed`.** The first draft passed the document bytes to `.sign()`
   with a `SHA256()` algorithm, which lets the library hash internally. That works,
   but it hides the hash-then-sign step that this activity is specifically about.
   We changed it to hash explicitly and sign the digest with `Prehashed`, so the
   two steps are visible in the code. This also required being careful not to hash
   twice.
2. **Added the explicit signature-length check.** The draft relied on
   `InvalidSignature` for every failure. We added a length check first so a
   truncated signature produces a precise message ("200 bytes, expected 256")
   instead of a generic rejection, which made T5 a much clearer demonstration.
3. **Tightened private key file permissions.** The draft wrote the PEM with
   `Path.write_bytes` then `chmod 600`, leaving a brief window where the key was
   world-readable. We replaced it with `os.open(..., 0o600)` so the mode is set at
   creation.
4. **Rejected a suggestion.** An early draft of the portal offered to store
   generated private keys server-side so the user would not have to paste them
   again. We removed it: a web service holding users' signing keys is the exact
   anti-pattern that smart cards and HSMs exist to prevent, and keeping it would
   have contradicted §6.1 of our own security analysis.
5. **Corrected an overstatement in the documentation.** A draft of the README said
   the system "provides non-repudiation" flatly. That is wrong without key custody
   guarantees, a trusted timestamp and certificate binding. We rewrote it to say
   non-repudiation holds mathematically but not legally, and explained why in §6
   of the security analysis.
6. **Replaced `xxd` with `od`** in the shell script after it failed on a machine
   that did not have `xxd` installed — a reminder that AI-suggested commands assume
   a toolchain that may not be present.

**What we deliberately did not do.** We did not ask the AI to implement RSA or
SHA-256 from scratch, even though it would have. Hand-rolled crypto primitives are
how timing leaks and padding bugs get introduced, and a textbook implementation
would have been less trustworthy than the `cryptography` library, not more
impressive.

---

## 4. What we learned by using AI

> **Rewrite this section yourselves.** What is below is a set of honest prompts to
> react to, not text to submit as-is. One paragraph each.

Points you may want to address:

- **Where the AI was genuinely useful.** For us it was fastest at the parts that
  are tedious but well-trodden: argparse wiring, HTTP handler plumbing, CSS. It
  also proposed test cases we had not considered — the PSS/PKCS#1 mismatch (T10)
  taught us that the padding scheme is part of the agreement, not an
  implementation detail, which we had not appreciated before.
- **Where it was confidently wrong or subtly misleading.** The original
  non-repudiation wording was the clearest case: fluent, authoritative and
  overclaiming. The first signing implementation also hid the exact step we were
  supposed to be demonstrating. Both would have passed an unthinking read.
- **Why cross-verification mattered more than reading the code.** We could not have
  convinced ourselves the code was correct by reading it, because we were not yet
  fluent enough in the library's API to spot a subtle padding error. Checking it
  against OpenSSL turned "it looks right" into "a second implementation agrees",
  and that was the moment the project felt trustworthy.
- **What you now understand that you did not before.** For example: why signing a
  digest is as binding as signing a document (collision resistance), why a valid
  signature under the wrong key is still a rejection, why T7 means the hard problem
  in real systems is identity binding rather than mathematics, or what changed in
  your understanding of "signing is not encryption" once you saw the plaintext
  sitting readable next to the signature in Wireshark.
- **How your working method changed.** We ended up treating AI output the way we
  would treat a confident classmate's answer: a good starting point that has to be
  checked against the primary source — the RFC, the library documentation, and a
  second implementation — before it goes in the report.

---

## 5. Declaration

The team understands the cryptographic content of this submission and can explain
any part of the code without assistance. AI tools were used for scaffolding,
drafting and review as detailed above; the cryptographic design decisions, the
verification strategy and the security analysis were checked and are defended by
the team.

| Member | Signature | Date |
|---|---|---|
| Sana | | |
| Ishan | | |
| Arnav | | |

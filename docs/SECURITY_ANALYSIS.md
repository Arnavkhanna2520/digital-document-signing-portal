# Security Analysis

**Activity 19 — Digital Document Signing and Verification Portal**
Cryptography and Network Security

---

## 1. What a digital signature actually guarantees

A verified signature supports exactly three claims, and it is worth being precise
about each because the words are often used loosely.

**Integrity.** The document has not changed by even one bit since it was signed.
This comes from the hash function, not from RSA. Verification recomputes
SHA-256 over the file as it exists now; if anything differs, the digest differs,
and the signature no longer corresponds to it. Tests T2, T8 and T9 demonstrate
this, T9 with nothing more than an appended space character.

**Authentication.** The signature was produced by the holder of the private key
paired with the public key used to verify. This comes from RSA: only that private
key can produce a value which, raised to the public exponent, yields correctly
padded `DigestInfo`. Tests T3 and T6 demonstrate it.

**Non-repudiation.** The signer cannot later credibly deny having signed.
This is the weakest of the three and the most often overstated, because it is not
a purely mathematical property — it holds only if the private key was genuinely
under the signer's sole control. It rests on assumptions about key custody that
cryptography cannot verify on its own. §5 and §6 cover what this prototype is
missing before the claim could be made in earnest.

A verified signature does **not** provide confidentiality, does not prove *when*
something was signed, and does not prove *who* the key holder is as a human
being.

---

## 2. Why hash-then-sign, rather than signing the document

Three reasons, in order of importance.

**It is the only way to sign a document larger than the key.** A 2048-bit RSA key
operates on inputs of at most 256 bytes. The digest is always 32 bytes, so the
scheme works identically for a one-line note and a 4 GB video.

**Performance.** RSA is thousands of times slower per byte than SHA-256. Hashing
first means one cheap pass over the data and one expensive operation on 32 bytes,
rather than an expensive operation on every block.

**Security, provided the hash is sound.** Signing the digest is as binding as
signing the document *only because* SHA-256 is collision-resistant: nobody can
find two different documents with the same digest. If that ever fails, the scheme
fails with it — which is exactly what happened to MD5 and SHA-1.

The avalanche effect is why a 32-byte digest is a faithful stand-in. Running
`python src/cli.py avalanche` flips a single input bit and reports that roughly
half of the 256 digest bits change. There is no way to make a small, controlled
change to a digest by making a small change to the document.

### The MD5 and SHA-1 lesson

| Hash | Digest | Status | Collision cost when broken |
|---|---|---|---|
| MD5 | 128 bits | **broken since 2004** | seconds on a laptop |
| SHA-1 | 160 bits | **broken** (SHAttered, 2017; chosen-prefix 2020) | ~$45,000 of GPU time |
| SHA-256 | 256 bits | secure | no practical attack known |
| SHA-3 / SHA-512 | 256–512 bits | secure | no practical attack known |

A collision alone is enough to destroy non-repudiation: an attacker prepares two
documents with the same digest, has one signed, and attaches the signature to the
other. The signature verifies against both. This is not theoretical — it is how
the Flame malware obtained a fraudulent Microsoft code-signing certificate in
2012, by exploiting an MD5 collision.

This is why the choice of hash matters as much as the key size, and why this
project uses SHA-256.

---

## 3. Threat model

What we assume the attacker can do: read anything in transit, modify documents
and signatures at will, generate any number of their own key pairs, and present
whatever public key they like as belonging to someone else.

What we assume they cannot do: read the signer's private key, break RSA-2048, or
find a SHA-256 collision.

| # | Attack | Mitigated? | Mechanism | Test |
|---|---|---|---|---|
| A1 | Edit the document after signing | **Yes** | digest recomputed at verification | T2, T9 |
| A2 | Substitute a document wholesale | **Yes** | same as A1 | T2 |
| A3 | Forge a signature without the private key | **Yes** | RSA-2048 hardness | — |
| A4 | Sign with your own key and claim to be someone else | **Partly** | detected *if* the verifier has the genuine public key | T3, T6, T7 |
| A5 | Corrupt or truncate the signature in transit | **Yes** | padding check, then length check | T4, T5 |
| A6 | Downgrade the padding scheme | **Yes** | scheme is fixed by the verifier, not read from the signature | T10 |
| A7 | Replay a valid signature on a different document | **Yes** | the digest binds signature to document | T2 |
| A8 | Steal the private key | **No** | out of scope; needs an HSM or smart card | — |
| A9 | Backdate a signature | **No** | needs an RFC 3161 timestamp authority | — |
| A10 | Use a key the owner has already revoked | **No** | needs CRL or OCSP | — |
| A11 | Swap the public key en route to the verifier | **No** | needs PKI; this is attack A4's root cause | T7 |
| A12 | Exhaust server memory with a huge upload | **Yes** | 32 MiB request cap in the portal | — |

A4 and A11 are the same weakness seen from two sides, and they are the most
important finding of this project. The mathematics is sound; the *trust* is what
is missing.

---

## 4. Choice of parameters

**RSA-2048.** NIST SP 800-57 rates it at roughly 112 bits of security and
acceptable through 2030; 3072 bits is advised beyond that. `crypto_core.py`
refuses to generate anything below 2048 bits rather than letting a weak key be
produced by a typo in a flag.

**Public exponent 65537.** Large enough to avoid the small-exponent attacks that
affect e=3, small enough to keep verification fast, and standard everywhere.

**SHA-256.** 256-bit digest, so a birthday attack needs about 2^128 work.

**PKCS#1 v1.5 as the default padding.** Chosen for interoperability: it is
deterministic and byte-identical to `openssl dgst -sha256 -sign`, which is what
makes the cross-verification in `openssl/cross_verify.sh` a meaningful comparison.
Its weakness is historical — Bleichenbacher's 1998 adaptive chosen-ciphertext
attack applied to v1.5 *encryption*, and signature forgery is possible against
*careless implementations* that parse the padding loosely rather than
reconstructing and comparing it (the Kühn / Bleichenbacher-style low-exponent
forgeries). The `cryptography` library reconstructs the expected padding and
compares, which is the correct approach.

**RSA-PSS is available and is the better choice for a new system.** It is
randomised, so signing the same digest twice produces different signatures
(tested in `test_pss_is_randomised`), and it has a security proof in the random
oracle model that PKCS#1 v1.5 lacks. T10 shows that a PSS signature verified as
PKCS#1 v1.5 fails — the hash algorithm and the padding scheme must be agreed in
advance, or an honest signature becomes unverifiable.

---

## 5. The central limitation: no PKI

Test T7 is the result worth dwelling on in the presentation.

Ishan generates his own key pair, signs the document, and hands over the document,
the signature and *his* public key. Verification succeeds. The cryptography is
flawless. What has been proven is:

> "the holder of the private key corresponding to **this** public key signed
> **this** document"

and nothing more. The verifier has no way to know whose key that is. If the
attacker also controls the channel over which the public key arrives, they
substitute their own and the forgery is undetectable.

This is what X.509 certificates solve. A certificate is itself a signed
document — the certificate authority signs the statement *"this public key belongs
to this named entity"*. The verifier then only has to trust a small number of CA
root keys shipped with the operating system or browser, rather than obtaining
every signer's key over a trusted channel.

Everything this prototype does happens *inside* the leaf of that chain. Adding
real PKI would mean issuing X.509 certificates (`openssl req`/`openssl x509`),
validating the chain to a trusted root, checking validity dates, and consulting a
CRL or OCSP responder for revocation. That is the natural next step for this
project, and the honest answer to "is this production-ready?" is no, because of
this gap specifically.

---

## 6. Non-repudiation in practice

Mathematically, only Sana's private key could have produced the signature in T1.
Legally and practically, the claim needs four further things this prototype does
not have.

1. **Sole control of the key.** If the key sat in an unencrypted `.pem` on a
   shared laptop, "someone else used my key" is a credible defence. Smart cards
   and HSMs exist to make that defence impossible: the key is generated inside
   the device and cannot be exported, so signing requires physical possession plus
   a PIN. This project's `--passphrase` option is a weak approximation — it
   protects a key at rest but the key is still in RAM while signing.
2. **A trusted timestamp.** The manifest's `signed_at_utc` comes from the signer's
   own clock and can be set to anything. An RFC 3161 timestamp authority
   counter-signs the digest with its own trusted clock, which also keeps a
   signature meaningful after the signer's certificate expires.
3. **Certificate binding.** §5.
4. **Revocation.** If a key leaks on Tuesday, every signature it ever made becomes
   doubtful, including Monday's — unless a trusted timestamp proves the signature
   predates the compromise. Revocation infrastructure and timestamping work
   together.

---

## 7. Network observation with Wireshark

The portal speaks plain HTTP on `127.0.0.1:8765`. Two things are worth capturing
and showing in the demo video.

### 7a. Loopback traffic does not reach the network

```bash
# Capture on the real network interface while using the portal.
sudo wireshark -i eth0 -k -f "tcp port 8765"      # or wlan0
```

Expected result: **nothing at all**. The server is bound to `127.0.0.1`, so
packets never reach a network interface, and the HTTP-without-TLS choice is
therefore not an exposure. Capture on the loopback interface instead and the
traffic appears:

```bash
sudo wireshark -i lo -k -f "tcp port 8765"
# Wireshark filter bar:  http.request.uri contains "/api/"
```

Follow the HTTP stream for `POST /api/sign` and the private key PEM is visible in
the JSON body. This is the demonstration of limitation 3 in the README: the design
is acceptable because the data never leaves the machine, and would be
unacceptable the moment the bind address changed to `0.0.0.0`.

### 7b. A signature travels in the clear

Capture the `POST /api/verify` request and note that the document content is
plainly readable in the body alongside the base64 signature. Nothing about
signing conceals it. This is §5 of the README made visible on the wire, and it is
the most convincing way to show that signing is not encryption.

Useful display filters:

| Filter | Shows |
|---|---|
| `http.request.method == "POST"` | every signing and verification request |
| `http.request.uri contains "/api/sign"` | the signing request, private key included |
| `json` | the decoded request bodies |
| `tcp.port == 8765 && tcp.flags.syn == 1` | connection setup on loopback only |

### 7c. For contrast: how a real deployment looks

Capture an HTTPS page load (`tcp.port == 443`), and the same filters reveal only
`Application Data` records. TLS supplies the confidentiality the portal lacks, and
the server certificate inside the `Server Hello` is itself a digital signature
chain being verified — the same operation this project implements, running
automatically in the browser. Pointing that out ties the activity to something the
audience uses every day.

> Wireshark needs capture privileges. On Linux:
> `sudo usermod -aG wireshark $USER` then log out and back in.

---

## 8. Implementation-level precautions taken

| Concern | What the code does |
|---|---|
| Home-made crypto | none; `cryptography` (over OpenSSL) supplies all primitives |
| Private key file permissions | `os.open(..., 0o600)` at creation, so there is no world-readable window. **POSIX only** — Windows accepts the mode and ignores it, governing access by NTFS ACLs instead, so the key inherits its folder's permissions. We found this by running the unit tests on Windows, where `st_mode & 0o077` came back as `0o66` rather than `0`. The test is now skipped there with that reason recorded, and on Windows the `--passphrase` option, not file permissions, is what protects a key at rest |
| Private key at rest | optional PKCS#8 + AES passphrase wrapping |
| Large files | SHA-256 streamed in 64 KiB chunks; memory use is constant |
| Signature length confusion | explicit length check before the RSA operation |
| Padding downgrade | the scheme is supplied by the verifier, never read from the signature |
| Error handling | verification returns a result object with a reason, so no failure path is silently swallowed |
| Information leakage | the portal never returns a traceback to the browser |
| Resource exhaustion | 32 MiB request cap |
| Browser-side injection | all values inserted into the DOM are HTML-escaped; a strict CSP is sent; the page loads no external resources |
| Accidental key commit | `.gitignore` excludes `*.pem`, `*.sig`, `keys/` |
| Double hashing | `Prehashed` is used explicitly, so the digest is signed once rather than hashed again |

A deliberate non-precaution: verification is **not** constant-time. It does not
need to be. Everything it touches — the document, the signature, the public key —
is public, so there is no secret whose comparison timing could leak.

---

## 9. Conclusion

The cryptography in this project is correct, and that is verified rather than
asserted: 38 unit tests, an 11-case scenario matrix, and 12 cross-implementation
checks in which OpenSSL and the Python application accept each other's signatures
and three independent tools agree on the digest.

The honest summary of what was built is that the **primitive** is sound and the
**trust infrastructure** is absent. Integrity and authentication hold completely
within the model. Non-repudiation holds mathematically but not yet legally,
because nothing binds a key to a person (§5), nothing proves when a signature was
made (§6.2), and nothing can withdraw a compromised key (§6.4).

That gap is the real lesson. Secure systems fail far more often at key management,
identity binding and revocation than at the mathematics — and this project, by
implementing the mathematics correctly and then showing exactly where it stops
being enough, makes that concrete rather than abstract.

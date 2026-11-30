# Demo Video Script

**Activity 19 — Digital Document Signing and Verification Portal**
Target length: **5–7 minutes**. Three speakers.

---

## Before you record

```bash
cd digital-document-signing-portal
python -m pip install -r requirements.txt
bash run_demo.sh            # confirm it runs clean, then delete demo_run/
rm -rf demo_run
```

- Terminal font at 16–18 pt. A dark theme reads better after video compression.
- Maximise the terminal; a small window makes 64-character digests unreadable.
- Close notifications and anything personal on screen.
- Record at 1080p. Narrate live if you can — voice-over added later tends to
  drift out of sync with the terminal.
- `PAUSE=1 bash run_demo.sh` waits for Enter between sections if you want to talk
  over each one. Otherwise run the commands individually, as laid out below.

---

## Shot list

### 0:00 – 0:30 · Opening (speaker 1)

On screen: `README.md`, the diagram at §1.

> "Activity 19: a document signing and verification portal. We hash a document
> with SHA-256, sign the 32-byte digest with an RSA-2048 private key, and verify
> it with the public key. The point of the demo is not that it works — it's that
> we can show exactly how it breaks."

Name the three guarantees: integrity, authentication, non-repudiation.

---

### 0:30 – 1:10 · Why a digest can stand in for the document (speaker 1)

```bash
python src/cli.py avalanche --text "Release Rs 50,000 to the vendor"
```

> "One bit of the input flipped. Roughly half the digest bits changed. There's no
> way to make a small, controlled change to the digest by making a small change to
> the document — which is why signing 32 bytes is as binding as signing the whole
> file."

**Point at the percentage on screen.** This is the most important 30 seconds of
the first half; don't rush it.

---

### 1:10 – 1:45 · Keys (speaker 2)

```bash
python src/cli.py keygen --name sana
python src/cli.py keygen --name ishan
```

> "Two unrelated key pairs: Sana is our genuine signer, Ishan is an outsider.
> Private key signs and stays secret — note the file is mode 600. Public key
> verifies and can be published. Different fingerprints, so these keys have
> nothing to do with each other."

---

### 1:45 – 2:30 · Sign and verify, the honest case (speaker 2)

```bash
python src/cli.py sign sample_docs/project_agreement.txt \
       --key keys/sana_private.pem --signer "Sana"
```

> "SHA-256 digest, then a 256-byte signature. Two things to notice: the signature
> is 256 bytes whatever the document's size, and the document itself is untouched
> and still perfectly readable. We did not encrypt anything."

```bash
cat sample_docs/project_agreement.txt            # still readable
python src/cli.py verify sample_docs/project_agreement.txt \
       --key keys/sana_public.pem
```

> "Valid. The digest was recomputed from the file on disk and the signature checks
> out under Sana's public key."

---

### 2:30 – 4:15 · The four attacks (speaker 3) — **the heart of the video**

Spend the most time here. Say what you expect *before* each command runs.

**Attack 1 — tamper with the document.**

```bash
sed -i 's/Rs 50,000/Rs 95,000/' sample_docs/project_agreement.txt
python src/cli.py verify sample_docs/project_agreement.txt --key keys/sana_public.pem
```

> "Rs 50,000 became Rs 95,000. Nine characters. Invalid — the digest no longer
> matches what was signed. That's integrity."

**Attack 2 — wrong public key.**

```bash
git checkout sample_docs/project_agreement.txt       # restore
python src/cli.py verify sample_docs/project_agreement.txt --key keys/ishan_public.pem
```

> "Untouched document, genuine signature, but verified with Ishan's key. Invalid.
> That's authentication."

**Attack 3 — damage the signature.**

```bash
python - sample_docs/project_agreement.txt.sig /tmp/damaged.sig <<'PY'
import sys, pathlib
b = bytearray(pathlib.Path(sys.argv[1]).read_bytes()); b[64] ^= 1
pathlib.Path(sys.argv[2]).write_bytes(bytes(b))
PY
python src/cli.py verify sample_docs/project_agreement.txt \
       --key keys/sana_public.pem --signature /tmp/damaged.sig
```

> "One bit out of 2048 in the signature. Invalid."

**Attack 4 — a perfect signature from the wrong signer.** *This is the one that
will get you marks.*

```bash
python src/cli.py sign sample_docs/project_agreement.txt \
       --key keys/ishan_private.pem --out /tmp/ishan.sig
python src/cli.py verify sample_docs/project_agreement.txt \
       --key keys/sana_public.pem --signature /tmp/ishan.sig     # invalid
python src/cli.py verify sample_docs/project_agreement.txt \
       --key keys/ishan_public.pem --signature /tmp/ishan.sig    # VALID
```

> "Ishan's signature is mathematically perfect — it verifies under his own public
> key. All the maths ever proves is 'the holder of *this* key signed it', never
> 'Sana signed it'. Binding a key to a person needs a certificate authority, and
> that's the one thing our prototype deliberately doesn't have."

---

### 4:15 – 4:45 · Independent verification against OpenSSL (speaker 1)

```bash
bash openssl/cross_verify.sh
```

Let it scroll, then scroll back to **step 6**:

> "This is the proof we're not just agreeing with ourselves. OpenSSL verifies our
> Python signatures and our Python code verifies OpenSSL's. And here — applying
> the public key to the signature recovers the ASN.1 structure that was signed:
> the SHA-256 object identifier and a 32-byte digest identical to the document's.
> That's hash-then-sign, visible."

---

### 4:45 – 5:30 · The portal (speaker 2)

```bash
python src/portal.py
```

In the browser: generate keys, sign the agreement, verify it (green), then edit
one character of the file and verify again (red).

> "Same engine behind a browser UI. Loopback only — nothing is exposed on the
> network, and nothing is written to disk."

*(Optional, if you captured it: 15 seconds of Wireshark on `lo` with filter
`http.request.uri contains "/api/"`, showing the document plainly readable in the
request body — the clearest possible proof that signing is not encryption.)*

---

### 5:30 – 6:15 · Test matrix and signing-vs-encryption (speaker 3)

```bash
python tests/run_security_tests.py | tail -40
```

> "Eleven scenarios, every combination the activity asks for, each checked against
> a stated expectation. Zero failures. Plus 38 unit tests."

```bash
python src/cli.py compare
```

> "Same key pair, opposite directions. Sign with the private key, anyone checks
> with the public key — that's authenticity. Encrypt with the public key, only the
> private key reads it — that's confidentiality. A signed document is not a secret
> document."

---

### 6:15 – 7:00 · Close (all three)

> "What we learned: the mathematics is the easy part. Integrity and authentication
> hold completely. Non-repudiation holds mathematically but not legally, because
> nothing here binds a key to a person, nothing proves when a signature was made,
> and nothing can revoke a stolen key. Those are the problems real PKI solves, and
> finding the exact point where our correct implementation stops being enough was
> the most useful part of the exercise."

End on the summary table in the README.

---

## Checklist

- [ ] Every claim is shown on screen, not just asserted
- [ ] All four attacks demonstrated, with the expectation stated first
- [ ] Attack 4 (valid signature, wrong signer) explained properly — the key insight
- [ ] OpenSSL cross-check shown, step 6 called out
- [ ] Portal shown with both a green and a red result
- [ ] Signing-vs-encryption distinction stated explicitly
- [ ] Limitations acknowledged out loud
- [ ] All three members speak
- [ ] Runtime between 5:00 and 7:00
- [ ] Digests and fingerprints legible in the recording
- [ ] No private keys from a real account on screen

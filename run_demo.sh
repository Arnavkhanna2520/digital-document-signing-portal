#!/usr/bin/env bash
#
# run_demo.sh - the complete demonstration, start to finish, in one command.
#
# Activity 19 - Digital Document Signing and Verification Portal
#
# This is the script to screen-record for the demo video. Every step prints what
# it is about to do and why, then does it.
#
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-python3}"
CLI="$ROOT/src/cli.py"
DEMO="$ROOT/demo_run"
PAUSE="${PAUSE:-0}"          # PAUSE=1 waits for Enter between sections

step() {
  printf '\n\033[1;36m%s\033[0m\n' "============================================================================"
  printf '\033[1;36m %s\033[0m\n' "$1"
  printf '\033[1;36m%s\033[0m\n' "============================================================================"
  [ "$PAUSE" = "1" ] && read -r -p "  (press Enter) " _ || true
}
note() { printf '\033[0;90m  %s\033[0m\n' "$1"; }

rm -rf "$DEMO"; mkdir -p "$DEMO/keys"
cp "$ROOT/sample_docs/project_agreement.txt" "$DEMO/agreement.txt"

step "PART 0  What we are building"
note "A document is hashed with SHA-256, the 32-byte digest is signed with an"
note "RSA-2048 private key, and anyone holding the matching public key can check"
note "that this exact document was signed by the holder of that private key."
note ""
note "   digest    = SHA-256(document)              <- hash function"
note "   signature = RSA_sign(private_key, digest)  <- digital signature"
note "   verify    = RSA_verify(public_key, signature, SHA-256(document))"

step "PART 1  Why we can sign a 32-byte digest instead of the whole document"
$PY "$CLI" avalanche --text "Release Rs 50,000 to the vendor"

step "PART 2  Generate two key pairs: Sana (the signer) and Ishan (an outsider)"
$PY "$CLI" keygen --name sana  --outdir "$DEMO/keys" --force
echo
$PY "$CLI" keygen --name ishan --outdir "$DEMO/keys" --force
note ""
note "The two fingerprints are unrelated. Only sana_private.pem can produce a"
note "signature that sana_public.pem will accept."

step "PART 3  Hash and sign the agreement with Sana's PRIVATE key"
$PY "$CLI" sign "$DEMO/agreement.txt" --key "$DEMO/keys/sana_private.pem" --signer "Sana"

step "PART 4  Verify with Sana's PUBLIC key - the honest case"
$PY "$CLI" verify "$DEMO/agreement.txt" --key "$DEMO/keys/sana_public.pem"

step "PART 5  ATTACK 1 - modify the document after it was signed"
note "Changing clause 2 from Rs 50,000 to Rs 95,000. Nothing else is touched."
sed -i.bak 's/Rs 50,000/Rs 95,000/' "$DEMO/agreement.txt" && rm -f "$DEMO/agreement.txt.bak"
grep -n "Rs 95,000" "$DEMO/agreement.txt" | sed 's/^/    /'
echo
$PY "$CLI" verify "$DEMO/agreement.txt" --key "$DEMO/keys/sana_public.pem"
note ""
note "INTEGRITY holds: the recomputed digest differs from the signed digest."

step "PART 6  ATTACK 2 - wrong public key"
note "Restoring the original document first, then verifying with Ishan's key."
sed -i.bak 's/Rs 95,000/Rs 50,000/' "$DEMO/agreement.txt" && rm -f "$DEMO/agreement.txt.bak"
$PY "$CLI" verify "$DEMO/agreement.txt" --key "$DEMO/keys/ishan_public.pem"
note ""
note "AUTHENTICATION holds: this signature did not come from Ishan's key pair."

step "PART 7  ATTACK 3 - damage the signature (flip one single bit)"
$PY - "$DEMO/agreement.txt.sig" "$DEMO/damaged.sig" <<'PYX'
import sys, pathlib
b = bytearray(pathlib.Path(sys.argv[1]).read_bytes())
b[64] ^= 0b0000_0001
pathlib.Path(sys.argv[2]).write_bytes(bytes(b))
print(f"    flipped 1 bit of byte 64 in a {len(b)}-byte signature")
PYX
echo
$PY "$CLI" verify "$DEMO/agreement.txt" --key "$DEMO/keys/sana_public.pem" \
    --signature "$DEMO/damaged.sig"

step "PART 8  ATTACK 4 - a perfectly valid signature from the WRONG signer"
note "Ishan signs the same document with HIS private key, then we verify with"
note "Sana's public key. The signature is well formed - and still rejected."
$PY "$CLI" sign "$DEMO/agreement.txt" --key "$DEMO/keys/ishan_private.pem" \
    --out "$DEMO/ishan.sig" --signer "Ishan" >/dev/null
$PY "$CLI" verify "$DEMO/agreement.txt" --key "$DEMO/keys/sana_public.pem" \
    --signature "$DEMO/ishan.sig"
note ""
note "Now the same signature under Ishan's own public key:"
echo
$PY "$CLI" verify "$DEMO/agreement.txt" --key "$DEMO/keys/ishan_public.pem" \
    --signature "$DEMO/ishan.sig"
note ""
note "The maths proves 'the holder of THIS key signed it', not 'Sana signed it'."
note "Binding a key to a person is the job of a certificate authority."

step "PART 9  Signing is not encryption"
$PY "$CLI" compare --text "Release Rs 50,000 to the vendor"

step "PART 10  The full test matrix (11 scenarios)"
$PY "$ROOT/tests/run_security_tests.py"

step "PART 11  Independent cross-check against OpenSSL"
bash "$ROOT/openssl/cross_verify.sh"

step "PART 12  Unit tests"
$PY -m unittest discover -s "$ROOT/tests" -p "test_*.py" 2>&1 | tail -5

step "DEMO COMPLETE"
note "Artefacts from this run are in: $DEMO"
note "To show the graphical portal, run:  python src/portal.py"
note "then open http://127.0.0.1:8765 in a browser."

#!/usr/bin/env python3
"""
portal.py - the local web portal front end.

Activity 19 - Digital Document Signing and Verification Portal

A small HTTP server (Python standard library only, no Flask/Django) bound to
127.0.0.1 that serves a single-page UI for:

    1. generating an RSA-2048 key pair,
    2. hashing + signing a document with the private key,
    3. verifying a document against a public key and a signature.

Security properties of this deployment
--------------------------------------
* Binds to the loopback interface only, so nothing is exposed on the network.
* The document, the keys and the signature are processed in memory; the server
  writes nothing to disk unless the user clicks a download button in the browser.
* Sending a private key over the wire would be unacceptable in a real product -
  real signing happens inside a smart card, HSM or the OS key store so the private
  key never leaves it. Here the key is pasted in deliberately, because the point
  of the exercise is to see every step. The README states this limitation plainly.

Run:
    python src/portal.py            # then open http://127.0.0.1:8765
"""

from __future__ import annotations

import base64
import binascii
import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crypto_core as cc  # noqa: E402

HOST, PORT = "127.0.0.1", 8765
MAX_BODY = 32 * 1024 * 1024  # 32 MiB request cap, so a huge upload cannot exhaust RAM

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Digital Document Signing and Verification Portal</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
  :root{--bg:#0f1420;--card:#19202e;--line:#2b3447;--ink:#e8ecf4;--dim:#95a1b8;
        --ok:#2ecc8f;--bad:#ff6b6b;--acc:#5b9cff}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
       font:15px/1.55 ui-sans-serif,system-ui,"Segoe UI",Roboto,sans-serif}
  header{padding:26px 20px 18px;border-bottom:1px solid var(--line);text-align:center}
  header h1{margin:0 0 4px;font-size:21px;letter-spacing:.2px}
  header p{margin:0;color:var(--dim);font-size:13px}
  main{max-width:1060px;margin:0 auto;padding:22px 18px 60px}
  .tabs{display:flex;gap:8px;margin-bottom:18px;flex-wrap:wrap}
  .tabs button{flex:1;min-width:150px;padding:11px;border:1px solid var(--line);
    background:var(--card);color:var(--dim);border-radius:9px;cursor:pointer;font-size:14px}
  .tabs button.on{color:#fff;border-color:var(--acc);background:#1d2942}
  .card{background:var(--card);border:1px solid var(--line);border-radius:12px;
        padding:20px;margin-bottom:16px}
  .card h2{margin:0 0 4px;font-size:16px}
  .card .hint{margin:0 0 16px;color:var(--dim);font-size:13px}
  label{display:block;margin:12px 0 5px;font-size:13px;color:var(--dim)}
  input[type=text],input[type=file],textarea{width:100%;padding:9px 10px;
    background:#121825;border:1px solid var(--line);border-radius:7px;color:var(--ink);
    font-size:13px;font-family:inherit}
  textarea{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:11.5px;min-height:112px;
    resize:vertical;white-space:pre;overflow-wrap:normal}
  button.go{margin-top:16px;padding:11px 20px;border:0;border-radius:8px;
    background:var(--acc);color:#061024;font-weight:650;cursor:pointer;font-size:14px}
  button.go:disabled{opacity:.5;cursor:default}
  .grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
  @media(max-width:760px){.grid{grid-template-columns:1fr}}
  pre{background:#0c111b;border:1px solid var(--line);border-radius:8px;padding:12px;
      font-size:11.5px;overflow-x:auto;white-space:pre-wrap;word-break:break-all;margin:12px 0 0}
  .verdict{padding:13px 15px;border-radius:9px;margin-top:14px;font-weight:600;font-size:14px}
  .verdict.ok{background:#11362a;border:1px solid var(--ok);color:var(--ok)}
  .verdict.bad{background:#3a1b1b;border:1px solid var(--bad);color:var(--bad)}
  .verdict .why{display:block;margin-top:6px;font-weight:400;color:var(--ink);font-size:13px}
  .kv{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:11.5px;color:var(--dim);
      word-break:break-all;margin:4px 0}
  .kv b{color:var(--ink);font-weight:600}
  .steps{margin:14px 0 0;padding-left:20px;color:var(--dim);font-size:12.5px}
  footer{text-align:center;color:var(--dim);font-size:12px;padding:0 20px 30px}
  .hidden{display:none}
</style></head><body>
<header>
  <h1>Digital Document Signing and Verification Portal</h1>
  <p>SHA-256 digest &rarr; RSA-2048 signature &rarr; public-key verification
     &middot; runs entirely on 127.0.0.1</p>
</header>
<main>
  <div class="tabs">
    <button id="t1" class="on" onclick="tab(1)">1 &middot; Generate keys</button>
    <button id="t2" onclick="tab(2)">2 &middot; Sign a document</button>
    <button id="t3" onclick="tab(3)">3 &middot; Verify a document</button>
  </div>

  <!-- ------------------------------------------------ keygen -->
  <section id="p1" class="card">
    <h2>Generate an RSA key pair</h2>
    <p class="hint">The private key signs and must stay secret. The public key
       verifies and can be published. Only the public key is needed by a verifier.</p>
    <label>Signer name (used in the file names)</label>
    <input type="text" id="kname" value="sana" />
    <button class="go" onclick="keygen()">Generate RSA-2048 key pair</button>
    <div id="kout"></div>
  </section>

  <!-- ------------------------------------------------ sign -->
  <section id="p2" class="card hidden">
    <h2>Sign a document</h2>
    <p class="hint">The file is hashed with SHA-256 and only the 32-byte digest is
       signed. The document is never modified and never encrypted.</p>
    <div class="grid">
      <div>
        <label>Document to sign</label>
        <input type="file" id="sdoc" />
        <label>Signer name recorded in the manifest (optional)</label>
        <input type="text" id="sname" placeholder="Sana" />
      </div>
      <div>
        <label>Private key (PEM) &mdash; paste it or load the .pem file</label>
        <input type="file" id="skeyf" onchange="loadPem('skeyf','skey')" />
        <textarea id="skey" placeholder="-----BEGIN PRIVATE KEY-----"></textarea>
      </div>
    </div>
    <button class="go" onclick="sign()">Compute SHA-256 and sign</button>
    <div id="sout"></div>
  </section>

  <!-- ------------------------------------------------ verify -->
  <section id="p3" class="card hidden">
    <h2>Verify a document</h2>
    <p class="hint">The digest is recomputed from the file as it is right now and
       checked against the signature using the public key. Try a modified document,
       a mismatched public key, or a damaged signature.</p>
    <div class="grid">
      <div>
        <label>Document to verify</label>
        <input type="file" id="vdoc" />
        <label>Signature (.sig file, or base64)</label>
        <input type="file" id="vsigf" onchange="loadSig()" />
        <textarea id="vsig" placeholder="base64 signature"></textarea>
      </div>
      <div>
        <label>Public key (PEM) &mdash; paste it or load the .pem file</label>
        <input type="file" id="vkeyf" onchange="loadPem('vkeyf','vkey')" />
        <textarea id="vkey" placeholder="-----BEGIN PUBLIC KEY-----"></textarea>
      </div>
    </div>
    <button class="go" onclick="verify()">Recompute digest and verify</button>
    <div id="vout"></div>
  </section>

  <footer>Activity 19 &middot; Cryptography and Network Security &middot;
    hash-then-sign with SHA-256 and RSA-2048 (PKCS#1 v1.5)</footer>
</main>
<script>
function tab(n){for(let i=1;i<=3;i++){
  document.getElementById('p'+i).classList.toggle('hidden',i!==n);
  document.getElementById('t'+i).classList.toggle('on',i===n);}}

function b64(buf){let s='',a=new Uint8Array(buf);
  for(let i=0;i<a.length;i+=0x8000)s+=String.fromCharCode.apply(null,a.subarray(i,i+0x8000));
  return btoa(s);}
function fileB64(el){return new Promise((res,rej)=>{const f=el.files[0];
  if(!f)return rej(new Error('Choose a file first.'));
  const r=new FileReader();r.onload=()=>res({name:f.name,size:f.size,b64:b64(r.result)});
  r.onerror=()=>rej(new Error('Could not read the file.'));r.readAsArrayBuffer(f);});}
function loadPem(src,dst){const f=document.getElementById(src).files[0];if(!f)return;
  const r=new FileReader();r.onload=()=>document.getElementById(dst).value=r.result;
  r.readAsText(f);}
function loadSig(){const f=document.getElementById('vsigf').files[0];if(!f)return;
  const r=new FileReader();r.onload=()=>document.getElementById('vsig').value=b64(r.result);
  r.readAsArrayBuffer(f);}
async function api(path,body){const r=await fetch(path,{method:'POST',
  headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  return await r.json();}
function err(id,m){document.getElementById(id).innerHTML=
  '<div class="verdict bad">Error<span class="why">'+esc(m)+'</span></div>';}
function esc(s){return String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));}
function dl(name,text){const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([text]));a.download=name;a.click();}
let last={};

async function keygen(){
  const o=document.getElementById('kout');o.innerHTML='<p class="hint">Generating...</p>';
  const d=await api('/api/keygen',{name:document.getElementById('kname').value||'signer'});
  if(d.error)return err('kout',d.error);
  last.priv=d.private_pem;last.pub=d.public_pem;
  o.innerHTML='<div class="verdict ok">RSA-'+d.key_size+' key pair generated'+
    '<span class="why">Fingerprint (SHA-256 of the public key): '+esc(d.fingerprint)+'</span></div>'+
    '<p class="kv"><b>Private key</b> &mdash; keep secret, used to sign</p>'+
    '<pre>'+esc(d.private_pem)+'</pre>'+
    '<p class="kv"><b>Public key</b> &mdash; share freely, used to verify</p>'+
    '<pre>'+esc(d.public_pem)+'</pre>'+
    '<button class="go" onclick="dl(\\''+d.name+'_private.pem\\',last.priv)">Download private key</button> '+
    '<button class="go" onclick="dl(\\''+d.name+'_public.pem\\',last.pub)">Download public key</button>';
  document.getElementById('skey').value=d.private_pem;
  document.getElementById('vkey').value=d.public_pem;
}

async function sign(){
  const o=document.getElementById('sout');
  let f;try{f=await fileB64(document.getElementById('sdoc'));}catch(e){return err('sout',e.message);}
  const key=document.getElementById('skey').value.trim();
  if(!key)return err('sout','Paste or load a private key in PEM format.');
  o.innerHTML='<p class="hint">Hashing and signing...</p>';
  const d=await api('/api/sign',{filename:f.name,content_b64:f.b64,private_pem:key,
                                 signer:document.getElementById('sname').value});
  if(d.error)return err('sout',d.error);
  last.sig=d.signature_b64;last.man=d.manifest_json;last.fn=f.name;
  o.innerHTML='<div class="verdict ok">Document signed'+
    '<span class="why">Signed the 32-byte digest, not the '+d.document_bytes+
    '-byte document. The file on disk is unchanged.</span></div>'+
    '<p class="kv"><b>document</b> '+esc(f.name)+' ('+d.document_bytes+' bytes)</p>'+
    '<p class="kv"><b>SHA-256 digest</b> '+esc(d.digest_hex)+'</p>'+
    '<p class="kv"><b>signature</b> RSA-'+d.key_size+' / PKCS#1 v1.5, '+d.signature_bytes+' bytes</p>'+
    '<p class="kv"><b>signer key fingerprint</b> '+esc(d.fingerprint)+'</p>'+
    '<ol class="steps"><li>digest = SHA-256(document)</li>'+
    '<li>signature = RSA_sign(private key, digest)</li>'+
    '<li>send document + signature + public key (digest is recomputed, never sent as proof)</li></ol>'+
    '<pre>'+esc(d.signature_b64)+'</pre>'+
    '<button class="go" onclick="dlsig()">Download signature (.sig)</button> '+
    '<button class="go" onclick="dl(last.fn+\\'.sigmeta.json\\',last.man)">Download manifest</button>';
  document.getElementById('vsig').value=d.signature_b64;
}
function dlsig(){const bin=atob(last.sig),a=new Uint8Array(bin.length);
  for(let i=0;i<bin.length;i++)a[i]=bin.charCodeAt(i);
  const el=document.createElement('a');el.href=URL.createObjectURL(new Blob([a]));
  el.download=last.fn+'.sig';el.click();}

async function verify(){
  const o=document.getElementById('vout');
  let f;try{f=await fileB64(document.getElementById('vdoc'));}catch(e){return err('vout',e.message);}
  const key=document.getElementById('vkey').value.trim();
  const sig=document.getElementById('vsig').value.trim().replace(/\\s+/g,'');
  if(!key)return err('vout','Paste or load a public key in PEM format.');
  if(!sig)return err('vout','Provide the signature (.sig file or base64).');
  o.innerHTML='<p class="hint">Recomputing digest and verifying...</p>';
  const d=await api('/api/verify',{filename:f.name,content_b64:f.b64,
                                   public_pem:key,signature_b64:sig});
  if(d.error)return err('vout',d.error);
  o.innerHTML='<div class="verdict '+(d.valid?'ok':'bad')+'">'+
    (d.valid?'SIGNATURE VALID':'SIGNATURE INVALID')+
    '<span class="why">'+esc(d.reason)+'</span></div>'+
    '<p class="kv"><b>document</b> '+esc(f.name)+' ('+f.size+' bytes)</p>'+
    '<p class="kv"><b>recomputed SHA-256</b> '+esc(d.digest_hex)+'</p>'+
    '<p class="kv"><b>verifier key fingerprint</b> '+esc(d.fingerprint)+'</p>'+
    '<p class="kv"><b>guarantees</b> '+esc(d.guarantees)+'</p>';
}
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    server_version = "SigningPortal/1.0"

    # ------------------------------------------------------------------ utils
    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        # Defence-in-depth headers; the page uses no external resources at all.
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'unsafe-inline'; "
                         "script-src 'unsafe-inline'; connect-src 'self'")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj: dict) -> None:
        self._send(code, json.dumps(obj).encode(), "application/json")

    def _read_json(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0:
            raise cc.SigningError("Empty request body.")
        if n > MAX_BODY:
            raise cc.SigningError(
                f"Request too large ({n} bytes). The portal caps uploads at "
                f"{MAX_BODY // (1024*1024)} MiB; use the CLI for bigger files."
            )
        try:
            return json.loads(self.rfile.read(n))
        except json.JSONDecodeError:
            raise cc.SigningError("Malformed JSON in request body.")

    @staticmethod
    def _b64(data: str, what: str) -> bytes:
        try:
            return base64.b64decode(data, validate=True)
        except (binascii.Error, ValueError):
            raise cc.SigningError(
                f"The {what} is not valid base64. If you edited it by hand to "
                "simulate damage, upload the raw .sig file instead so the portal "
                "sees damaged signature bytes rather than damaged base64."
            )

    def log_message(self, fmt, *a):  # quieter console during a demo
        sys.stderr.write("    [portal] %s\n" % (fmt % a))

    # ------------------------------------------------------------------ routes
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE.encode(), "text/html; charset=utf-8")
        else:
            self._send(404, b"not found", "text/plain")

    def do_POST(self):
        try:
            if self.path == "/api/keygen":
                return self._keygen()
            if self.path == "/api/sign":
                return self._sign()
            if self.path == "/api/verify":
                return self._verify()
            self._json(404, {"error": "No such endpoint."})
        except cc.SigningError as exc:
            self._json(200, {"error": str(exc)})
        except Exception as exc:  # never leak a traceback to the browser
            self._json(200, {"error": f"Unexpected server error: {type(exc).__name__}"})

    def _keygen(self):
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa

        body = self._read_json()
        name = "".join(c for c in str(body.get("name", "signer"))
                       if c.isalnum() or c in "-_") or "signer"
        key = rsa.generate_private_key(public_exponent=cc.RSA_PUBLIC_EXPONENT,
                                       key_size=cc.RSA_KEY_SIZE)
        priv = key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption()).decode()
        pub = key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        self._json(200, {
            "name": name, "key_size": key.key_size,
            "private_pem": priv, "public_pem": pub,
            "fingerprint": cc.key_fingerprint(key.public_key()),
        })

    def _sign(self):
        body = self._read_json()
        content = self._b64(body.get("content_b64", ""), "document")
        key = cc.load_private_key_from_pem(
            str(body.get("private_pem", "")).encode())
        digest = cc.sha256_bytes(content)
        sig = cc.sign_digest(digest, key)
        pub = key.public_key()
        manifest = {
            "document": body.get("filename", ""),
            "document_bytes": len(content),
            "hash_algorithm": "SHA-256",
            "digest_hex": cc.hexdigest(digest),
            "signature_algorithm": "RSA-PKCS1V15 with SHA-256",
            "key_size_bits": key.key_size,
            "public_key_fingerprint_sha256": cc.key_fingerprint(pub),
            "signature_base64": base64.b64encode(sig).decode(),
            "signer_name": body.get("signer", ""),
        }
        self._json(200, {
            "digest_hex": cc.hexdigest(digest),
            "signature_b64": base64.b64encode(sig).decode(),
            "signature_bytes": len(sig),
            "document_bytes": len(content),
            "key_size": key.key_size,
            "fingerprint": cc.key_fingerprint(pub),
            "manifest_json": json.dumps(manifest, indent=2) + "\n",
        })

    def _verify(self):
        body = self._read_json()
        content = self._b64(body.get("content_b64", ""), "document")
        sig = self._b64(str(body.get("signature_b64", "")).strip(), "signature")
        pub = cc.load_public_key_from_pem(str(body.get("public_pem", "")).encode())
        digest = cc.sha256_bytes(content)
        valid, reason = cc.verify_digest(sig, digest, pub)
        self._json(200, {
            "valid": valid,
            "reason": reason,
            "digest_hex": cc.hexdigest(digest),
            "fingerprint": cc.key_fingerprint(pub),
            "guarantees": (
                "integrity, authentication and non-repudiation"
                if valid else
                "none - do not trust this document or its claimed origin"
            ),
        })


def main() -> int:
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}"
    print("Digital Document Signing and Verification Portal")
    print(f"  serving on {url}   (loopback only - not reachable from the network)")
    print("  press Ctrl+C to stop\n")
    if "--no-browser" not in sys.argv:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n  portal stopped.")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

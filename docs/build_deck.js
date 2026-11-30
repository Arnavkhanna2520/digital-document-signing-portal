// build_deck.js - generates presentation.pptx for Activity 19.
// Run:  node build_deck.js
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/34bd5317-c5d4-40d0-9789-f2a7bcecd188_265e6e76-7953-47ed-8ef0-2c9dc0ab1776/pptx/scripts/apply_theme.js");

const THEME = {
  name: "Signing Portal",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "0B1020",   // near-black navy  (text1 on light / bg on dark)
    lt1: "FFFFFF",   // white            (background1)
    dk2: "16203A",   // deep card navy   (text2)
    lt2: "EDF2F9",   // pale slate       (background2)
    accent1: "00A896", // teal      - primary
    accent2: "02C39A", // mint      - supporting
    accent3: "2ECC8F", // green     - VALID
    accent4: "FF6B6B", // coral     - INVALID
    accent5: "5B9CFF", // blue      - neutral / info
    accent6: "FFC857", // amber     - caveat
    hlink:   "5B9CFF",
    folHlink:"02C39A",
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";            // 13.3 x 7.5 in - set BEFORE adding slides
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.author = "Sana, Ishan and team";
pres.title = "Digital Document Signing and Verification Portal";
pres.subject = "Activity 19 - Cryptography and Network Security";

const C = pres.SchemeColor;
const W = 13.3, H = 7.5, M = 0.7;       // slide size and margin

// --------------------------------------------------------------------------- //
// Layouts
// --------------------------------------------------------------------------- //
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.35, w: W - 2 * M, h: 1.5,
        fontSize: 42, bold: true, color: C.background1, align: "left", valign: "bottom", margin: 0 }, text: " " } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.18, w: W - 2 * M, h: 1.7,
        fontSize: 16, color: C.background2, align: "left", valign: "top", margin: 0 }, text: " " } },
  ],
});

pres.defineSlideMaster({
  title: "SECTION_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.9, w: W - 2 * M, h: 1.1,
        fontSize: 38, bold: true, color: C.background1, align: "left", valign: "middle", margin: 0 }, text: " " } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.05, w: W - 2 * M, h: 1.0,
        fontSize: 15, color: C.accent2, align: "left", valign: "top", margin: 0 }, text: " " } },
  ],
});

pres.defineSlideMaster({
  title: "TITLE_ONLY_LIGHT",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.44, w: W - 2 * M, h: 0.78,
        fontSize: 32, bold: true, color: C.text1, align: "left", valign: "middle", margin: 0 }, text: " " } },
    { text: { text: "Activity 19  ·  Digital Document Signing and Verification Portal",
        options: { x: M, y: H - 0.56, w: 8.6, h: 0.3, fontSize: 9, color: "8A97AD", align: "left", margin: 0, isTextBox: true } } },
  ],
  slideNumber: { x: W - M - 0.5, y: H - 0.56, w: 0.5, h: 0.3, fontSize: 9, color: "8A97AD", align: "right" },
});

pres.defineSlideMaster({
  title: "TITLE_ONLY_DARK",
  background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.44, w: W - 2 * M, h: 0.78,
        fontSize: 32, bold: true, color: C.background1, align: "left", valign: "middle", margin: 0 }, text: " " } },
    { text: { text: "Activity 19  ·  Digital Document Signing and Verification Portal",
        options: { x: M, y: H - 0.56, w: 8.6, h: 0.3, fontSize: 9, color: "5A6B88", align: "left", margin: 0, isTextBox: true } } },
  ],
  slideNumber: { x: W - M - 0.5, y: H - 0.56, w: 0.5, h: 0.3, fontSize: 9, color: "5A6B88", align: "right" },
});

// --------------------------------------------------------------------------- //
// Helpers
// --------------------------------------------------------------------------- //
const MONO = "Courier New";

function card(s, { x, y, w, h, fill, line, name }) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w, h, rectRadius: 0.07, objectName: name,
    fill: { color: fill },
    line: line ? { color: line, width: 1 } : { color: fill, width: 0 },
  });
}

function dot(s, { x, y, d = 0.46, fill, glyph, glyphColor, name }) {
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, objectName: name });
  s.addText(glyph, { x, y, w: d, h: d, fontSize: 15, bold: true, color: glyphColor,
    align: "center", valign: "middle", margin: 0, isTextBox: true });
}

function txt(s, t, o) { s.addText(t, Object.assign({ isTextBox: true, margin: 0 }, o)); }

// =========================================================================== //
// 1 - Title
// =========================================================================== //
pres.addSection({ title: "Opening" });
let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Opening" });
txt(s, "ACTIVITY 19  ·  CRYPTOGRAPHY AND NETWORK SECURITY",
  { x: M, y: 1.75, w: W - 2 * M, h: 0.3, fontSize: 12, bold: true, charSpacing: 2.4, color: C.accent2 });
s.addText("Digital Document Signing\nand Verification Portal", { placeholder: "title" });
s.addText([
  { text: "SHA-256 digest  →  RSA-2048 signature  →  public-key verification", options: { breakLine: true, fontSize: 17, color: C.background1 } },
  { text: "Sana  ·  Ishan  ·  Arnav          30 November 2026", options: { fontSize: 14, color: "8FA3C4" } },
], { placeholder: "body" });
["Python", "OpenSSL", "Wireshark"].forEach((t, i) => {
  card(s, { x: M + i * 1.95, y: 6.05, w: 1.78, h: 0.44, fill: C.text2, name: `tool${i}` });
  txt(s, t, { x: M + i * 1.95, y: 6.05, w: 1.78, h: 0.44, fontSize: 11, bold: true,
    color: C.accent2, align: "center", valign: "middle" });
});
s.addNotes("Opening. State the three guarantees we will demonstrate: integrity, authentication, non-repudiation. Say up front that the interesting part is not that it works, but that we can show exactly how it breaks.");

// =========================================================================== //
// 2 - The problem
// =========================================================================== //
pres.addSection({ title: "The problem" });
s = pres.addSlide({ masterName: "TITLE_ONLY_LIGHT", sectionTitle: "The problem" });
s.addText("A signed document answers three questions", { placeholder: "title" });
const guarantees = [
  ["1", "Integrity", "Has this document changed by even one bit since it was signed?", C.accent1],
  ["2", "Authentication", "Was it really signed by the holder of this public key, and nobody else?", C.accent5],
  ["3", "Non-repudiation", "Can the signer later deny having signed it?", C.accent6],
];
guarantees.forEach(([n, head, body, col], i) => {
  const y = 1.58 + i * 1.33;
  card(s, { x: M, y, w: W - 2 * M, h: 1.13, fill: C.background2, name: `g${i}` });
  dot(s, { x: M + 0.34, y: y + 0.33, fill: col, glyph: n, glyphColor: "FFFFFF", name: `gd${i}` });
  txt(s, head, { x: M + 1.02, y: y + 0.19, w: 3.2, h: 0.36, fontSize: 19, bold: true, color: C.text1, valign: "middle" });
  txt(s, body, { x: M + 1.02, y: y + 0.58, w: W - 2 * M - 1.4, h: 0.4, fontSize: 14, color: "48566E", valign: "top" });
});
card(s, { x: M, y: 5.68, w: W - 2 * M, h: 0.86, fill: C.text1, name: "note" });
txt(s, [
  { text: "What it does NOT do:  ", options: { bold: true, color: C.accent4, fontSize: 15 } },
  { text: "hide the contents. A signed document is not a secret document — that is encryption, a different operation with a different key.", options: { color: "D5DEEC", fontSize: 15 } },
], { x: M + 0.3, y: 5.68, w: W - 2 * M - 0.6, h: 0.86, valign: "middle" });
s.addNotes("These are the three claims a verified signature supports. Flag early that confidentiality is not among them - we come back to this on the signing-vs-encryption slide.");

// =========================================================================== //
// 3 - Hash-then-sign pipeline
// =========================================================================== //
pres.addSection({ title: "How it works" });
s = pres.addSlide({ masterName: "TITLE_ONLY_DARK", sectionTitle: "How it works" });
s.addText("Hash-then-sign: the whole scheme in two lines", { placeholder: "title" });

txt(s, [
  { text: "digest    = SHA-256(document)", options: { breakLine: true, fontSize: 18, color: C.accent2, fontFace: MONO } },
  { text: "signature = RSA_sign(private_key, digest)", options: { fontSize: 18, color: C.accent2, fontFace: MONO } },
], { x: M, y: 1.42, w: W - 2 * M, h: 0.9, valign: "middle" });

// signing row
const boxes = [
  ["Document", "any size", C.text2, C.background1],
  ["SHA-256", "32 bytes", C.accent1, "062A26"],
  ["RSA private key", "sign the digest", C.accent5, "081A33"],
  ["Signature", "256 bytes", C.accent3, "06291C"],
];
boxes.forEach(([head, sub, fill, ink], i) => {
  const x = M + i * 3.12;
  card(s, { x, y: 2.56, w: 2.72, h: 1.0, fill, name: `pipe${i}` });
  txt(s, head, { x: x + 0.12, y: 2.68, w: 2.48, h: 0.36, fontSize: 15, bold: true, color: ink, align: "center" });
  txt(s, sub, { x: x + 0.12, y: 3.04, w: 2.48, h: 0.3, fontSize: 12, color: ink, align: "center" });
  if (i < 3) txt(s, "→", { x: x + 2.72, y: 2.78, w: 0.4, h: 0.5, fontSize: 22, bold: true, color: "6B7C99", align: "center", valign: "middle" });
});

txt(s, "VERIFICATION  —  the digest is recomputed, never trusted",
  { x: M, y: 3.86, w: W - 2 * M, h: 0.3, fontSize: 12, bold: true, charSpacing: 1.6, color: "8FA3C4" });
card(s, { x: M, y: 4.22, w: W - 2 * M, h: 1.22, fill: C.text2, name: "verifybox" });
txt(s, [
  { text: "RSA_verify( public_key,  signature,  SHA-256(document as it is now) )", options: { breakLine: true, fontSize: 17, color: C.background1, fontFace: MONO } },
  { text: "→  VALID", options: { fontSize: 15, bold: true, color: C.accent3 } },
  { text: "   or   ", options: { fontSize: 15, color: "8FA3C4" } },
  { text: "INVALID", options: { fontSize: 15, bold: true, color: C.accent4 } },
], { x: M + 0.3, y: 4.22, w: W - 2 * M - 0.6, h: 1.22, valign: "middle" });

card(s, { x: M, y: 5.66, w: W - 2 * M, h: 0.84, fill: "0F1830", line: C.accent1, name: "why" });
txt(s, [
  { text: "Why hash first?  ", options: { bold: true, color: C.accent2, fontSize: 14 } },
  { text: "RSA-2048 can only operate on 256 bytes. The digest is always 32 bytes, so one scheme signs a one-line note and a 4 GB video identically — and signatures are a fixed 256 bytes either way.", options: { color: "BFCCE0", fontSize: 14 } },
], { x: M + 0.3, y: 5.66, w: W - 2 * M - 0.6, h: 0.84, valign: "middle" });
s.addNotes("The private key operates on the digest, never on the document. Mention that detached signatures leave the document untouched, so the recipient reads the exact bytes that were signed.");

// =========================================================================== //
// 4 - Avalanche effect
// =========================================================================== //
s = pres.addSlide({ masterName: "TITLE_ONLY_LIGHT", sectionTitle: "How it works" });
s.addText("Why signing 32 bytes binds the whole document", { placeholder: "title" });
txt(s, "Flip one single bit of the input and roughly half the digest bits change. There is no way to make a small, controlled change to a digest by making a small change to the document.",
  { x: M, y: 1.34, w: 7.4, h: 0.8, fontSize: 15, color: "48566E" });

const demo = [
  ["Release Rs 50,000 to the vendor", "d6201f47 b80ffbde 844d5a13 3e2f091a", C.accent1],
  ["Selease Rs 50,000 to the vendor", "c1923a7a 7e251fbe 1b466fcc 0e4f056c", C.accent4],
];
demo.forEach(([inp, dig, col], i) => {
  const y = 2.3 + i * 1.12;
  card(s, { x: M, y, w: 7.4, h: 0.95, fill: C.background2, name: `av${i}` });
  txt(s, i === 0 ? "input" : "input, one bit flipped", { x: M + 0.24, y: y + 0.1, w: 3, h: 0.26, fontSize: 10, bold: true, charSpacing: 1, color: col });
  txt(s, `"${inp}"`, { x: M + 0.24, y: y + 0.33, w: 6.9, h: 0.26, fontSize: 12.5, color: C.text1, fontFace: MONO });
  txt(s, `SHA-256  ${dig} …`, { x: M + 0.24, y: y + 0.6, w: 6.9, h: 0.26, fontSize: 11.5, color: "5A6B88", fontFace: MONO });
});

card(s, { x: 8.42, y: 1.34, w: 4.18, h: 3.03, fill: C.text1, name: "stat" });
txt(s, "47.7%", { x: 8.42, y: 1.72, w: 4.18, h: 1.0, fontSize: 60, bold: true, color: C.accent2, align: "center", valign: "middle" });
txt(s, "of the 256 digest bits changed", { x: 8.42, y: 2.72, w: 4.18, h: 0.3, fontSize: 14, color: C.background1, align: "center" });
txt(s, "when we flipped a single input bit", { x: 8.42, y: 3.0, w: 4.18, h: 0.3, fontSize: 14, color: C.background1, align: "center" });
txt(s, "python src/cli.py avalanche", { x: 8.42, y: 3.68, w: 4.18, h: 0.3, fontSize: 11, color: C.accent5, align: "center", fontFace: MONO });

card(s, { x: M, y: 4.66, w: W - 2 * M, h: 1.52, fill: C.background2, line: "D5DEEC", name: "hashhist" });
txt(s, "The security rests entirely on collision resistance", { x: M + 0.3, y: 4.86, w: 11.3, h: 0.34, fontSize: 16, bold: true, color: C.text1 });
txt(s, [
  { text: "MD5", options: { bold: true, color: C.accent4, fontSize: 13.5 } },
  { text: " broken since 2004 — collisions in seconds.    ", options: { color: "48566E", fontSize: 13.5 } },
  { text: "SHA-1", options: { bold: true, color: C.accent4, fontSize: 13.5 } },
  { text: " broken in 2017.    ", options: { color: "48566E", fontSize: 13.5 } },
  { text: "SHA-256", options: { bold: true, color: C.accent1, fontSize: 13.5 } },
  { text: " no practical attack known.", options: { color: "48566E", fontSize: 13.5, breakLine: true } },
  { text: "A collision alone destroys non-repudiation: get document A signed, attach the signature to document B. This is exactly how the Flame malware forged a Microsoft code-signing certificate in 2012.", options: { color: "48566E", fontSize: 13.5 } },
], { x: M + 0.3, y: 5.2, w: 11.3, h: 1.1, valign: "top" });
s.addNotes("Run the avalanche command live if time allows. The percentages vary slightly per input, which is itself the point. Emphasise that the choice of hash matters as much as the key size.");

// =========================================================================== //
// 5 - What we built
// =========================================================================== //
pres.addSection({ title: "What we built" });
s = pres.addSlide({ masterName: "TITLE_ONLY_LIGHT", sectionTitle: "What we built" });
s.addText("What we built", { placeholder: "title" });
const comps = [
  ["crypto_core.py", "The engine", "Streaming SHA-256, RSA-2048 key generation at mode 0600, hash-then-sign with explicit Prehashed, verification that returns a reason rather than an exception.", C.accent1],
  ["portal.py", "Local web portal", "Three tabs — generate keys, sign, verify. Python standard library only, no framework. Bound to 127.0.0.1, writes nothing to disk.", C.accent5],
  ["cli.py", "Command line tool", "keygen · hash · sign · verify · inspect, plus the avalanche and signing-vs-encryption demonstrations. Exit status 0 valid, 2 invalid.", C.accent2],
  ["tests + openssl/", "The evidence", "38 unit tests, an 11-scenario verification matrix, and 12 cross-implementation checks against the OpenSSL command line.", C.accent6],
];
comps.forEach(([file, head, body, col], i) => {
  const x = M + (i % 2) * 6.25, y = 1.5 + Math.floor(i / 2) * 2.52;
  card(s, { x, y, w: 5.95, h: 2.28, fill: C.background2, name: `c${i}` });
  dot(s, { x: x + 0.32, y: y + 0.3, d: 0.42, fill: col, glyph: String(i + 1), glyphColor: "FFFFFF", name: `cd${i}` });
  txt(s, head, { x: x + 0.93, y: y + 0.3, w: 4.7, h: 0.42, fontSize: 18, bold: true, color: C.text1, valign: "middle" });
  txt(s, file, { x: x + 0.32, y: y + 0.84, w: 5.3, h: 0.28, fontSize: 12, color: col, fontFace: MONO });
  txt(s, body, { x: x + 0.32, y: y + 1.16, w: 5.3, h: 1.0, fontSize: 13, color: "48566E", valign: "top" });
});
txt(s, "One command runs the entire demonstration:   bash run_demo.sh",
  { x: M, y: 6.62, w: W - 2 * M, h: 0.3, fontSize: 13, bold: true, color: C.accent1 });
s.addNotes("Keep this slide brief - it is orientation, not the argument. The next three slides are the argument.");

// =========================================================================== //
// 6 - The four attacks
// =========================================================================== //
pres.addSection({ title: "Breaking it" });
s = pres.addSlide({ masterName: "SECTION_DARK", sectionTitle: "Breaking it" });
s.addText("Now we try to break it", { placeholder: "title" });
s.addText("Working code proves nothing about a verifier — a function that always returns VALID passes the happy path. So most of our testing checks that bad input is rejected.", { placeholder: "body" });
s.addNotes("Transition slide. This is the single most important idea in our testing strategy: we test the failure cases, not the success case.");

s = pres.addSlide({ masterName: "TITLE_ONLY_LIGHT", sectionTitle: "Breaking it" });
s.addText("Four attacks, four rejections", { placeholder: "title" });
const attacks = [
  ["Modify the document", "Rs 50,000 → Rs 95,000. Nine characters changed, nothing else touched.", "REJECTED", "Recomputed digest ≠ signed digest", "INTEGRITY"],
  ["Wrong public key", "Genuine document, genuine signature, verified with an outsider's public key.", "REJECTED", "Padding check fails under that key", "AUTHENTICATION"],
  ["Damage the signature", "One bit flipped out of 2048 in the signature blob.", "REJECTED", "PKCS#1 padding no longer valid", "SIGNATURE INTEGRITY"],
  ["Valid signature, wrong signer", "An outsider signs the same document with his own private key — flawlessly.", "REJECTED", "Verifies under his key, not ours", "KEY OWNERSHIP ≠ IDENTITY"],
];
attacks.forEach(([head, body, verdict, why, tag], i) => {
  const x = M + (i % 2) * 6.25, y = 1.46 + Math.floor(i / 2) * 2.56;
  card(s, { x, y, w: 5.95, h: 2.32, fill: C.background2, name: `a${i}` });
  dot(s, { x: x + 0.32, y: y + 0.28, d: 0.44, fill: C.accent4, glyph: String(i + 1), glyphColor: "FFFFFF", name: `ad${i}` });
  txt(s, head, { x: x + 0.93, y: y + 0.22, w: 4.7, h: 0.42, fontSize: 17, bold: true, color: C.text1, valign: "middle" });
  txt(s, body, { x: x + 0.32, y: y + 0.94, w: 5.3, h: 0.58, fontSize: 13, color: "48566E", valign: "top" });
  card(s, { x: x + 0.32, y: y + 1.58, w: 5.3, h: 0.6, fill: "FFE8E8", name: `av${i}` });
  txt(s, verdict, { x: x + 0.46, y: y + 1.58, w: 1.5, h: 0.6, fontSize: 14, bold: true, color: "C0392B", valign: "middle" });
  txt(s, why, { x: x + 1.96, y: y + 1.58, w: 3.5, h: 0.6, fontSize: 11.5, color: "8A4038", valign: "middle" });
  txt(s, tag, { x: x + 0.93, y: y + 0.62, w: 4.7, h: 0.24, fontSize: 9.5, bold: true, charSpacing: 1.1, color: C.accent1 });
});
s.addNotes("Attack 4 is the one to dwell on. State the expectation before running each command in the demo.");

// =========================================================================== //
// 7 - T7 / key ownership vs identity
// =========================================================================== //
s = pres.addSlide({ masterName: "TITLE_ONLY_DARK", sectionTitle: "Breaking it" });
s.addText("The result worth dwelling on", { placeholder: "title" });
txt(s, "Ishan generates his own key pair, signs our document and hands over the document, the signature and his public key. Verification succeeds. The cryptography is flawless. What has it proven?",
  { x: M, y: 1.34, w: W - 2 * M, h: 0.62, fontSize: 15.5, color: "BFCCE0" });

card(s, { x: M, y: 2.12, w: 5.95, h: 1.18, fill: "0F2A1E", line: C.accent3, name: "proves" });
txt(s, "WHAT THE MATHS PROVES", { x: M + 0.3, y: 2.3, w: 5.35, h: 0.26, fontSize: 10, bold: true, charSpacing: 1.2, color: C.accent3 });
txt(s, "“The holder of this private key signed this document.”", { x: M + 0.3, y: 2.6, w: 5.35, h: 0.6, fontSize: 16, italic: true, color: C.background1, valign: "top" });

card(s, { x: 7.05, y: 2.12, w: 5.55, h: 1.18, fill: "2E1618", line: C.accent4, name: "notproves" });
txt(s, "WHAT IT DOES NOT PROVE", { x: 7.35, y: 2.3, w: 4.95, h: 0.26, fontSize: 10, bold: true, charSpacing: 1.2, color: C.accent4 });
txt(s, "“Sana signed this document.”", { x: 7.35, y: 2.6, w: 4.95, h: 0.6, fontSize: 16, italic: true, color: C.background1, valign: "top" });

card(s, { x: M, y: 3.54, w: W - 2 * M, h: 2.7, fill: C.text2, name: "pki" });
txt(s, "This gap is what X.509 and certificate authorities exist to close", { x: M + 0.35, y: 3.76, w: 11.2, h: 0.36, fontSize: 18, bold: true, color: C.background1 });
txt(s, [
  { text: "A certificate is itself a signed document: a certificate authority signs the statement ", options: { color: "BFCCE0", fontSize: 14 } },
  { text: "“this public key belongs to this named entity”", options: { italic: true, color: C.accent2, fontSize: 14 } },
  { text: ". The verifier then only has to trust a handful of CA root keys shipped with the operating system, instead of obtaining every signer's key over a trusted channel.", options: { color: "BFCCE0", fontSize: 14, breakLine: true } },
  { text: "Everything our portal does happens inside the leaf of that chain. If an attacker also controls the channel the public key arrives on, they substitute their own and the forgery is undetectable — and no amount of correct RSA code prevents it.", options: { color: "BFCCE0", fontSize: 14 } },
], { x: M + 0.35, y: 4.2, w: 11.2, h: 1.3, valign: "top" });
txt(s, "Secure systems fail far more often at key management and identity binding than at the mathematics.",
  { x: M + 0.35, y: 5.72, w: 11.2, h: 0.36, fontSize: 14, bold: true, color: C.accent6 });
s.addNotes("This is the intellectual centre of the presentation. If the audience remembers one thing, make it this.");

// =========================================================================== //
// 8 - Independent verification matrix
// =========================================================================== //
pres.addSection({ title: "Verification" });
s = pres.addSlide({ masterName: "TITLE_ONLY_LIGHT", sectionTitle: "Verification" });
s.addText("Independent verification: every combination", { placeholder: "title" });

const hdr = ["", "Document", "Public key", "Signature", "Result", "Proves"];
const rows = [
  ["T1", "original", "correct", "valid", "VALID", "the honest path"],
  ["T2", "modified", "correct", "valid", "INVALID", "integrity"],
  ["T3", "original", "wrong", "valid", "INVALID", "authentication"],
  ["T4", "original", "correct", "1 bit flipped", "INVALID", "signature integrity"],
  ["T5", "original", "correct", "truncated 200/256 B", "INVALID", "length check"],
  ["T6", "original", "correct", "other private key", "INVALID", "wrong signer still fails"],
  ["T7", "original", "the outsider's", "the outsider's", "VALID", "key ownership, not identity"],
  ["T8", "modified", "the outsider's", "the outsider's", "INVALID", "tampering fails under any key"],
  ["T9", "one extra space", "correct", "valid", "INVALID", "a 1-byte invisible edit"],
  ["T10", "original", "correct", "PSS read as PKCS#1", "INVALID", "scheme must be agreed"],
  ["T11", "original", "correct", "PSS read as PSS", "VALID", "correct scheme passes"],
];
const tbl = [hdr.map(h => ({ text: h, options: { bold: true, color: "FFFFFF", fill: { color: "16203A" }, fontSize: 11.5, valign: "middle" } }))];
rows.forEach((r, i) => {
  const bg = i % 2 ? "FFFFFF" : "F4F7FB";
  tbl.push(r.map((cell, j) => {
    const o = { fontSize: 11, color: "2B3647", fill: { color: bg }, valign: "middle" };
    if (j === 0) { o.bold = true; o.color = "5A6B88"; }
    if (j === 4) { o.bold = true; o.color = cell === "VALID" ? "1F8A5E" : "C0392B"; }
    if (j === 5) o.color = "5A6B88";
    return { text: cell, options: o };
  }));
});
s.addTable(tbl, { x: M, y: 1.44, w: W - 2 * M, colW: [0.62, 2.08, 2.0, 2.65, 1.25, 3.3],
  rowH: 0.33, border: { type: "solid", color: "E2E8F0", pt: 0.5 }, autoPage: false, objectName: "matrix" });
txt(s, "11 scenarios  ·  38 unit tests  ·  12 OpenSSL cross-checks  ·  0 failures",
  { x: M, y: 5.56, w: W - 2 * M, h: 0.3, fontSize: 13, bold: true, color: C.accent1, fontFace: MONO });
card(s, { x: M, y: 5.98, w: W - 2 * M, h: 0.62, fill: C.background2, name: "mnote" });
txt(s, "Each row states what should happen before it runs, then compares that with what the verifier actually reports. The script exits non-zero if any expectation is violated, so it doubles as a regression test.",
  { x: M + 0.3, y: 5.98, w: W - 2 * M - 0.6, h: 0.62, fontSize: 13, color: "48566E", valign: "middle" });
s.addNotes("Do not read the table out. Point at T7 and T10 as the two rows that taught us something we had not anticipated.");

// =========================================================================== //
// 9 - OpenSSL cross-verification
// =========================================================================== //
s = pres.addSlide({ masterName: "TITLE_ONLY_DARK", sectionTitle: "Verification" });
s.addText("Checked by a second, unrelated implementation", { placeholder: "title" });
txt(s, "Our own tests can only confirm that our code agrees with itself. So we made OpenSSL and our Python application check each other's work.",
  { x: M, y: 1.32, w: W - 2 * M, h: 0.4, fontSize: 15, color: "BFCCE0" });

const xs = [
  ["Sign with OpenSSL,\nverify with our app", "openssl dgst -sha256 -sign", "ACCEPTED"],
  ["Sign with our app,\nverify with OpenSSL", "openssl dgst -sha256 -verify", "ACCEPTED"],
  ["Digest confirmed by\nthree separate tools", "openssl · sha256sum · our code", "IDENTICAL"],
];
xs.forEach(([head, cmd, verdict], i) => {
  const x = M + i * 4.06;
  card(s, { x, y: 1.86, w: 3.82, h: 1.72, fill: C.text2, name: `x${i}` });
  txt(s, head, { x: x + 0.26, y: 2.02, w: 3.3, h: 0.6, fontSize: 14.5, bold: true, color: C.background1, valign: "top" });
  txt(s, cmd, { x: x + 0.26, y: 2.66, w: 3.3, h: 0.44, fontSize: 10.5, color: C.accent5, fontFace: MONO, valign: "top" });
  txt(s, "✓ " + verdict, { x: x + 0.26, y: 3.1, w: 3.3, h: 0.3, fontSize: 13, bold: true, color: C.accent3 });
});

card(s, { x: M, y: 3.76, w: W - 2 * M, h: 2.0, fill: "0F1830", line: C.accent1, name: "digestinfo" });
txt(s, "And we opened the signature up to look inside", { x: M + 0.32, y: 3.92, w: 11.2, h: 0.32, fontSize: 16, bold: true, color: C.accent2 });
txt(s, "openssl pkeyutl -verifyrecover -pubin -inkey public.pem -in doc.sig | openssl asn1parse",
  { x: M + 0.32, y: 4.26, w: 11.2, h: 0.26, fontSize: 11, color: C.accent5, fontFace: MONO });
txt(s, [
  { text: "  0:d=0  SEQUENCE        4:d=2  OBJECT :sha256       17:d=1  OCTET STRING  [32 bytes]", options: { fontSize: 11, color: "9FB2CC", fontFace: MONO, breakLine: true } },
  { text: "  digest inside the signature :  bd503e284287f8f4cbcbb0accd9894913f68ef3dfd35d8739987cbc05894573a", options: { fontSize: 11, color: C.accent3, fontFace: MONO, breakLine: true } },
  { text: "  digest of the document      :  bd503e284287f8f4cbcbb0accd9894913f68ef3dfd35d8739987cbc05894573a", options: { fontSize: 11, color: C.accent3, fontFace: MONO } },
], { x: M + 0.32, y: 4.56, w: 11.2, h: 0.78, valign: "top" });
txt(s, "The SHA-256 object identifier and the document's own digest, recovered from inside the signature. Hash-then-sign, made visible — exactly as RFC 8017 §9.2 specifies.",
  { x: M + 0.32, y: 5.36, w: 11.2, h: 0.32, fontSize: 13, color: "BFCCE0" });
txt(s, "bash openssl/cross_verify.sh   →   12 checks passed, 0 failed",
  { x: M, y: 5.94, w: W - 2 * M, h: 0.3, fontSize: 13, bold: true, color: C.accent2, fontFace: MONO });
s.addNotes("Two unrelated implementations accepting each other's signatures means both follow the standard - the agreement is on RFC 8017, not on a shared bug. This is what turned 'it looks right' into 'we can trust it'.");

// =========================================================================== //
// 10 - Signing vs encryption
// =========================================================================== //
pres.addSection({ title: "The distinction" });
s = pres.addSlide({ masterName: "TITLE_ONLY_LIGHT", sectionTitle: "The distinction" });
s.addText("Signing is not encryption", { placeholder: "title" });
txt(s, "The same RSA key pair, used in opposite directions, for opposite goals.",
  { x: M, y: 1.3, w: W - 2 * M, h: 0.32, fontSize: 15, color: "48566E" });

const cols = [
  { head: "DIGITAL SIGNATURE", col: C.accent1, bg: "E8F7F4", ink: "0A5F55", rows: [
      ["produced with", "the signer's PRIVATE key"],
      ["checked with", "the signer's PUBLIC key"],
      ["goal", "integrity + authenticity"],
      ["also provides", "non-repudiation"],
      ["hides the content?", "NO — anyone can read it"],
      ["output size", "256 bytes, whatever the input"],
    ] },
  { head: "ENCRYPTION", col: C.accent5, bg: "E9F0FE", ink: "123C7A", rows: [
      ["produced with", "the recipient's PUBLIC key"],
      ["checked with", "the recipient's PRIVATE key"],
      ["goal", "confidentiality"],
      ["also provides", "nothing about the sender"],
      ["hides the content?", "YES — unreadable without the key"],
      ["output size", "grows with the message"],
    ] },
];
cols.forEach((c, i) => {
  const x = M + i * 6.25;
  card(s, { x, y: 1.78, w: 5.95, h: 3.58, fill: c.bg, name: `sv${i}` });
  card(s, { x, y: 1.78, w: 5.95, h: 0.56, fill: c.col, name: `svh${i}` });
  txt(s, c.head, { x: x + 0.3, y: 1.78, w: 5.35, h: 0.56, fontSize: 14, bold: true, charSpacing: 1.2, color: "FFFFFF", valign: "middle" });
  c.rows.forEach(([k, v], j) => {
    const y = 2.46 + j * 0.47;
    txt(s, k, { x: x + 0.3, y, w: 1.95, h: 0.34, fontSize: 11.5, color: "6B7C99", valign: "middle" });
    txt(s, v, { x: x + 2.3, y, w: 3.4, h: 0.34, fontSize: 12.5, bold: j === 4, color: c.ink, valign: "middle" });
  });
});
card(s, { x: M, y: 5.62, w: W - 2 * M, h: 0.9, fill: C.text1, name: "wire" });
txt(s, [
  { text: "Seen in Wireshark:  ", options: { bold: true, color: C.accent6, fontSize: 14.5 } },
  { text: "capture the portal's verify request on the loopback interface and the document sits there, plainly readable, right next to its signature. A signed document is not a secret document.", options: { color: "D5DEEC", fontSize: 14.5 } },
], { x: M + 0.32, y: 5.62, w: W - 2 * M - 0.64, h: 0.9, valign: "middle" });
s.addNotes("python src/cli.py compare performs all four operations on one message, so this table is demonstrated rather than asserted. Mention that TLS and S/MIME apply both operations together.");

// =========================================================================== //
// 11 - Limitations
// =========================================================================== //
pres.addSection({ title: "Limitations" });
s = pres.addSlide({ masterName: "TITLE_ONLY_LIGHT", sectionTitle: "Limitations" });
s.addText("What our prototype deliberately does not solve", { placeholder: "title" });
txt(s, "Integrity and authentication hold completely. Non-repudiation holds mathematically but not legally, and these four gaps are why.",
  { x: M, y: 1.3, w: W - 2 * M, h: 0.32, fontSize: 15, color: "48566E" });

const lims = [
  ["No PKI", "A public key is not bound to a human identity. Anyone can generate a key pair and call themselves Sana.", "Needs X.509 certificates and a certificate authority"],
  ["No trusted timestamp", "The manifest's timestamp comes from the signer's own clock, so it is a claim rather than evidence.", "Needs an RFC 3161 timestamp authority"],
  ["Key custody", "The private key sits in a file and is in RAM while signing. “Someone else used my key” stays a credible defence.", "Needs a smart card or HSM"],
  ["No revocation", "If a key leaks on Tuesday, every signature it ever made becomes doubtful — including Monday's.", "Needs CRL or OCSP, plus timestamping"],
];
lims.forEach(([head, body, fix], i) => {
  const y = 1.78 + i * 1.2;
  card(s, { x: M, y, w: W - 2 * M, h: 1.04, fill: C.background2, name: `l${i}` });
  dot(s, { x: M + 0.3, y: y + 0.29, d: 0.46, fill: C.accent6, glyph: "!", glyphColor: "3A2A00", name: `ld${i}` });
  txt(s, head, { x: M + 0.98, y: y + 0.12, w: 2.9, h: 0.34, fontSize: 16, bold: true, color: C.text1, valign: "middle" });
  txt(s, body, { x: M + 0.98, y: y + 0.48, w: 6.15, h: 0.46, fontSize: 12.5, color: "48566E", valign: "top" });
  txt(s, fix, { x: 8.05, y: y + 0.26, w: 3.95, h: 0.52, fontSize: 12, italic: true, color: C.accent1, valign: "middle", align: "right" });
});
txt(s, "The honest answer to “is this production-ready?” is no — and being able to say precisely why is the point of the exercise.",
  { x: M, y: 6.6, w: W - 2 * M, h: 0.3, fontSize: 13.5, bold: true, color: C.text1 });
s.addNotes("Do not rush this slide. Acknowledging limitations precisely is what distinguishes understanding from a working demo.");

// =========================================================================== //
// 12 - AI usage
// =========================================================================== //
s = pres.addSlide({ masterName: "TITLE_ONLY_LIGHT", sectionTitle: "Limitations" });
s.addText("How we used AI, and how we checked it", { placeholder: "title" });
const ai = [
  ["Used for", "Project structure, argparse and HTTP boilerplate, the portal's HTML and CSS, first drafts of the crypto calls and the documentation, and several test cases we had not thought of.", C.accent5],
  ["Verified by", "Cross-checking against OpenSSL in both directions, recovering the DigestInfo to confirm RFC 8017 conformance, confirming the digest with three tools, and testing the failure cases rather than the happy path.", C.accent1],
  ["Changed by us", "Rewrote signing to hash explicitly and use Prehashed, so the hash-then-sign step is visible. Added the signature length check. Fixed a 0600 permissions race. Removed a suggestion to store users' private keys server-side. Corrected an overstated non-repudiation claim.", C.accent3],
  ["Learned", "AI output is fluent and sometimes confidently wrong — the overstated non-repudiation claim read perfectly. Reading the code was not enough to trust it; a second implementation agreeing was. We now treat it as a confident classmate's answer: a starting point to check against the RFC.", C.accent6],
];
ai.forEach(([head, body, col], i) => {
  const y = 1.5 + i * 1.22;
  card(s, { x: M, y, w: W - 2 * M, h: 1.06, fill: C.background2, name: `ai${i}` });
  txt(s, head, { x: M + 0.3, y: y + 0.14, w: 2.3, h: 0.8, fontSize: 15, bold: true, color: col, valign: "top" });
  txt(s, body, { x: M + 2.7, y: y + 0.14, w: 9.1, h: 0.84, fontSize: 13, color: "48566E", valign: "top" });
});
txt(s, "Full declaration in docs/AI_USAGE.md",
  { x: M, y: 6.46, w: W - 2 * M, h: 0.3, fontSize: 12, italic: true, color: "6B7C99" });
s.addNotes("Required by the submission guidelines. Be specific - the modifications and the verification are what matter, not the list of tools.");

// =========================================================================== //
// 13 - Conclusion
// =========================================================================== //
pres.addSection({ title: "Conclusion" });
s = pres.addSlide({ masterName: "TITLE_ONLY_DARK", sectionTitle: "Conclusion" });
s.addText("What we learned", { placeholder: "title" });
const stats = [
  ["11", "scenarios in the\nverification matrix", C.accent1],
  ["38", "unit tests, mostly\nchecking rejections", C.accent5],
  ["12", "cross-checks against\nOpenSSL", C.accent2],
  ["0", "failures across all\nthree suites", C.accent3],
];
stats.forEach(([n, lbl, col], i) => {
  const x = M + i * 3.12;
  card(s, { x, y: 1.4, w: 2.84, h: 1.56, fill: C.text2, name: `st${i}` });
  txt(s, n, { x, y: 1.5, w: 2.84, h: 0.78, fontSize: 42, bold: true, color: col, align: "center", valign: "middle" });
  txt(s, lbl, { x: x + 0.16, y: 2.28, w: 2.52, h: 0.6, fontSize: 11.5, color: "9FB2CC", align: "center", valign: "top" });
});

card(s, { x: M, y: 3.22, w: W - 2 * M, h: 1.08, fill: "0F2A1E", line: C.accent3, name: "works" });
txt(s, [
  { text: "The mathematics is the easy part.  ", options: { bold: true, color: C.accent3, fontSize: 15.5 } },
  { text: "Integrity and authentication hold completely: every tampered document, mismatched key and damaged signature was rejected, and a second implementation agrees with ours.", options: { color: "D5DEEC", fontSize: 15.5 } },
], { x: M + 0.32, y: 3.22, w: 11.36, h: 1.08, valign: "middle" });

card(s, { x: M, y: 4.44, w: W - 2 * M, h: 1.08, fill: "2E2410", line: C.accent6, name: "hard" });
txt(s, [
  { text: "The trust infrastructure is the hard part.  ", options: { bold: true, color: C.accent6, fontSize: 15.5 } },
  { text: "Nothing here binds a key to a person, proves when a signature was made, or withdraws a stolen key. Real systems fail at key management far more often than at the maths.", options: { color: "D5DEEC", fontSize: 15.5 } },
], { x: M + 0.32, y: 4.44, w: 11.36, h: 1.08, valign: "middle" });

txt(s, "Next step:  issue X.509 certificates with OpenSSL, validate the chain to a trusted root, and add RFC 3161 timestamping.",
  { x: M, y: 5.74, w: W - 2 * M, h: 0.34, fontSize: 14, bold: true, color: C.accent2 });
txt(s, "Thank you  ·  questions welcome",
  { x: M, y: 6.3, w: W - 2 * M, h: 0.4, fontSize: 20, bold: true, color: C.background1 });
s.addNotes("Close on the contrast between the two boxes. Finding the exact point where a correct implementation stops being enough was the most useful part of the exercise.");

// --------------------------------------------------------------------------- //
(async () => {
  await pres.writeFile({ fileName: "presentation.pptx" });
  await applyTheme("presentation.pptx", THEME);
  console.log("presentation.pptx written and themed");
})();

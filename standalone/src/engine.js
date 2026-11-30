// JavaScript port of core/analyzer.py, common.py, generator.py and report.py.
// DATA is injected by build.py from the files in data/.
const WORDS = new Set(DATA.words);
const COMMON = new Set(DATA.common);
const LEET = { "@": "a", "4": "a", "3": "e", "1": "i", "!": "i", "0": "o", "5": "s", "$": "s", "7": "t" };
const deleet = (t) => t.replace(/[@431!05$7]/g, (c) => LEET[c]);
const PUNCT = "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~";
const LOWER = "abcdefghijklmnopqrstuvwxyz", UPPER = LOWER.toUpperCase(), DIGITS = "0123456789";
const ROWS = ["1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm", "1qaz2wsx3edc4rfv5tgb6yhn7ujm8ik9ol0p"];
const round1 = (n) => Math.round(n * 10) / 10;

function checkCommon(pw) {
  const low = pw.toLowerCase();
  if (COMMON.has(low)) return { match: "exact", reason: "This is on the list of commonly used passwords." };
  const trim = (t) => t.replace(/^[^\p{L}]+|[^\p{L}]+$/gu, "");
  const variants = [deleet(low), trim(low), deleet(trim(low)), deleet(low).replace(/[^\p{L}]+$/u, "")];
  if (variants.some((v) => v.length >= 4 && COMMON.has(v)))
    return { match: "variant", reason: "This is a simple variation of a common password or word." };
  return { match: null, reason: "" };
}

function poolSize(pw) {
  let pool = 0;
  if (/[a-z]/.test(pw)) pool += 26;
  if (/[A-Z]/.test(pw)) pool += 26;
  if (/[0-9]/.test(pw)) pool += 10;
  if ([...pw].some((c) => c === " " || PUNCT.includes(c))) pool += 33;
  if ([...pw].some((c) => c.codePointAt(0) > 127)) pool += 100;
  return pool || 1;
}

// Positions below are UTF-16 offsets; "step" keeps emoji and similar characters whole.
const step = (s, i) => (s.codePointAt(i) > 0xffff ? 2 : 1);

function runs(low, sources, minimum) {
  const lines = sources.flatMap((s) => [s, [...s].reverse().join("")]);
  const spans = [];
  let i = 0;
  while (i < low.length) {
    let best = 0;
    for (let j = i + minimum; j <= low.length; j++) {
      if (lines.some((l) => l.includes(low.slice(i, j)))) best = j - i; else break;
    }
    if (best) { spans.push([i, i + best]); i += best; } else i += 1;
  }
  return spans;
}

function findPatterns(pw, personal) {
  const low = pw.toLowerCase(), plain = deleet(low), found = [];
  for (const item of personal) {
    for (const text of [low, plain]) {
      const pos = text.indexOf(item);
      if (pos >= 0) { found.push([pos, pos + item.length, "personal", 2]); break; }
    }
  }
  for (const text of [low, plain]) {
    for (let i = 0; i < text.length; i++) {
      for (let size = Math.min(12, text.length - i); size > 2; size--) {
        if (WORDS.has(text.slice(i, i + size))) {
          found.push([i, i + size, "word", Math.log2(WORDS.size)]);
          i += size - 1;
          break;
        }
      }
    }
  }
  const scan = (regex, add) => { for (const m of low.matchAll(regex)) add(m); };
  scan(/(.)\1{2,}/gu, (m) => found.push([m.index, m.index + m[0].length, "repeat", 7]));
  scan(/(.{2,}?)\1+/gu, (m) => found.push([m.index, m.index + m[0].length, "block",
    [...m[1]].length * Math.log2(poolSize(pw)) + 2]));
  runs(low, [LOWER, DIGITS], 3).forEach(([s, e]) => found.push([s, e, "sequence", 6]));
  runs(low, ROWS, 4).forEach(([s, e]) => found.push([s, e, "keyboard", 7]));
  scan(/19\d\d|20\d\d/g, (m) => found.push([m.index, m.index + 4, "year", 7]));
  return found;
}

function estimate(pw, patterns) {
  const perChar = Math.log2(poolSize(pw));
  const best = new Array(pw.length + 1).fill(Infinity), used = [];
  best[0] = 0; used[0] = [];
  for (let start = 0; start < pw.length; ) {
    const end = start + step(pw, start);
    best[end] = best[start] + perChar; used[end] = used[start];
    for (const [s, e, kind, bits] of patterns) {
      if (e === end && best[s] + bits < best[end]) { best[end] = best[s] + bits; used[end] = [...used[s], kind]; }
    }
    start = end;
  }
  return [best[pw.length], new Set(used[pw.length])];
}

function formatTime(seconds) {
  if (seconds < 1) return "less than a second";
  const units = [[60, 1, "second"], [3600, 60, "minute"], [86400, 3600, "hour"], [2592000, 86400, "day"],
    [31536000, 2592000, "month"], [3153600000, 31536000, "year"]];
  for (const [limit, size, name] of units) {
    if (seconds < limit) { const n = Math.floor(seconds / size); return `${n} ${name}${n !== 1 ? "s" : ""}`; }
  }
  return "more than 100 years";
}

const PATTERN_TEXT = {
  formula: ["Follows the predictable 'word + number' shape", "Names or words followed by a number or year are guessed early."],
  personal: ["Contains your personal information", "Remove your name, email, username or birth year."],
  word: ["Contains dictionary words", "Use several unrelated random words (4 or more), or a random generator."],
  repeat: ["Contains repeated characters", "Avoid repeats such as the same character three times."],
  block: ["Repeats the same block of characters", "Repeating a chunk adds very little strength."],
  sequence: ["Contains a sequence of letters or numbers", "Avoid runs in alphabetical or numeric order."],
  keyboard: ["Contains a keyboard pattern", "Avoid keys that sit next to each other on the keyboard."],
  year: ["Contains a year", "Years and dates are among the first things attackers try."],
};

function analyze(password, personal = []) {
  const chars = [...password], length = chars.length;
  if (!length) throw new Error("Please enter a password.");
  if (length > 128) throw new Error("Password must be 128 characters or fewer.");
  const count = (f) => chars.filter(f).length;
  const info = {
    lowercase: count((c) => /\p{Ll}/u.test(c)), uppercase: count((c) => /\p{Lu}/u.test(c)),
    digits: count((c) => /\p{Nd}/u.test(c)), symbols: count((c) => !/[\p{L}\p{N}]/u.test(c)),
    unique: new Set(chars).size,
  };
  const tokens = new Set(personal.flatMap((v) => v.toLowerCase().split(/[\s@._\-/]+/))
    .filter((p) => p.length >= 3 && !["com", "org", "net", "gmail", "yahoo"].includes(p)));
  const common = checkCommon(password), isCommon = common.match !== null;
  const patterns = findPatterns(password, [...tokens]);
  let [bits, kinds] = estimate(password, patterns);
  if (patterns.some((p) => p[2] === "personal")) kinds.add("personal");
  if (isCommon) bits = Math.min(bits, common.match === "exact" ? 10 : 20);

  let score = Math.min(100, Math.round(bits * 1.25));
  if (length < 8) score = Math.min(score, 25);
  else if (length < 12) score = Math.min(score, 59);
  if (kinds.has("personal")) score = Math.min(score, 39);
  if (isCommon) score = Math.min(score, common.match === "exact" ? 10 : 30);
  if (/^[A-Za-z]+(?:[^\p{L}\p{N}]|_){0,3}\p{Nd}{1,8}(?:[^\p{L}\p{N}]|_){0,3}$/u.test(password)) {
    kinds.add("formula"); bits = Math.min(bits, 30); score = Math.min(score, 38);
  }
  const [, rating, color] = [[20, "Very Weak", "danger"], [40, "Weak", "danger"], [60, "Fair", "warning"],
    [80, "Strong", "info"], [101, "Very Strong", "success"]].find((r) => score < r[0]);
  const classes = ["lowercase", "uppercase", "digits", "symbols"].filter((k) => info[k]).length;
  const rule = (text, passed) => ({ rule: text, passed });
  const complexity = [
    rule("At least 12 characters", length >= 12), rule("Has a lowercase letter", info.lowercase > 0),
    rule("Has an uppercase letter", info.uppercase > 0), rule("Has a number", info.digits > 0),
    rule("Has a symbol or space", info.symbols > 0), rule("Not a common password", !isCommon),
    rule("No sequence, repeat or keyboard pattern", !["repeat", "block", "sequence", "keyboard"].some((k) => kinds.has(k))),
    rule("No personal information", !kinds.has("personal")),
  ];
  const nist = [rule("15+ characters (password used on its own)", length >= 15),
    rule("8+ characters (only as part of multi-factor login)", length >= 8),
    rule("Not found in the local blocklist", !isCommon)];
  const warnings = [], tips = [];
  if (isCommon) {
    warnings.push(common.reason);
    tips.push("Choose a completely different password. Small edits to a common one are easy to guess.");
  }
  for (const [kind, [warning, tip]] of Object.entries(PATTERN_TEXT)) {
    if (kinds.has(kind) && !(kind === "word" && score >= 60)) { warnings.push(warning); tips.push(tip); }
  }
  if (length < 15) tips.push("Make it at least 15 characters. Length is the most effective improvement.");
  if (classes < 3 && length < 20) tips.push("Mix in other character types, or make the password much longer.");
  tips.push("Use a different password for every account and store them in a password manager.",
    "Turn on multi-factor authentication (MFA) wherever it is offered.");
  const guesses = 2 ** Math.min(bits, 200) / 2;
  const crack = [["Online attack, rate limited (10/sec)", 10], ["Offline attack, slow hash (10 thousand/sec)", 1e4],
    ["Offline attack, fast hash (10 billion/sec)", 1e10]].map(([scenario, r]) => ({ scenario, time: formatTime(guesses / r) }));
  return { score, rating, color, length, characters: info, character_types: classes, entropy_bits: round1(bits),
    is_common: isCommon, complexity, nist, warnings, recommendations: tips, crack_times: crack };
}

// ---------- Secure random generation (Web Crypto, never Math.random) ----------
function randBelow(n) {
  const limit = Math.floor(0x100000000 / n) * n, buf = new Uint32Array(1);
  do crypto.getRandomValues(buf); while (buf[0] >= limit);   // rejection sampling avoids bias
  return buf[0] % n;
}
const pick = (list) => list[randBelow(list.length)];

function randomPassword(o = {}) {
  const s = { length: 18, lower: true, upper: true, digits: true, symbols: true, avoid_ambiguous: true, ...o };
  if (!(s.length >= 12 && s.length <= 64)) throw new Error("Length must be between 12 and 64.");
  let sets = [[s.lower, LOWER], [s.upper, UPPER], [s.digits, DIGITS], [s.symbols, "!@#$%^&*()-_=+[]{};:,.?"]]
    .filter((x) => x[0]).map((x) => x[1]);
  if (!sets.length) throw new Error("Select at least one character type.");
  if (s.avoid_ambiguous) sets = sets.map((x) => [...x].filter((c) => !"Il1O0|".includes(c)).join(""));
  const pool = sets.join("");
  let pw;
  do pw = Array.from({ length: s.length }, () => pick(pool)).join("");
  while (!sets.every((set) => [...pw].some((c) => set.includes(c))));
  return { password: pw, bits: round1(s.length * Math.log2(pool.length)) };
}

function passphrase(o = {}) {
  const s = { words: 6, separator: "-", capitalize: true, number: true, ...o };
  let picked = Array.from({ length: s.words }, () => pick(DATA.words));
  let bits = s.words * Math.log2(DATA.words.length);
  if (s.capitalize) picked = picked.map((w) => w[0].toUpperCase() + w.slice(1));
  if (s.number) { const i = randBelow(s.words); picked[i] += String(randBelow(90) + 10); bits += Math.log2(90 * s.words); }
  return { password: picked.join(s.separator), bits: round1(bits) };
}

const suggestions = () => [
  { type: "Random (maximum strength)", ...randomPassword() },
  { type: "Letters and numbers (for sites that reject symbols)", ...randomPassword({ symbols: false }) },
  { type: "Passphrase (easier to remember)", ...passphrase() },
];

// ---------- Report text (never contains the password) ----------
function reportText(r) {
  const out = ["Password Security Analysis Report", "=================================", `Generated: ${new Date().toLocaleString()}`];
  const section = (title, lines) => out.push("", title, "-".repeat(title.length), ...lines);
  section("Summary", [`Rating: ${r.rating}`, `Score: ${r.score} / 100`, `Length: ${r.length}`,
    `Estimated entropy: ${r.entropy_bits} bits`, `Common password: ${r.is_common ? "Yes" : "No match in local list"}`]);
  section("Character mix", Object.entries(r.characters).map(([k, v]) => `${k}: ${v}`));
  for (const [title, key] of [["Complexity validation", "complexity"], ["NIST SP 800-63B-4 checks", "nist"]])
    section(title, r[key].map((x) => `${x.rule}: ${x.passed ? "PASS" : "FAIL"}`));
  section("Estimated time to crack", r.crack_times.map((x) => `${x.scenario}: ${x.time}`));
  section("Warnings", (r.warnings.length ? r.warnings : ["None detected"]).map((x) => `* ${x}`));
  section("Recommendations", r.recommendations.map((x) => `* ${x}`));
  out.push("", "For privacy, this report does not contain the analysed password. Strength and crack-time figures are estimates, not a guarantee of security.", "");
  return out.join("\n");
}

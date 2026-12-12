// Generates parity fixtures from the TypeScript engine (k12-learning-tools).
// Usage: node tools/make_fixtures.mjs /path/to/k12-learning-tools
import { writeFileSync } from "node:fs";
import { gzipSync } from "node:zlib";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

const root = process.argv[2] ?? "../k12-learning-tools";
const load = (p) => import(pathToFileURL(`${root}/packages/${p}`).href);
const M = await load("math-engine/dist/index.js");
const out = new URL("../tests/fixtures/", import.meta.url);

const canon = (v) => {
  if (Array.isArray(v)) return `[${v.map(canon).join(",")}]`;
  if (v && typeof v === "object")
    return `{${Object.keys(v).sort().filter((k) => v[k] !== undefined).map((k) => `${JSON.stringify(k)}:${canon(v[k])}`).join(",")}}`;
  return JSON.stringify(v);
};
const sha = (s) => createHash("sha1").update(s).digest("hex").slice(0, 16);

// ---- questions -------------------------------------------------------------
const seeds = [...Array.from({ length: 400 }, (_, i) => i), 4294967295, 4294967294, 123456789, 987654321, 2147483648, 1e9, 3735928559, 305419896];
const full = {};
const hashes = {};
for (const t of M.TOPICS) {
  hashes[t.id] = {};
  for (const d of [1, 2, 3]) {
    const row = [];
    for (const seed of seeds) {
      const q = M.generateQuestion(t.id, { seed, difficulty: d });
      row.push(sha(canon(q)));
      if (seed < 12 || seed > 4e9) (full[`${t.id}:${d}:${q.seed}`] = q);
    }
    hashes[t.id][d] = row;
  }
}
const topicsMeta = M.TOPICS.map((t) => ({ id: t.id, title: t.title, strand: t.strand, grades: t.grades, description: t.description }));
// Question sets
const sets = [];
for (const [topics, count, seed, difficulty] of [
  [["add-unlike-fractions"], 20, 7, "mixed"],
  [["add-unlike-fractions", "multiply-fractions", "percent-of-number"], 12, "hello", 2],
  [["count-on", "compare-numbers"], 30, 99, 1],
  [["linear-functions", "slope", "quadratic-equations", "systems-of-equations"], 25, "é中😀", "mixed"],
  [M.TOPICS.map((t) => t.id), 73, 2026, 3],
]) {
  sets.push({ topics, count, seed, difficulty, ids: M.generateQuestionSet({ topics, count, seed, difficulty }).map((q) => q.id), prompts: M.generateQuestionSet({ topics, count, seed, difficulty }).map((q) => q.prompt) });
}
const rngSample = [0, 1, 42, 4294967295, 123456789].map((seed) => {
  const r = M.createRandom(seed);
  return { seed, next: Array.from({ length: 8 }, () => r.next()), ints: Array.from({ length: 8 }, () => r.int(-5, 20)) };
});
const seedStrings = ["", "a", "hello", "2026-12-12", "é中😀"].map((s) => ({ s, seed: M.seedFromString(s) }));
const derived = [[1, 0], [12345, 7], [4294967295, 1000]].map(([s, i]) => ({ s, i, seed: M.deriveSeed(s, i) }));

writeFileSync(new URL("questions-full.json", out), JSON.stringify({ seeds: seeds.map((s) => s >>> 0), full, topics: topicsMeta, sets, rngSample, seedStrings, derived }));
writeFileSync(new URL("questions-hashes.json.gz", out), gzipSync(JSON.stringify({ seeds: seeds.map((s) => s >>> 0), hashes })));

// ---- calculators -----------------------------------------------------------
const norm = (v) => {
  if (v && typeof v === "object" && !Array.isArray(v) && Number.isInteger(v.n) && Number.isInteger(v.d) && Object.keys(v).length === 2)
    return v.d === 1 ? String(v.n) : `${v.n}/${v.d}`;
  if (Array.isArray(v)) return v.map(norm);
  if (v && typeof v === "object") return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, norm(x)]));
  return v;
};
const cases = [];
const add = (name, args, py) => {
  let expect;
  try {
    const fn = name.startsWith("rational.") ? null : M[name];
    const r = fn(...args);
    expect = { result: r.result, value: norm(r.value), steps: r.steps };
  } catch (e) {
    expect = { error: e.message };
  }
  cases.push({ name, args, py: py ?? null, expect });
};
const FR = ["3/4", "1/6", "-5/8", "2 3/5", "0.75", "-1 1/2", "7", "0", "12/18", "1/3", ".5", "1,250", "abc", "1/0", "5/ 7", "3 /4", "-0.125", "100/7"];
for (const a of ["3/4", "-5/8", "2 3/5", "0.75", "-1 1/2", "0", "1/3", "abc", "1/0"]) for (const b of ["1/6", "7/9", "0.2", "3", "0", "-2/3", "1 1/4"]) for (const op of ["+", "-", "×", "÷"]) if ((a.length + b.length + op.length) % 3 === 0 || a === "abc" || b === "0") add("fractionCalculator", [a, op, b]);
for (const a of ["3/4", "18/24", "-6/8", "5/5", "7/1", "0/9", "1/0", "x", "100/75", "-12/-18", "9/4", "-11/3"]) add("simplifyFraction", [a]);
for (const a of ["2 3/4", "-1 1/2", "5 0/3", "3 3/9", "1 1/0", "3/4", "10 5/10"]) add("mixedToImproper", [a]);
for (const a of ["11/4", "-7/3", "8/4", "3/4", "0/5", "5/0", "q", "100/7"]) add("improperToMixed", [a]);
for (const a of FR) add("fractionToDecimal", [a]);
for (const a of ["0.375", "-0.5", ".25", "2.0", "0.333", "12.05", "abc", "5", "0.1", "-.75", "3.14159"]) add("decimalToFraction", [a]);
for (const c of [[2, 3, 0, 11], [3, -4, 1, 2], [2, 0, 2, 5], [1, 2, 1, 2], [0, 5, 0, 5], [4, 1, 2, 1], ["1/2", 3, 0, "7/2"], [0.5, 0.25, 0, 1.75], [2, 3, 0, 4], [5, 0, 3, 0], [-3, 7, 0, 1], ["x", 1, 0, 2], [1.5, -2.5, 0.5, 4]]) add("solveLinear", c);
add("solveLinear", [2, 3, 0, 11, "y"]);
for (const c of [[1, 1, 5, 1, -1, 1], [2, 3, 8, 1, -1, -1], [1, 2, 3, 2, 4, 6], [1, 2, 3, 2, 4, 7], [3, -2, 4, 5, 1, 9], [-1, 1, 0, 1, 1, 2], [1.5, 1, 1, 1, 1, 1], [0, 1, 4, 1, 0, 3], [2, 5, 1, 3, 7, 2]]) add("solveSystem", c);
for (const c of [[0, 0, 4, 8], [1, 2, 3, 8], [-1, 4, 3, -2], [2, 2, 2, 5], [1, 1, 1, 2], [0, 0, 3, 3], [0, 5, 2, 5], [1, 1, 5, 5], [0, 0, 0, 0], [1, 2, 2.5, 3], [-3, -3, 3, 3]]) add("lineThroughPoints", c);
for (const c of [[1, -3, 2], [1, 2, 1], [1, 0, 4], [2, 5, 7], [1, -5, 6], [-1, 0, 9], [0, 1, 1], [3, 0.5, -2], [1, 0, 0], [2, -4, 2], [1.5, 3, -1]]) add("solveQuadratic", c);
const shapes = [
  { kind: "rectangle", length: 3, width: 4.5 }, { kind: "rectangle", length: -1, width: 2 }, { kind: "square", side: 2.5 }, { kind: "square", side: 0 },
  { kind: "triangle", base: 6, height: 7 }, { kind: "circle", radius: 3 }, { kind: "circle", radius: 0.5 }, { kind: "circle", radius: 12.75 },
  { kind: "trapezoid", a: 3, b: 5, height: 4 }, { kind: "trapezoid", a: 3, b: 5, height: -4 }, { kind: "parallelogram", base: 8, height: 2.25 },
];
for (const s of shapes) add("area", [s]);
for (const s of [
  { kind: "rectangle", length: 3, width: 4 }, { kind: "square", side: 2.5 }, { kind: "triangle", a: 3, b: 4, c: 5 }, { kind: "triangle", a: 1, b: 2, c: 3 },
  { kind: "triangle", a: 7.5, b: 8, c: 9.25 }, { kind: "circle", radius: 3 }, { kind: "circle", radius: 0.1 }, { kind: "rectangle", length: 0, width: 2 },
]) add("perimeter", [s]);
for (const s of [
  { kind: "rectangular-prism", length: 2, width: 3, height: 4.5 }, { kind: "cube", side: 3 }, { kind: "cube", side: 1.1 }, { kind: "cylinder", radius: 2, height: 5 },
  { kind: "cone", radius: 3, height: 4 }, { kind: "sphere", radius: 2 }, { kind: "sphere", radius: 0.5 }, { kind: "cylinder", radius: -2, height: 5 },
]) add("volume", [s]);
for (const c of [[3, 4, null], [null, 12, 13], [5, null, 13], [1, 1, null], [3, 4, 5], [null, null, 5], [9, null, 5], [2.5, 6, null], [8, null, 8]]) add("pythagorean", c);
for (const v of [[1, 2, 3, 4, 5], [5, 3, 3, 1], [2, 2, 3, 3], [10], [1.5, 2.5, 3.5, 4.5], [7, 7, 7], [-3, 0, 3, 3], [0.1, 0.2, 0.3], [1, 2], [100, 200, 300, 400, 500, 600], []]) add("describeData", [v]);
for (const v of [[[2, 4, 4, 4, 5, 5, 7, 9], false], [[2, 4, 4, 4, 5, 5, 7, 9], true], [[1, 2, 3, 4], true], [[5], false], [[5], true], [[1.5, 2.5, 3.5], false], [[], false]]) add("standardDeviation", v);
for (const c of [[15, 80], [12.5, 240], [100, 7], [0.5, 1000], [33.333, 90], [-10, 50], [250, 4]]) add("percentOf", c);
for (const c of [[15, 60], [1, 3], [7, 8], [50, 200], [3, 0], [0, 5], [120, 100], [-5, 20]]) add("whatPercent", c);
for (const c of [[50, 75], [80, 60], [20, 20], [0, 5], [200, 250], [-40, -20], [3, 4]]) add("percentChange", c);
for (const c of [[12, 18], [4, 6, 10], [5, 7], [8, 8], [0, 3], [2.5, 5], [7], [100, 250, 400]]) add("simplifyRatio", c);
for (const c of [[1, 2, 3, null], [null, 4, 6, 8], [3, null, 9, 12], [2, 5, null, 10], [1, 2, 3, 4], [0, null, 1, 2], [null, 3, 0, 5], [1.5, 3, 4.5, null]]) add("solveProportion", c);
for (const c of [[150, 3], [10, 4, "kg"], [7.5, 2.5], [5, 0], [-9, 3, "hour"], [1, 3]]) add("unitRate", c);
for (const c of [[3, 12], [4, 4], [0, 5], [7, 0], [5, 3], [2.5, 4]]) add("ratioToFraction", c);
for (const c of [[5, "km", "mi"], [100, "cm", "in"], [1, "gallon (UK)", "gallon (US)"], [2.5, "kg", "lb"], [90, "min", "h"], [1, "m", "kg"], [12, "in", "ft"], [3, "week", "day"], [1, "cup (US)", "ml"], [0, "ft", "m"], [7, "xx", "m"], [1e-3, "km", "mm"]]) add("convertUnits", c);
for (const c of [0, 37, 100, -40, 21.5, 36.6]) { add("celsiusToFahrenheit", [c]); add("fahrenheitToCelsius", [c]); }
for (const c of [[3, 10], [0, 5], [5, 5], [1, 3], [6, 6], [7, 4], [-1, 4], [2, 0], [2.5, 5], [13, 52]]) add("simpleProbability", c);
for (const c of [[5, 2], [10, 3], [52, 5], [30, 15], [0, 0], [6, 6], [7, 8], [61, 3], [40, 20], [12, 1]]) add("combinations", c);
for (const c of [[5, 2], [10, 3], [6, 6], [0, 0], [15, 4], [21, 2], [3, 5], [8, 0]]) add("permutations", c);
for (const c of [["sin", 30], ["cos", 60], ["tan", 45], ["tan", 90], ["sin", 90], ["cos", 90], ["sin", 0.5, "rad"], ["tan", 1, "rad"], ["cos", 180], ["tan", 135], ["sin", -30], ["cos", 3.14159, "rad"]]) add("trigValue", c);
for (const c of [[30, { side: "hypotenuse", length: 10 }], [45, { side: "opposite", length: 5 }], [60, { side: "adjacent", length: 7.5 }], [0, { side: "adjacent", length: 3 }], [90, { side: "adjacent", length: 3 }], [37, { side: "hypotenuse", length: 0 }], [10, { side: "opposite", length: 100 }]]) add("solveRightTriangle", c);

writeFileSync(new URL("calculators.json", out), JSON.stringify(cases));

// ---- answer checking -------------------------------------------------------
const checks = [];
const variants = (q) => {
  const a = q.answer;
  const v = new Set([a, ` ${a} `, a.toUpperCase(), "", "   ", "abc", "0", "1", "-1", "x = " + a, a + "%", a + " cm", "$" + a, a.replace(/-/g, "−"), "(" + a + ")", "3/6", "1/2", "2 1/2", "5/2", "0.5", "x < 4", "x >= 2", "x ≥ 2", "4 > x", "(2, -1)", "x = 2, y = -1", "x = -3 or x = 2", "2, -3", "4:15 PM", "16:15", "12:00 am", "A", "b", "C", "d"]);
  if (/^-?\d+$/.test(a)) { v.add(String(Number(a) + 1)); v.add(`${a}.0`); v.add(`${a}/1`); v.add(`${Number(a) * 2}/2`); v.add(Number(a).toLocaleString("en-US")); }
  if (q.choices) for (const c of q.choices) { v.add(c); v.add(c.toLowerCase()); v.add(c.toUpperCase()); }
  if (q.accept) for (const c of q.accept) v.add(c);
  if (q.kind === "expression") { v.add(a.replace(/ /g, "")); v.add(a.replace(/\^2/g, "²")); v.add("y = " + a); v.add("f(x) = " + a); v.add("2(" + a + ")"); }
  if (q.kind === "fraction") { const m = /^(-?\d+)\/(\d+)$/.exec(a); if (m) { v.add(`${m[1] * 2}/${m[2] * 2}`); v.add(`${Math.trunc(m[1] / m[2])} ${Math.abs(m[1]) % m[2]}/${m[2]}`); v.add((m[1] / m[2]).toString()); } }
  return [...v];
};
for (const t of M.TOPICS) for (const d of [1, 2, 3]) for (const seed of [1, 2, 3, 4, 5, 6]) {
  const q = M.generateQuestion(t.id, { seed: seed * 7919, difficulty: d });
  for (const input of variants(q)) {
    const r = M.checkAnswer(q, input);
    checks.push([q.id, input, r.correct, !!r.almost, r.feedback]);
  }
}
writeFileSync(new URL("checks.json.gz", out), gzipSync(JSON.stringify(checks)));
// normalize / parse helpers
const texts = ["  Hello,  World!! ", "−5", "It’s", "ＡＢＣ", "x = 3.", "A—B", "", "ﬁne"];
const clocks = ["4:15 PM", "4:15pm", "16:15", "4:15 p.m.", "12:00 AM", "12:30 pm", "0:05", "24:00", "13:00 pm", "9:5", "7:61", "noon"];
writeFileSync(new URL("misc.json", out), JSON.stringify({
  normalizeText: texts.map((s) => [s, M.normalizeText(s)]),
  parseClock: clocks.map((s) => [s, M.parseClock(s)]),
  parseRational: ["3/4", "-3/4", "1 1/2", "-2 3/5", "0.375", "-.5", "12", "1,250", "1/0", "abc", "", " 7 ", "1.2.3", "−4", "0.1234567890123", "3 / 4", "-0", "+5"].map((s) => [s, (() => { const r = M.parseRational(s); return r ? norm(r) : null; })()]),
  formatNumber: [[1234.5678, 2], [0.005, 2], [1.005, 2], [-0.0001, 2], [-2.5, 0], [1e6, 3], [0, 4], [12.3, 6], [99.995, 2], [-1234567.891, 1], [2.675, 2], [1 / 3, 8]].map(([v, p]) => [v, p, M.formatNumber(v, p)]),
  formatInt: [0, 5, 999, 1000, -1234, 1234567, -999999].map((v) => [v, M.formatInt(v)]),
  roundTo: [[1.005, 2], [2.5, 0], [-2.5, 0], [0.285, 2], [1e-9, 3]].map(([v, p]) => [v, p, M.roundTo(v, p)]),
  expressions: [["3x^2 - 2x + 1", "1 - 2x + 3x²"], ["(x+2)(x-5)", "x^2 - 3x - 10"], ["2(x + 1)", "2x+2"], ["x/0", "x"], ["(x", "x"], ["2^x", "x^2"], ["x(x)", "x^2"], ["-x^2", "(-x)^2"], ["−x²", "-x^2"], ["2x3", "6x"], ["x+", "x"], ["1/x", "1/x"], ["(-8)^(1/3)", "x"], ["5", "5.0000000001"]].map(([a, b]) => [a, b, M.expressionsEqual(a, b)]),
  arithmetic: ["3 + 4 × 2", "(1+2)(3+4)", "10 / 4", "2^10", "1/0", "abc", "-3^2", "2 3"].map((s) => [s, M.evaluateArithmetic(s)]),
}));


// ---- worksheets ------------------------------------------------------------
const W = await load("worksheet-generator/dist/index.js");
const sheets = [];
for (const [o, r] of [
  [{ topics: ["add-unlike-fractions"], count: 20, seed: 7, difficulty: "mixed" }, {}],
  [{ topics: ["add-unlike-fractions", "linear-functions", "compare-fractions"], count: 12, seed: "class 5B", difficulty: 2, title: "Fractions & <functions>", subtitle: "Week 3 \"quiz\"" }, { paper: "a4", includeSolutions: true, footerText: "Mrs O'Neil & class", footerUrl: "https://example.com/maths/" }],
  [{ topics: ["count-on", "compare-numbers", "elapsed-time", "money"], count: 16, seed: 4294967295, difficulty: 1 }, { columns: 1, showNameLine: false, includeAnswerKey: false }],
  [{ topics: ["square-roots", "factors-multiples", "prime-numbers", "probability"], count: 40, seed: 99, difficulty: 3 }, { includeSolutions: true, lang: "en-GB" }],
  [{ topics: ["mean-median-mode-range"], count: 1, seed: 0 }, { footerUrl: "http://insecure.example/x", footerText: "plain" }],
  [{ topics: M.TOPICS.map((t) => t.id).filter((id) => id !== "place-value").slice(0, 12), count: 60, seed: 12345, difficulty: "mixed" }, { includeSolutions: true, footerUrl: "https://taleemsquare.com/free-math-assessment?utm_source=pypi&utm_medium=referral" }],
]) {
  const ws = W.createWorksheet(o);
  sheets.push({ options: o, render: r, id: ws.id, title: ws.title, subtitle: ws.subtitle, html: W.renderWorksheetHtml(ws, r), roundTrip: W.parseWorksheetId(ws.id) });
}
writeFileSync(new URL("worksheets.json", out), JSON.stringify({ sheets, toWinAnsi: ["−5 ≤ x ≤ 10", "√2 ≈ 1.41", "π r²", "tan⁻¹(3/4) ≈ 36.9°", "∛27 = 3", "aₙ = a₁ + (n − 1)d", "日本語 ✓", "Δx = 3", "½ × 4 × 5", "£5 café"].map((t) => [t, W.toWinAnsi(t)]), ids: ["add-unlike-fractions_m20_abc", "x_e1_0", "bad id", "a.b_x5_zzzzzzz", "a_h60_1z141z3", "a_h61_1", "a_q5_1", "a-b.c-d_m5_1z141z4"].map((i) => [i, W.parseWorksheetId(i)]) }));
console.log(`worksheets: ${sheets.length}`);

// ---- curriculum / english ---------------------------------------------------
const C = await load("curriculum/dist/index.js");
const E = await load("english-tools/dist/index.js");
const plans = [];
for (const o of [
  { system: "us", grade: "G4", subjects: ["math"], weeks: 12, daysPerWeek: 4, minutesPerSession: 30, startDate: "2027-01-04" },
  { system: "england", grade: "Y6", subjects: ["math", "english"], weeks: 8, daysPerWeek: 3, minutesPerSession: 45 },
  { system: "australia", grade: "Y10", subjects: ["math"], weeks: 20, daysPerWeek: 5, minutesPerSession: 20, startDate: "2027-02-01", reviewEvery: 4 },
  { system: "ib", grade: "MYP2", subjects: ["english"], weeks: 6, daysPerWeek: 2, minutesPerSession: 60, includeReview: false, startDate: "2027-03-01" },
  { system: "canada", grade: "K", subjects: ["math", "english"], weeks: 3, daysPerWeek: 1, minutesPerSession: 10, reviewEvery: 0 },
]) {
  const p = C.createLearningPlan(o);
  plans.push({ options: o, plan: p, csv: C.planToCsv(p), ics: o.startDate ? C.planToIcs(p) : null });
}
const english = {
  localize: ["The color of the center is gray; I traveled to the theater.", "Organize the neighborhood's favorite programs and practice sessions!", "Colour, behaviour, grey, centre, travelled, catalogue", "COLORS and Colors and colors", "She was practising and practicing the program", "defence defense licence license", "Realise recognise analyse analyze"].flatMap((s) => [[s, "en-GB", E.localizeSpelling(s, "en-GB")], [s, "en-US", E.localizeSpelling(s, "en-US")]]),
  accepted: ["color", "colour", "math", "maths", "banana", "theater", "centre"].flatMap((w) => [[w, "en-US", E.isAcceptedSpelling(w, "en-US")], [w, "en-GB", E.isAcceptedSpelling(w, "en-GB")]]),
  passageText: E.PASSAGES.map((p) => [p.id, "en-GB", E.passageText(p, "en-GB")]),
  passageQuestions: E.PASSAGES.map((p) => [p.id, "en-GB", E.passageQuestions(p, "en-GB").map((q) => ({ id: q.id, prompt: q.prompt, answer: q.answer, choices: q.choices, explanation: q.solution[0].text }))]),
  wordCount: E.PASSAGES.map((p) => [p.id, E.wordCount(p.text)]),
};
writeFileSync(new URL("curriculum-english.json", out), JSON.stringify({
  plans,
  placeTopic: C.TOPIC_MAP.flatMap((t) => Object.keys(C.SYSTEMS).map((s) => [t.id, s, C.placeTopic(t.id, s)])),
  forGrade: Object.keys(C.SYSTEMS).flatMap((s) => C.SYSTEMS[s].grades.flatMap((g) => ["math", "english", null].map((sub) => [s, g.code, sub, C.topicsForGradeLevel(s, g.code, sub ?? undefined).map((t) => t.id)]))),
  convert: Object.keys(C.SYSTEMS).flatMap((f) => C.SYSTEMS[f].grades.flatMap((g) => Object.keys(C.SYSTEMS).map((t) => [f, g.code, t, C.convertGrade(f, g.code, t)?.code ?? null]))),
  chain: C.TOPIC_MAP.map((t) => [t.id, C.prerequisiteChain(t.id), C.nextTopics(t.id).map((x) => x.id)]),
  order: [C.TOPIC_MAP.map((t) => t.id).slice(0, 40), C.TOPIC_MAP.map((t) => t.id).filter((_, i) => i % 3 === 0)].map((ids) => [ids, C.orderTopics(ids)]),
  english,
}));
console.log(`fixtures: ${cases.length} calculator cases, ${checks.length} answer checks, ${M.TOPICS.length} topics`);

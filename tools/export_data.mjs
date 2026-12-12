// Exports the open datasets from the TypeScript packages as JSON package data.
// Usage: node tools/export_data.mjs /path/to/k12-learning-tools
import { mkdirSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const root = process.argv[2] ?? "../k12-learning-tools";
const load = (p) => import(pathToFileURL(`${root}/packages/${p}`).href);
const C = await load("curriculum/dist/index.js");
const E = await load("english-tools/dist/index.js");
const out = new URL("../src/taleemsquare/data/", import.meta.url);
mkdirSync(out, { recursive: true });

const ATTRIBUTION =
  "Content from TaleemSquare K-12 Learning Tools (https://github.com/taleemsquare/k12-learning-tools), CC BY 4.0";

const systems = Object.keys(C.SYSTEMS);
writeFileSync(
  new URL("curriculum.json", out),
  `${JSON.stringify(
    {
      name: "TaleemSquare K-12 curriculum map",
      version: C.DATASET_VERSION,
      licence: "CC BY 4.0 (data), MIT (code). Attribution: TaleemSquare (https://taleemsquare.com)",
      attribution: ATTRIBUTION,
      status: "Original mapping. Not an official curriculum document. Non-US placements are age-equivalent estimates.",
      systems: C.SYSTEMS,
      uae: C.UAE,
      strandLabels: C.STRAND_LABELS,
      topics: C.TOPIC_MAP.map((t) => ({ ...t, placements: Object.fromEntries(systems.map((s) => [s, C.placeTopic(t.id, s)])) })),
      sources: C.SOURCES,
    },
    null,
    1,
  )}\n`,
);
writeFileSync(
  new URL("passages.json", out),
  `${JSON.stringify({ name: "TaleemSquare original reading passages", licence: "CC BY 4.0", attribution: ATTRIBUTION, passages: E.PASSAGES }, null, 1)}\n`,
);
writeFileSync(
  new URL("words.json", out),
  `${JSON.stringify(
    {
      name: "TaleemSquare word lists, grammar items and spellings",
      licence: "CC BY 4.0",
      attribution: ATTRIBUTION,
      CVC_WORDS: E.CVC_WORDS, DIGRAPH_WORDS: E.DIGRAPH_WORDS, BLEND_WORDS: E.BLEND_WORDS, MAGIC_E_PAIRS: E.MAGIC_E_PAIRS,
      SYNONYMS: E.SYNONYMS, ANTONYMS: E.ANTONYMS, PARTS_OF_SPEECH: E.PARTS_OF_SPEECH, GRAMMAR_ITEMS: E.GRAMMAR_ITEMS,
      SPELLING_WORDS: E.SPELLING_WORDS, US_UK_SPELLINGS: E.US_UK_SPELLINGS,
    },
    null,
    1,
  )}\n`,
);
console.log(`curriculum: ${C.TOPIC_MAP.length} topics; passages: ${E.PASSAGES.length}; US/UK pairs: ${E.US_UK_SPELLINGS.length}`);

#!/usr/bin/env node
/*
 * Mise en Code — build
 * ────────────────────
 * index.src.html  →  index.html   (still ONE self-contained file)
 *
 * What it does
 *   1. Compiles the <script type="text/babel"> block ahead of time with the
 *      SAME Babel version (7.26.2) and the SAME options the browser used at
 *      runtime (presets react + env, the three default plugins, strict mode).
 *      Behaviour is unchanged; the page no longer downloads Babel (~3 MB)
 *      or spends seconds compiling on every visit.
 *   2. Moves the embedded data (BOOT, BOOT_SIDECAR) into
 *      <script type="application/json"> tags — JSON parses faster than a
 *      JavaScript literal and keeps it out of the compiler.
 *   3. Drops the Babel <script> tag and marks the output as a built file.
 *
 * Edit index.src.html (it still runs on its own, just slowly), then:
 *   npm install --no-save @babel/standalone@7.26.2   (once)
 *   node build.mjs
 * GitHub Pages serves index.html from the main branch as it is, so commit
 * both files together.
 */
import fs from "fs";
import { createRequire } from "module";

const require = createRequire(import.meta.url);
const Babel = require("@babel/standalone");

const SRC = process.argv[2] || "index.src.html";
const OUT = process.argv[3] || "index.html";
const BABEL_TAG_RE = /\s*<script crossorigin src="https:\/\/cdnjs\.cloudflare\.com\/ajax\/libs\/babel-standalone\/[^"]+"><\/script>/;
const APP_OPEN = '<script type="text/babel">';

const t0 = Date.now();
let html = fs.readFileSync(SRC, "utf8");

/* 1. Locate the app script */
const open = html.indexOf(APP_OPEN);
if (open < 0) throw new Error(`No ${APP_OPEN} block in ${SRC}`);
const start = open + APP_OPEN.length;
const end = html.indexOf("</script>", start);
let code = html.slice(start, end);

/* 2. Data literals → JSON script tags */
const dataTags = [];
for (const [name, id] of [["BOOT", "mec-boot"], ["BOOT_SIDECAR", "mec-boot-sidecar"]]) {
  const re = new RegExp(`^const ${name} = (\\{.*\\});[ \\t]*$`, "m");
  const m = code.match(re);
  if (!m) throw new Error(`const ${name} = {...}; not found on a single line`);
  JSON.parse(m[1]); /* must be valid JSON — fail the build otherwise */
  /* "<" only ever appears inside JSON strings, so \u003c is always safe and
     stops "</script>" or "<!--" in recipe text from ending the tag early. */
  dataTags.push(`<script type="application/json" id="${id}">${m[1].replace(/</g, "\\u003c")}</script>`);
  code = code.replace(m[0], `const ${name} = JSON.parse(document.getElementById("${id}").textContent);`);
}

/* 3. Compile exactly as the browser did (no sourceType → "module" → "use strict") */
const out = Babel.transform(code, {
  filename: "Inline Babel script",
  presets: ["react", "env"],
  plugins: ["transform-class-properties", "transform-object-rest-spread", "transform-flow-strip-types"],
  compact: true,
  comments: false,
});
const js = out.code.replace(/<\/script/gi, "<\\/script");

/* 4. Assemble */
let built = html.slice(0, open)
  + dataTags.join("\n  ") + "\n  <script>" + js + "</script>"
  + html.slice(end + "</script>".length);
if (!BABEL_TAG_RE.test(built)) throw new Error("Babel <script> tag not found — was the source changed?");
built = built.replace(BABEL_TAG_RE, "");
built = built.replace("<!DOCTYPE html>", `<!DOCTYPE html>\n<!-- BUILT FILE — generated from ${SRC} by build.mjs on ${new Date().toISOString().slice(0, 10)}. Edit ${SRC}, then run: node build.mjs -->`);

fs.writeFileSync(OUT, built);
const kb = (n) => Math.round(n / 1024) + " KB";
console.log(`${OUT}: ${kb(built.length)} (source ${kb(html.length)}), app script ${kb(js.length)}, built in ${Date.now() - t0} ms`);

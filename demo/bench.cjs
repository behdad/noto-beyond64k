// CHROMIUM=/path/to/chrome node demo/bench.cjs dist/
// Requires Playwright, Python with FontTools and Brotli, and patched Chromium.
const { chromium } = require("playwright");
const { execFileSync } = require("node:child_process");
const path = require("node:path");
const assert = require("node:assert/strict");

function codePoints(file) {
  const script = [
    "import json, sys",
    "from fontTools.ttLib import TTFont",
    "with TTFont(sys.argv[1], lazy=True) as font:",
    "    print(json.dumps(sorted(font.getBestCmap())))",
  ].join("\n");
  return JSON.parse(execFileSync("python3", ["-c", script, file], { encoding: "utf8" }));
}

async function measure(browser, file, points) {
  const page = await browser.newPage();
  try {
    await page.setContent('<input type="file">');
    await page.locator("input").setInputFiles(file);
    return await page.evaluate(async points => {
      const data = await document.querySelector("input").files[0].arrayBuffer();
      const chars = points.map(cp => String.fromCodePoint(cp));
      const canvas = document.createElement("canvas");
      canvas.width = canvas.height = 1024;
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      const start = performance.now();
      const face = new FontFace("Beyond", data, { weight: "400 700" });
      await face.load();
      document.fonts.add(face);
      const loaded = performance.now();
      ctx.font = "400 32px Beyond";
      // A separate text run per character prevents joining across cmap entries.
      for (let i = 0; i < chars.length; ++i) {
        const cell = i % 256;
        if (!cell) ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.fillText(chars[i], (cell % 16) * 64 + 12, Math.floor(cell / 16) * 64 + 44);
        // Flush before reusing the canvas.
        if (cell === 255) ctx.getImageData(0, 0, 1, 1);
      }
      const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);
      const end = performance.now();
      if (!pixels.data.some(value => value)) throw Error("No ink");
      return { load: loaded - start, draw: end - loaded, total: end - start };
    }, points);
  } finally {
    await page.close();
  }
}

async function main() {
  const dir = process.argv[2];
  assert(dir && process.env.CHROMIUM, "Provide CHROMIUM and a font directory");
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM });
  try {
    const runs = 5;
    console.log("Chromium", browser.version(), "median ms over", runs, "runs");
    for (const family of ["Sans", "Serif"]) {
      const file = path.join(dir, `Noto${family}Beyond64K.woff2`);
      const points = codePoints(file);
      console.log(family, points.length, "code points");
      const results = [];
      for (let pass = 0; pass <= runs; ++pass) {
        const sample = await measure(browser, file, points);
        if (pass) results.push(sample);
      }
      for (const key of ["load", "draw", "total"]) {
        const ms = results.map(r => r[key]).sort((a, b) => a - b)[Math.floor(runs / 2)];
        console.log(family, key, ms.toFixed(1), "ms");
        if (key === "draw") {
          console.log(family, "per 1,000", (1000 * ms / points.length).toFixed(2), "ms");
        }
      }
    }
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });

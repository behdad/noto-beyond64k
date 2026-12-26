// CHROMIUM=/path/to/chrome node demo/bench.cjs previous-release/ dist/
// Requires Playwright and a Chromium build that supports Beyond64K.
const { chromium } = require("playwright");
const path = require("node:path");
const fs = require("node:fs");
const assert = require("node:assert/strict");

async function measure(browser, file) {
  const page = await browser.newPage();
  try {
    await page.setContent('<input type="file">');
    await page.locator("input").setInputFiles(file);
    return await page.evaluate(async () => {
      const data = await document.querySelector("input").files[0].arrayBuffer();
      const canvas = document.createElement("canvas");
      canvas.width = 40 * 32;
      canvas.height = 25 * 40;
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      const lines = Array.from({ length: 25 }, (_, row) =>
        Array.from({ length: 40 }, (_, col) =>
          String.fromCodePoint(0x4e00 + 40 * row + col)).join(""));
      const start = performance.now();
      const face = new FontFace("CJK", data, { weight: "400 700" });
      await face.load();
      document.fonts.add(face);
      const loaded = performance.now();
      ctx.font = "400 32px CJK";
      lines.forEach((line, row) => ctx.fillText(line, 0, 32 + 40 * row));
      // Flush the canvas before stopping the clock.
      const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);
      const end = performance.now();
      if (!pixels.data.some(value => value)) throw Error("No ink");
      return { load: loaded - start, draw: end - loaded, total: end - start };
    });
  } finally {
    await page.close();
  }
}

async function main() {
  const dirs = process.argv.slice(2);
  assert(dirs.length && process.env.CHROMIUM, "Provide CHROMIUM and release directories");
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM });
  try {
    console.log("Chromium", browser.version(), "median ms over 7 runs");
    for (const family of ["Sans", "Serif"]) {
      const files = dirs.map(dir => {
        const stem = path.join(dir, `Noto${family}Beyond64K`);
        if (fs.existsSync(stem + ".woff2")) return stem + ".woff2";
        // Through 0.7.0, Sans without CJK occupied the "Variable" filename.
        return stem + (family === "Sans" ? "VariableCJK.woff2" : "Variable.woff2");
      });
      const results = dirs.map(() => []);
      // Warm up each file once. Alternate releases on each pass.
      for (let pass = 0; pass <= 7; pass++) {
        for (const [index, file] of files.entries()) {
          const sample = await measure(browser, file);
          if (pass) results[index].push(sample);
        }
      }
      for (const [index, dir] of dirs.entries()) {
        const median = key => results[index].map(r => r[key]).sort((a, b) => a - b)[3];
        console.log(family, dir, "load", median("load").toFixed(1),
          "draw", median("draw").toFixed(1), "total", median("total").toFixed(1));
      }
    }
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });

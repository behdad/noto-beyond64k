// CHROMIUM=/path/to/chrome node demo/bench.cjs flat/ dist/
// Requires Playwright and a Chromium build that supports Beyond64K.
const { chromium } = require("playwright");
const path = require("node:path");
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
      function draw() {
        lines.forEach((line, row) => ctx.fillText(line, 0, 32 + 40 * row));
        // Flush the canvas before stopping the clock.
        return ctx.getImageData(0, 0, canvas.width, canvas.height);
      }
      const start = performance.now();
      const face = new FontFace("CJK", data, { weight: "400 700" });
      await face.load();
      document.fonts.add(face);
      const loaded = performance.now();
      ctx.font = "400 32px CJK";
      const pixels = draw();
      const end = performance.now();
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const again = performance.now();
      const redraw = draw();
      const repeat = performance.now() - again;
      if (!pixels.data.some(value => value)) throw Error("No ink");
      if (!pixels.data.every((value, i) => value === redraw.data[i]))
        throw Error("Redrawing the same text changed the pixels");
      return { load: loaded - start, draw: end - loaded, total: end - start, repeat };
    });
  } finally {
    await page.close();
  }
}

async function main() {
  const dirs = process.argv.slice(2);
  assert(dirs.length && process.env.CHROMIUM, "Provide CHROMIUM and font directories");
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM });
  try {
    const runs = 15;
    console.log("Chromium", browser.version(), "median ms over", runs, "runs");
    for (const family of ["Sans", "Serif"]) {
      const files = dirs.map(dir => path.join(dir, `Noto${family}Beyond64K.woff2`));
      const results = dirs.map(() => []);
      // Warm up once, then reverse the order on each pass.
      const order = [...files.keys()];
      for (let pass = 0; pass <= runs; pass++) {
        for (const index of order) {
          const sample = await measure(browser, files[index]);
          if (pass) results[index].push(sample);
        }
        order.reverse();
      }
      for (const key of ["load", "draw", "total", "repeat"]) {
        const medians = results.map(samples =>
          samples.map(r => r[key]).sort((a, b) => a - b)[Math.floor(runs / 2)]);
        for (const [i, ms] of medians.entries()) {
          const delta = 100 * (ms / medians[0] - 1);
          const change = i ? ` (${delta >= 0 ? "+" : ""}${delta.toFixed(1)}%)` : "";
          console.log(family, dirs[i], key, ms.toFixed(1) + " ms" + change);
        }
      }
    }
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });

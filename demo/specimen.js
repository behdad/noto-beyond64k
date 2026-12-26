"use strict";

const get = id => document.getElementById(id);
const menu = get("font");
const weight = get("weight");
const play = get("play");
const size = get("size");
const proof = get("proof");
const statusLine = get("status");
const count = n => n.toLocaleString("en-US");
const mib = font => (font.bytes / 1048576).toFixed(1) + " MiB";
const serif = font => font.file.startsWith("NotoSerif");
const fonts = specimen.fonts;
const faces = new Map();

if (specimen.tag) {
  get("release").textContent = "Release " + specimen.tag;
  get("release").href += "/tag/" + encodeURIComponent(specimen.tag);
}

function samples(font) {
  const pair = serif(font)
    ? ["zh-HK", "糨糪", "GIDs 65,535 · 65,536", "boundary"]
    : ["zh-HK", "璛璜", "Chinese (HK)", true];
  const examples = [
    ["ar", "السَّلَامُ", serif(font) ? "Naskh Arabic" : "Arabic", serif(font)],
    ["ta", "தமிழ்", "Tamil", !serif(font)],
    pair,
    ["en", "Noto", "Latin"],
    ["hi", "नमस्ते", "Devanagari"],
    ["ja", "骨髄", "Japanese", true],
  ];
  get("samples").replaceChildren();
  for (const [lang, text, label, high] of examples) {
    const figure = document.createElement("figure");
    const sample = document.createElement("div");
    const caption = document.createElement("figcaption");
    sample.className = "type";
    sample.lang = lang;
    sample.dir = "auto";
    if (high === "boundary") {
      // GID 65,535 is the Hong Kong form, 65,536 the Taiwan form.
      const second = document.createElement("span");
      second.lang = "zh-TW";
      second.textContent = text[1];
      sample.append(text[0], second);
    } else {
      sample.textContent = text;
    }
    caption.textContent = label;
    if (high) {
      figure.className = "high";
      if (high !== "boundary") caption.textContent += " · GIDs > 65,535";
    }
    figure.append(sample, caption);
    get("samples").append(figure);
  }
}

function setSize() {
  get("pixels").value = size.value + " px";
  proof.style.setProperty("--size", size.value + "px");
}

function setWeight() {
  get("value").value = weight.value;
  proof.style.setProperty("--weight", weight.value);
}

let frame;
function stop() {
  cancelAnimationFrame(frame);
  frame = null;
  play.textContent = "Play weight";
}

play.onclick = () => {
  if (frame) return stop();
  play.textContent = "Pause";
  const start = performance.now();
  const phase = Math.acos((550 - weight.valueAsNumber) / 150);
  function tick(now) {
    weight.value = Math.round(550 - 150 * Math.cos(phase + (now - start) * Math.PI / 3000));
    setWeight();
    frame = requestAnimationFrame(tick);
  }
  frame = requestAnimationFrame(tick);
};
weight.oninput = () => { stop(); setWeight(); };
size.oninput = setSize;
get("language").onchange = event => { get("custom").lang = event.target.value; };

async function selectFont() {
  stop();
  const id = menu.value;
  const font = fonts[id];
  const url = encodeURIComponent(font.file) + "?v=" + font.sha256.slice(0, 12);
  proof.hidden = true;
  get("reference").hidden = true;
  size.disabled = weight.disabled = false;
  play.disabled = true;
  setWeight();
  statusLine.className = "";
  const format = font.file.endsWith(".woff2") ? "WOFF2" : "TTF";
  statusLine.textContent = "Loading " + font.file + " · " + mib(font) + "…";
  get("download").href = url;
  get("download").textContent = format + " · " + mib(font);
  get("ttf").hidden = !font.ttf;
  if (font.ttf) {
    get("ttf").href = "https://github.com/behdad/noto-beyond64k/releases/download/" +
      encodeURIComponent(specimen.tag) + "/" + encodeURIComponent(font.ttf.file);
    get("ttf").textContent = "TTF · " + mib(font.ttf);
  }
  if (!faces.has(id)) {
    const face = new FontFace("Beyond" + id, 'url("' + url + '")',
                              {weight: "400 700"});
    faces.set(id, face);
    document.fonts.add(face);
  }
  const face = faces.get(id);
  try {
    await face.load();
  } catch {
    document.fonts.delete(face);
    faces.delete(id);
    if (menu.value !== id) return;
    statusLine.className = "error";
    statusLine.textContent = "This browser couldn’t load the font. Showing static samples.";
    size.disabled = weight.disabled = true;
    get("reference").hidden = false;
    return;
  }
  if (menu.value !== id) return;
  proof.style.setProperty("--family", face.family);
  samples(font);
  statusLine.textContent = count(font.glyphs) + " glyphs  ·  " +
    count(font.codepoints) + " code points  ·  " +
    count(font.mapped_above_65535) + " mapped above GID 65,535";
  play.disabled = false;
  proof.hidden = false;
}

for (const [id, font] of fonts.entries()) {
  const name = serif(font) ? "Serif" : "Sans";
  menu.append(new Option(`${name} · ${mib(font)}`, id));
}
const initial = fonts.findIndex(serif);
if (initial >= 0) menu.value = initial;
menu.onchange = selectFont;
get("language").value = get("custom").lang;
setSize();
selectFont();

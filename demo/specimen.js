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
const variable = font => Boolean(font.variable_inputs);
const serif = font => font.file.startsWith("NotoSerif");
const cjk = font => !/NoCJK|SansBeyond64KVariable\./.test(font.file);
const fonts = specimen.fonts;
const faces = new Map();

if (specimen.tag) {
  get("release").textContent = "Release " + specimen.tag;
  get("release").href += "/tag/" + encodeURIComponent(specimen.tag);
}

function samples(font) {
  // The two Serif builds straddle the 16-bit boundary at different pairs.
  // Use the matching language to select the intended localized glyphs.
  const boundary = font.varc_glyphs ? ["zh-HK", "糨糪"]
    : variable(font) ? ["ja", "甙甚"] : ["zh-HK", "璛璜"];
  const pair = serif(font)
    ? [...boundary, "GIDs 65,535 · 65,536", "boundary"]
    : ["zh-HK", "璛璜", "Chinese (HK)", true];
  const examples = [
    ["ar", "السَّلَامُ", serif(font) ? "Naskh Arabic" : "Arabic", serif(font)],
    ["ta", "தமிழ்", "Tamil", !serif(font)],
    cjk(font) ? pair : ["ml", "മലയാളം", "Malayalam"],
    ["en", "Noto", "Latin"],
    ["hi", "नमस्ते", "Devanagari"],
    cjk(font) ? ["ja", "骨髄", "Japanese", true] : ["th", "ภาษาไทย", "Thai", true],
  ];
  get("samples").replaceChildren();
  for (const [lang, text, label, high] of examples) {
    const figure = document.createElement("figure");
    const sample = document.createElement("div");
    const caption = document.createElement("figcaption");
    sample.className = "type";
    sample.lang = lang;
    sample.dir = "auto";
    if (high === "boundary" && font.varc_glyphs) {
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

let lastWeight = weight.value;
async function selectFont() {
  stop();
  const id = menu.value;
  const font = fonts[id];
  const url = encodeURIComponent(font.file) + "?v=" + font.sha256.slice(0, 12);
  proof.hidden = true;
  get("reference").hidden = true;
  if (!weight.disabled) lastWeight = weight.value;
  size.disabled = false;
  weight.disabled = !variable(font);
  weight.value = weight.disabled ? "400" : lastWeight;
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
                              {weight: variable(font) ? "400 700" : "400"});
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
  play.disabled = !variable(font);
  proof.hidden = false;
}

for (const isVariable of [true, false]) {
  const group = document.createElement("optgroup");
  group.label = isVariable ? "Variable · 400–700" : "Static · 400";
  for (const [id, font] of fonts.entries()) {
    if (variable(font) !== isVariable) continue;
    const name = (serif(font) ? "Serif" : "Sans") + (isVariable ? " VF" : " Regular");
    const coverage = cjk(font) ? "with CJK" : "without CJK";
    group.append(new Option(`${name} ${coverage} · ${mib(font)}`, id));
  }
  if (group.children.length) menu.append(group);
}
const initial = fonts.findIndex(font => variable(font) && serif(font) && cjk(font));
if (initial >= 0) menu.value = initial;
menu.onchange = selectFont;
get("language").value = get("custom").lang;
setSize();
selectFont();

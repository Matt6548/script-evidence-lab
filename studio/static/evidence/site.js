const find = (s) => document.querySelector(s),
  all = (s) => document.querySelectorAll(s);
for (const link of all("nav a,.picks a"))
  if (link.pathname === location.pathname)
    link.setAttribute("aria-current", "page");
for (const answer of all("[data-response]"))
  answer.onclick = () => {
    for (const other of all("[data-response]"))
      other.setAttribute("aria-pressed", String(answer === other));
    find("#feedback").textContent = answer.dataset.response;
  };
let plateImage;
const statusText = find("#status"),
  show = find("#show");
function draw(canvas, id, binary) {
  const [, r, c] = id.match(/^km-r(\d)-c(\d\d)$/);
  const ctx = canvas.getContext("2d");
  ctx.drawImage(
    plateImage,
    34 + 28 * Number(c),
    4 + 28 * Number(r),
    28,
    28,
    0,
    0,
    28,
    28,
  );
  if (binary) {
    const pixels = ctx.getImageData(0, 0, 28, 28);
    for (let i = 0; i < pixels.data.length; i += 4) {
      const value = pixels.data[i] >= 128 ? 255 : 0;
      pixels.data.fill(value, i, i + 3);
    }
    ctx.putImageData(pixels, 0, 0);
  }
}
const assetBase = new URL(".", document.currentScript.src);
// In a portable export the public image is bundled once as a local data URL.
async function verifiedBitmap(path, expected, mime) {
  let data;
  if (typeof bundledPhoto === "string") {
    data = Uint8Array.from(atob(bundledPhoto.split(",")[1]), (c) =>
      c.charCodeAt(0),
    );
  } else {
    const response = await fetch(new URL(path, assetBase));
    if (!response.ok) throw Error();
    data = await response.arrayBuffer();
  }
  const hash = Array.from(
    new Uint8Array(await crypto.subtle.digest("SHA-256", data)),
    (n) => n.toString(16).padStart(2, "0"),
  ).join("");
  if (hash !== expected) throw Error("Image integrity");
  return createImageBitmap(new Blob([data], { type: mime }));
}
async function load() {
  try {
    plateImage = await verifiedBitmap(
      "plate.png",
      "6b5bee58fa1272f2647f4b24534eae993d38fef531deb3fa5203cafceb139f1e",
      "image/png",
    );
    const source = find("#plate-source");
    if (source) {
      source.width = plateImage.width;
      source.height = plateImage.height;
      source.getContext("2d").drawImage(plateImage, 0, 0);
    }
    for (const c of all("[data-glyph]"))
      draw(c, c.dataset.glyph, c.hasAttribute("data-binary"));
    if (statusText) statusText.hidden = true;
    if (show) show.disabled = false;
  } catch {
    if (statusText) statusText.textContent = statusText.dataset.error;
  }
}
if (find("[data-glyph],#plate-source")) load();
if (find("#zoom"))
  find("#zoom").oninput = (e) => {
    for (const c of all(".duo canvas"))
      c.style.transform = "scale(" + e.target.value + ")";
  };
for (const button of all(".rank"))
  button.onclick = () => {
    for (const other of all(".rank"))
      other.setAttribute("aria-pressed", String(other === button));
    const selected = button.dataset.label;
    find("#candidate").textContent = selected;
    if (find("#target")) draw(find("#target"), selected, true);
    else find("#insert").textContent = selected;
  };
if (show)
  show.onclick = () => {
    show.setAttribute("aria-expanded", "true");
    show.hidden = statusText.hidden = true;
    find("#list").hidden = find(".interpret").hidden = false;
    const first = find(".rank");
    first?.click();
    if (first) first.focus({ preventScroll: true });
  };
for (const option of all("[data-group]"))
  option.onclick = () => {
    for (const other of all("[data-group]"))
      other.setAttribute("aria-pressed", String(other === option));
    for (const pane of all("[data-subset]"))
      pane.hidden = pane.dataset.subset !== option.dataset.group;
  };

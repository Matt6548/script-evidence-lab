// All scores and positions are recorded. View controls never recompute them.
const plate = find("[data-image]");
const boxOf = (node) => node.dataset.xywh.split(",").map(Number);
const reference = boxOf(plate);
const highlight = ["#963c22", "#07564f"];

function outline(ctx, rect, index, label, size) {
  const [x, y, w, h] = rect;
  const color = highlight[index];
  ctx.strokeStyle = "#fff9e7";
  ctx.lineWidth = size * 0.24;
  ctx.strokeRect(x, y, w, h);
  ctx.strokeStyle = color;
  ctx.lineWidth = size * 0.14;
  ctx.strokeRect(x, y, w, h);
  ctx.fillStyle = color;
  ctx.fillRect(x + w / 2 - size * 1.2, y + h, size * 2.4, size * 1.45);
  ctx.fillStyle = "#fff";
  ctx.font = "bold " + size + "px sans-serif";
  ctx.textAlign = "center";
  ctx.fillText(label, x + w / 2, y + h + size * 1.08);
}

function cover(image) {
  const ctx = plate.getContext("2d");
  ctx.scale(2, 2);
  ctx.drawImage(image, 232, 71, 720, 456, 0, 0, 720, 456);
  const [x, y, w, h] = reference;
  ctx.strokeStyle = "#153632";
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.moveTo(x - 232 + w, y - 71 + h / 2);
  ctx.lineTo(303, 87);
  ctx.lineTo(506, 275);
  ctx.stroke();
  outline(ctx, [x - 232, y - 71, w, h], 0, "A1", 15);
  ctx.translate(506, 275);
  ctx.beginPath();
  ctx.arc(0, 0, 119, 0, Math.PI * 2);
  ctx.shadowColor = "#301c15aa";
  ctx.shadowBlur = 34;
  ctx.shadowOffsetY = 14;
  ctx.fill();
  ctx.shadowColor = "transparent";
  for (const [width, color] of [
    [18, "#182f2a"],
    [11, "#f5cf91"],
    [6, "#9d6735"],
  ]) {
    ctx.lineWidth = width;
    ctx.strokeStyle = color;
    ctx.stroke();
  }
  ctx.clip();
  // A magnified window centred on A1, preserving the photograph's aspect.
  ctx.drawImage(
    image,
    x + w / 2 - 32,
    y + h / 2 - 32,
    64,
    64,
    -119,
    -119,
    238,
    238,
  );
}

function study(image) {
  let selected;
  const scale = find("#scale"),
    mono = find("#mono"),
    aligned = find("#aligned");
  function crop(canvas, rect, turn, zoom) {
    const [x, y, w, h] = rect;
    const ctx = canvas.getContext("2d");
    const ratio =
      Math.min(canvas.width / (turn ? h : w), canvas.height / (turn ? w : h)) *
      zoom;
    ctx.save();
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.translate(canvas.width / 2, canvas.height / 2);
    ctx.rotate((-turn * Math.PI) / 180);
    ctx.scale(ratio, ratio);
    ctx.drawImage(image, x, y, w, h, -w / 2, -h / 2, w, h);
    ctx.restore();
  }
  function compare() {
    const zoom = 0.91 * Number(scale.value);
    crop(find("#sample"), reference, 0, zoom);
    crop(
      find("#detail"),
      boxOf(selected),
      aligned.checked ? Number(selected.dataset.turn) : 0,
      zoom,
    );
    find(".pair").classList.toggle("gray", mono.checked);
  }
  function map(canvas, area, size) {
    const ctx = canvas.getContext("2d");
    const [x, y, w, h] = area;
    const ratio = canvas.width / w;
    ctx.drawImage(image, x, y, w, h, 0, 0, canvas.width, canvas.height);
    for (const [i, rect] of [reference, boxOf(selected)].entries()) {
      const [a, b, c, d] = rect;
      outline(
        ctx,
        [(a - x) * ratio, (b - y) * ratio, c * ratio, d * ratio],
        i,
        i ? selected.dataset.id : "A1",
        size,
      );
    }
    canvas.setAttribute(
      "aria-label",
      canvas.dataset.title + " · A1 / " + selected.dataset.id,
    );
  }
  for (const el of all("#strip,#full"))
    el.dataset.title = el.getAttribute("aria-label");
  for (const control of [scale, mono, aligned]) control.oninput = compare;
  for (const item of all(".options button")) {
    crop(item.querySelector("canvas"), boxOf(item), 0, 1);
    item.onclick = () => {
      selected = item;
      for (const b of all(".quick button"))
        b.setAttribute(
          "aria-pressed",
          String(b.textContent === item.dataset.id),
        );
      for (const other of all(".options button")) {
        other.setAttribute("aria-pressed", String(other === item));
        document.getElementById(other.getAttribute("aria-controls")).hidden =
          other !== item;
      }
      find("#name").textContent = item.dataset.id;
      find("#rotation").hidden = item.dataset.turn === "0";
      aligned.checked = true;
      map(find("#strip"), [360, 100, 620, 260], 24);
      map(find("#full"), [0, 0, image.width, image.height], 28);
      compare();
    };
  }
  for (const b of all(".quick button"))
    b.onclick = () => find('[data-id="' + b.textContent + '"]').click();
  find(".options button").click();
  plate.hidden = false;
}
verifiedBitmap("../collection/544320.webp", plate.dataset.image, "image/webp")
  .then((image) => {
    if (plate.id === "cover") cover(image);
    else study(image);
    find("#photo-status").hidden = true;
  })
  .catch(() => {
    plate.hidden = true;
    const message = find("#photo-status");
    message.textContent = message.dataset.error;
  });

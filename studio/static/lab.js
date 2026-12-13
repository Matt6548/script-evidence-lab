const one = (sel) => document.querySelector(sel);
one(".locale select").addEventListener("change", (e) => e.target.form.submit());
one(".mobile").onclick = (e) => {
  const open = one("nav").classList.toggle("visible");
  e.currentTarget.setAttribute("aria-expanded", String(open));
};
for (const a of document.querySelectorAll("nav a"))
  if (location.pathname.startsWith(a.pathname))
    a.setAttribute("aria-current", "page");

if (one("#compare")) {
  const a = one("#a"),
    b = one("#b"),
    stage = one(".stage"),
    mode = one("#mode"),
    zoom = one("#zoom"),
    mix = one("#mix");
  const [left, right] = stage.children;
  let x = 0,
    y = 0,
    drag;
  function render() {
    const split = mode.value === "side";
    stage.classList.toggle("layered", !split);
    one("#slider").hidden = split;
    right.style.opacity = mode.value === "opacity" ? mix.value / 100 : 1;
    right.style.clipPath =
      mode.value === "wipe" ? "inset(0 0 0 " + mix.value + "%)" : "none";
    const bound = (v, size) =>
      Math.max((-size * zoom.value) / 2, Math.min((size * zoom.value) / 2, v));
    x = bound(x, left.clientWidth);
    y = bound(y, left.clientHeight);
    for (const pane of [left, right])
      pane.firstChild.style.transform =
        "translate(" + x + "px," + y + "px) scale(" + zoom.value + ")";
  }
  function reset() {
    x = y = 0;
    zoom.value = 1;
    mix.value = 50;
    render();
  }
  function load() {
    [a, b].forEach((input, i) => {
      const img = stage.children[i].firstChild,
        opt = input.selectedOptions[0];
      img.src = opt.dataset.src;
      img.alt = opt.text;
    });
    history.replaceState(
      null,
      "",
      "?" + new URLSearchParams({ a: a.value, b: b.value }),
    );
    reset();
  }
  one("#swap").onclick = () => {
    [a.value, b.value] = [b.value, a.value];
    load();
  };
  a.onchange = b.onchange = load;
  mode.onchange = zoom.oninput = mix.oninput = render;
  one("#reset").onclick = reset;
  stage.onpointerdown = (e) => {
    stage.setPointerCapture(e.pointerId);
    drag = e;
  };
  stage.onlostpointercapture = () => {
    drag = null;
  };
  stage.onpointermove = (e) => {
    if (!drag || drag.pointerId !== e.pointerId) return;
    x += e.clientX - drag.clientX;
    y += e.clientY - drag.clientY;
    drag = e;
    render();
  };
  stage.onkeydown = (e) => {
    const delta = {
      ArrowUp: [0, -20],
      ArrowDown: [0, 20],
      ArrowLeft: [-20, 0],
      ArrowRight: [20, 0],
    }[e.key];
    if (delta) {
      e.preventDefault();
      x += delta[0];
      y += delta[1];
      render();
    }
  };
  load();
}
if (one(".readings")) {
  const readings = [one("#first"), one("#second")];
  function compareLines() {
    const lines = readings.map((input) => input.value.split("\n"));
    readings.forEach((input, col) => {
      const output = input.nextElementSibling;
      output.replaceChildren();
      for (
        let i = 0;
        i < Math.max(...lines.map((group) => group.length));
        i++
      ) {
        const line = document.createElement("div");
        line.classList.toggle("different", lines[0][i] !== lines[1][i]);
        const text = document.createElement("bdi");
        text.textContent = lines[col][i] ?? "—";
        line.append(i + 1 + "  ", text);
        output.append(line);
      }
    });
  }
  readings.forEach((input) => (input.oninput = compareLines));
}
if (one("#run-local")) {
  const form = one("#run-local");
  const submit = form.querySelector("button");
  const initial = submit.textContent;
  form.action = "/reproduce/" + one("#preset").value + "/";
  form.onsubmit = () => {
    form.action = "/reproduce/" + one("#preset").value + "/";
    submit.disabled = true;
    submit.textContent = submit.dataset.loading;
  };
  addEventListener("pageshow", () => {
    submit.disabled = false;
    submit.textContent = initial;
  });
}

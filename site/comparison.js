"use strict";

const byId = id => document.getElementById(id);
const methods = {
  hodge_44: "Hodge · k = 44",
  rbl: "Rank-based linkage",
  hdbscan: "HDBSCAN",
  hodge_15: "Hodge · k = 15",
};
const palette = ["#006d65", "#a64418", "#275ec3", "#883472"];
const source = Array.from({length: 600}, (_, i) => i < 540 ? Math.floor(i / 135) : -1);

function svgElement(tag, attributes) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  return node;
}

function colors(labels) {
  // Match large overlaps first for display only. Scores use the original cluster IDs.
  const ids = Array.from(new Set(labels.filter(id => id !== -1)));
  const overlaps = [];
  for (const id of ids) {
    const counts = [0, 0, 0, 0];
    for (let i = 0; i < 540; i++) if (labels[i] === id) counts[source[i]]++;
    counts.forEach((size, group) => overlaps.push({size, id, group}));
  }
  const used = new Set(), assigned = new Map();
  for (const {id, group, size} of overlaps.sort((a, b) => b.size - a.size)) {
    if (!size || used.has(group) || assigned.has(id)) continue;
    assigned.set(id, palette[group]);
    used.add(group);
  }
  let extra = 0;
  for (const id of ids) {
    if (assigned.has(id)) continue;
    assigned.set(id, "hsl(" + ((45 + 137.508 * extra++) % 360) + ", 76%, 42%)");
  }
  return assigned;
}

function plot(svg, xy, labels, count) {
  const color = colors(labels);
  const drawing = document.createDocumentFragment();
  for (let i = 30; i <= 290; i += 65) {
    drawing.append(svgElement("path", {
      d: "M" + i + " 8 V312 M8 " + i + " H312",
      stroke: i === 160 ? "#c9d5d5" : "#e8edeb", fill: "none",
    }));
  }
  // Place open noise markers on top of the filled points.
  for (const noise of [false, true]) {
    for (let i = 0; i < count; i++) {
      if ((labels[i] === -1) !== noise) continue;
      const [x, y] = xy[i];
      const point = svgElement("circle", {
        cx: (160 + x * 13).toFixed(2), cy: (160 - y * 13).toFixed(2),
        r: noise ? 2.75 : 2.6,
        stroke: noise ? "#384e52" : "#fff", "stroke-width": noise ? 1.05 : 0.44,
        fill: noise ? "#fff" : color.get(labels[i]), "fill-opacity": noise ? 0.5 : 0.87,
      });
      const title = svgElement("title", {});
      title.textContent = "Point " + (i + 1) + " · " + (noise ? "noise" : "group " + labels[i]);
      point.append(title);
      drawing.append(point);
    }
  }
  svg.replaceChildren(drawing);
}

function rangePlot(svg, scores, selected) {
  const x = value => 4 + 292 * value;
  const low = x(Math.min(...scores)), high = x(Math.max(...scores));
  svg.replaceChildren(
    svgElement("path", {d: "M4 12 H296", stroke: "#dae2e1", "stroke-width": 1.2}),
    svgElement("path", {d: "M" + low + " 12 H" + high, stroke: "#5b8980", "stroke-width": 2}),
  );
  scores.forEach((score, i) => {
    svg.append(svgElement("circle", {
      cx: x(score), cy: 12 + ((i % 3) - 1) * 3.7, r: 2.3, fill: "#006654", opacity: 0.65,
    }));
  });
  svg.append(svgElement("circle", {
    cx: x(scores[selected]), cy: 12 + ((selected % 3) - 1) * 3.7,
    r: 4.2, fill: "#bb411b", stroke: "#fff", "stroke-width": 1,
  }));
}

function init({rows}, partitions) {
  const params = new URLSearchParams(location.search);
  let current = Object.hasOwn(methods, params.get("method")) ? params.get("method") : "hodge_44";
  const selector = byId("seed");
  for (const row of rows) selector.add(new Option("Seed " + row.seed, String(row.seed)));
  if (rows.some(row => String(row.seed) === params.get("seed"))) selector.value = params.get("seed");
  byId("signal").checked = params.get("score") === "signal";
  const choices = {};
  for (const [id, name] of Object.entries(methods)) {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.method = id;
    const row = document.createElement("span");
    row.className = "choice";
    const caption = document.createElement("span");
    caption.textContent = name;
    const average = document.createElement("b");
    row.append(caption, average);
    const svg = svgElement("svg", {viewBox: "0 0 300 24", preserveAspectRatio: "none", "aria-hidden": "true"});
    button.append(row, svg);
    byId("methods").append(button);
    choices[id] = {button, average, svg};
    button.addEventListener("click", () => { current = id; draw(); });
  }
  function draw() {
    const subset = byId("signal").checked;
    const column = subset ? "ari_signal_only" : "ari";
    const count = subset ? 540 : 600;
    const index = selector.selectedIndex;
    const {seed, scores} = rows[index];
    for (const [id, {button, average, svg}] of Object.entries(choices)) {
      const values = rows.map(row => row.scores[id][column]);
      average.textContent = (values.reduce((sum, n) => sum + n, 0) / values.length).toFixed(3);
      button.setAttribute("aria-pressed", String(current === id));
      rangePlot(svg, values, index);
    }
    const partition = partitions[String(seed)];
    const selected = partition[current].slice(0, count);
    const groups = new Set(selected.filter(label => label !== -1)).size;
    const noise = selected.filter(label => label === -1).length;
    byId("sample").textContent = "Seed " + seed + "  /  " + count + " points";
    byId("score").textContent = scores[current][column].toFixed(4);
    byId("active").textContent = methods[current];
    byId("truthInfo").textContent = "4 groups · " + (count - 540) + " noise";
    byId("predictedInfo").textContent = groups + " groups · " + noise + " noise";
    byId("scope").textContent = subset
      ? "The 60 added points are hidden and excluded from scoring. All models still used 600 points."
      : "All 600 points are scored. The 60 added noise points share one reference label.";
    plot(byId("truth"), partition.xy, source, count);
    plot(byId("predicted"), partition.xy, selected, count);
    byId("predicted").setAttribute("aria-label", methods[current] + ", " + byId("predictedInfo").textContent);
    byId("truth").setAttribute("aria-label", "Generated data, " + byId("truthInfo").textContent);
    const url = new URL(location.href);
    url.searchParams.set("method", current);
    url.searchParams.set("seed", seed);
    if (subset) url.searchParams.set("score", "signal");
    else url.searchParams.delete("score");
    history.replaceState(null, "", url);
  }
  selector.addEventListener("change", draw);
  byId("signal").addEventListener("change", draw);
  for (const [id, offset] of [["prev", -1], ["next", 1]]) {
    byId(id).addEventListener("click", () => {
      selector.selectedIndex = (selector.selectedIndex + offset + rows.length) % rows.length;
      draw();
    });
  }
  draw();
  byId("message").hidden = true;
  byId("viewer").hidden = false;
}

async function read(name) {
  const response = await fetch("data/" + name + ".json");
  if (!response.ok) throw new Error(name + " unavailable: HTTP " + response.status);
  return response.json();
}
Promise.all([read("comparison"), read("partitions")])
  .then(([summary, labels]) => init(summary, labels))
  .catch(error => {
    console.error(error);
    byId("message").textContent = "Could not load the comparison. Reload the published site or serve the site folder over HTTP.";
  });

/* Hand-drawn outlines for the map and exercise cards, using the scene player's sketch().
   The pages already have plain shapes, so they still work if the player is missing. */
const SVG = "http://www.w3.org/2000/svg";

function draw(sketch, parent, options) {
  const group = parent.appendChild(document.createElementNS(SVG, "g"));
  const shape = sketch(group, options);
  if (shape instanceof Node && shape !== group) group.append(shape);
  return group;
}

try {
  const { sketch } = await import("./scene.js");

  for (const node of document.querySelectorAll("[data-sketch]")) {
    const { sketch: shape, x, y, w, h, color, seed } = node.dataset;
    const box = { shape, x: +x, y: +y, w: +w, h: +h, color, seed: +seed, fill: "fill" in node.dataset };
    node.replaceChildren();
    draw(sketch, node, box);
  }

  const resized = new ResizeObserver((entries) => {
    for (const { target } of entries) {
      const svg = target.querySelector(".card-ink");
      svg.replaceChildren();
      const { offsetWidth: w, offsetHeight: h } = target;
      draw(sketch, svg, { shape: "box", x: 3, y: 3, w: w - 6, h: h - 6, color: target.dataset.color, seed: 11 });
      target.classList.add("sketched");
    }
  });
  for (const card of document.querySelectorAll(".card")) resized.observe(card, { box: "border-box" });
} catch (error) {
  console.warn("Hand-drawn outlines are unavailable:", error);
}

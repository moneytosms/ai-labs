/* Hand-drawn outlines for the course map, using the scene player's sketch().
   The map already has plain shapes, so it still works if the player is missing. */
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
} catch (error) {
  console.warn("Hand-drawn outlines are unavailable:", error);
}

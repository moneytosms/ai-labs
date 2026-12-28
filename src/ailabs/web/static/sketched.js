/* Hand-drawn outlines and illustrations for the course map, using the scene player's helpers.
   The map already has plain shapes, so it still works if the player is missing. */
const SVG = "http://www.w3.org/2000/svg";

try {
  const { sketch, mountIcon } = await import("./scene.js");

  for (const node of document.querySelectorAll("[data-sketch]")) {
    const { sketch: shape, x, y, w, h, color, seed } = node.dataset;
    node.replaceChildren();
    const fill = "fill" in node.dataset;
    sketch(node, { shape, x: +x, y: +y, w: +w, h: +h, color, seed: +seed, fill });
  }

  for (const node of document.querySelectorAll("[data-art]")) {
    const { art, x, y, color } = node.dataset;
    const holder = document.createElementNS(SVG, "g");
    const icon = mountIcon(holder, JSON.parse(art), color);
    for (const [name, value] of Object.entries({ x, y, width: 72, height: 72 })) {
      icon.setAttribute(name, value);
    }
    node.replaceChildren(holder);
  }
} catch (error) {
  console.warn("Hand-drawn outlines are unavailable:", error);
}

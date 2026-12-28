// Home page: draws each lesson's icon with the same renderer as the diagrams (scene.js).
// Inline scripts are blocked by the app's Content Security Policy, so this lives in a file.
import { mountIcon } from "./scene.js";

for (const slot of document.querySelectorAll("[data-icon]")) {
  mountIcon(slot, JSON.parse(slot.dataset.icon), slot.dataset.color, slot.dataset.name);
}

// Dev-only: rasterise public/icon.svg into the PWA PNG icons. Run: npm run icons
import sharp from "sharp";
import { readFile } from "node:fs/promises";

const svg = await readFile(new URL("../public/icon.svg", import.meta.url));
const out = (f) => new URL(`../public/${f}`, import.meta.url).pathname;
for (const size of [192, 512]) await sharp(svg).resize(size, size).png().toFile(out(`icon-${size}.png`));
// Maskable: full-bleed background, mark inside the 80% safe zone.
const inner = await sharp(svg).resize(360, 360).png().toBuffer();
await sharp({ create: { width: 512, height: 512, channels: 4, background: "#14532d" } })
  .composite([{ input: inner, gravity: "center" }]).png().toFile(out("icon-maskable-512.png"));

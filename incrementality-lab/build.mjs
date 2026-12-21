import { build } from "esbuild";
import { readFileSync, writeFileSync } from "node:fs";
const result = await build({
  entryPoints: ["app.jsx"],
  bundle: true,
  minify: true,
  write: false,
});
writeFileSync(
  "Incrementality.html",
  `<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Incrementality Lab</title>
<style>${readFileSync("style.css", "utf8")}</style><div id="root"></div>
<script>${result.outputFiles[0].text.replaceAll("</script", "<\\/script")}</script></html>`,
);

/* Deterministic local WebGL-to-H.264 exporter. No access to user browser state. */
import {readFile, writeFile} from "node:fs/promises";
import {createServer} from "node:http";
import {createRequire} from "node:module";
import {dirname, join} from "node:path";
import {fileURLToPath} from "node:url";
import {spawn} from "node:child_process";
import {once} from "node:events";

const spec = JSON.parse(await readFile(process.argv[2], "utf8"));
const require = createRequire(join(spec.dependencies, "puppeteer-core/package.json"));
const puppeteer = require(join(spec.dependencies, "puppeteer-core"));
const here = dirname(fileURLToPath(import.meta.url));
const route = new Map([
  ["/world.mjs", [join(here, "world.mjs"), "text/javascript"]],
  ["/digestion.mjs", [join(here, "digestion.mjs"), "text/javascript"]],
  ["/farm.mjs",[join(here,"farm.mjs"),"text/javascript"]],
  ["/presenter.mjs", [join(here, "presenter.mjs"), "text/javascript"]],
  ["/performance.mjs", [join(here,"performance.mjs"),"text/javascript"]],
  ["/motion.mjs", [join(here,"motion.mjs"),"text/javascript"]],
  ["/mathematics.mjs", [join(here, "mathematics.mjs"), "text/javascript"]],
  ["/circle.mjs", [join(here, "circle.mjs"), "text/javascript"]],
  ["/three.mjs", [join(spec.dependencies, "three/build/three.module.js"), "text/javascript"]],
]);
const server = createServer(async (req, res) => {
  try {
    if (req.url === "/") {
      res.setHeader("Content-Type", "text/html");
      res.end('<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0;background:#111"><script type="module" src="/world.mjs"></script></body></html>');
    } else if (req.url === "/favicon.ico") {
      res.writeHead(204).end();
    } else if (route.has(req.url)) {
      const [file, type] = route.get(req.url);
      res.setHeader("Content-Type", type);
      res.end(await readFile(file));
    } else {
      res.writeHead(404).end();
    }
  } catch { res.writeHead(500).end(); }
});
server.listen(0, "127.0.0.1");
await once(server, "listening");
const origin = `http://127.0.0.1:${server.address().port}`;
let browser, encoder;
try {
  browser = await puppeteer.launch({
    executablePath: spec.browser, headless: true,
    args: ["--disable-background-networking", "--disable-component-update", "--disable-sync",
           "--hide-scrollbars", "--disable-renderer-backgrounding",
           ...(process.platform === "darwin" ? ["--use-angle=metal"] : [])],
    defaultViewport: {width: spec.width, height: spec.height, deviceScaleFactor: 1},
  });
  const page = await browser.newPage();
  await page.setRequestInterception(true);
  page.on("request", req => req.url().startsWith(origin + "/") || req.url().startsWith("data:")
    ? req.continue() : req.abort());
  const errors = [];
  page.on("pageerror", err => errors.push(String(err)));
  page.on("console", msg => { if (msg.type() === "error") errors.push(msg.text()); });
  await page.goto(origin, {waitUntil: "domcontentloaded"});
  await page.waitForFunction("typeof window.setupWorld === 'function'", {timeout: 20000});
  await page.evaluate(config => window.setupWorld(config), spec);
  if (errors.length) throw new Error(errors.join("\n"));
  if (spec.preview_times) {
    const samples = [];
    for (const [i, t] of spec.preview_times.entries()) {
      const result = await page.evaluate(t => window.frameAt(t), t);
      await writeFile(join(spec.output, `preview-${i + 1}.jpg`), Buffer.from(result.jpeg, "base64"));
      samples.push({time: t, ...result.state});
    }
    await writeFile(join(spec.output, "preview-states.json"), JSON.stringify(samples, null, 2));
  } else {
  const count = Math.round(spec.options.duration * spec.options.fps);
  const previews = [];
  const previewFrames = new Map(spec.timeline.map((segment, index) =>
    [Math.round((segment.start + segment.end) * .5 * spec.options.fps), index]));
  const evidence = {engine: "three.js", version: "0.170.0", world: spec.world,
    shots: spec.shots, board_seconds: 0, perspective_projection: true,
    depth_test: true, lighting: "directional key, hemisphere fill, physically shaded materials",
    sample_states: [], previews, frames: count};
  encoder = spawn("ffmpeg", ["-nostdin", "-y", "-v", "warning", "-f", "image2pipe",
    "-framerate", String(spec.options.fps), "-vcodec", "mjpeg", "-i", "pipe:0", "-an",
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
    "-threads", "2", "-movflags", "+faststart", join(spec.output, "visual.mp4")],
    {stdio: ["pipe", "inherit", "inherit"]});
  const exited = new Promise((resolve, reject) => {
    encoder.on("error", reject);
    encoder.on("close", code => code === 0 ? resolve() : reject(new Error(`FFmpeg exited ${code}`)));
  });
  // Suppress an early unhandled rejection while the current frame is in flight.
  exited.catch(() => {});
  encoder.stdin.on("error", () => {});
  // Keep capture order and JPEG settings identical. Bound each IPC batch by
  // both frame count and pixels so very large frames are transferred singly.
  const size=Math.max(1,Math.min(8,Math.floor(2000000/(spec.width*spec.height))));
  for(let first=0;first<count;first+=size){
    const batch=await page.evaluate(([start,end,fps])=>{
      const result=[];for(let k=start;k<end;k++)result.push(window.frameAt(k/fps));
      return result;
    },[first,Math.min(first+size,count),spec.options.fps]);
    for(const [offset,result] of batch.entries()){
    const frame=first+offset;
    const bytes = Buffer.from(result.jpeg, "base64");
    if (!encoder.stdin.write(bytes)) await once(encoder.stdin, "drain");
    if (previewFrames.has(frame)) {
      const index = previewFrames.get(frame);
      const name = `scene-${String(index + 1).padStart(2, "0")}.jpg`;
      await writeFile(join(spec.output, name), bytes);
      previews.push(name);
    }
    if (frame % Math.max(1, Math.round(spec.options.fps * 2)) === 0)
      evidence.sample_states.push({time: frame / spec.options.fps, ...result.state});
    if (frame && frame % (spec.options.fps * 10) === 0)
      console.log(JSON.stringify({frames: frame, total: count}));
    if (errors.length) throw new Error(errors.join("\n"));
    }
  }
  encoder.stdin.end();
  await exited;
  await writeFile(join(spec.output, "spatial-evidence.json"), JSON.stringify(evidence, null, 2));
  }
} finally {
  if (encoder?.exitCode === null) encoder.kill("SIGTERM");
  if (browser) await browser.close();
  server.close();
}

// Render scenes (or the thumbnail) from a timeline. Usage:
//   node render.mjs scenes <timeline.json> <outDir> [sceneId,...] [--draft]
//   node render.mjs stills <timeline.json> <outDir> sceneId@seconds,...
//   node render.mjs thumb <props.json> <out.png>
// Each scene is its own file, named by a hash of its props, plates and the renderer source, so an interrupted
// or partly edited production re-renders only what changed.
import {bundle} from '@remotion/bundler';
import {openBrowser, renderMedia, renderStill, selectComposition} from '@remotion/renderer';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const [mode, input, dest, ...rest] = process.argv.slice(2);
const draft = rest.includes('--draft'), pick = rest.find((r) => !r.startsWith('--'))?.split(',');
const props = JSON.parse(fs.readFileSync(input, 'utf8'));
const exe = process.env.STUDIO_CHROME || ['/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell'].find((p) => fs.existsSync(p)) || null;
const walk = (d) => fs.readdirSync(d, {withFileTypes: true}).flatMap((e) => e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]);
const srcHash = crypto.createHash('sha256');
for (const f of walk(path.join(here, 'src')).sort()) if (!f.endsWith('Thumb.tsx')) srcHash.update(fs.readFileSync(f));
const src = srcHash.digest('hex');

fs.mkdirSync(mode === 'thumb' ? path.dirname(dest) : dest, {recursive: true});
const publicDir = path.join(here, 'public'); fs.mkdirSync(publicDir, {recursive: true});
const serveUrl = await bundle({entryPoint: path.join(here, 'src/index.ts'), publicDir, symlinkPublicDir: true,
  webpackOverride: (c) => c});
const browser = await openBrowser('chrome', {browserExecutable: exe, chromeMode: 'headless-shell'});
const base = {serveUrl, puppeteerInstance: browser, browserExecutable: exe, chromeMode: 'headless-shell', logLevel: 'error', timeoutInMilliseconds: 120000};
const sceneProps = (s) => ({scene: {...s, words: undefined, segs: undefined, sfx: undefined, music: undefined, start: undefined}, theme: props.theme, fps: props.fps, size: props.size});

if (mode === 'thumb') {
  const composition = await selectComposition({...base, id: 'Thumb', inputProps: props});
  await renderStill({...base, composition, inputProps: props, output: dest});
} else if (mode === 'stills') {
  for (const p of pick) {
    const [id, sec] = p.split('@'), s = props.scenes.find((x) => x.id === id), ip = sceneProps(s);
    const composition = await selectComposition({...base, id: 'Scene', inputProps: ip});
    await renderStill({...base, composition, inputProps: ip, frame: Math.min(s.frames - 1, Math.round(sec * props.fps)), output: path.join(dest, `${id}_${sec}.jpeg`), imageFormat: 'jpeg', scale: 0.5});
  }
} else {
  const index = {};
  for (const s of props.scenes) {
    const ip = sceneProps(s);
    const h = crypto.createHash('sha256').update(src + JSON.stringify(ip) + draft).digest('hex').slice(0, 16);
    const file = path.join(dest, `${s.id}.${h}.mp4`); index[s.id] = path.basename(file);
    if (pick && !pick.includes(s.id)) continue;
    if (fs.existsSync(file)) { console.log(`cached ${s.id}`); continue; }
    const t = Date.now();
    const composition = await selectComposition({...base, id: 'Scene', inputProps: ip});
    await renderMedia({...base, composition, inputProps: ip, codec: 'h264', crf: draft ? 26 : 19, x264Preset: draft ? 'ultrafast' : 'medium', pixelFormat: 'yuv420p', colorSpace: 'bt709', muted: true, jpegQuality: 92,
      scale: draft ? 0.5 : 1, concurrency: Number(process.env.STUDIO_CONCURRENCY || 4), outputLocation: file + '.part.mp4', offthreadVideoCacheSizeInBytes: 1.5e9});
    fs.renameSync(file + '.part.mp4', file);
    console.log(`rendered ${s.id} ${s.frames}f in ${((Date.now() - t) / 1000).toFixed(0)}s`);
  }
  fs.writeFileSync(path.join(dest, draft ? 'index.draft.json' : 'index.json'), JSON.stringify(index, null, 1));
}
await browser.close({silent: true});
process.exit(0);

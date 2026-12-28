// Read text files aloud with Clipchamp text-to-speech by driving the Clipchamp web editor in an Edge/Chrome
// that is already open with remote debugging (CDP), and save the audio Clipchamp synthesises (MP3, 24 kHz).
//
//   node clipchamp_tts.mjs --texts <dir with "part N.txt"> --out <dir> --voice "Adam Multilingual" [--parts 1-15]
//   node clipchamp_tts.mjs --sample "<text>" --voices "Adam Multilingual,Fable Turbo" --out <dir>
//   node clipchamp_tts.mjs --list-voices
//
// Options: --port 9222  --pace 1.0 (0.5-2)  --gap 20-40 (random seconds between parts)  --force (redo existing files)
// Playwright is loaded from $PLAYWRIGHT_DIR, else from the google-flow-browser-mcp checkout ($FLOW_MCP_DIR), else
// from node_modules. With no browser on the port, the Flow MCP's launcher starts its Edge profile (visible window).
// Used by vidgen (clipchamp.py / the app's Voice tab); the Claude Code skill clipchamp-tts points here.
import fs from 'fs';
import path from 'path';
import { pathToFileURL, fileURLToPath } from 'url';
import { listVoices, setVoice } from './clipchamp_voices.mjs';

const args = Object.fromEntries(process.argv.slice(2).reduce((acc, a, i, all) => {
  if (a.startsWith('--')) acc.push([a.slice(2), all[i + 1] && !all[i + 1].startsWith('--') ? all[i + 1] : true]);
  return acc;
}, []));
const port = args.port || 9222;
const FLOW_MCP = process.env.FLOW_MCP_DIR || 'D:/Projects/MCPs/google-flow-browser-mcp';
const log = (...m) => console.log(new Date().toLocaleTimeString(), ...m);
const die = (m) => { console.log('ERROR', m); process.exit(1); };

async function loadPlaywright() {
  const cands = [process.env.PLAYWRIGHT_DIR, path.join(FLOW_MCP, 'node_modules/playwright')].filter(Boolean);
  for (const c of cands) {
    const f = path.join(c, 'index.mjs');
    if (fs.existsSync(f)) return (await import(pathToFileURL(f).href)).chromium;
  }
  try { return (await import('playwright')).chromium; } catch { die('playwright not found: set PLAYWRIGHT_DIR to a node_modules/playwright folder'); }
}

const visibleBox = (p, pred) => p.evaluate((src) => {
  const f = new Function('e', 'r', 't', 'return ' + src);
  for (const e of document.querySelectorAll('button,[role=button],div,span')) {
    const r = e.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    const t = (e.innerText || '').trim();
    if (f(e, r, t)) return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
  }
  return null;
}, pred);

async function clickWhere(p, pred, what, waitMs = 0) {
  // waitMs: keep looking that long (the editor can still be loading right after sign-in / a new video)
  let b = await visibleBox(p, pred);
  for (const t0 = Date.now(); !b && Date.now() - t0 < waitMs;) { await p.waitForTimeout(1500); b = await visibleBox(p, pred); }
  if (!b) throw new Error('not found: ' + what);
  await p.mouse.click(b.x, b.y);
  await p.waitForTimeout(1500);
}

const panelOpen = (p) => p.getByRole('button', { name: 'Preview' }).isVisible().catch(() => false);

async function openEditor() {
  if (p.url().includes('/login')) {
    // wait for the user to sign in in this window (the session does not always survive a browser restart)
    log('WAITING: Clipchamp is not signed in - sign in in the browser window (up to 5 minutes)…');
    const t0 = Date.now();
    while (Date.now() - t0 < 300000) {
      await p.waitForTimeout(3000);
      const pages = p.context().pages().filter(x => x.url().includes('clipchamp.com') && !x.url().includes('/login'));
      if (pages.length) { p = pages[0]; break; }
      if (!p.url().includes('clipchamp.com')) continue; // on the Google / Microsoft sign-in page
    }
    if (p.url().includes('/login')) die('Clipchamp is not signed in: sign in once in this browser window, then run again');
    log('signed in');
    await p.waitForTimeout(6000);
  }
  if (!p.url().includes('/editor')) {
    // home page: start a blank video
    await clickWhere(p, `e.tagName==='BUTTON' && /create (a )?new video/i.test(t)`, 'Create a new video', 30000);
    await p.waitForTimeout(6000);
    if (!p.url().includes('/editor')) die('could not open the editor; open a blank Clipchamp video by hand and run again');
  }
}

async function ensurePanel(p) {
  if (await panelOpen(p)) return;
  // an existing text-to-speech clip on the timeline: select it, then its Text to speech property tab
  const clip = await visibleBox(p, `t==='New text to speech' && e.children.length===0`);
  if (clip) {
    await p.mouse.click(clip.x, clip.y); await p.waitForTimeout(1500);
    if (await panelOpen(p)) return;
    const tab = await visibleBox(p, `r.x>innerWidth-260 && r.y<200 && /Text to\\s*speech/.test(t)`);
    if (tab) { await p.mouse.click(tab.x, tab.y); await p.waitForTimeout(2000); }
    if (await panelOpen(p)) return;
    log('clip tab not found, opening text to speech from Record & create');
  }
  // new text-to-speech clip: Record & create > Text to speech (the card may already be showing)
  if (!(await visibleBox(p, `e.tagName==='BUTTON' && t==='Text to speech' && r.x<400`)))
    await clickWhere(p, `e.tagName==='BUTTON' && t==='Record & create'`, 'Record & create', 60000);
  await clickWhere(p, `e.tagName==='BUTTON' && t==='Text to speech' && r.x<400`, 'Text to speech card', 15000);
  for (let i = 0; i < 10 && !(await panelOpen(p)); i++) await p.waitForTimeout(1000);
  if (!(await panelOpen(p))) throw new Error('text-to-speech panel did not open');
}

async function setPace(p, pace) {
  if (!pace) return;
  const r = p.locator('input[type=range]').first();
  if (!(await r.isVisible().catch(() => false))) {
    await clickWhere(p, `e.tagName==='BUTTON' && t==='Advanced'`, 'Advanced');
  }
  // slider 0..20, 10 = 1x; 0.5x..2x is not linear, so map each half separately
  const v = pace <= 1 ? Math.round((pace - 0.5) / 0.5 * 10) : Math.round(10 + (pace - 1) * 10);
  await r.evaluate((el, val) => {
    const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
    set.call(el, String(val)); el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true }));
  }, Math.max(0, Math.min(20, v)));
}

async function setText(p, text) {
  const box = p.locator('[contenteditable=true]').last();
  await box.click();
  await p.keyboard.press('Control+A'); await p.keyboard.press('Delete');
  await p.keyboard.insertText(text);
  await p.waitForTimeout(500);
}

async function synth(p, out, timeoutMs = 240000) {
  const blobs = [];
  const h = r => { if (r.url().startsWith('blob:') && /audio/.test(r.headers()['content-type'] || '')) blobs.push(r.url()); };
  p.on('response', h);
  await p.getByRole('button', { name: 'Preview' }).click();
  const t0 = Date.now();
  while (!blobs.length && Date.now() - t0 < timeoutMs) await p.waitForTimeout(1000);
  p.off('response', h);
  if (!blobs.length) throw new Error('no audio from Clipchamp within ' + timeoutMs / 1000 + ' s');
  const b64 = await p.evaluate(async u => {
    const a = new Uint8Array(await (await fetch(u)).arrayBuffer()); let s = '';
    for (let i = 0; i < a.length; i += 32768) s += String.fromCharCode(...a.subarray(i, i + 32768));
    return btoa(s);
  }, blobs.at(-1));
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, Buffer.from(b64, 'base64'));
  return out;
}

async function once(p, voice, text, out) {
  for (let a = 1; a <= 2; a++) {
    try {
      await ensurePanel(p);
      await setVoice(p, voice);
      if (args.pace) await setPace(p, Number(args.pace));
      await setText(p, text);
      await synth(p, out);
      return true;
    } catch (e) { log('attempt', a, 'failed:', e.message.split('\n')[0]); await p.waitForTimeout(8000); }
  }
  return false;
}

const chromium = await loadPlaywright();
async function connect() {
  try { return await chromium.connectOverCDP(`http://127.0.0.1:${port}`); } catch { return null; }
}
const ownProfile = fileURLToPath(new URL('../browser-profile-clipchamp/', import.meta.url));
const launcher = path.join(FLOW_MCP, 'src/browser/connect.js');
let browser = await connect();
if (!browser && fs.existsSync(launcher) && (args.port || !fs.existsSync(ownProfile))) {
  log('starting the browser (Flow profile)…');
  const cwd = process.cwd();
  process.chdir(FLOW_MCP);
  try {
    await (await import(pathToFileURL(launcher).href)).launchChromeDirect({ headless: false, cdpPort: Number(port) });
    browser = await connect();
  } catch (e) {
    log('launcher:', e.message.split('\n')[0]);
  } finally { process.chdir(cwd); }
}
if (!browser && args.port) die('could not connect on port ' + port);
async function dedicatedContext() {
  log('Đang mở trình duyệt riêng cho Clipchamp…');
  const channel = process.platform === 'win32' && fs.existsSync('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe') ? 'msedge' : 'chrome';
  return chromium.launchPersistentContext(ownProfile, {channel, headless: false, viewport: {width: 1440, height: 900}});
}
const ctx = browser ? browser.contexts()[0] : await dedicatedContext().catch(e => die(e.message.split('\n')[0]));
let p = ctx.pages().find(x => x.url().includes('clipchamp.com'));
const editorFile = path.join(ownProfile, 'vidgen-editor.txt');
if (!p) {
  let url = 'https://app.clipchamp.com/';
  if (!browser && fs.existsSync(editorFile)) {
    const saved = fs.readFileSync(editorFile, 'utf8').trim();
    if (/^https:\/\/app\.clipchamp\.com\/(?:consumer\/)?editor(?:\/|\?|$)/.test(saved)) url = saved;
  }
  p = !browser && ctx.pages().length ? ctx.pages()[0] : await ctx.newPage();
  await p.goto(url, { waitUntil: 'domcontentloaded' });
  await p.waitForTimeout(8000);
}
await p.bringToFront();
await openEditor();
if (!browser && /^https:\/\/app\.clipchamp\.com\/(?:consumer\/)?editor(?:\/|\?|$)/.test(p.url())) {
  fs.writeFileSync(editorFile, p.url());
}
await ensurePanel(p);

async function finish(code) {
  if (!browser) await ctx.close();
  process.exit(code);
}

if (args['list-voices'] || args['list-voices-json']) {
  const catalog = await listVoices(p).catch(e => die(e.message.split('\n')[0]));
  if (args['list-voices-json']) console.log('VIDGEN_VOICES=' + JSON.stringify(catalog));
  else for (const v of catalog.voices) console.log(v);
  await finish(0);
}

if (args.sample) {
  const out = args.out || '.';
  let bad = 0;
  for (const v of String(args.voices || 'Adam Multilingual').split(',').map(s => s.trim()).filter(Boolean)) {
    const f = path.join(out, v.replace(/[^\w]+/g, '_') + '.mp3');
    if (await once(p, v, String(args.sample), f)) log('sample', v, '->', f); else { log('FAILED', v); bad++; }
    await p.waitForTimeout(3000);
  }
  await finish(bad ? 1 : 0);
}

if (!args.texts || !args.out) die('need --texts <dir> --out <dir> (or --sample / --list-voices)');
const files = fs.readdirSync(args.texts).map(f => [f, /^part (\d+)\.txt$/i.exec(f)]).filter(x => x[1]).map(([f, m]) => [Number(m[1]), f]).sort((a, b) => a[0] - b[0]);
let [lo, hi] = String(args.parts || '1-9999').split('-').map(Number); hi = hi || lo;
const [g1, g2] = String(args.gap || '20-40').split('-').map(Number);
const voice = args.voice || 'Adam Multilingual';
const todo = files.filter(([n]) => n >= lo && n <= hi);
for (const [i, [n, f]] of todo.entries()) {
  const out = path.join(args.out, `part ${n}.mp3`);
  if (fs.existsSync(out) && !args.force) { log('skip', n, '(exists)'); continue; }
  const text = fs.readFileSync(path.join(args.texts, f), 'utf8').trim();
  if (!(await once(p, voice, text, out))) { log('STOPPED at part', n); process.exit(1); }
  log('done part', n);
  if (i < todo.length - 1) await p.waitForTimeout(1000 * (g1 + Math.random() * ((g2 || g1) - g1)));
}
log('ALL DONE');
await finish(0);

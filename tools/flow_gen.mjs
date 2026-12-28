// One Google Flow generation for vidgen - an image (Nano Banana) or a clip from an image (Veo) - through the
// google-flow-browser-mcp handlers, in the Edge profile the Flow tool uses (remote debugging port 9222; started if needed).
//
//   node flow_gen.mjs <job.json>
//   image job: {prompt, out_dir, ratio:"16:9", model:"Nano Banana 3", references:[abs paths], project_url?}
//   video job: {kind:"video", prompt, out_dir, start_frame:<abs path>, ratio, model:"Veo 3.1 - Lite", duration:8, max_credits, project_url?}
//   no project_url: a new Flow project is made (its URL comes back, keep it for the next images)
// Prints one line "RESULT {json}": {ok, files:[...], project_url} or {ok:false, error}.
import fs from 'fs';
import path from 'path';
import { pathToFileURL } from 'url';

const FLOW_MCP = process.env.FLOW_MCP_DIR || 'D:/Projects/MCPs/google-flow-browser-mcp';
const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
let page = null;
const projectUrl = () => { const m = page && page.url().match(/^(.*\/project\/[^/?#]+)/); return m ? m[1] : null; };
const done = (r) => { console.log('RESULT ' + JSON.stringify({ project_url: projectUrl(), ...r })); process.exit(0); };
const imp = (rel) => import(pathToFileURL(path.join(FLOW_MCP, 'src', rel)).href);

try {
  process.chdir(FLOW_MCP); // the MCP reads its config relative to its checkout
  const { launchKiaraProfile, navigateToFlow } = await imp('browser/launch-profile.js');
  const { setPage, getContext } = await imp('browser/connect.js');
  const { handleGenerateImage } = await imp('tools/generate-image.js');
  const { handleGenerateVideo } = await imp('tools/generate-video.js');
  await launchKiaraProfile(false);
  const ctx = getContext();
  page = ctx.pages().find(p => job.project_url && p.url().startsWith(job.project_url))
    || ctx.pages().find(p => p.url().includes('flow.google.com/project/'))
    || ctx.pages().find(p => p.url().includes('flow.google.com'));
  if (!page) page = await ctx.newPage();
  // each vidgen project keeps its own Flow project: open it, or Flow's home so that a new one is made
  if (!(job.project_url && page.url().startsWith(job.project_url))) {
    if (page.url().includes('/project/')) await page.goto('https://flow.google.com/', { waitUntil: 'domcontentloaded' });
    const nav = await navigateToFlow(page, true); // handles the public /about page and checks the sign-in
    if (!nav.authenticated) done({ ok: false, signin: true, error: nav.message || 'not signed in to Google Flow' });
    if (job.project_url) {
      await page.goto(job.project_url, { waitUntil: 'domcontentloaded', timeout: 60000 });
      await page.waitForTimeout(4000);
      if (!page.url().includes('/project/')) done({ ok: false, error: 'could not open the Flow project ' + job.project_url });
    }
  }
  setPage(page);
  await page.bringToFront();
  if (job.kind === 'open') done({ ok: true }); // just show the Flow window on the project
  fs.mkdirSync(job.out_dir, { recursive: true });
  const r = job.kind === 'video'
    ? await handleGenerateVideo({
      prompt: job.prompt, start_frame: job.start_frame, ratio: job.ratio || '16:9', duration: job.duration || 8,
      quantity: 1, model: job.model || 'Veo 3.1 - Lite', auto_confirm: !job.dry, // dry: set up, stop before Generate
      max_credits: job.max_credits ?? 10, audio: false,
      output_folder: job.out_dir,
    })
    : await handleGenerateImage({
      prompt: job.prompt, ratio: job.ratio || '16:9', quantity: 1, model: job.model || 'Nano Banana 3',
      reference_images: job.references || [], auto_confirm: true, output_folder: job.out_dir,
    });
  const files = (r.files || (r.file ? [r.file] : [])).map(f => typeof f === 'string' ? f : (f.path || f.file)).filter(Boolean);
  if (job.dry) done({ ok: true, dry: true, status: r.status, credits: r.credits, ui: r.ui_settings, screenshot: r.screenshot });
  done({ ok: files.length > 0, files, error: files.length ? null : JSON.stringify(r).slice(0, 400) });
} catch (e) {
  done({ ok: false, code: e.code || null, error: String(e.message || e).slice(0, 500) });
}

// Prefer a local Playwright install. Python Playwright also bundles the same Node driver.
const path = require('node:path'), fs = require('node:fs'), cp = require('node:child_process');
function playwright() {
  try { return require('playwright'); } catch {}
  const dir = cp.execFileSync(process.env.SLIDES_PYTHON || 'python3', ['-c', 'from pathlib import Path;import playwright;print(Path(playwright.__file__).parent/"driver/package")'], {encoding:'utf8'}).trim();
  return require(dir);
}
const pw = playwright();
const launch = pw.chromium.launch.bind(pw.chromium);
pw.chromium.launch = (options = {}) => {
  const e = process.env.SLIDES_CHROMIUM;
  const root = path.join(require('node:os').homedir(), 'Library', 'Caches', 'ms-playwright');
  const cached = !fs.existsSync(root) ? [] : fs.readdirSync(root)
    .filter(s => /^chromium_headless_shell-\d+$/.test(s)).sort().reverse()
    .flatMap(s=>['arm64','x64'].map(cpu=>path.join(root,s,'chrome-headless-shell-mac-'+cpu,'chrome-headless-shell')));
  const executablePath = [e, ...cached].find(p=>p && fs.existsSync(p));
  return launch({...executablePath && {executablePath}, ...options});
};
module.exports = pw;

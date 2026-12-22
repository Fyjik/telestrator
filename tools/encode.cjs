// node tools/encode.cjs -> an unasked picture is made into a JPEG in a worker, off the thread that draws the glasses' frames; if the worker cannot, the page does it itself.
const { suite, open, ok } = require('./harness.cjs');
suite(async () => {
  const { p, W, J } = await open('&hf=1&company=0&beds=0', { xr: true, start: null });
  await J(() => { document.getElementById('optGlance').checked = false; }); await p.click('#goSkip'); await W(2500);
  ok('session started', await J(() => T.S.mode === 'xr' && T.S.started));
  const enc = await J(async () => { const c = document.createElement('canvas'); c.width = 1000; c.height = 563; const x = c.getContext('2d'); x.fillStyle = '#c33'; x.fillRect(0, 0, 1000, 563); const t0 = performance.now(), u = await T.encodeOff(c, .82); return { ok: typeof u === 'string' && u.startsWith('data:image/jpeg;base64,') && u.length > 2000, ms: Math.round(performance.now() - t0), by: T.encState() }; });
  ok('an unasked picture is encoded off the drawing thread', enc.ok && enc.by === 'worker', enc);
  const fallback = await J(async () => { const bitmap = window.createImageBitmap; window.createImageBitmap = () => Promise.reject(new Error('encoder unavailable'));
    try { return { encoded: await T.encodeOff(document.createElement('canvas'), .82), by: T.encState() }; } finally { window.createImageBitmap = bitmap; } });
  ok('if the worker fails, the page can encode the original canvas', !fallback.encoded && fallback.by === 'page', fallback);
});

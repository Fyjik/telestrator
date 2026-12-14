"""Run the actual web board with a stand-in for the Claude host. No account or microphone."""
import os
import subprocess
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


HOST = r"""
const test = window.host = {starts:0, on:false, heard:[], mode:location.search};
const mic = {
  active: () => test.on,
  start: async () => {
    test.starts++;
    if (test.mode === '?denied') throw {code:'not_granted'};
    test.on = true;
    test.state({state:'listening'});
  },
  stop: () => { test.on = false; test.state({state:'idle',reason:'stopped'}); },
  onPartial: f => test.partial = f, onFinal: f => test.final = f, onState: f => test.state = f
};
const sample = async (input, options) => {
  if (typeof input === 'string') return {text:test.mode === '?bad' ? 'not ready' : 'ready'};
  const last = JSON.parse(input.at(-1).content.split('\n\n').at(-1));
  test.heard.push(last);
  if (test.mode === '?typing' && test.heard.length === 1) throw {code:'temporary'};
  const words = JSON.stringify(last.new);
  if (words?.includes('Atlantic')) return {text:JSON.stringify([
    {op:'add',kind:'sketch',id:'drawing',shapes:[{circle:[30,30,14],stroke:'gold'},{line:[50,30,90,30]}]},
    {op:'add',kind:'text',id:'atlas',text:'Atlantic',size:'large'},
    {op:'add',kind:'icon',id:'group',name:'cloud',w:16,after:.5}
  ])};
  const text = '[{"op":"add","kind":"icon","name":"sun","id":"sun","w":16,"anim":"grow"}]';
  for (let i = 0; i < text.length; i += 9) options.onText({delta:text.slice(i,i+9)});
  return {text};
};
if (test.mode !== '?off') window.claude = {
  use: async name => name === 'sample' ? sample : test.mode === '?typing' ? null : mic
};
"""


def trial(browser, url):
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)[:300]))
    page.add_init_script(HOST)
    page.set_default_timeout(20000)
    wait, read, key = page.wait_for_function, page.evaluate, page.keyboard.press
    things = 'BOARD.state.slides[BOARD.state.cur]?.things'
    for mode in ('live', 'typing', 'denied', 'off', 'bad'):
        page.goto(url + '?' + mode)
        wait("['here','failed'].includes(TELE_WEB.tom)")
        assert read('host.starts === 0')
        if mode in ('off', 'bad'):
            assert page.is_disabled('#go'), mode
            key('Enter')
            assert not read('LIVE.L.started')
            continue
        assert page.inner_text('#line').startswith(('Tom is ready','Tom draws')), page.inner_text('#line')
        assert page.locator('#start input').count() == 0
        page.click('#go')
        if mode == 'live':
            wait('host.on')
            page.evaluate("host.final({text:'Tom, draw a sun.'})")
            wait(things + '?.sun')
            assert read('host.starts === 1 && host.heard[0].new.includes("sun")')
            key('Space')
            wait('!host.on')
            key('Space')
            wait('host.on && host.starts === 2')
            page.evaluate("host.state({state:'idle'})")
            wait('!LIVE.L.on && !!TELE_WEB.micHint')
            key('t')
        elif mode == 'denied':
            wait('!LIVE.L.on && !!TELE_WEB.micHint')
            assert page.is_visible('#type')
        else:
            assert read('host.starts === 0 && document.activeElement.id === "type"')
        page.fill('#type', 'Tom, put the Atlantic under a cloud.')
        key('Enter')
        wait(things + '?.atlas && ' + things + '?.group')
        assert page.locator('[data-id="drawing"] .shape path').count() >= 2
        assert not read('host.on || TELE_WEB.micHint')
        if mode == 'typing':
            assert read("host.heard[1].new.includes('Atlantic') && !TELE_WEB.warning")
        key('Escape')
        page.click('[data-a="finish"]')
        page.click('#finish')
        wait('LIVE.L.ended && !LIVE.L.started')
        assert not read('host.on')
        page.click('#go')
        wait('LIVE.L.started && !LIVE.L.ended')
        print(mode, 'passed')
    assert not errors, errors
    print('Missing host and failed readiness passed')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        subprocess.run(['node', str(Path(__file__).with_name('build.mjs')),
                        str(Path(tmp) / 'nested')], check=True)
        handler = partial(Quiet, directory=tmp)
        with ThreadingHTTPServer(('127.0.0.1', 0), handler) as httpd:
            Thread(target=httpd.serve_forever, daemon=True).start()
            try:
                chrome = pw.chromium.launch(channel=os.getenv('CHROME_CHANNEL'))
                trial(chrome, f'http://127.0.0.1:{httpd.server_port}/nested/index.html')
                chrome.close()
            finally:
                httpd.shutdown()

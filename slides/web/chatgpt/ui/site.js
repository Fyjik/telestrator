// Same page, pen, microphone watchdog and presenter as desktop. Translate
// only the local board protocol to the Site's authenticated JSON endpoint.
const Site = (() => {
  const $ = id => document.getElementById(id)
  const prompt = "Use the Telestrator board_turn tool to illustrate my live talk until I end the presentation or ask you to stop. Start with ops=[] and keep passing back session, cursor and after. Use wait_s=8 while listening, even through pauses. Follow my direction, show what helps and let good drawings breathe. Use only this tool. Stop when ended is true."
  const dialog = $('connect')
  const nativeFetch = window.fetch.bind(window)
  let session, state, pending, layout, nextFeed = 0, claim = Promise.resolve()
  const delay = ms => new Promise(resolve => setTimeout(resolve, ms))

  async function api(action, data={}, signal) {
    const response = await nativeFetch('/api/board', {
      method:'POST', headers:{'Content-Type':'application/json'}, signal,
      body:JSON.stringify({...data, action}), keepalive:['end','ear'].includes(action)
    })
    if (!response.ok) throw Error('Board unavailable. Sign in and reload.')
    return response.json()
  }
  function reflect(s) {
    const L = window.LIVE?.L
    session = s.session
    state = s
    if (L?.clean) return
    const live = !!s.author
    $('show').hidden = !live && !s.hasContent && s.ear !== 'other'
    $('newTalk').hidden = !s.ended && !s.hasContent
    $('reconnect').hidden = live || s.ended
    $('helpTom').hidden = live
    $('copyTom').hidden = live
    if (live && dialog.open) dialog.close()
    if (L?.started && !pending && !!L.ended !== s.ended) {
      if (s.ended && L.on) window.LIVE.pause(false)
      L.ended = s.ended
    }
  }
  async function status(pid, signal) {
    const s = await api('status',{pid},signal)
    reflect(s)
    return s
  }
  function connect() {
    $('workState').textContent = 'Paste it into your Work chat and press Enter. Then come back here.'
    $('helpTom').open = false
    $('copyTom').textContent = 'Copy prompt'
    $('manual').hidden = true
    dialog.showModal()
  }
  dialog.querySelector('.close').onclick = () => dialog.close()
  dialog.onclick = e => { if (e.target === dialog) dialog.close() }
  $('reconnect').onclick = connect
  $('copyTom').onclick = async () => {
    try {
      await navigator.clipboard.writeText(prompt)
      $('copyTom').textContent = 'Copied'
      $('workState').textContent = 'Copied. Paste it in ChatGPT Work, press Enter and come back here.'
    } catch {
      const box = $('manual')
      box.value = prompt
      box.hidden = false
      box.focus()
      box.select()
      $('workState').textContent = 'Copy the selected message. Paste it in ChatGPT Work and send it. Then come back here.'
    }
  }
  async function change(action) {
    if (pending) return
    const button = $('finish')
    button.disabled = true
    try {
      pending = api(action,{session})
      const reply = await pending
      session = reply.session
      if (action === 'reset') return location.replace(location.pathname)
      if (action === 'resume') {
        reflect(await api('status'))
        connect()
      }
    } catch {
      alert('The board did not confirm that change. Check the connection and try again.')
    } finally {
      button.disabled = false
      pending = null
    }
  }
  function reset() {
    if (confirm('Clear the words and drawings and start a new talk?')) return change('reset')
  }
  $('newTalk').onclick = reset
  // Let the presenter stop the microphone immediately. The server also
  // signals the Work chat and other tabs, including on a later reload.
  $('finish').addEventListener('click', () => {
    change(window.LIVE.L.ended ? 'resume' : 'end')
  }, true)
  async function intercept(path, options={}) {
    if (path === 'demos') return Response.json(['welcome'])
    if (path === 'demo/welcome') return nativeFetch('welcome.json', options)
    const [action, query] = path.split('?')
    const q = new URLSearchParams(query)
    const pid = q.get('pid'), signal = options.signal
    if (action === 'status') return Response.json(await status(pid,signal))
    if (action === 'feed') {
      if (nextFeed > Date.now()) await delay(nextFeed - Date.now())
      nextFeed = Date.now() + (document.hidden ? 2400 : 800)
      const L = window.LIVE?.L
      const r = await api('feed',{pid,session:q.get('sid'),after:Number(q.get('after')),
        listening:L?.on, layout:L?.clean ? undefined : layout},signal)
      if (!signal?.aborted) reflect(r.status)
      return Response.json(r)
    }
    if (action === 'page') {
      const p = JSON.parse(options.body)
      if (p.talk === session && p.boxes && !window.LIVE?.L.clean) {
        layout = {seq:p.seq, visible:Object.keys(p.boxes).slice(0,22),
          room:p.free?.slice(0,4), warnings:p.notes?.slice(0,3)}
      }
      return Response.json({})
    }
    if (action === 'new') {
      await reset()
      return Response.json({})
    }
    const data = JSON.parse(options.body || '{}')
    if (action === 'say' && !data.final && !data.typed) return Response.json({ok:true})
    if (!session) await status(data.pid,signal)
    if (action === 'ear') {
      // Serialize claims and releases so a quick pause/restart can't
      // turn off a new microphone or race its first words.
      claim = claim.catch(() => {}).then(() => api(action,{...data,session},signal))
      return Response.json(await claim)
    }
    if (action === 'say' && !data.typed) await claim
    return Response.json(await api(action,{...data,session:data.expected_talk || session},signal))
  }
  window.fetch = (path, options) =>
    typeof path === 'string' && /^(status|feed|ear|note|page|say|new|demos|demo\/welcome)(\?|$)/.test(path)
      ? intercept(path,options) : nativeFetch(path,options)

  return {
    ready(L) {
      if (L.auto || L.clean || L.viewOnly || state?.author || state?.ear === 'other') return true
      if (state?.ended) change('resume')
      else connect()
      return false
    },
    release(pid) { api('ear',{session,pid,off:true}).catch(() => {}) }
  }
})()

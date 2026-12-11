// Only numeric events. Never record handshake, audio, tokens or transcript here.
(() => {
  const log = window.__times = [];
  const clock = () => (performance.timeOrigin + performance.now()) / 1000;
  const Base = window.WebSocket;
  window.WebSocket = class extends Base {
    constructor(...args) {
      super(...args);
      const seen = new Set();
      this.addEventListener("message", e => {
        try {
          const d = JSON.parse(e.data), id = d.item_id, type = d.type || "";
          if (type.endsWith("transcription.delta") && !seen.has(id)) {
            seen.add(id); log.push(["delta", clock(), id]);
          }
          if (type.endsWith("transcription.completed")) log.push(["final", clock(), id]);
          if (type === "input_audio_buffer.committed") log.push(["ack", clock(), id]);
        } catch {}
      });
    }
    send(s) {
      if (typeof s === "string" && s.includes("input_audio_buffer.commit")) log.push(["commit", clock()]);
      return super.send(s);
    }
  };
  document.addEventListener("DOMContentLoaded", () => {
    if (!window.BOARD) return;
    const apply = BOARD.apply;
    BOARD.apply = function(o, by) {
      const recv = clock(), before = Math.max(0, (BOARD.state.penAt - performance.now())/1000);
      const result = apply.call(this, o, by);
      const row = ["apply", recv, by, o.op, o.id || "", before, Math.max(0,(BOARD.state.penAt-performance.now())/1000)];
      log.push(row);
      requestAnimationFrame(() => row.push(clock()));
      return result;
    };
  });
})();

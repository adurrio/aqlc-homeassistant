/*
 * AQLC Schedule Card
 * A Lovelace card to build the device's native daily light curves (DAILYG)
 * with per-channel colour mixing, then save them to the controller via the
 * aqlc.create_daily service.
 *
 * Install: copy to <config>/www/aqlc-schedule-card.js and add as a dashboard
 * resource (URL /local/aqlc-schedule-card.js, type: module).
 *
 * Config:
 *   type: custom:aqlc-schedule-card
 *   entry_id: <your aqlc config entry id>   # optional if only one device
 *   names: ["White","WFS","Blue","Red"]     # optional display names
 *   colors: ["#f5f5f5","#ffd27f","#3a7bff","#ff4d4d"]  # optional per-channel
 */

const DEFAULT_COLORS = ["#dddddd", "#ffcc66", "#3a7bff", "#ff4d4d", "#66ff99"];

class AqlcScheduleCard extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
    this._channels = null; // [{points:[{time,value}]}]
    this._active = 0;
    this._name = "Nowy harmonogram";
    this._rendered = false;
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._channels) this._initChannels();
    if (!this._rendered) this._render();
  }

  _names() {
    if (this._config.names) return this._config.names;
    return ["Ch0", "Ch1", "Ch2", "Ch3"];
  }

  _colors() {
    return this._config.colors || DEFAULT_COLORS;
  }

  _initChannels() {
    const n = this._names().length;
    this._channels = [];
    for (let i = 0; i < n; i++) {
      this._channels.push({
        points: [
          { time: 420, value: 0 },
          { time: 720, value: 80 },
          { time: 1260, value: 0 },
        ],
      });
    }
  }

  _fmt(min) {
    const h = Math.floor(min / 60);
    const m = min % 60;
    return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
  }

  _curvePath(points, w, h) {
    if (!points.length) return "";
    const sorted = [...points].sort((a, b) => a.time - b.time);
    return sorted
      .map((p, i) => {
        const x = (p.time / 1440) * w;
        const y = h - (p.value / 100) * h;
        return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");
  }

  _render() {
    if (!this._hass) return;
    const names = this._names();
    const colors = this._colors();
    const w = 520;
    const h = 150;

    const ch = this._channels[this._active];
    const rows = ch.points
      .map(
        (p, i) => `
        <tr>
          <td><input data-i="${i}" data-k="time" type="number" min="0" max="1440" value="${p.time}" class="num"></td>
          <td class="t">${this._fmt(p.time)}</td>
          <td><input data-i="${i}" data-k="value" type="number" min="0" max="100" value="${p.value}" class="num"></td>
          <td><button data-del="${i}" class="del">✕</button></td>
        </tr>`
      )
      .join("");

    const overlays = this._channels
      .map(
        (c, idx) =>
          `<path d="${this._curvePath(c.points, w, h)}" fill="none" stroke="${
            colors[idx] || "#888"
          }" stroke-width="${idx === this._active ? 3 : 1.2}" opacity="${
            idx === this._active ? 1 : 0.4
          }"/>`
      )
      .join("");

    const tabs = names
      .map(
        (nm, idx) =>
          `<button class="tab ${idx === this._active ? "on" : ""}" data-tab="${idx}"
             style="border-color:${colors[idx] || "#888"}">${nm}</button>`
      )
      .join("");

    const grid = [0, 360, 720, 1080, 1440]
      .map(
        (t) =>
          `<line x1="${(t / 1440) * w}" y1="0" x2="${
            (t / 1440) * w
          }" y2="${h}" stroke="var(--divider-color,#444)" stroke-width="0.5"/>
           <text x="${(t / 1440) * w + 2}" y="${h - 2}" font-size="9" fill="var(--secondary-text-color,#999)">${this._fmt(
            t % 1440
          )}</text>`
      )
      .join("");

    this.innerHTML = `
      <ha-card header="Harmonogram dobowy (DAILYG)">
        <style>
          .wrap{padding:12px}
          .tabs{display:flex;gap:6px;margin-bottom:8px;flex-wrap:wrap}
          .tab{padding:4px 10px;border:2px solid;border-radius:14px;background:transparent;color:var(--primary-text-color);cursor:pointer}
          .tab.on{background:var(--primary-color);color:var(--text-primary-color,#fff)}
          table{width:100%;border-collapse:collapse;margin-top:8px;font-size:13px}
          td{padding:2px 4px}
          .num{width:70px}
          .t{color:var(--secondary-text-color);width:46px}
          .del{background:transparent;border:none;color:var(--error-color,#c33);cursor:pointer}
          .bar{display:flex;gap:8px;align-items:center;margin-top:10px;flex-wrap:wrap}
          input.name{flex:1;min-width:160px;padding:4px}
          button.act{padding:6px 12px;border:none;border-radius:6px;background:var(--primary-color);color:var(--text-primary-color,#fff);cursor:pointer}
          svg{background:var(--card-background-color);border:1px solid var(--divider-color,#444);border-radius:6px;width:100%}
        </style>
        <div class="wrap">
          <div class="tabs">${tabs}</div>
          <svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none">${grid}${overlays}</svg>
          <table>
            <tr><th>min</th><th>czas</th><th>%</th><th></th></tr>
            ${rows}
          </table>
          <button class="act" id="add">+ punkt</button>
          <div class="bar">
            <input class="name" id="pname" placeholder="Nazwa programu" value="${this._name}">
            <button class="act" id="save">Zapisz do urządzenia</button>
          </div>
        </div>
      </ha-card>`;

    this.querySelectorAll(".tab").forEach((b) =>
      b.addEventListener("click", () => {
        this._active = +b.dataset.tab;
        this._render();
      })
    );
    this.querySelectorAll("input.num").forEach((inp) =>
      inp.addEventListener("change", () => {
        const i = +inp.dataset.i;
        const k = inp.dataset.k;
        let v = parseInt(inp.value, 10) || 0;
        v = k === "time" ? Math.max(0, Math.min(1440, v)) : Math.max(0, Math.min(100, v));
        this._channels[this._active].points[i][k] = v;
        this._render();
      })
    );
    this.querySelectorAll(".del").forEach((b) =>
      b.addEventListener("click", () => {
        this._channels[this._active].points.splice(+b.dataset.del, 1);
        this._render();
      })
    );
    this.querySelector("#add").addEventListener("click", () => {
      this._channels[this._active].points.push({ time: 720, value: 50 });
      this._render();
    });
    const nameInp = this.querySelector("#pname");
    nameInp.addEventListener("input", () => (this._name = nameInp.value));
    this.querySelector("#save").addEventListener("click", () => this._save());
    this._rendered = true;
  }

  _save() {
    const points = this._channels.map((c) =>
      [...c.points].sort((a, b) => a.time - b.time).map((p) => ({ time: p.time, value: p.value }))
    );
    const data = { name: this._name || "Harmonogram", points };
    if (this._config.entry_id) data.entry_id = this._config.entry_id;
    this._hass.callService("aqlc", "create_daily", data).then(
      () => this._toast("Zapisano harmonogram na urządzeniu"),
      (e) => this._toast("Błąd zapisu: " + e.message)
    );
  }

  _toast(msg) {
    const ev = new Event("hass-notification", { bubbles: true, composed: true });
    ev.detail = { message: msg };
    this.dispatchEvent(ev);
  }

  getCardSize() {
    return 6;
  }
}

customElements.define("aqlc-schedule-card", AqlcScheduleCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "aqlc-schedule-card",
  name: "AQLC Schedule Card",
  description: "Edytor dobowych krzywych świateł AQLC (DAILYG).",
});

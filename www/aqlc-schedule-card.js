/*
 * AQLC Schedule Card
 * A Lovelace card to build the device's native daily light curves (DAILYG)
 * with per-channel colour mixing, then save them to the controller via the
 * aqlc.create_daily service.
 *
 * Graphical editor: drag the dots on the active channel's curve, click on the
 * graph to add a point, or edit values precisely in the table below.
 *
 * Install: copy to <config>/www/aqlc-schedule-card.js and add as a dashboard
 * resource (URL /local/aqlc-schedule-card.js, type: module).
 *
 * Config:
 *   type: custom:aqlc-schedule-card
 *   entry_id: <your aqlc config entry id>   # optional if only one device
 *   names: ["White","WFS","Blue","Red"]     # optional display names
 *   colors: ["#f5f5f5","#ffd27f","#3a7bff","#ff4d4d"]  # optional per-channel
 *   snap: 5                                  # optional time snap in minutes
 */

const DEFAULT_COLORS = ["#dddddd", "#ffcc66", "#3a7bff", "#ff4d4d", "#66ff99"];
const W = 720;
const H = 260;

class AqlcScheduleCard extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
    this._channels = null; // [{points:[{time,value}]}]
    this._active = 0;
    this._name = "Nowy harmonogram";
    this._rendered = false;
    this._drag = null; // {index}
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

  _snap() {
    const s = parseInt(this._config.snap, 10);
    return Number.isFinite(s) && s > 0 ? s : 5;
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

  // HH:MM value for a <input type="time"> (clamped to 00:00..23:59).
  _hhmm(min) {
    return this._fmt(Math.max(0, Math.min(1439, Math.round(min))));
  }

  // Parse "HH:MM" from a time input back into minutes-from-midnight (0..1440).
  _parseHhmm(str) {
    const [h, m] = (str || "0:0").split(":").map((x) => parseInt(x, 10) || 0);
    return Math.max(0, Math.min(1440, h * 60 + m));
  }

  _sorted(points) {
    return [...points].sort((a, b) => a.time - b.time);
  }

  _curvePath(points) {
    if (!points.length) return "";
    return this._sorted(points)
      .map((p, i) => {
        const x = (p.time / 1440) * W;
        const y = H - (p.value / 100) * H;
        return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");
  }

  // Map a pointer event to {time, value} inside the stretched (preserveAspectRatio=none) SVG.
  _eventToPoint(evt, svg) {
    const rect = svg.getBoundingClientRect();
    const px = Math.max(0, Math.min(1, (evt.clientX - rect.left) / rect.width));
    const py = Math.max(0, Math.min(1, (evt.clientY - rect.top) / rect.height));
    const snap = this._snap();
    let time = Math.round((px * 1440) / snap) * snap;
    time = Math.max(0, Math.min(1440, time));
    const value = Math.max(0, Math.min(100, Math.round((1 - py) * 100)));
    return { time, value };
  }

  _render() {
    if (!this._hass) return;
    const names = this._names();
    const colors = this._colors();
    const activeColor = colors[this._active] || "#888";

    const ch = this._channels[this._active];
    const rows = this._sorted(ch.points)
      .map((p) => {
        const i = ch.points.indexOf(p);
        return `
        <tr>
          <td><input data-i="${i}" data-k="time" type="time" value="${this._hhmm(p.time)}" class="tnum"></td>
          <td><input data-i="${i}" data-k="value" type="number" min="0" max="100" value="${p.value}" class="num"></td>
          <td><button data-del="${i}" class="del">✕</button></td>
        </tr>`;
      })
      .join("");

    const overlays = this._channels
      .map(
        (c, idx) =>
          `<path d="${this._curvePath(c.points)}" fill="none" stroke="${
            colors[idx] || "#888"
          }" stroke-width="${idx === this._active ? 2.5 : 1.2}" opacity="${
            idx === this._active ? 1 : 0.35
          }"/>`
      )
      .join("");

    // Draggable dots for the active channel only.
    const dots = ch.points
      .map((p, i) => {
        const x = (p.time / 1440) * W;
        const y = H - (p.value / 100) * H;
        return `<circle class="dot" data-i="${i}" cx="${x.toFixed(1)}" cy="${y.toFixed(
          1
        )}" r="7" fill="${activeColor}" stroke="#000" stroke-width="1.5"/>`;
      })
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
          `<line x1="${(t / 1440) * W}" y1="0" x2="${
            (t / 1440) * W
          }" y2="${H}" stroke="var(--divider-color,#444)" stroke-width="0.5"/>
           <text x="${(t / 1440) * W + 2}" y="${H - 3}" font-size="11" fill="var(--secondary-text-color,#999)">${this._fmt(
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
          .hint{font-size:12px;color:var(--secondary-text-color);margin:6px 2px 0}
          table{width:100%;border-collapse:collapse;margin-top:8px;font-size:13px}
          td{padding:2px 4px}
          .num{width:70px}
          .tnum{width:104px;color-scheme:dark}
          .del{background:transparent;border:none;color:var(--error-color,#c33);cursor:pointer}
          .bar{display:flex;gap:8px;align-items:center;margin-top:10px;flex-wrap:wrap}
          input.name{flex:1;min-width:160px;padding:4px}
          button.act{padding:6px 12px;border:none;border-radius:6px;background:var(--primary-color);color:var(--text-primary-color,#fff);cursor:pointer}
          svg{background:var(--card-background-color);border:1px solid var(--divider-color,#444);border-radius:6px;width:100%;touch-action:none}
          .dot{cursor:grab}
          .dot:active{cursor:grabbing}
        </style>
        <div class="wrap">
          <div class="tabs">${tabs}</div>
          <svg id="graph" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
            ${grid}${overlays}${dots}
          </svg>
          <div class="hint">Przeciągnij kropki, aby zmienić krzywą. Kliknij wykres, aby dodać punkt. Podwójny klik na kropkę usuwa ją.</div>
          <table>
            <tr><th>godzina</th><th>%</th><th></th></tr>
            ${rows}
          </table>
          <button class="act" id="add">+ punkt</button>
          <div class="bar">
            <input class="name" id="pname" placeholder="Nazwa programu" value="${this._name}">
            <button class="act" id="save">Zapisz do urządzenia</button>
          </div>
        </div>
      </ha-card>`;

    this._bind();
    this._rendered = true;
  }

  _bind() {
    const svg = this.querySelector("#graph");

    this.querySelectorAll(".tab").forEach((b) =>
      b.addEventListener("click", () => {
        this._active = +b.dataset.tab;
        this._render();
      })
    );

    this.querySelectorAll("input[data-i]").forEach((inp) =>
      inp.addEventListener("change", () => {
        const i = +inp.dataset.i;
        const k = inp.dataset.k;
        const p = this._channels[this._active].points[i];
        if (k === "time") {
          p.time = this._parseHhmm(inp.value);
        } else {
          p.value = Math.max(0, Math.min(100, parseInt(inp.value, 10) || 0));
        }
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

    // --- drag + add-on-click on the graph ---
    const dots = this.querySelectorAll(".dot");
    dots.forEach((dot) => {
      dot.addEventListener("pointerdown", (e) => {
        e.stopPropagation();
        this._drag = { index: +dot.dataset.i, moved: false };
        dot.setPointerCapture(e.pointerId);
      });
      dot.addEventListener("dblclick", (e) => {
        e.stopPropagation();
        if (this._channels[this._active].points.length > 1) {
          this._channels[this._active].points.splice(+dot.dataset.i, 1);
          this._render();
        }
      });
    });

    svg.addEventListener("pointermove", (e) => {
      if (!this._drag) return;
      const pt = this._eventToPoint(e, svg);
      const p = this._channels[this._active].points[this._drag.index];
      p.time = pt.time;
      p.value = pt.value;
      this._drag.moved = true;
      this._redrawActive(svg);
    });

    const endDrag = () => {
      if (this._drag) {
        const moved = this._drag.moved;
        this._drag = null;
        if (moved) this._render(); // rebuild table + sync
      }
    };
    svg.addEventListener("pointerup", endDrag);
    svg.addEventListener("pointercancel", endDrag);

    // Click on empty graph area adds a point to the active channel.
    svg.addEventListener("click", (e) => {
      if (e.target.classList.contains("dot")) return;
      if (this._drag) return;
      const pt = this._eventToPoint(e, svg);
      this._channels[this._active].points.push(pt);
      this._render();
    });
  }

  // Live update during drag without a full re-render (keeps pointer capture).
  _redrawActive(svg) {
    const idx = this._active;
    const ch = this._channels[idx];
    const paths = svg.querySelectorAll("path");
    if (paths[idx]) paths[idx].setAttribute("d", this._curvePath(ch.points));
    const dot = svg.querySelector(`.dot[data-i="${this._drag.index}"]`);
    if (dot) {
      const p = ch.points[this._drag.index];
      dot.setAttribute("cx", ((p.time / 1440) * W).toFixed(1));
      dot.setAttribute("cy", (H - (p.value / 100) * H).toFixed(1));
    }
  }

  _save() {
    const points = this._channels.map((c) =>
      this._sorted(c.points).map((p) => ({ time: p.time, value: p.value }))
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
    return 7;
  }
}

customElements.define("aqlc-schedule-card", AqlcScheduleCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "aqlc-schedule-card",
  name: "AQLC Schedule Card",
  description: "Graficzny edytor dobowych krzywych świateł AQLC (DAILYG).",
});

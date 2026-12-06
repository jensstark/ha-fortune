/* Fortune profile card: choose databases, percentages and settings of a
 * Fortune profile on a dashboard. Ships with the Fortune integration
 * (https://github.com/jensstark/ha-fortune). Changes are saved at once. */

const TEXTS = {
  en: {
    title: "Fortune profile", databases: "Databases", standard: "Inoffensive",
    offensive: "Offensive", all: "All", none: "None", settings: "Settings",
    selected: "{n} of {total} selected", percent: "Percent",
    percentHelp: "Optional share in percent; databases without one share the rest.",
    saving: "Saving…", saved: "Saved", noProfile: "No Fortune profile found.",
    adminOnly: "Only administrators can change profiles.", sources: "Free sources (expert)",
    sourcesHelp: "Further fortune sources, e.g. a directory or 'all'; added to the selection.",
    sum: "Sum of percentages: {sum}%", emptyHint: "Nothing selected: all standard databases are used.",
  },
  de: {
    title: "Fortune-Profil", databases: "Datenbanken", standard: "Harmlos",
    offensive: "Anstößig", all: "Alle", none: "Keine", settings: "Einstellungen",
    selected: "{n} von {total} ausgewählt", percent: "Prozent",
    percentHelp: "Optionaler Anteil in Prozent; Datenbanken ohne Angabe teilen sich den Rest.",
    saving: "Speichere…", saved: "Gespeichert", noProfile: "Kein Fortune-Profil gefunden.",
    adminOnly: "Nur Administratoren können Profile ändern.", sources: "Freie Quellen (Experten)",
    sourcesHelp: "Weitere fortune-Quellen, z. B. ein Verzeichnis oder „all“; kommen zur Auswahl hinzu.",
    sum: "Summe der Prozente: {sum} %", emptyHint: "Nichts ausgewählt: Es werden alle harmlosen Datenbanken verwendet.",
  },
  fr: {
    title: "Profil Fortune", databases: "Bases de données", standard: "Inoffensives",
    offensive: "Offensantes", all: "Toutes", none: "Aucune", settings: "Paramètres",
    selected: "{n} sur {total} sélectionnées", percent: "Pourcentage",
    percentHelp: "Part facultative en pour cent ; les bases sans part se partagent le reste.",
    saving: "Enregistrement…", saved: "Enregistré", noProfile: "Aucun profil Fortune trouvé.",
    adminOnly: "Seuls les administrateurs peuvent modifier les profils.", sources: "Sources libres (experts)",
    sourcesHelp: "Autres sources fortune, p. ex. un répertoire ou « all » ; ajoutées à la sélection.",
    sum: "Somme des pourcentages : {sum} %", emptyHint: "Rien de sélectionné : toutes les bases standard sont utilisées.",
  },
  it: {
    title: "Profilo Fortune", databases: "Database", standard: "Innocui",
    offensive: "Offensivi", all: "Tutti", none: "Nessuno", settings: "Impostazioni",
    selected: "{n} di {total} selezionati", percent: "Percentuale",
    percentHelp: "Quota facoltativa in percentuale; i database senza quota si dividono il resto.",
    saving: "Salvataggio…", saved: "Salvato", noProfile: "Nessun profilo Fortune trovato.",
    adminOnly: "Solo gli amministratori possono modificare i profili.", sources: "Fonti libere (esperti)",
    sourcesHelp: "Altre fonti fortune, ad es. una cartella o «all»; si aggiungono alla selezione.",
    sum: "Somma delle percentuali: {sum}%", emptyHint: "Nessuna selezione: si usano tutti i database standard.",
  },
  es: {
    title: "Perfil de Fortune", databases: "Bases de datos", standard: "Inofensivas",
    offensive: "Ofensivas", all: "Todas", none: "Ninguna", settings: "Ajustes",
    selected: "{n} de {total} seleccionadas", percent: "Porcentaje",
    percentHelp: "Cuota opcional en porcentaje; las bases sin cuota se reparten el resto.",
    saving: "Guardando…", saved: "Guardado", noProfile: "No se encontró ningún perfil de Fortune.",
    adminOnly: "Solo los administradores pueden cambiar perfiles.", sources: "Fuentes libres (expertos)",
    sourcesHelp: "Otras fuentes de fortune, p. ej. un directorio o «all»; se añaden a la selección.",
    sum: "Suma de porcentajes: {sum} %", emptyHint: "Nada seleccionado: se usan todas las bases estándar.",
  },
};

const CHECKS = ["fit_state", "equal", "show_file"];
const NUMBERS = { length: [1, 100000], no_repeat: [0, 1000], interval: [0, 10080] };
const SAVE_DELAY = 800;

class FortuneProfileCard extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
    this._loaded = false;
  }

  static getStubConfig() {
    return {};
  }

  getCardSize() {
    return 12;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first || !this._loaded) this._load();
  }

  _t(key, vars = {}) {
    const lang = (this._hass?.locale?.language || this._hass?.language || "en").split("-")[0];
    let text = (TEXTS[lang] || TEXTS.en)[key] || TEXTS.en[key] || key;
    for (const [k, v] of Object.entries(vars)) text = text.replace(`{${k}}`, v);
    return text;
  }

  async _load() {
    if (this._loading || !this._hass) return;
    this._loading = true;
    try {
      if (!this._hass.user?.is_admin) {
        this._message(this._t("adminOnly"));
        return;
      }
      const result = await this._hass.callWS({
        type: "fortune/profiles",
        language: this._hass.locale?.language || this._hass.language,
      });
      this._catalog = result.databases;
      this._texts = result.texts;
      const wanted = this._config.profile;
      const profile =
        result.profiles.find((p) => p.id === wanted || p.title === wanted) || result.profiles[0];
      this._profiles = result.profiles;
      if (!profile) {
        this._message(this._t("noProfile"));
        return;
      }
      this._select(profile);
      this._loaded = true;
    } catch (err) {
      this._message(err.message || String(err));
    } finally {
      this._loading = false;
    }
  }

  _select(profile) {
    this._profile = profile;
    const d = profile.data;
    this._state = {
      databases: new Set(d.databases || []),
      percentages: { ...(d.percentages || {}) },
      sources: d.sources || "",
      lists: d.lists || "standard",
      length_filter: d.length_filter || "any",
      length: d.length ?? 160,
      fit_state: !!d.fit_state,
      equal: !!d.equal,
      show_file: !!d.show_file,
      no_repeat: d.no_repeat ?? 20,
      interval: d.interval ?? 60,
      draw_time: (d.draw_time || "").slice(0, 5),
    };
    this._render();
  }

  _message(text) {
    this.innerHTML = `<ha-card><div class="card-content">${escapeHtml(text)}</div></ha-card>`;
  }

  _label(key) {
    return this._texts?.label?.[key] || key;
  }

  _help(key) {
    return this._texts?.help?.[key] || "";
  }

  _option(selector, value) {
    return this._texts?.options?.[selector]?.[value] || value;
  }

  _render() {
    const s = this._state;
    const groups = [
      ["standard", this._catalog.filter((d) => !d.offensive)],
      ["offensive", this._catalog.filter((d) => d.offensive)],
    ];
    const header =
      this._profiles.length > 1 && !this._config.profile
        ? `<select class="profile">${this._profiles
            .map(
              (p) =>
                `<option value="${escapeHtml(p.id)}" ${p.id === this._profile.id ? "selected" : ""}>${escapeHtml(p.title)}</option>`
            )
            .join("")}</select>`
        : `<span class="name">${escapeHtml(this._profile.title)}</span>`;
    const select = (key, values) => `
      <label class="field"><span>${escapeHtml(this._label(key))}</span>
        <select data-key="${key}" title="${escapeHtml(this._help(key))}">
          ${values
            .map(
              (v) => `<option value="${v}" ${s[key] === v ? "selected" : ""}>${escapeHtml(this._option(key, v))}</option>`
            )
            .join("")}
        </select></label>`;
    const number = (key, unit = "") => `
      <label class="field"><span>${escapeHtml(this._label(key))}</span>
        <span class="unit"><input type="number" data-key="${key}" min="${NUMBERS[key][0]}" max="${NUMBERS[key][1]}"
          value="${s[key]}" title="${escapeHtml(this._help(key))}">${unit}</span></label>`;
    const check = (key) => `
      <label class="check" title="${escapeHtml(this._help(key))}">
        <input type="checkbox" data-key="${key}" ${s[key] ? "checked" : ""}>
        <span>${escapeHtml(this._label(key))}</span></label>`;

    this.innerHTML = `
      <ha-card>
        <style>${STYLE}</style>
        <div class="head"><span class="title">${escapeHtml(this._t("title"))}</span>${header}
          <span class="status"></span></div>
        <div class="card-content">
          <h3>${escapeHtml(this._t("databases"))}</h3>
          ${groups
            .map(
              ([group, items]) => `
            <div class="group" data-group="${group}">
              <div class="group-head">
                <span class="group-title">${escapeHtml(this._t(group))}</span>
                <span class="count"></span>
                <button data-all="${group}">${escapeHtml(this._t("all"))}</button>
                <button data-none="${group}">${escapeHtml(this._t("none"))}</button>
              </div>
              <div class="list">
                ${items
                  .map(
                    (d) => `
                  <div class="db ${s.databases.has(d.name) ? "on" : ""}" data-name="${escapeHtml(d.name)}">
                    <label><input type="checkbox" ${s.databases.has(d.name) ? "checked" : ""}>
                      <span class="db-name">${escapeHtml(d.name.replace(/^off\//, ""))}</span>
                      <span class="db-count">${d.count}</span></label>
                    <span class="unit"><input type="number" class="pct" min="0" max="100" step="0.1"
                      placeholder="–" title="${escapeHtml(this._t("percentHelp"))}"
                      value="${s.percentages[d.name] ?? ""}" ${s.databases.has(d.name) ? "" : "disabled"}>%</span>
                  </div>`
                  )
                  .join("")}
              </div>
            </div>`
            )
            .join("")}
          <div class="hint"></div>
          <h3>${escapeHtml(this._t("settings"))}</h3>
          <div class="settings">
            ${select("lists", ["standard", "all", "offensive"])}
            ${select("length_filter", ["any", "short", "long"])}
            ${number("length")}
            ${number("no_repeat")}
            ${number("interval", "min")}
            <label class="field"><span>${escapeHtml(this._label("draw_time"))}</span>
              <input type="time" data-key="draw_time" value="${s.draw_time}" title="${escapeHtml(this._help("draw_time"))}"></label>
            <label class="field wide"><span>${escapeHtml(this._t("sources"))}</span>
              <input type="text" data-key="sources" value="${escapeHtml(s.sources)}" title="${escapeHtml(this._t("sourcesHelp"))}"></label>
          </div>
          <div class="checks">${CHECKS.map(check).join("")}</div>
          <div class="error"></div>
        </div>
      </ha-card>`;
    this._wire();
    this._summary();
  }

  _wire() {
    const s = this._state;
    this.querySelector("select.profile")?.addEventListener("change", (ev) => {
      this._select(this._profiles.find((p) => p.id === ev.target.value));
    });
    for (const row of this.querySelectorAll(".db")) {
      const name = row.dataset.name;
      const box = row.querySelector("input[type=checkbox]");
      const pct = row.querySelector(".pct");
      box.addEventListener("change", () => this._toggle(row, box.checked));
      pct.addEventListener("input", () => {
        if (pct.value === "") delete s.percentages[name];
        else s.percentages[name] = Number(pct.value);
        this._summary();
        this._queue();
      });
    }
    for (const button of this.querySelectorAll("button[data-all],button[data-none]")) {
      const on = "all" in button.dataset;
      const group = button.dataset.all || button.dataset.none;
      button.addEventListener("click", () => {
        for (const row of this.querySelectorAll(`.group[data-group=${group}] .db`)) {
          row.querySelector("input[type=checkbox]").checked = on;
          this._toggle(row, on, false);
        }
        this._summary();
        this._queue();
      });
    }
    for (const input of this.querySelectorAll(".settings [data-key], .checks [data-key]")) {
      const key = input.dataset.key;
      const event = input.tagName === "SELECT" || input.type === "checkbox" ? "change" : "input";
      input.addEventListener(event, () => {
        if (input.type === "checkbox") s[key] = input.checked;
        else if (input.type === "number") {
          if (input.value === "" || !input.checkValidity()) return;
          s[key] = Number(input.value);
        } else s[key] = input.value;
        this._queue();
      });
    }
  }

  _toggle(row, on, save = true) {
    const name = row.dataset.name;
    const pct = row.querySelector(".pct");
    row.classList.toggle("on", on);
    pct.disabled = !on;
    if (on) this._state.databases.add(name);
    else this._state.databases.delete(name);
    if (save) {
      this._summary();
      this._queue();
    }
  }

  _summary() {
    const s = this._state;
    for (const group of this.querySelectorAll(".group")) {
      const rows = group.querySelectorAll(".db");
      const n = [...rows].filter((r) => s.databases.has(r.dataset.name)).length;
      group.querySelector(".count").textContent = this._t("selected", { n, total: rows.length });
    }
    const sum = [...s.databases].reduce((acc, name) => acc + (s.percentages[name] || 0), 0);
    const hint = [];
    if (!s.databases.size && !s.sources.trim()) hint.push(this._t("emptyHint"));
    if (sum) hint.push(this._t("sum", { sum: Math.round(sum * 10) / 10 }));
    this.querySelector(".hint").textContent = hint.join(" ");
  }

  _queue() {
    clearTimeout(this._timer);
    this._status(this._t("saving"));
    this._timer = setTimeout(() => this._save(), SAVE_DELAY);
  }

  async _save(retry = true) {
    const s = this._state;
    const databases = this._catalog.map((d) => d.name).filter((n) => s.databases.has(n));
    const percentages = {};
    for (const name of databases) if (s.percentages[name] != null) percentages[name] = s.percentages[name];
    const data = {
      databases,
      percentages,
      sources: s.sources,
      lists: s.lists,
      length_filter: s.length_filter,
      length: s.length,
      fit_state: s.fit_state,
      equal: s.equal,
      show_file: s.show_file,
      no_repeat: s.no_repeat,
      interval: s.interval,
      draw_time: s.draw_time,
    };
    const error = this.querySelector(".error");
    try {
      await this._hass.callWS({ type: "fortune/update_profile", profile_id: this._profile.id, data });
      error.textContent = "";
      this._status(`✓ ${this._t("saved")}`);
    } catch (err) {
      if (retry && (err.code === "not_loaded" || err.code === "not_found")) {
        // The integration is reloading after the previous change.
        setTimeout(() => this._save(false), 1500);
        return;
      }
      this._status("");
      error.textContent = err.message || String(err);
    }
  }

  _status(text) {
    const el = this.querySelector(".status");
    if (el) el.textContent = text;
  }
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

const STYLE = `
  .head { display: flex; align-items: baseline; gap: 12px; padding: 16px 16px 0; flex-wrap: wrap; }
  .title { font-size: 1.3em; font-weight: 500; }
  .name { color: var(--secondary-text-color); }
  .status { margin-left: auto; color: var(--secondary-text-color); font-size: 0.9em; }
  h3 { margin: 16px 0 8px; font-weight: 500; }
  .group { margin-bottom: 12px; }
  .group-head { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; flex-wrap: wrap; }
  .group-title { font-weight: 500; }
  .count { color: var(--secondary-text-color); font-size: 0.9em; margin-right: auto; }
  button { background: none; border: 1px solid var(--primary-color); color: var(--primary-color);
    border-radius: 16px; padding: 4px 14px; cursor: pointer; font: inherit; }
  button:hover { background: rgba(var(--rgb-primary-color, 3, 169, 244), 0.1); }
  .list { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 2px 16px; }
  .db { display: flex; align-items: center; justify-content: space-between; gap: 6px;
    padding: 2px 4px; border-radius: 6px; }
  .db.on { background: rgba(var(--rgb-primary-color, 3, 169, 244), 0.08); }
  .db label { display: flex; align-items: center; gap: 6px; cursor: pointer; min-width: 0; flex: 1; }
  .db-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .db-count { color: var(--secondary-text-color); font-size: 0.8em; }
  .unit { display: inline-flex; align-items: center; gap: 3px; color: var(--secondary-text-color); }
  .pct { width: 4.2em; }
  .pct:disabled { opacity: 0.35; }
  input, select { font: inherit; color: var(--primary-text-color); background: var(--card-background-color);
    border: 1px solid var(--divider-color); border-radius: 4px; padding: 3px 5px; }
  input[type=checkbox] { accent-color: var(--primary-color); width: 16px; height: 16px; }
  .hint { color: var(--secondary-text-color); font-size: 0.9em; min-height: 1.2em; }
  .settings { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 10px 16px; }
  .field { display: flex; flex-direction: column; gap: 3px; font-size: 0.9em; }
  .field input[type=number] { width: 7em; }
  .field.wide { grid-column: 1 / -1; }
  .checks { display: flex; flex-wrap: wrap; gap: 8px 24px; margin-top: 12px; }
  .check { display: flex; align-items: center; gap: 6px; cursor: pointer; }
  .error { color: var(--error-color); margin-top: 10px; white-space: pre-wrap; }
`;

if (!customElements.get("fortune-profile-card")) {
  customElements.define("fortune-profile-card", FortuneProfileCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "fortune-profile-card",
    name: "Fortune profile",
    description: "Databases, percentages and settings of a Fortune profile.",
    documentationURL: "https://github.com/jensstark/ha-fortune",
  });
}

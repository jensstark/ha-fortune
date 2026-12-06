/* Fortune profile card: choose databases, percentages and settings of a
 * Fortune profile on a dashboard. Ships with the Fortune integration
 * (https://github.com/jensstark/ha-fortune). Changes are saved at once.
 * Built from Home Assistant's own elements (ha-card, ha-filter-chip,
 * ha-button, ha-form, ha-expansion-panel). */

const TEXTS = {
  en: {
    profiles: "Profiles", newProfile: "New profile", copy: "Copy", remove: "Delete profile", confirmRemove: "Really delete?", name: "Name", newName: "Fortune", copyName: "{name} copy",
    title: "Fortune profile", standard: "Inoffensive", offensive: "Offensive",
    all: "All", none: "None", settings: "Settings", shares: "Shares",
    sharesHelp: "Optional: a share in percent for selected databases; the others share the rest.",
    noShares: "Select databases first.",
    saving: "Saving…", saved: "Saved", noProfile: "No Fortune profile found.",
    adminOnly: "Only administrators can change profiles.", sources: "Free sources (expert)",
    sum: "total {sum} %", emptyHint: "Nothing selected: all standard databases are used.",
  },
  de: {
    profiles: "Profile", newProfile: "Neues Profil", copy: "Kopieren", remove: "Profil löschen", confirmRemove: "Wirklich löschen?", name: "Name", newName: "Fortune", copyName: "{name} Kopie",
    title: "Fortune-Profil", standard: "Harmlos", offensive: "Anstößig",
    all: "Alle", none: "Keine", settings: "Einstellungen", shares: "Anteile",
    sharesHelp: "Optional: ein Anteil in Prozent für ausgewählte Datenbanken; die übrigen teilen sich den Rest.",
    noShares: "Zuerst Datenbanken auswählen.",
    saving: "Speichere…", saved: "Gespeichert", noProfile: "Kein Fortune-Profil gefunden.",
    adminOnly: "Nur Administratoren können Profile ändern.", sources: "Freie Quellen (Experten)",
    sum: "Summe {sum} %", emptyHint: "Nichts ausgewählt: Es werden alle harmlosen Datenbanken verwendet.",
  },
  fr: {
    profiles: "Profils", newProfile: "Nouveau profil", copy: "Copier", remove: "Supprimer le profil", confirmRemove: "Vraiment supprimer ?", name: "Nom", newName: "Fortune", copyName: "{name} copie",
    title: "Profil Fortune", standard: "Inoffensives", offensive: "Offensantes",
    all: "Toutes", none: "Aucune", settings: "Paramètres", shares: "Parts",
    sharesHelp: "Facultatif : une part en pour cent pour les bases sélectionnées ; les autres se partagent le reste.",
    noShares: "Sélectionnez d'abord des bases.",
    saving: "Enregistrement…", saved: "Enregistré", noProfile: "Aucun profil Fortune trouvé.",
    adminOnly: "Seuls les administrateurs peuvent modifier les profils.", sources: "Sources libres (experts)",
    sum: "total {sum} %", emptyHint: "Rien de sélectionné : toutes les bases standard sont utilisées.",
  },
  it: {
    profiles: "Profili", newProfile: "Nuovo profilo", copy: "Copia", remove: "Elimina profilo", confirmRemove: "Eliminare davvero?", name: "Nome", newName: "Fortune", copyName: "{name} copia",
    title: "Profilo Fortune", standard: "Innocui", offensive: "Offensivi",
    all: "Tutti", none: "Nessuno", settings: "Impostazioni", shares: "Quote",
    sharesHelp: "Facoltativo: una quota in percentuale per i database selezionati; gli altri si dividono il resto.",
    noShares: "Seleziona prima dei database.",
    saving: "Salvataggio…", saved: "Salvato", noProfile: "Nessun profilo Fortune trovato.",
    adminOnly: "Solo gli amministratori possono modificare i profili.", sources: "Fonti libere (esperti)",
    sum: "totale {sum}%", emptyHint: "Nessuna selezione: si usano tutti i database standard.",
  },
  es: {
    profiles: "Perfiles", newProfile: "Nuevo perfil", copy: "Copiar", remove: "Eliminar perfil", confirmRemove: "¿Eliminar de verdad?", name: "Nombre", newName: "Fortune", copyName: "{name} copia",
    title: "Perfil de Fortune", standard: "Inofensivas", offensive: "Ofensivas",
    all: "Todas", none: "Ninguna", settings: "Ajustes", shares: "Cuotas",
    sharesHelp: "Opcional: una cuota en porcentaje para las bases seleccionadas; las demás se reparten el resto.",
    noShares: "Selecciona primero bases de datos.",
    saving: "Guardando…", saved: "Guardado", noProfile: "No se encontró ningún perfil de Fortune.",
    adminOnly: "Solo los administradores pueden cambiar perfiles.", sources: "Fuentes libres (expertos)",
    sum: "total {sum} %", emptyHint: "Nada seleccionado: se usan todas las bases estándar.",
  },
};

const SAVE_DELAY = 800;

async function ensureHaElements() {
  if (customElements.get("ha-form") && customElements.get("ha-filter-chip")) return;
  try {
    // Opening a card editor makes Home Assistant load ha-form and friends.
    const helpers = await window.loadCardHelpers();
    const card = await helpers.createCardElement({ type: "entities", entities: [] });
    await card.constructor.getConfigElement();
  } catch (err) {
    /* the elements may still arrive */
  }
  await Promise.race([
    Promise.all(["ha-form", "ha-filter-chip"].map((n) => customElements.whenDefined(n))),
    new Promise((r) => setTimeout(r, 5000)),
  ]);
}

class FortuneProfileCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }

  setConfig(config) {
    this._config = config || {};
  }

  static getStubConfig() {
    return {};
  }

  getCardSize() {
    return 8;
  }

  getGridOptions() {
    return { columns: "full" };
  }

  set hass(hass) {
    this._hass = hass;
    for (const form of this.shadowRoot.querySelectorAll("ha-form")) form.hass = hass;
    if (!this._started) {
      this._started = true;
      this._load();
    }
  }

  _t(key, vars = {}) {
    const lang = (this._hass?.locale?.language || this._hass?.language || "en").split("-")[0];
    let text = (TEXTS[lang] || TEXTS.en)[key] || TEXTS.en[key] || key;
    for (const [k, v] of Object.entries(vars)) text = text.replace(`{${k}}`, v);
    return text;
  }

  async _load() {
    if (!this._hass.user?.is_admin) return this._message(this._t("adminOnly"));
    try {
      const [result] = await Promise.all([
        this._hass.callWS({ type: "fortune/profiles", language: this._hass.locale?.language || this._hass.language }),
        ensureHaElements(),
      ]);
      this._catalog = result.databases;
      this._texts = result.texts;
      this._profiles = result.profiles;
      const wanted = this._config.profile;
      this._select(result.profiles.find((p) => p.id === wanted || p.title === wanted) || result.profiles[0]);
    } catch (err) {
      this._message(err.message || String(err));
    }
  }

  // Reload the profile list after the integration reloaded; select ``id``.
  async _reloadProfiles(id) {
    for (let i = 0; i < 15; i++) {
      await new Promise((r) => setTimeout(r, 700));
      try {
        const result = await this._hass.callWS({ type: "fortune/profiles" });
        if (id && !result.profiles.some((p) => p.id === id)) continue;
        this._profiles = result.profiles;
        this._select(result.profiles.find((p) => p.id === id) || result.profiles[0]);
        return;
      } catch (err) {
        if (err.code !== "not_loaded") throw err;
      }
    }
  }

  async _flush() {
    if (this._timer) {
      clearTimeout(this._timer);
      this._timer = undefined;
      await this._save();
    }
  }

  async _create(copy) {
    await this._flush();
    const msg = { type: "fortune/create_profile" };
    if (copy) {
      msg.copy_from = this._profile.id;
      msg.name = this._t("copyName", { name: this._profile.title });
    } else msg.name = this._t("newName");
    try {
      const result = await this._hass.callWS(msg);
      this._status(this._t("saving"));
      await this._reloadProfiles(result.id);
    } catch (err) {
      this._error(err);
    }
  }

  async _remove(button) {
    if (!button.dataset.armed) {
      button.dataset.armed = "1";
      button.textContent = this._t("confirmRemove");
      button.setAttribute("variant", "danger");
      setTimeout(() => {
        delete button.dataset.armed;
        button.textContent = this._t("remove");
        button.removeAttribute("variant");
      }, 4000);
      return;
    }
    clearTimeout(this._timer);
    this._timer = undefined;
    try {
      await this._hass.callWS({ type: "fortune/delete_profile", profile_id: this._profile.id });
      await this._reloadProfiles();
    } catch (err) {
      this._error(err);
    }
  }

  _select(profile) {
    this._profile = profile;
    if (!profile) return this._renderEmpty();
    const d = profile.data;
    this._chosen = new Set(d.databases || []);
    this._percentages = { ...(d.percentages || {}) };
    this._name = profile.title;
    this._settings = {
      lists: d.lists || "standard",
      length_filter: d.length_filter || "any",
      length: d.length ?? 160,
      fit_state: !!d.fit_state,
      no_repeat: d.no_repeat ?? 20,
      interval: d.interval ?? 60,
      draw_time: d.draw_time || undefined,
      equal: !!d.equal,
      show_file: !!d.show_file,
      sources: d.sources || "",
    };
    this._render();
  }

  _message(text) {
    this.shadowRoot.innerHTML = `<ha-card><div class="card-content">${esc(text)}</div></ha-card>`;
  }

  _settingsSchema() {
    const opts = (key, values) => values.map((value) => ({ value, label: this._texts?.options?.[key]?.[value] || value }));
    const box = (min, max, unit) => ({ number: { min, max, step: 1, mode: "box", ...(unit ? { unit_of_measurement: unit } : {}) } });
    return [
      { type: "grid", name: "", column_min_width: "200px", schema: [
        { name: "lists", selector: { select: { mode: "dropdown", options: opts("lists", ["standard", "all", "offensive"]) } } },
        { name: "length_filter", selector: { select: { mode: "dropdown", options: opts("length_filter", ["any", "short", "long"]) } } },
        { name: "length", selector: box(1, 100000) },
        { name: "no_repeat", selector: box(0, 1000) },
        { name: "interval", selector: box(0, 10080, "min") },
        { name: "draw_time", selector: { time: {} } },
      ] },
      { name: "fit_state", selector: { boolean: {} } },
      { name: "equal", selector: { boolean: {} } },
      { name: "show_file", selector: { boolean: {} } },
      { name: "sources", selector: { text: {} } },
    ];
  }

  _sharesSchema() {
    const names = this._catalog.map((d) => d.name).filter((n) => this._chosen.has(n));
    return [{ type: "grid", name: "", column_min_width: "140px", schema: names.map((name) => ({
      name, selector: { number: { min: 0, max: 100, step: 0.1, mode: "box", unit_of_measurement: "%" } },
    })) }];
  }

  _render() {
    const groups = [["standard", false], ["offensive", true]];
    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <ha-card>
        <div class="header">
          <div class="title">${esc(this._t("title"))}${this._config.profile ? `<span class="name">${esc(this._profile.title)}</span>` : ""}</div>
          <span class="status"></span>
        </div>
        <div class="card-content">
          ${this._config.profile ? "" : `
          <div class="manage">
            <div class="chips profile-chips">
              ${this._profiles.map((p) => `<ha-filter-chip class="profile" data-id="${esc(p.id)}" label="${esc(p.title)}"
                ${p.id === this._profile.id ? "selected" : ""}></ha-filter-chip>`).join("")}
              <ha-button appearance="plain" size="small" class="new">+ ${esc(this._t("newProfile"))}</ha-button>
            </div>
            <div class="name-row">
              <ha-form class="name-form"></ha-form>
              <ha-button appearance="plain" size="small" class="copy">${esc(this._t("copy"))}</ha-button>
              <ha-button appearance="plain" size="small" class="remove">${esc(this._t("remove"))}</ha-button>
            </div>
          </div>`}
          ${groups.map(([group, offensive]) => `
            <div class="group" data-group="${group}">
              <div class="group-head">
                <span class="group-title">${esc(this._t(group))}</span>
                <span class="count"></span>
                <span class="spacer"></span>
                <ha-button appearance="plain" size="small" data-set="1">${esc(this._t("all"))}</ha-button>
                <ha-button appearance="plain" size="small" data-set="0">${esc(this._t("none"))}</ha-button>
              </div>
              <div class="chips">
                ${this._catalog.filter((d) => d.offensive === offensive).map((d) => `
                  <ha-filter-chip data-name="${esc(d.name)}" label="${esc(d.name.replace(/^off\//, ""))}"
                    title="${d.count}" ${this._chosen.has(d.name) ? "selected" : ""}></ha-filter-chip>`).join("")}
              </div>
            </div>`).join("")}
          <div class="hint"></div>
          <div class="panels">
            <ha-expansion-panel outlined class="shares">
              <span slot="header" class="panel-head">${esc(this._t("shares"))}<span class="sum"></span></span>
              <p class="help">${esc(this._t("sharesHelp"))}</p>
              <p class="help none-chosen">${esc(this._t("noShares"))}</p>
              <ha-form class="shares-form"></ha-form>
            </ha-expansion-panel>
            <ha-expansion-panel outlined>
              <span slot="header" class="panel-head">${esc(this._t("settings"))}</span>
              <ha-form class="settings-form"></ha-form>
            </ha-expansion-panel>
          </div>
          <ha-alert alert-type="error" class="error" hidden></ha-alert>
        </div>
      </ha-card>`;
    this._wire();
    this._summary();
  }

  _wire() {
    const root = this.shadowRoot;
    for (const chip of root.querySelectorAll("ha-filter-chip.profile")) {
      chip.addEventListener("click", async () => {
        const target = this._profiles.find((p) => p.id === chip.dataset.id);
        if (target.id === this._profile.id) {
          chip.selected = true;
          return;
        }
        await this._flush();
        this._select(target);
      });
    }
    root.querySelector(".new")?.addEventListener("click", () => this._create(false));
    root.querySelector(".copy")?.addEventListener("click", () => this._create(true));
    const remove = root.querySelector(".remove");
    remove?.addEventListener("click", () => this._remove(remove));
    const nameForm = root.querySelector(".name-form");
    if (nameForm) {
      nameForm.hass = this._hass;
      nameForm.schema = [{ name: "name", required: true, selector: { text: {} } }];
      nameForm.data = { name: this._name };
      nameForm.computeLabel = () => this._t("name");
      nameForm.addEventListener("value-changed", (ev) => {
        const name = String(ev.detail.value.name || "");
        nameForm.data = { name };
        if (!name.trim()) return;
        this._name = name.trim();
        const chip = root.querySelector(`ha-filter-chip.profile[data-id="${CSS.escape(this._profile.id)}"]`);
        if (chip) chip.label = this._name;
        this._changed(false);
      });
    }
    for (const chip of root.querySelectorAll(".group ha-filter-chip")) {
      chip.addEventListener("click", () => setTimeout(() => {
        this._set(chip.dataset.name, !!chip.selected);
        this._changed(true);
      }));
    }
    for (const group of root.querySelectorAll(".group")) {
      for (const button of group.querySelectorAll("ha-button")) {
        button.addEventListener("click", () => {
          const on = button.dataset.set === "1";
          for (const chip of group.querySelectorAll("ha-filter-chip")) {
            chip.selected = on;
            this._set(chip.dataset.name, on);
          }
          this._changed(true);
        });
      }
    }
    const settings = root.querySelector(".settings-form");
    settings.hass = this._hass;
    settings.schema = this._settingsSchema();
    settings.data = this._settings;
    settings.computeLabel = (s) => (s.name === "sources" ? this._t("sources") : this._texts?.label?.[s.name] || s.name);
    settings.computeHelper = (s) => (s.name === "sources" ? this._texts?.help?.sources : undefined);
    settings.addEventListener("value-changed", (ev) => {
      this._settings = { ...ev.detail.value };
      settings.data = this._settings;
      this._changed(false);
    });
    const shares = root.querySelector(".shares-form");
    shares.hass = this._hass;
    shares.computeLabel = (s) => s.name.replace(/^off\//, "");
    shares.addEventListener("value-changed", (ev) => {
      this._percentages = {};
      for (const [k, v] of Object.entries(ev.detail.value)) {
        if (v !== undefined && v !== null && v !== "") this._percentages[k] = Number(v);
      }
      shares.data = this._percentages;
      this._changed(false);
    });
    this._updateShares();
  }

  _set(name, on) {
    if (on) this._chosen.add(name);
    else this._chosen.delete(name);
  }

  _updateShares() {
    const form = this.shadowRoot.querySelector(".shares-form");
    form.schema = this._sharesSchema();
    form.data = Object.fromEntries(Object.entries(this._percentages).filter(([k]) => this._chosen.has(k)));
    this.shadowRoot.querySelector(".none-chosen").hidden = this._chosen.size > 0;
  }

  _changed(selection) {
    if (selection) this._updateShares();
    this._summary();
    clearTimeout(this._timer);
    this._status(this._t("saving"));
    this._timer = setTimeout(() => this._save(), SAVE_DELAY);
  }

  _summary() {
    const root = this.shadowRoot;
    for (const group of root.querySelectorAll(".group")) {
      const chips = [...group.querySelectorAll("ha-filter-chip")];
      const n = chips.filter((c) => this._chosen.has(c.dataset.name)).length;
      group.querySelector(".count").textContent = `${n} / ${chips.length}`;
    }
    const sum = [...this._chosen].reduce((acc, name) => acc + (this._percentages[name] || 0), 0);
    root.querySelector(".hint").textContent =
      !this._chosen.size && !String(this._settings.sources || "").trim() ? this._t("emptyHint") : "";
    root.querySelector(".sum").textContent = sum ? ` · ${this._t("sum", { sum: Math.round(sum * 10) / 10 })}` : "";
  }

  async _save(retry = true) {
    const databases = this._catalog.map((d) => d.name).filter((n) => this._chosen.has(n));
    const percentages = {};
    for (const name of databases) if (this._percentages[name] != null) percentages[name] = this._percentages[name];
    const s = this._settings;
    const data = { ...s, name: this._name, databases, percentages, sources: s.sources || "", draw_time: s.draw_time || "" };
    const error = this.shadowRoot.querySelector(".error");
    try {
      const result = await this._hass.callWS({ type: "fortune/update_profile", profile_id: this._profile.id, data });
      this._profile.title = this._name;
      this._profile.data = result.data;
      error.hidden = true;
      this._status(`✓ ${this._t("saved")}`);
    } catch (err) {
      if (retry && err.code === "not_loaded") {
        // The integration is reloading after the previous change.
        setTimeout(() => this._save(false), 1500);
        return;
      }
      this._error(err);
    }
  }

  _error(err) {
    this._status("");
    const error = this.shadowRoot.querySelector(".error");
    if (!error) return this._message(err.message || String(err));
    error.textContent = err.message || String(err);
    error.hidden = false;
  }

  _renderEmpty() {
    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <ha-card>
        <div class="header"><div class="title">${esc(this._t("title"))}</div><span class="status"></span></div>
        <div class="card-content">
          <span class="hint">${esc(this._t("noProfile"))}</span>
          <div><ha-button class="new">+ ${esc(this._t("newProfile"))}</ha-button></div>
          <ha-alert alert-type="error" class="error" hidden></ha-alert>
        </div>
      </ha-card>`;
    this.shadowRoot.querySelector(".new").addEventListener("click", () => this._create(false));
  }

  _status(text) {
    const el = this.shadowRoot.querySelector(".status");
    if (el) el.textContent = text;
  }
}

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

const STYLE = `
  .header { display: flex; align-items: baseline; gap: 12px; padding: 16px 16px 0; }
  .title { font-size: var(--ha-font-size-xl, 20px); font-weight: var(--ha-font-weight-medium, 500); }
  .name { margin-left: 10px; font-size: var(--ha-font-size-m, 14px); font-weight: normal;
    color: var(--secondary-text-color); }
  .status { margin-left: auto; font-size: var(--ha-font-size-s, 12px); color: var(--secondary-text-color); }
  .card-content { display: flex; flex-direction: column; gap: 16px; }
  .group-head { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
  .group-title { font-weight: var(--ha-font-weight-medium, 500); }
  .count { font-size: var(--ha-font-size-s, 12px); color: var(--secondary-text-color); }
  .spacer { flex: 1; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .manage { display: flex; flex-direction: column; gap: 8px; padding-bottom: 16px;
    border-bottom: 1px solid var(--divider-color); }
  .name-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .name-form { flex: 1; min-width: 180px; }
  .hint { font-size: var(--ha-font-size-s, 12px); color: var(--secondary-text-color); }
  .hint:empty { display: none; }
  .panels { display: flex; flex-direction: column; gap: 8px; }
  .panel-head { font-weight: var(--ha-font-weight-medium, 500); }
  .sum { font-weight: normal; color: var(--secondary-text-color); }
  .help { margin: 0 0 8px; font-size: var(--ha-font-size-s, 12px); color: var(--secondary-text-color); }
  .help[hidden] { display: none; }
`;

if (!customElements.get("fortune-profile-card")) {
  customElements.define("fortune-profile-card", FortuneProfileCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "fortune-profile-card",
    name: "Fortune profile",
    description: "Databases, shares and settings of a Fortune profile.",
    documentationURL: "https://github.com/jensstark/ha-fortune",
  });
}

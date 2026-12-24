/* Local HA card: drafts are never authority. No browser-to-adapter connection. */
const HIOC_TYPES = [
  ["router_gateway", "Router / Gateway"], ["raspberry_pi_server", "Raspberry Pi / Server"],
  ["network_switch", "Network Switch"], ["wireless_access_point_mesh_node", "Wireless Access Point / Mesh Node"],
  ["smart_home_hub_bridge", "Smart Home Hub / Bridge"], ["other_infrastructure", "Other Infrastructure"],
];
const HIOC_PENDING = new Set();
function hiocOperationId() {
  // Browser CSPRNG is available on the owner-accepted HTTP HA origin too.
  if (!globalThis.crypto || typeof globalThis.crypto.getRandomValues !== "function") throw new Error("Secure randomness unavailable");
  const bytes = new Uint8Array(16); globalThis.crypto.getRandomValues(bytes);
  bytes[6] = (bytes[6] & 15) | 64; bytes[8] = (bytes[8] & 63) | 128;
  return Array.from(bytes, value => value.toString(16).padStart(2, "0")).join("");
}
class HiocAssetEditor extends HTMLElement {
  setConfig(config) {
    if (!config || (config.asset_id && !/^dev_[0-9a-f]{16}$/.test(config.asset_id)) ||
        (!config.asset_id && config.inventory_entity !== "sensor.hioc_inventory_devices")) throw new Error("An explicit Asset ID or supported inventory selector is required");
    const fixed = config.asset_id || null;
    if (this.config && this._configuredAsset === fixed && this.config.inventory_entity === config.inventory_entity) return;
    if (this.config && (this.operation || HIOC_PENDING.has(this.config.asset_id))) throw new Error("Reconcile the pending operation first");
    this._configuredAsset = fixed;
    this.config = {...config}; this.loaded = false; this.confirmed = null; this.draft = null;
    this.status = null; this.statusPhase = "unavailable"; this.statusGeneration = (this.statusGeneration || 0) + 1;
    this.phase = "loading"; this.generation = (this.generation || 0) + 1; this.operation = null; this.render();
    if (fixed && this._hass) { this.loaded = true; void this.reload(); }
  }
  set hass(value) {
    this._hass = value;
    if (this.config && this.config.asset_id && !this.loaded) { this.loaded = true; void this.reload(); }
    else if (this.config && !this.config.asset_id) this.refreshSelector();
  }
  // HA replaces the hass object on unrelated state updates. Never replace the
  // selector/card on those updates; only refresh actual inventory membership or
  // descriptions, and defer even that while the native select has focus.
  deviceRows() {
    const devices = this._hass?.states?.[this.config.inventory_entity]?.attributes?.devices;
    if (!Array.isArray(devices) || devices.length > 4096) return null;
    const seen = new Set(), rows = [];
    for (const device of devices) {
      if (!device || typeof device !== "object" || typeof device.id !== "string" ||
          !/^dev_[0-9a-f]{16}$/.test(device.id) || seen.has(device.id)) continue;
      seen.add(device.id);
      const name = [device.display_name, device.name].find(value => typeof value === "string" && value.trim());
      rows.push({id: device.id, label: name ? name.trim().slice(0, 200) : "Device"});
    }
    return rows.sort((a,b) => a.label.localeCompare(b.label) || a.id.localeCompare(b.id));
  }
  refreshSelector(force = false) {
    if (!this._deviceSelect || !this._deviceFilter) return;
    const rows = this.deviceRows();
    const query = this._deviceFilter.value.trim().toLocaleLowerCase();
    const signature = JSON.stringify([rows, query]);
    if (!force && signature === this._selectorSignature) return;
    // A focused native popup can be closed by changing its option children.
    // Keep the old options until blur, and revalidate a selection against the
    // newest inventory before making its read request.
    if (!force && (document.activeElement === this._deviceSelect || this._deviceSelect.matches(":focus"))) return;
    this._selectorSignature = signature;
    const select = this._deviceSelect;
    const placeholder = this.element("option", "Select device"); placeholder.value = "";
    const options = [placeholder];
    const filtered = (rows || []).filter(row => !query || (row.label + " " + row.id).toLocaleLowerCase().includes(query));
    for (const row of filtered) {
      const option = this.element("option", row.label + " (" + row.id + ")");
      option.value = row.id; options.push(option);
    }
    select.replaceChildren(...options);
    select.value = ""; select.disabled = rows === null || filtered.length === 0;
    this._deviceHelp.textContent = rows === null ? "Inventory unavailable" : filtered.length + " of " + rows.length + " devices";
  }
  canChangeDevice() {
    return !this._configuredAsset && this.config.asset_id && !this.operation &&
      !HIOC_PENDING.has(this.config.asset_id) && !["loading","saving","reconciling","uncertain"].includes(this.phase);
  }
  changeDevice() {
    if (!this.canChangeDevice()) return;
    delete this.config.asset_id; this.loaded = false;
    this.confirmed = null; this.draft = null; this.status = null;
    this.statusPhase = "unavailable"; this.phase = "loading";
    ++this.generation; ++this.statusGeneration; this.render();
  }
  controlStyle(node) {
    Object.assign(node.style, {
      display: "block", width: "100%", maxWidth: "100%", minWidth: "0",
      boxSizing: "border-box", minHeight: "44px", padding: "10px 12px",
      font: "inherit", lineHeight: "1.4", borderRadius: "8px",
      border: "1px solid var(--divider-color, #66788a)",
      background: "var(--card-background-color, #1b2635)",
      color: "var(--primary-text-color, #e6eef7)", margin: "6px 0 12px",
      colorScheme: "light dark",
    });
    return node;
  }
  getCardSize() { return 5; }
  async service(service, data) {
    if (!this._hass || typeof this._hass.callWS !== "function") throw new Error("Service unavailable");
    const result = await this._hass.callWS({type: "call_service", domain: "hioc_operator", service,
      service_data: data, return_response: true});
    const response = result && result.response;
    if (!response || response.schema_version !== "1.0") throw new Error("Service unavailable");
    return response;
  }
  async reload() {
    if (HIOC_PENDING.has(this.config.asset_id)) return;
    const generation = ++this.generation;
    this.phase = "loading"; this.render();
    try {
      const response = await this.service("get_policy", {asset_id: this.config.asset_id});
      if (generation !== this.generation) return;
      if (response.result !== "read" || response.commit_state !== "CONFIRMED") throw new Error("Read unavailable");
      this.accept(response.policy); this.phase = "ready"; await this.readStatus();
    } catch (_) { if (generation === this.generation) this.phase = "unavailable"; }
    this.render();
  }
  accept(policy) {
    if (!policy || policy.asset_id !== this.config.asset_id) throw new Error("Policy unavailable");
    this.confirmed = {...policy};
    this.draft = Object.fromEntries(["expected_availability", "infrastructure_device", "infrastructure_type"]
      .map(key => [key, policy[key]]));
  }
  async save() {
    const key = this.config.asset_id;
    if (this.phase !== "ready" || !this.confirmed || HIOC_PENDING.has(key)) return;
    if (this.confirmed.revision === null && this.confirmed.attachment !== "strong") return;
    if (this.draft.expected_availability === true && this.confirmed.attachment !== "strong") return;
    let operation_id;
    try { operation_id = hiocOperationId(); }
    catch (_) { this.phase = "failed"; this.render(); return; }
    HIOC_PENDING.add(key); ++this.generation;
    const data = {asset_id: key, store_epoch: this.confirmed.store_epoch,
      expected_store_revision: this.confirmed.store_revision, expected_revision: this.confirmed.revision,
      operation_id, fields: {...this.draft}};
    this.operation = {operation_id, asset_id: key};
    this.status = null; this.statusPhase = "unavailable"; ++this.statusGeneration;
    this.phase = "saving"; this.render();
    try {
      const response = await this.service(this.confirmed.revision === null ? "create_asset_policy" : "update_asset_policy", data);
      if (response.result === "error") {
        this.phase = response.error_code === "REVISION_CONFLICT" ? "conflict" :
          response.commit_state === "UNKNOWN" ? "uncertain" : "failed";
      } else if (response.commit_state === "CONFIRMED" && response.operation_id === operation_id) {
        this.accept(response.policy); this.phase = "ready"; this.operation = null; await this.readStatus();
      } else this.phase = "uncertain";
    } catch (_) { this.phase = "uncertain"; }
    finally { HIOC_PENDING.delete(key); this.render(); }
  }
  async reconcile() {
    if (!this.operation || HIOC_PENDING.has(this.config.asset_id)) return;
    HIOC_PENDING.add(this.config.asset_id); this.phase = "reconciling"; this.render();
    try {
      const response = await this.service("get_operation_result", {...this.operation});
      if (response.result === "found" && response.commit_state === "CONFIRMED") {
        this.accept(response.policy); this.operation = null; this.phase = "ready"; await this.readStatus();
      } else this.phase = "uncertain";
    } catch (_) { this.phase = "uncertain"; }
    finally { HIOC_PENDING.delete(this.config.asset_id); this.render(); }
  }
  async readStatus() {
    const generation = ++this.statusGeneration;
    const key = this.config.asset_id;
    this.status = null; this.statusPhase = "loading";
    try {
      const response = await this.service("get_availability_status", {asset_id:key});
      if (generation !== this.statusGeneration || key !== this.config.asset_id) return;
      if (!["READ", "NOT_EVALUATED", "UNAVAILABLE"].includes(response.result) || response.asset_id !== key) throw new Error("Status unavailable");
      // Closed response validation is performed at the authenticated HA bridge.
      this.status = response; this.statusPhase = response.result;
    } catch (_) { if (generation === this.statusGeneration) { this.status = null; this.statusPhase = "unavailable"; } }
  }
  element(tag, text) { const node = document.createElement(tag); if (text !== undefined) node.textContent = text; return node; }
  render() {
    this.replaceChildren(); this._deviceSelect = null; this._deviceFilter = null; this._deviceHelp = null;
    this._selectorSignature = null; if (!this.config) return;
    this.style.display = "block"; this.style.minWidth = "0"; this.style.maxWidth = "100%";
    const card = this.element("ha-card"); card.setAttribute("header", "HIOC Asset policy");
    const body = this.element("div"); Object.assign(body.style, {padding:"16px", minWidth:"0", maxWidth:"100%", boxSizing:"border-box"});
    if (!this.config.asset_id) {
      body.append(this.element("p", "Select a discovered device to read its policy. Viewing creates no Asset."));
      const filterLabel = this.element("label", "Find device");
      const filter = this.controlStyle(this.element("input")); filter.type = "search";
      filter.placeholder = "Search device name or ID"; filter.setAttribute("aria-label", "Find device");
      filter.addEventListener("input", () => this.refreshSelector(true));
      filterLabel.append(filter); body.append(filterLabel);
      const deviceLabel = this.element("label", "Discovered device");
      const select = this.controlStyle(this.element("select")); select.setAttribute("aria-label", "Asset device");
      select.addEventListener("blur", () => this.refreshSelector());
      select.addEventListener("change", () => {
        const key = select.value;
        if (!key) return;
        if (!(this.deviceRows() || []).some(row => row.id === key)) {
          this.refreshSelector(true); this._deviceHelp.textContent = "Device no longer present. Select again."; return;
        }
        this.config.asset_id = key; this.loaded = true; void this.reload();
      });
      deviceLabel.append(select); body.append(deviceLabel);
      const help = this.element("p"); help.setAttribute("role", "status");
      Object.assign(help.style, {margin:"4px 0 0", color:"var(--secondary-text-color, #aab9c8)", fontSize:"0.88em"});
      body.append(help); this._deviceSelect = select; this._deviceFilter = filter; this._deviceHelp = help;
      card.append(body); this.append(card); this.refreshSelector(true); return;
    }
    if (!this._configuredAsset) {
      const change = this.element("button", this.confirmed && this.draft && Object.keys(this.draft).some(key => this.draft[key] !== this.confirmed[key])
        ? "Discard unsaved changes and change device" : "Change device");
      change.disabled = !this.canChangeDevice(); this.controlStyle(change);
      change.addEventListener("click", () => this.changeDevice()); body.append(change);
    }
    const selected = (this.deviceRows() || []).find(row => row.id === this.config.asset_id);
    const identity = this.element("p", selected ? selected.label + " (" + this.config.asset_id + ")" : this.config.asset_id);
    identity.style.overflowWrap = "anywhere"; body.append(identity);
    const messages = {loading: "Loading saved policy", unavailable: "Unavailable / unauthorized; no policy assumed",
      ready: "Backend-confirmed policy; unsaved drafts remain separate", saving: "Saving; awaiting backend confirmation",
      conflict: "Revision conflict: reload, then explicitly reapply your edit", failed: "Save failed; confirmed policy retained",
      uncertain: "Save outcome uncertain. Read saved result; do not retry the mutation", reconciling: "Reading saved result"};
    body.append(this.element("p", messages[this.phase] || "Unavailable"));
    const enabled = this.phase === "ready" && this.confirmed;
    if (this.confirmed) {
      body.append(this.element("p", `Attachment: ${this.confirmed.attachment}; persisted revision: ${this.confirmed.revision ?? "no Asset"}`));
      const state = this.status;
      if (!state || state.policy_binding !== "CURRENT" || state.applied_policy_revision !== this.confirmed.revision)
        body.append(this.element("p", "Pending next valid evaluation; persistence is not application"));
      body.append(this.element("p", `Availability status: ${this.statusPhase}`));
      if (state) {
        body.append(this.element("p", `Saved revision: ${this.confirmed.revision ?? "none"}; last applied revision: ${state.applied_policy_revision ?? "not established"}; policy binding: ${state.policy_binding}`));
        if (state.evaluation) {
          const e = state.evaluation;
          const expiry = e.valid_until ? Date.parse(e.valid_until) : NaN;
          const fresh = e.freshness === "FRESH" && Number.isFinite(expiry) && Date.now() < expiry && Date.now() >= Date.parse(e.evaluated_at);
          const samePolicy = state.policy_binding === "CURRENT" && state.current_policy_revision === this.confirmed.revision && state.expected_availability === this.confirmed.expected_availability;
          body.append(this.element("p", `${fresh && samePolicy ? "Evaluated snapshot at read; expires at displayed deadline" : "Last-known evaluation; not current"}: ${e.availability_state}; reason: ${e.reason_code}; scope: ${e.evidence_scope}`));
          body.append(this.element("p", `Evaluated at ${e.evaluated_at}; exclusive deadline ${e.valid_until ?? "unknown"}; read at ${state.read_at}`));
          for (const row of state.observations || []) body.append(this.element("p", `Source ${row.source_ref}: ${row.scope}; ${row.collection_status}; ${row.completeness}; ${row.freshness}`));
        } else body.append(this.element("p", state.result === "NOT_EVALUATED" ? "Not evaluated" : `Status unavailable: ${state.status_reason}`));
      } else body.append(this.element("p", "Status unavailable; no evaluated state assumed"));
      body.append(this.element("p", "Operator-owned policy; edits use authenticated Home Assistant provenance"));
      for (const [key, title] of [["expected_availability", "Expected Availability"], ["infrastructure_device", "Infrastructure Device"]]) {
        const row = this.element("div"); const label = this.element("label", title + " ");
        const toggle = this.element("input"); toggle.type = "checkbox"; toggle.checked = this.draft[key] === true;
        toggle.disabled = !enabled || (key === "expected_availability" && this.confirmed.attachment !== "strong" && this.draft[key] !== true);
        toggle.setAttribute("aria-label", title); toggle.addEventListener("change", () => { this.draft[key] = toggle.checked; this.render(); });
        label.append(toggle); row.append(label, this.element("span", this.draft[key] === null ? " Not configured (effective OFF)" : this.draft[key] ? " ON" : " OFF"));
        const reset = this.element("button", "Reset to unconfigured"); reset.disabled = !enabled;
        reset.addEventListener("click", () => { this.draft[key] = null; this.render(); }); row.append(reset); body.append(row);
      }
      if (this.draft.infrastructure_device === true) {
        const label = this.element("label", "Infrastructure Type "); const select = this.controlStyle(this.element("select")); select.disabled = !enabled;
        for (const [value, title] of [["", "Unassigned / Unknown"], ...HIOC_TYPES]) {
          const option = this.element("option", title); option.value = value; select.append(option);
        }
        select.value = this.draft.infrastructure_type ?? "";
        select.addEventListener("change", () => { this.draft.infrastructure_type = select.value || null; });
        label.append(select); body.append(label);
      }
      const save = this.element("button", this.confirmed.revision === null ? "Create Asset and Save" : "Save policy");
      save.disabled = !enabled || (this.confirmed.revision === null && this.confirmed.attachment !== "strong");
      save.addEventListener("click", () => { void this.save(); }); body.append(save);
    }
    const reload = this.element("button", "Reload confirmed policy");
    reload.disabled = HIOC_PENDING.has(this.config.asset_id); reload.addEventListener("click", () => { void this.reload(); }); body.append(reload);
    if (this.operation) { const read = this.element("button", "Read saved result"); read.disabled = HIOC_PENDING.has(this.config.asset_id);
      read.addEventListener("click", () => { void this.reconcile(); }); body.append(read); }
    card.append(body); this.append(card);
  }
}
customElements.define("hioc-asset-editor", HiocAssetEditor);

/* Real editor module against an explicit DOM/event fixture; no HA or network. */
const {test} = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const crypto = require("node:crypto").webcrypto;
const source = fs.readFileSync(path.join(__dirname,"../homeassistant/www/hioc-asset-editor.js"),"utf8");
const A="dev_477aac9468d832e8", B="dev_c40d146447e47f25", C="dev_1234567890abcdef";
const inventory = [{id:A,display_name:"Wyze Regleta"},{id:B,display_name:"Office Main Light 1"}];
function fixture() {
  let doc, Editor;
  class Element {
    constructor(tag="custom") { this.tagName=tag; this.children=[]; this.style={}; this.attributes={}; this.listeners={}; this.value=""; this.textContent=""; this.disabled=false; this.replacements=0; }
    append(...nodes) { this.children.push(...nodes); }
    replaceChildren(...nodes) { this.replacements++; this.children=nodes; }
    setAttribute(k,v) { this.attributes[k]=v; }
    addEventListener(k,v) { (this.listeners[k] ||= []).push(v); }
    matches(selector) { return selector===":focus" && doc.activeElement===this; }
    fire(k) { for (const f of this.listeners[k] || []) f({target:this}); }
    focus() { doc.activeElement=this; }
    blur() { doc.activeElement=null; this.fire("blur"); }
  }
  doc={activeElement:null,createElement:tag=>new Element(tag)};
  vm.runInNewContext(source,{HTMLElement:Element,document:doc,customElements:{define:(name,c)=>{ assert.equal(name,"hioc-asset-editor"); Editor=c; }},crypto,console,Date});
  const calls=[], records=new Map();
  const makeHass=(devices,unrelated=0)=>({states:{"sensor.hioc_inventory_devices":{attributes:{devices}}, "sensor.unrelated":{state:unrelated}},callWS:async message=>{
    calls.push(message); const key=message.service_data.asset_id;
    const policy=records.get(key)||{asset_id:key,revision:null,store_epoch:"epoch",store_revision:1,attachment:"strong",expected_availability:null,infrastructure_device:null,infrastructure_type:null};
    if (message.service==="get_policy") return {response:{schema_version:"1.0",result:"read",commit_state:"CONFIRMED",policy}};
    if (message.service==="get_availability_status") return {response:{schema_version:"1.0",asset_id:key,result:"NOT_EVALUATED",policy_binding:"UNKNOWN",current_policy_revision:policy.revision,applied_policy_revision:null}};
    if (message.service==="create_asset_policy") {
      const value={...policy,...message.service_data.fields,revision:1,store_revision:2};
      records.set(key,value);return {response:{schema_version:"1.0",result:"created",commit_state:"CONFIRMED",operation_id:message.service_data.operation_id,policy:value}};
    }
    throw Error("unexpected service");
  }});
  const editor=new Editor(); editor.setConfig({inventory_entity:"sensor.hioc_inventory_devices"});
  editor.hass=makeHass(inventory);
  return {editor,doc,calls,records,makeHass};
}
const settle=()=>new Promise(resolve=>setImmediate(resolve));
const find=(node,predicate)=>predicate(node)?node:(node.children||[]).map(c=>find(c,predicate)).find(Boolean);
const button=(editor,text)=>find(editor,n=>n.tagName==="button"&&n.textContent===text);
const checkbox=(editor,title)=>find(editor,n=>n.tagName==="input"&&n.attributes["aria-label"]===title);
test("unrelated HA updates keep the exact select, card and option DOM nodes",()=>{
  const {editor,makeHass,calls}=fixture(); const select=editor._deviceSelect, card=editor.children[0], options=select.children.slice(), replacements=select.replacements;
  select.focus();
  for (let i=0;i<50;i++) editor.hass=makeHass(inventory.map(d=>({...d,status:i})),i);
  assert.equal(editor._deviceSelect,select); assert.equal(editor.children[0],card);
  assert.equal(select.replacements,replacements); assert.ok(options.every((n,i)=>n===select.children[i]));
  assert.equal(select.style.width,"100%"); assert.equal(select.style.boxSizing,"border-box"); assert.equal(select.style.minHeight,"44px"); assert.equal(calls.length,0);
});
test("changed inventory waits for blur, preserves focus, then refreshes options",()=>{
  const {editor,makeHass}=fixture();const select=editor._deviceSelect;
  select.focus();const count=select.replacements;
  editor.hass=makeHass([...inventory,{id:C,display_name:"New device"}]);
  assert.equal(select.replacements,count);
  select.blur();assert.equal(editor._deviceSelect,select);assert.ok(select.children.some(o=>o.value===C));
});
test("device search narrows options, real selection only reads, and stale choice is refused",async()=>{
  const {editor,makeHass,calls}=fixture();const filter=editor._deviceFilter;
  filter.value="office";filter.fire("input");assert.deepEqual(editor._deviceSelect.children.map(n=>n.value),["",B]);
  const select=editor._deviceSelect;
  select.focus();editor.hass=makeHass([inventory[0]]);
  select.value=B;select.fire("change");assert.equal(calls.length,0);assert.equal(editor.config.asset_id,undefined);
  filter.value="wyze";filter.fire("input");select.value=A;select.fire("change");await settle();
  assert.deepEqual(calls.map(c=>c.service),["get_policy","get_availability_status"]);
  assert.equal(editor.phase,"ready");assert.equal(editor.confirmed.revision,null);
});
test("real two-device UI path: explicit save, change device, save again; HA churn preserves draft",async()=>{
  const {editor,calls,records,makeHass}=fixture();
  editor._deviceSelect.value=A;editor._deviceSelect.fire("change");await settle();
  let expected=checkbox(editor,"Expected Availability");expected.checked=true;expected.fire("change");
  const card=editor.children[0];editor.hass=makeHass(inventory,123);
  assert.equal(editor.children[0],card);assert.equal(editor.draft.expected_availability,true);
  let infra=checkbox(editor,"Infrastructure Device");infra.checked=true;infra.fire("change");infra=checkbox(editor,"Infrastructure Device");infra.checked=false;infra.fire("change");
  button(editor,"Create Asset and Save").fire("click");await settle();
  assert.equal(records.get(A).expected_availability,true);assert.equal(records.get(A).infrastructure_device,false);
  assert.equal(records.get(A).revision,1);button(editor,"Change device").fire("click");
  assert.equal(editor.config.asset_id,undefined);assert.equal(editor.confirmed,null);assert.equal(editor._deviceFilter.value,"");
  editor._deviceSelect.value=B;editor._deviceSelect.fire("change");await settle();
  expected=checkbox(editor,"Expected Availability");expected.checked=true;expected.fire("change");
  expected=checkbox(editor,"Expected Availability");expected.checked=false;expected.fire("change");
  infra=checkbox(editor,"Infrastructure Device");infra.checked=true;infra.fire("change");infra=checkbox(editor,"Infrastructure Device");infra.checked=false;infra.fire("change");
  button(editor,"Create Asset and Save").fire("click");await settle();
  assert.equal(records.get(B).expected_availability,false);assert.equal(records.get(B).infrastructure_device,false);
  assert.deepEqual(calls.filter(c=>c.service==="create_asset_policy").map(c=>c.service_data.asset_id),[A,B]);
});
test("uncertain operation cannot be abandoned through change device; duplicate config retains draft",async()=>{
  const {editor}=fixture();
  editor._deviceSelect.value=A;editor._deviceSelect.fire("change");await settle();
  editor.draft.expected_availability=true;
  editor.setConfig({inventory_entity:"sensor.hioc_inventory_devices"});assert.equal(editor.draft.expected_availability,true);
  editor.operation={asset_id:A,operation_id:"pending"};editor.phase="uncertain";editor.render();
  assert.equal(button(editor,"Discard unsaved changes and change device").disabled,true);
  editor.changeDevice();assert.equal(editor.config.asset_id,A);assert.ok(editor.operation);
});

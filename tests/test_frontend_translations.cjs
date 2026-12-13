const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const root = "custom_components/family_pickup_planner/";
const source = fs.readFileSync(root + "frontend/pickup-planner-card.js", "utf8");
const ctx = vm.createContext({HTMLElement: class {}, customElements:{get:()=>true}, window:{}});
vm.runInContext(source + "\nthis.translations = strings;", ctx);
const {de,en} = ctx.translations;
assert.deepEqual(Object.keys(de).sort(), Object.keys(en).sort());
const keys = new Set([...source.matchAll(/this\.t\(["']([\w]+)["']\)/g)].map(m=>m[1]));
const conflict = fs.readFileSync(root + "conflict.py", "utf8");
for (const match of conflict.matchAll(/(?:warn\(|"code":\s*)["']([\w]+)["']/g)) keys.add(match[1]);
for (const key of ["missingProfile","noCare","busyPerson","checkUnknown"]) keys.add(key);
for (const key of keys) {
  for (const language of [de,en]) assert.ok(typeof language[key] === "string" && language[key].trim(), "Missing translation: " + key);
}
for (const language of [de,en]) for (const [key,value] of Object.entries(language)) assert.ok(typeof value === "string" && value.trim(), "Empty translation: " + key);
console.log("Frontend translation parity and " + keys.size + " referenced keys verified");

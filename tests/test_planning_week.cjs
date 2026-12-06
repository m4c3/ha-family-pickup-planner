// Execute the actual frontend date helpers without a browser.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const source = fs.readFileSync("custom_components/family_pickup_planner/frontend/pickup-planner-card.js", "utf8");
const ctx = vm.createContext({Date});
vm.runInContext(source.slice(0, source.indexOf("const strings =")) + "\nthis.helpers = {monday, planningWeek};", ctx);
const {monday, planningWeek} = ctx.helpers;
for (const [day, expected] of [
 ["2026-12-04", "2026-11-30"],
 ["2026-12-05", "2026-12-07"],
 ["2026-12-06", "2026-12-07"],
 ["2026-12-07", "2026-12-07"],
 ["2027-01-02", "2027-01-04"],
 ["2027-03-28", "2027-03-29"]
]) {
 assert.equal(planningWeek(new Date(day + "T12:00:00")), expected, day);
}
assert.equal(monday(new Date("2026-12-06T12:00:00")), "2026-11-30");
console.log("Planning week date regression tests passed");

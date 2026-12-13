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


// Exhaustive daily checks across leap years, year boundaries and DST.
for (let year = 2024; year <= 2032; year++) {
 for (let month = 0; month < 12; month++) {
  for (let day = 1; day <= new Date(year, month + 1, 0).getDate(); day++) {
   const input = new Date(year, month, day, 0, 5);
   const original = input.getTime();
   const weekday = input.getDay();
   const expected = new Date(year, month, day + (weekday === 0 ? 1 : weekday === 6 ? 2 : 1 - weekday), 12);
   const iso = d => [d.getFullYear(), String(d.getMonth()+1).padStart(2,"0"), String(d.getDate()).padStart(2,"0")].join("-");
   assert.equal(planningWeek(input), iso(expected), iso(input));
   assert.equal(input.getTime(), original, "input date mutated");
   assert.equal(monday(input), iso(new Date(year, month, day - ((weekday+6)%7), 12)));
  }
 }
}
console.log("Exhaustive planning week checks passed");

// Exercise the actual dayCard rendering with lightweight DOM stubs.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const source = fs.readFileSync("custom_components/family_pickup_planner/frontend/pickup-planner-card.js", "utf8");
const ctx = vm.createContext({HTMLElement: class {}, customElements:{get:()=>true}, window:{}, Date, Map, Set});
vm.runInContext(source + "\nthis.Card = FamilyPickupPlannerCard;", ctx);
const node = (tag,text,cls) => ({tag,text,cls,children:[],append(...items){this.children.push(...items)},get childElementCount(){return this.children.length},classList:{add(){}},setAttribute(){}});
const card = Object.create(ctx.Card.prototype);
Object.assign(card, {_hass:{language:"de",user:{is_admin:false}},_data:{children:[{id:"c",name:"Child"}]},_checks:{},_split:new Set(),node,avatar:()=>node("avatar"),btn:(label,fn)=>({...node("button",label),fn}),picker:()=>node("picker"),actionMenu:(label,actions)=>({...node("menu",label),actions}),t:key=>({regularTime:"Regulär",travelOverride:"Individuelle Fahrtzeit"}[key]||key)});
const day = {date:"2026-12-17",holidays:[],children:[{child_id:"c",status:"pickup",caregiver_id:"p",actual_time:"16:15",regular_time:"16:30",differs_from_profile:true,intentional_override:true}]};
function flatten(n){return [n,...n.children.flatMap(flatten)]}
let nodes=flatten(card.dayCard(day));
const times=nodes.find(n=>n.cls==="pickup-times");
assert.equal(times.children[0].text,"16:15");
assert.equal(times.children[0].tag,"button");
assert.equal(times.children[1].text,"Regulär: 16:30");
assert.ok(nodes.find(n=>n.tag==="menu").actions.some(a=>a[0]==="Individuelle Fahrtzeit"));
assert.ok(!nodes.some(n=>n.text?.startsWith("Individuelle Abholzeit")));
day.children[0].actual_time="16:30";
day.children[0].differs_from_profile=false;
nodes=flatten(card.dayCard(day));
assert.ok(!nodes.some(n=>n.cls==="regular-time"));
console.log("Pickup time display tests passed");

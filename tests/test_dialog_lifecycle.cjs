// Test the shared dialog lifecycle without requiring a browser.
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const ctx=vm.createContext({HTMLElement:class{},customElements:{get:()=>true},window:{}});
vm.runInContext(fs.readFileSync("custom_components/family_pickup_planner/frontend/pickup-planner-card.js","utf8")+"\nthis.Card=FamilyPickupPlannerCard;",ctx);
function node(tag,text,cls){
 return {tag,text,cls,children:[],events:{},open:false,append(...items){this.children.push(...items)},setAttribute(){},addEventListener(key,fn){this.events[key]=fn},showModal(){this.open=true},close(){this.open=false},remove(){this.removed=true}};
}
(async()=>{
 const card=Object.create(ctx.Card.prototype);
 Object.assign(card,{node,t:k=>k,shadowRoot:node("root")});
 let complete;
 const first=card.openDialog("Title",(d,head,finish)=>{d.append(head);complete=finish});
 assert.equal(await card.openDialog("Another",()=>{}),null);
 complete(0);assert.equal(await first,0);assert.equal(card._dialogCancel,null);
 const second=card.openDialog("Cancel",(d,head)=>d.append(head));
 complete(1);assert.equal(typeof card._dialogCancel,"function");
 card._dialogCancel();assert.equal(await second,null);
 const third=card.openDialog("Escape",(d,head)=>d.append(head));
 card.shadowRoot.children.at(-1).events.cancel({preventDefault(){}});
 assert.equal(await third,null);
 const failed=card.openDialog("Failure",()=>{throw Error("test")});
 assert.equal(await failed,null);assert.equal(card._dialogCancel,null);
 console.log("Dialog lifecycle tests passed");
})().catch(err=>{console.error(err);process.exitCode=1});

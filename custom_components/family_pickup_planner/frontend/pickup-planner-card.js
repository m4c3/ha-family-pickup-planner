// Native Lovelace card, no external dependencies.
const DOMAIN = "family_pickup_planner";
const dayISO = d => [d.getFullYear(), String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-");
function monday(value = new Date()) {
  const d = new Date(value); d.setHours(12,0,0,0);
  d.setDate(d.getDate()-((d.getDay()+6)%7)); return dayISO(d);
}
const shift = (s,n) => {const d=new Date(s+"T12:00:00");d.setDate(d.getDate()+n);return dayISO(d)};
const strings = {
 de:{missingProfile:"Keine Abholzeiten hinterlegt",adopt:"Vorhandenen Termin übernehmen",adoptConfirm:"Diesen vorhandenen Abholtermin übernehmen?",incompatible_assignments:"Gleiche Abholzeit erfordert dieselbe Abholperson",title:"Abholplanung",today:"Diese Woche",copy:"Vorwoche übernehmen",reload:"Aktualisieren",open:"Offen",absence:"Keine Betreuung",split:"Getrennte Abholung",shared:"Gemeinsame Abholung",loading:"Kalender werden geladen…",saving:"Speichern…",saved:"Gespeichert",error:"Fehler",uncertain:"Speicherung nicht vollständig bestätigt. Kalenderstand prüfen.",confirm:"Vorwoche übernehmen? Bestehende Abholungen können ersetzt werden.",unknown:"Kalenderstand unklar",holiday:"Feiertag",noCare:"Keine reguläre Betreuung",different:"Abweichende Abholzeit",time:"Abholzeit",cancel:"Abbrechen",apply:"Speichern",remove:"Betreuungsausfall aufheben",absenceConfirm:"Vorhandenen Abholtermin durch Betreuungsausfall ersetzen?",reason:"Grund für Betreuungsausfall",notChecked:"Keine Verfügbarkeitsprüfung",conflict:"Zeitlicher Konflikt",checkUnknown:"Verfügbarkeit unklar",clear:"Kein Konflikt erkannt",skipped:"Einige Zuweisungen wurden nicht übernommen.",range:"Betreuungsausfall",from:"Von",to:"Bis",note:"Notiz",settings:"Einstellungen über Geräte & Dienste",work_overlap:"Arbeitszeit überschneidet sich",travel_conflict:"Fahrtzeit reicht nicht",appointment_overlap:"Belegter Termin",appointment_travel_conflict:"Fahrtzeit nach Termin reicht nicht",travel_unknown:"Fahrtzeit unbekannt",work_availability_unknown:"Arbeitszeit unbekannt",calendar_unavailable:"Kalender nicht verfügbar",all_day_busy:"Ganztägig belegt",all_day_availability_unknown:"Ganztägiger Termin: Belegt-Status unbekannt"},
 en:{missingProfile:"Pickup schedule not configured",adopt:"Adopt existing pickup",adoptConfirm:"Adopt this existing pickup event?",incompatible_assignments:"Equal pickup times require the same caregiver",title:"Pickup planner",today:"This week",copy:"Copy previous week",reload:"Refresh",open:"Unassigned",absence:"No care",split:"Separate pickups",shared:"Shared pickup",loading:"Loading calendars…",saving:"Saving…",saved:"Saved",error:"Error",uncertain:"Save not fully verified. Check calendars.",confirm:"Copy previous week? Existing assignments may be replaced.",unknown:"Calendar state unclear",holiday:"Holiday",noCare:"No regular care",different:"Pickup time differs",time:"Pickup time",cancel:"Cancel",apply:"Save",remove:"Remove absence",absenceConfirm:"Replace existing pickup with absence?",reason:"Reason for absence",notChecked:"Availability not checked",conflict:"Scheduling conflict",checkUnknown:"Availability unknown",clear:"No conflict detected",skipped:"Some assignments were skipped.",range:"Childcare absence",from:"From",to:"To",note:"Note",settings:"Settings in Devices & services",work_overlap:"Work overlaps pickup",travel_conflict:"Insufficient travel time",appointment_overlap:"Busy appointment",appointment_travel_conflict:"Insufficient travel after appointment",travel_unknown:"Travel time unknown",work_availability_unknown:"Work schedule unknown",calendar_unavailable:"Calendar unavailable",all_day_busy:"Busy all day",all_day_availability_unknown:"All-day event availability unknown"}
};
class FamilyPickupPlannerCard extends HTMLElement {
 constructor(){super();this.attachShadow({mode:"open"});this._week=monday();this._split=new Set();this._seq=0;this._busy=false;this._notice="";this._checks={};}
 static getStubConfig(){return {}}
 static getConfigElement(){return document.createElement("family-pickup-planner-card-editor")}
 setConfig(config){this._config={...config};this._entryId=config.entry_id||null;this._data=null;this._seq++;if(this._hass&&this.isConnected)this.load();}
 set hass(value){const first=!this._hass;this._hass=value;if(first&&this._config&&this.isConnected)this.load();}
 connectedCallback(){if(this._config&&this._hass&&!this._data&&!this._busy)this.load();this._refreshTimer=setInterval(()=>{if(this.isConnected&&!this._busy&&this._data&&!this.shadowRoot.querySelector("dialog[open]"))this.load(true)},60000);}
 disconnectedCallback(){clearInterval(this._refreshTimer);this._seq++;this._busy=false;}
 getCardSize(){return 6}
 getGridOptions(){return {columns:"full"};}
 t(key){const lang=(this._hass?.language||"en").startsWith("de")?"de":"en";return strings[lang][key]||key}
 rpc(action,payload={}){return this._hass.callWS({type:DOMAIN+"/"+action,entry_id:this._entryId,...payload})}
 node(tag,text,cls){const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n}
 btn(label,fn,disabled=false){const b=this.node("button",label);b.type="button";b.disabled=disabled||this._busy;b.addEventListener("click",fn);return b}
 async load(preserve=false){const seq=++this._seq;this._busy=true;this._checks={};if(!preserve)this._notice="";this.render();
  try{if(!this._entryId){const ids=await this._hass.callWS({type:DOMAIN+"/discover"});if(seq!==this._seq)return;if(ids.length!==1)throw Error("No unique accessible planner configured");this._entryId=ids[0];}const data=await this.rpc("week",{monday:this._week});if(seq!==this._seq)return;this._data=data;this._loadedWeek=this._week;}
  catch(e){if(seq!==this._seq)return;this._data=null;this._notice=this.t("error")+": "+(this.t(e.code||e.message||""));}
  finally{if(seq===this._seq){this._busy=false;this.render();}}
  if(seq===this._seq&&this._data)this.checkAll(seq);
 }
 async checkAll(seq){const data=this._data;for(const day of data.days){for(const row of day.children){if(!row.caregiver_id||row.status!=="pickup"||day.holidays.length)continue;
   try{const result=await this.rpc("conflicts",{date:day.date,child_id:row.child_id,caregiver_id:row.caregiver_id,time:row.actual_time||row.regular_time});if(seq!==this._seq)return;this._checks[day.date+row.child_id]=result;}
   catch(e){if(seq!==this._seq)return;this._checks[day.date+row.child_id]={status:"unknown",warnings:[]};}
  }}if(seq===this._seq)this.render();}
 async write(action,payload){if(this._busy)return;this._seq++;this._busy=true;this._notice=this.t("saving");this.render();
  try{const result=await this.rpc(action,{revision:this._data.revision,...payload});const rows=result.results||[];this._notice=rows.some(x=>x.status!=="verified")?this.t("uncertain"):result.skipped?.length?this.t("skipped"):this.t("saved");}
  catch(e){this._notice=this.t("error")+": "+(e.message||e.code||"")+" — "+this.t("uncertain");}
  finally{this._busy=false;await this.load(true);}
 }
 navigate(s){this._week=s;this._data=null;this._split.clear();this._forceShared=null;this.load();}
 assign(day,rows,person,time){return this.write("assign",{date:day.date,assignments:rows.map(r=>({child_id:r.child_id,caregiver_id:person,expected:r.fingerprint,...(person?{time:time||r.actual_time||r.regular_time}:{})}))})}
 avatar(person){const a=this.node("span",person.name.trim().split(/\s+/).slice(0,2).map(s=>s[0]).join("").toUpperCase(),"avatar");
  if(/^#[0-9a-f]{6}$/i.test(person.color||""))a.style.background=person.color;
  const src=this._hass.states[person.person_entity]?.attributes?.entity_picture;
  // Only existing HA-hosted person pictures; never fetch an external URL.
  if(typeof src==="string"&&src.startsWith("/")&&!src.startsWith("//")&&!src.includes("\\")){const im=this.node("img");im.src=src;im.alt="";im.addEventListener("load",()=>{a.textContent="";a.append(im)},{once:true});}
  return a;}
 picker(day,rows){const g=this.node("div",null,"people");for(const p of this._data.caregivers){const b=this.btn("",()=>this.assign(day,rows,p.id));b.append(this.avatar(p),this.node("span",p.name));const selected=rows.every(r=>r.caregiver_id===p.id);b.setAttribute("aria-pressed",String(selected));if(selected){b.classList.add("selected");if(/^#[0-9a-f]{6}$/i.test(p.color||""))b.style.borderColor=p.color;}g.append(b);}
  const open=this.btn(this.t("open"),()=>this.assign(day,rows,null));open.classList.add("open");g.append(open);return g;}
 async absence(day,row,remove=false){if(remove){if(!window.confirm(this.t("remove")))return;}else if(!window.confirm(this.t("absenceConfirm")))return;
  const reason=remove?null:window.prompt(this.t("reason"),this.t("absence"));if(!remove&&!reason?.trim())return;
  return this.write("absence",{from:day.date,to:day.date,confirmed:true,reason,targets:[{child_id:row.child_id,date:day.date,expected:row.fingerprint}]});}
 async range(){const from=window.prompt(this.t("from"),this._week);if(!from)return;const to=window.prompt(this.t("to"),shift(this._week,4));if(!to)return;
  if(!/^\d{4}-\d{2}-\d{2}$/.test(from)||!/^\d{4}-\d{2}-\d{2}$/.test(to)||from>to||monday(new Date(from+"T12:00:00"))>monday(new Date(to+"T12:00:00"))){return;}
  const selected=this._data.children.filter(c=>window.confirm(c.name+" — "+this.t("range"))).map(c=>c.id);if(!selected.length)return;
  const reason=window.prompt(this.t("reason"),this.t("absence"));if(!reason?.trim())return;const note=window.prompt(this.t("note"),"")||"";
  if(!window.confirm(this.t("absenceConfirm")))return;this._busy=true;this.render();
  try{const targets=[];let w=monday(new Date(from+"T12:00:00")),count=0;
   while(w<=to){if(++count>53)throw Error("Maximum 53 weeks");const data=await this.rpc("week",{monday:w});if(data.revision!==this._data.revision)throw Error("stale_settings");
    for(const d of data.days)if(d.date>=from&&d.date<=to&&!d.holidays.length)for(const r of d.children)if(selected.includes(r.child_id)){if(!["open","pickup","absence"].includes(r.status))throw Error(this.t("unknown"));targets.push({child_id:r.child_id,date:d.date,expected:r.fingerprint});}w=shift(w,7);}
   this._busy=false;if(targets.length)await this.write("absence",{from,to,reason,note,confirmed:true,targets});else this.render();
  }catch(e){this._busy=false;this._notice=this.t("error")+": "+e.message;this.render();}}
 dayCard(day){const box=this.node("section",null,"day");const lang=this._hass.language||"en";box.append(this.node("h3",new Date(day.date+"T12:00:00").toLocaleDateString(lang,{weekday:"long",day:"numeric",month:"numeric"})));
  if(day.holidays.length){box.append(this.node("p",day.holidays.join(", ")));return box;}
  const eligible=[];for(const row of day.children){const child=this._data.children.find(c=>c.id===row.child_id);const line=this.node("div",null,"child");line.append(this.avatar(child),this.node("strong",child.name));const time=row.actual_time||row.regular_time;
   line.append(this.node("span",row.status==="absence"?this.t("absence"):time||this.t(row.profile_configured===false?"missingProfile":"noCare"),"time"));box.append(line);
   if(row.status==="unrecognized"||row.status==="unavailable"){box.append(this.node("p",this.t("unknown"),"warning"));if(row.legacy&&this._data.caregivers.some(p=>row.legacy.summary===p.name+" holt ab")){box.append(this.node("p",row.legacy.summary));box.append(this.btn(this.t("adopt"),()=>{if(window.confirm(this.t("adoptConfirm")))this.write("adopt",{date:day.date,child_id:row.child_id,uid:row.legacy.uid,expected:row.legacy.fingerprint,confirmed:true})}));}continue;}
   if(row.status==="absence"){box.append(this.btn(this.t("remove"),()=>this.absence(day,row,true)));continue;}
   if(row.differs_from_profile)box.append(this.node("p",this.t("different")+": "+(row.regular_time||"—"),"warning"));
   if(time)eligible.push(row);
   const actions=this.node("div",null,"actions");actions.append(this.btn(this.t("absence"),()=>this.absence(day,row)));
   if(row.status==="pickup"&&row.caregiver_id)actions.append(this.btn(this.t("time"),()=>{const v=window.prompt(this.t("time"),time);if(v&&/^([01]\d|2[0-3]):[0-5]\d$/.test(v))this.assign(day,[row],row.caregiver_id,v)}));box.append(actions);
   const check=this._checks[day.date+row.child_id];if(check){const msg=this.node("div",null,check.status==="conflict"||check.status==="unknown"?"warning":"muted");msg.append(this.node("strong",this.t({conflict:"conflict",unknown:"checkUnknown",clear:"clear",not_configured:"notChecked"}[check.status]||"checkUnknown")));
    for(const w of check.warnings||[])msg.append(this.node("div",this.t(w.code)+(w.arrival?" · "+new Date(w.arrival).toLocaleTimeString(lang,{hour:"2-digit",minute:"2-digit",timeZone:this._hass.config.time_zone}):"")));box.append(msg);}
  }
  if(!eligible.length)return box;
  const different=new Set(eligible.map(r=>r.actual_time||r.regular_time)).size>1;
  const mixed=new Set(eligible.map(r=>r.caregiver_id||null)).size>1;
  const separate=different&&this._forceShared!==day.date&&(this._split.has(day.date)||mixed);
  if(different){const toggle=this.btn(separate?this.t("shared"):this.t("split"),()=>{if(separate){this._split.delete(day.date);this._forceShared=day.date;}else{this._split.add(day.date);this._forceShared=null;}this.render()});box.append(toggle);}
  if(separate&&this._forceShared!==day.date){const groups=new Map();for(const r of eligible){const k=r.actual_time||r.regular_time;if(!groups.has(k))groups.set(k,[]);groups.get(k).push(r);}for(const [time,rows] of groups){box.append(this.node("p",time+" · "+rows.map(r=>this._data.children.find(c=>c.id===r.child_id).name).join(", ")));box.append(this.picker(day,rows));}}
  else box.append(this.picker(day,eligible));return box;}
 render(){if(!this.shadowRoot)return;const css=this.node("style");css.textContent=`
 :host{display:block;min-width:0;container-type:inline-size} ha-card{padding:16px;color:var(--primary-text-color)} h2,h3,p{margin:0 0 8px}.heading{display:flex;align-items:center;gap:10px}.heading img{width:32px;height:32px;object-fit:contain;flex-shrink:0} .toolbar,.child,.actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px}.toolbar{justify-content:space-between}.days{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px}.day{border:1px solid var(--divider-color);border-radius:12px;padding:12px;min-width:0}.child strong{flex:1}.time{font-variant-numeric:tabular-nums}.people{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin:8px 0}.people button{display:flex;align-items:center;gap:5px;flex-wrap:wrap;justify-content:center;overflow-wrap:anywhere;min-width:0}.open{grid-column:1/-1}button{font:inherit;color:inherit;background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:8px;min-height:36px;cursor:pointer}button:disabled{opacity:.45;cursor:default}button.selected{border:2px solid var(--primary-color);background:var(--secondary-background-color)}.avatar{width:28px;height:28px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;background:var(--secondary-background-color);overflow:hidden;flex-shrink:0;font-size:12px}.avatar img{width:100%;height:100%;object-fit:cover}.warning{border-left:3px solid var(--warning-color,#d97706);padding:6px;margin:8px 0;font-size:12px}.muted{color:var(--secondary-text-color);font-size:12px;margin:8px 0}.actions button{font-size:11px;padding:4px;min-height:26px}@container (max-width: 760px){.days{grid-template-columns:repeat(2,minmax(0,1fr))}}@container (max-width: 480px){.days{grid-template-columns:1fr}}
 `;const card=this.node("ha-card");const heading=this.node("h2",null,"heading");const logo=this.node("img");logo.src="/family_pickup_planner/icon.png";logo.alt="";logo.width=32;logo.height=32;logo.addEventListener("error",()=>logo.remove(),{once:true});heading.append(logo,this.node("span",this.t("title")));card.append(heading);const top=this.node("div",null,"toolbar");top.append(this.btn("‹",()=>this.navigate(shift(this._week,-7))),this.node("strong",this._week+" – "+shift(this._week,4)),this.btn("›",()=>this.navigate(shift(this._week,7))));card.append(top);
 const controls=this.node("div",null,"toolbar");controls.append(this.btn(this.t("today"),()=>this.navigate(monday())),this.btn(this.t("reload"),()=>this.load()),this.btn(this.t("copy"),()=>{if(window.confirm(this.t("confirm")))this.write("copy_week",{monday:this._week,confirmed:true,targets:this._data.days.flatMap(d=>d.children.map(r=>({date:d.date,child_id:r.child_id,expected:r.fingerprint})))})},!this._data),this.btn(this.t("range"),()=>this.range(),!this._data));card.append(controls);
 if(this._notice)card.append(this.node("p",this._notice,"muted"));if(this._busy)card.append(this.node("p",this.t("loading")));
 if(this._data&&this._loadedWeek===this._week){const days=this.node("div",null,"days");for(const day of this._data.days)days.append(this.dayCard(day));card.append(days);}
 card.append(this.node("p",this.t("settings"),"muted"));this.shadowRoot.replaceChildren(css,card);}
}
class FamilyPickupPlannerCardEditor extends HTMLElement {
 setConfig(config){this._config={...config};this.render();}
 set hass(value){this._hass=value;if(!this.firstChild)this.render();}
 render(){this.replaceChildren();const info=document.createElement("p");info.textContent="Family Pickup Planner — "+((this._hass?.language||"").startsWith("de")?"Integration wird automatisch erkannt. Weitere Einstellungen unter Geräte & Dienste.":"Integration is discovered automatically. Configure it in Devices & services.");this.append(info);}
}
if(!customElements.get("family-pickup-planner-card-editor"))customElements.define("family-pickup-planner-card-editor",FamilyPickupPlannerCardEditor);
if(!customElements.get("family-pickup-planner-card"))customElements.define("family-pickup-planner-card",FamilyPickupPlannerCard);
window.customCards=window.customCards||[];
window.customCards.push({type:"family-pickup-planner-card",name:"Family Pickup Planner",description:"Calendar-based childcare pickup planning"});

// Native Lovelace card, no external dependencies.
const DOMAIN = "family_pickup_planner";
const dayISO = d => [d.getFullYear(), String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-");
function monday(value = new Date()) {
  const d = new Date(value); d.setHours(12,0,0,0);
  d.setDate(d.getDate()-((d.getDay()+6)%7)); return dayISO(d);
}
// The planning week advances on Saturday; date-range calculations still use monday().
function planningWeek(value = new Date()) {
  const d = new Date(value);
  return shift(monday(d), d.getDay() === 0 || d.getDay() === 6 ? 7 : 0);
}
const shift = (s,n) => {const d=new Date(s+"T12:00:00");d.setDate(d.getDate()+n);return dayISO(d)};
function isoWeek(s){const d=new Date(s+"T12:00:00Z");d.setUTCDate(d.getUTCDate()+3);const first=new Date(Date.UTC(d.getUTCFullYear(),0,1));return Math.ceil(((d-first)/86400000+1)/7);}
const strings = {
 de:{travelOverride:"Individuelle Fahrtzeit",travelMinutes:"Fahrtzeit in Minuten (leer = automatisch)",absenceOverview:"Zukünftige Betreuungsausfälle",noneFound:"Keine Einträge",regularTime:"Regulär",starting:"Abholplanung wird verbunden…",connectionFailed:"Abholplanung nicht erreichbar. Verbindung wird automatisch erneut versucht.",busyPerson:"Keine Zeit",availablePerson:"Verfügbar",pendingCheck:"Prüfung läuft",useRegular:"Reguläre Abholzeit übernehmen",copyTitle:"Vorwoche übernehmen",copyText:"Die Abholzuordnungen dieser Woche werden durch die Vorwoche ersetzt. Betreuungsausfälle und Feiertage bleiben erhalten. Es gelten die regulären Abholzeiten der Zielwoche. Nicht kompatible Zuordnungen werden übersprungen.",takeOver:"Übernehmen",record:"Eintragen",close:"Schließen",optionalNote:"Notiz (optional)",partial:"Teilweise zugewiesen",weekLabel:"KW",more:"Weitere Aktionen",optionalReason:"Grund (optional)",none:"Kein Grund",absenceTitle:"Betreuungsausfall erfassen",absenceNew:"Betreuungsausfall eintragen",selectChild:"Mindestens ein Kind auswählen",invalidRange:"Ungültiger Zeitraum (maximal 366 Tage)",illness:"Krankheit",vacation:"Urlaub",closure:"Schließzeit",other:"Sonstiges",missingProfile:"Keine Abholzeiten hinterlegt",incompatible_assignments:"Gleiche Abholzeit erfordert dieselbe Abholperson",title:"Abholplanung",today:"Diese Woche",nextPlanningWeek:"Nächste Woche",copy:"Vorwoche übernehmen",reload:"Aktualisieren",open:"Offen",absence:"Entfällt",split:"Getrennte Abholung",shared:"Gemeinsame Abholung",loading:"Abholplanung wird geladen…",saving:"Speichern…",saved:"Gespeichert",error:"Fehler",uncertain:"Speicherung nicht vollständig bestätigt. Planung erneut laden.",confirm:"Vorwoche übernehmen? Bestehende Abholungen können ersetzt werden.",unknown:"Planungsstand unklar",holiday:"Feiertag",noCare:"Keine reguläre Betreuung",different:"Abweichende Abholzeit",time:"Abholzeit",cancel:"Abbrechen",apply:"Speichern",remove:"Betreuungsausfall aufheben",absenceConfirm:"Vorhandenen Abholtermin durch Betreuungsausfall ersetzen?",reason:"Grund für Betreuungsausfall",notChecked:"Keine Verfügbarkeitsprüfung",conflict:"Zeitlicher Konflikt",checkUnknown:"Verfügbarkeit unklar",clear:"Kein Konflikt erkannt",skipped:"Einige Zuweisungen wurden nicht übernommen.",range:"Betreuungsausfall",from:"Von",to:"Bis",note:"Notiz",settings:"Einstellungen über Geräte & Dienste",work_overlap:"Noch in der Arbeit",travel_conflict:"Fahrtzeit reicht nicht aus",appointment_overlap:"Überschneidender Kalendereintrag",appointment_travel_conflict:"Fahrtzeit nach Termin reicht nicht",travel_unknown:"Fahrtzeit unbekannt",work_availability_unknown:"Arbeitszeit unbekannt",calendar_unavailable:"Kalender nicht erreichbar",all_day_busy:"Ganztägig belegt",all_day_availability_unknown:"Ganztägiger Termin: Belegt-Status unbekannt"},
 en:{travelOverride:"Individual travel time",travelMinutes:"Travel minutes (blank = automatic)",absenceOverview:"Upcoming childcare absences",noneFound:"No entries",regularTime:"Regular",starting:"Connecting to pickup planner…",connectionFailed:"Pickup planner unavailable. Retrying automatically.",busyPerson:"Unavailable",availablePerson:"Available",pendingCheck:"Checking availability",useRegular:"Use regular pickup time",copyTitle:"Copy previous week",copyText:"This week’s assignments will be replaced by the previous week. Absences and holidays are preserved. The target week’s regular pickup times apply. Incompatible assignments are skipped.",takeOver:"Copy",record:"Record",close:"Close",optionalNote:"Note (optional)",partial:"Partially assigned",weekLabel:"Week",more:"More actions",optionalReason:"Reason (optional)",none:"No reason",absenceTitle:"Record childcare absence",absenceNew:"Record absence",selectChild:"Select at least one child",invalidRange:"Invalid date range (maximum 366 days)",illness:"Illness",vacation:"Vacation",closure:"Closure",other:"Other",missingProfile:"Pickup schedule not configured",incompatible_assignments:"Equal pickup times require the same caregiver",title:"Pickup planner",today:"This week",nextPlanningWeek:"Next week",copy:"Copy previous week",reload:"Refresh",open:"Unassigned",absence:"Cancelled",split:"Separate pickups",shared:"Shared pickup",loading:"Loading pickup plan…",saving:"Saving…",saved:"Saved",error:"Error",uncertain:"Save not fully verified. Reload the plan.",confirm:"Copy previous week? Existing assignments may be replaced.",unknown:"Planning state unclear",holiday:"Holiday",noCare:"No regular care",different:"Pickup time differs",time:"Pickup time",cancel:"Cancel",apply:"Save",remove:"Remove absence",absenceConfirm:"Replace existing pickup with absence?",reason:"Reason for absence",notChecked:"Availability not checked",conflict:"Scheduling conflict",checkUnknown:"Availability unknown",clear:"No conflict detected",skipped:"Some assignments were skipped.",range:"Childcare absence",from:"From",to:"To",note:"Note",settings:"Settings in Devices & services",work_overlap:"Work overlaps pickup",travel_conflict:"Insufficient travel time",appointment_overlap:"Overlapping calendar event",appointment_travel_conflict:"Insufficient travel after appointment",travel_unknown:"Travel time unknown",work_availability_unknown:"Work schedule unknown",calendar_unavailable:"Calendar unavailable",all_day_busy:"Busy all day",all_day_availability_unknown:"All-day event availability unknown"}
};
class FamilyPickupPlannerCard extends HTMLElement {
 constructor(){super();this.attachShadow({mode:"open"});this._week=planningWeek();this._followDefaultWeek=true;this._split=new Set();this._seq=0;this._busy=false;this._notice="";this._checks={};this._availability={};this._retryCount=0;}
 static getStubConfig(){return {show_title:false,show_logo:true,show_conflict_reasons:true}}
 static getConfigElement(){return document.createElement("family-pickup-planner-card-editor")}
 setConfig(config){this._config={...config};this._entryId=config.entry_id||null;this._data=null;this._availability={};this._retryCount=0;clearTimeout(this._retryTimer);this._seq++;if(this._hass&&this.isConnected)this.load();}
 set hass(value){const first=!this._hass;this._hass=value;if(first&&this._config&&this.isConnected)this.load();}
 connectedCallback(){
  if(this._followDefaultWeek&&this._week!==planningWeek()){this._week=planningWeek();this._data=null;this._checks={};this._availability={};}
  if(this._config&&this._hass&&!this._data&&!this._busy)this.load();
  this._refreshTimer=setInterval(()=>{
   if(!this.isConnected||this._busy||this._refreshing||this._dialogCancel||this.shadowRoot.querySelector("dialog[open]"))return;
   if(this._followDefaultWeek&&this._week!==planningWeek())this.navigate(planningWeek(),true);
   else if(this._data)this.load(true,true);
  },60000);
 }
 disconnectedCallback(){clearInterval(this._refreshTimer);clearTimeout(this._retryTimer);clearTimeout(this._noticeTimer);this._seq++;this._busy=false;this._refreshing=false;this._dialogCancel?.();}
 getCardSize(){return 6}
 getGridOptions(){return {columns:"full"};}
 t(key){const lang=(this._hass?.language||"en").startsWith("de")?"de":"en";return strings[lang][key]||key}
 rpc(action,payload={}){return this._hass.callWS({type:DOMAIN+"/"+action,entry_id:this._entryId,...payload})}
 node(tag,text,cls){const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n}
 btn(label,fn,disabled=false){const b=this.node("button",label);b.type="button";b.disabled=disabled||this._busy; if(this._busy&&this._pendingDay&&this._renderDay&&this._pendingDay!==this._renderDay)b.classList.add("quiet-disabled");b.addEventListener("click",fn);return b}
 async load(preserve=false,background=false){
  if(background&&(this._busy||this._refreshing||this._dialogCancel))return;
  clearTimeout(this._retryTimer);const seq=++this._seq,week=this._week;this._refreshing=true;
  if(!background){this._busy=true;if(!preserve)this._notice="";this.render();}
  try{
   if(!this._entryId){const ids=await this._hass.callWS({type:DOMAIN+"/discover"});if(seq!==this._seq)return;if(ids.length!==1)throw Error("No unique accessible planner configured");this._entryId=ids[0];}
   const data=await this.rpc("week",{monday:week});
   if(seq!==this._seq)return;
   if(this._dialogCancel&&background)return;
   const previous=this._data,checks={};
   if(previous&&this._loadedWeek===week&&previous.revision===data.revision){
    for(const day of data.days)for(const row of day.children){
     const old=previous.days.find(d=>d.date===day.date)?.children.find(r=>r.child_id===row.child_id);
     const key=day.date+row.child_id;
     if(old&&old.fingerprint===row.fingerprint&&old.caregiver_id===row.caregiver_id&&old.actual_time===row.actual_time&&this._checks[key])checks[key]=this._checks[key];
    }
   }
   if(!previous||this._loadedWeek!==week||previous.revision!==data.revision)this._availability={};
   this._checks=checks;this._data=data;this._loadedWeek=week;this._retryCount=0;
   if(this._refreshError){this._refreshError=false;if(!this._writeError)this._notice="";}
  }catch(e){
   if(seq!==this._seq)return;
   this._data=null;this._checks={};this._availability={};this._refreshError=true;
   const code=e.code||e.message||"";
   this._retryCount++;
   const transient=["unknown_command","planner_unavailable","calendar_unavailable","read_failed","connection_lost","disconnected"].some(x=>String(code).includes(x));
   if(transient&&this._retryCount<=12&&!this._writeError)this._notice=this.t("starting");
   else if(!this._writeError)this._notice=this.t("connectionFailed")+" ("+code+")";
   if(this.isConnected)this._retryTimer=setTimeout(()=>{if(this.isConnected&&!this._busy&&!this._refreshing&&!this._dialogCancel)this.load(true,true);},this._retryCount<=12?5000:60000);
  }finally{
   if(seq===this._seq){this._refreshing=false;this._busy=false;this._pendingDay=null;this.render();}
  }
  if(seq===this._seq&&this._data)this.checkAll(seq);
 }
 slotKey(day,time,person){return JSON.stringify([day,time,person]);}
 async checkAll(seq){
  const data=this._data,slots=new Map(),availability={},checks={};
  for(const day of data.days)if(!day.holidays.length)for(const row of day.children){
   if(!["open","pickup"].includes(row.status))continue;
   for(const time of new Set([row.actual_time,row.regular_time].filter(Boolean)))slots.set(JSON.stringify([day.date,time]),{date:day.date,time});
  }
  try{
   const result=await this.rpc("availability",{monday:this._week,revision:data.revision,slots:[...slots.values()]});
   for(const r of result.results)availability[this.slotKey(r.date,r.time,r.caregiver_id)]=r;
  }catch(e){
   for(const slot of slots.values())for(const person of data.caregivers)availability[this.slotKey(slot.date,slot.time,person.id)]={status:"unknown",warnings:[]};
  }
  if(seq!==this._seq)return;
  for(const day of data.days)for(const row of day.children){
   if(row.status==="pickup"&&row.caregiver_id)checks[day.date+row.child_id]=availability[this.slotKey(day.date,row.actual_time||row.regular_time,row.caregiver_id)];
  }
  this._availability=availability;this._checks=checks;this.render();
 }
 availabilityFor(day,rows,person){
  const checks=rows.map(r=>this._availability[this.slotKey(day.date,r.actual_time||r.regular_time,person)]);
  const status=checks.some(c=>c?.status==="conflict")?"conflict":checks.some(c=>c?.status==="unknown")?"unknown":checks.some(c=>!c)?"pending":checks.some(c=>c.status==="not_configured")?"not_configured":"clear";
  const warnings=[...new Set(checks.flatMap(c=>(c?.warnings||[]).map(w=>this.t(w.code))))];
  return {status,warnings};
 }
 async write(action,payload){
  if(this._busy||!this._data)return;
  this._seq++;this._refreshing=false;this._busy=true;this._pendingDay=payload.date||(payload.from===payload.to?payload.from:null)||null;
  this._notice="";this._writeError=false;this.render();
  try{
   const result=await this.rpc(action,{revision:this._data.revision,...payload});const rows=result.results||[];
   if(rows.some(x=>x.status!=="verified"))this._notice=this.t("uncertain");
   else if(result.skipped?.length)this._notice=this.t("skipped");
   this._writeError=Boolean(this._notice);
  }catch(e){this._writeError=true;this._notice=this.t("error")+": "+(e.message||e.code||"")+" — "+this.t("uncertain");}
  finally{await this.load(true);}
 }
 navigate(s,followDefault=false){if(this._busy)return;this._followDefaultWeek=followDefault||s===planningWeek();this._week=s;this._data=null;this._checks={};this._availability={};this._retryCount=0;this._split.clear();this._forceShared=null;this.load();}
 assign(day,rows,person,time,override=false){return this.write("assign",{date:day.date,assignments:rows.map(r=>({child_id:r.child_id,caregiver_id:person,expected:r.fingerprint,...(person?{time:time||r.actual_time||r.regular_time,intentional_override:time?override:!!r.intentional_override}:{})}))})}
 avatar(person){const a=this.node("span",person.name.trim().split(/\s+/).slice(0,2).map(s=>s[0]).join("").toUpperCase(),"avatar");
  if(/^#[0-9a-f]{6}$/i.test(person.color||""))a.style.background=person.color;
  const src=this._hass.states[person.person_entity]?.attributes?.entity_picture;
  // Only existing HA-hosted person pictures; never fetch an external URL.
  if(typeof src==="string"&&src.startsWith("/")&&!src.startsWith("//")&&!src.includes("\\")){const im=this.node("img");im.src=src;im.alt="";im.addEventListener("load",()=>{a.textContent="";a.append(im)},{once:true});}
  return a;}
 picker(day,rows){
  const g=this.node("div",null,"people");
  for(const p of this._data.caregivers){
   const b=this.btn("",()=>this.assign(day,rows,p.id)),state=this.availabilityFor(day,rows,p.id);
   b.append(this.avatar(p),this.node("span",p.name,"person-name"));
   const selected=rows.every(r=>r.caregiver_id===p.id),partial=!selected&&rows.some(r=>r.caregiver_id===p.id);
   b.setAttribute("aria-pressed",selected?"true":partial?"mixed":"false");
   const label=this.t({clear:"availablePerson",conflict:"busyPerson",unknown:"checkUnknown",not_configured:"notChecked",pending:"pendingCheck"}[state.status]);
   const icon=this.node("span",{clear:"",conflict:"!",unknown:"?",not_configured:"",pending:"…"}[state.status],"availability-icon "+state.status);
   if(state.status==="clear"){
    const thumb=document.createElementNS("http://www.w3.org/2000/svg","svg");
    thumb.setAttribute("viewBox","0 0 24 24");thumb.setAttribute("aria-hidden","true");thumb.setAttribute("focusable","false");
    const path=document.createElementNS("http://www.w3.org/2000/svg","path");
    path.setAttribute("d","M7 10v10H3a1 1 0 0 1-1-1v-8a1 1 0 0 1 1-1h4zm2 0 4-7a2 2 0 0 1 2 2v4h5a2 2 0 0 1 2 2.4l-1.6 7A2 2 0 0 1 18.5 20H9z");path.setAttribute("fill","currentColor");thumb.append(path);icon.append(thumb);
   }
   icon.setAttribute("aria-hidden","true");if(state.status!=="not_configured")b.append(icon);
   b.title=[label,...state.warnings].join(" · ");b.setAttribute("aria-label",p.name+" · "+b.title+(partial?" · "+this.t("partial"):""));
   b.classList.add("availability-"+state.status);
   if(selected||partial){
    b.classList.add(selected?"selected":"partial");
    if(!["conflict","unknown"].includes(state.status)&&/^#[0-9a-f]{6}$/i.test(p.color||""))b.style.borderColor=p.color;
   }
   g.append(b);
  }
  const open=this.btn(this.t("open"),()=>this.assign(day,rows,null));open.classList.add("open");const isOpen=rows.every(r=>r.status==="open");open.setAttribute("aria-pressed",String(isOpen));if(isOpen)open.classList.add("selected");g.append(open);return g;
 }
 dialog(title,build,validate=()=>true,actionLabel=this.t("apply")){
  if(this._dialogCancel)return Promise.resolve(null);
  return new Promise(resolve=>{
   const d=this.node("dialog"),form=this.node("form"),body=this.node("div",null,"dialog-body");
   form.method="dialog";const heading=this.node("h2",title);heading.id="pickup-dialog-title";d.setAttribute("aria-labelledby",heading.id);
   const head=this.node("div",null,"dialog-heading"),close=this.node("button","×","dialog-close");close.type="button";close.setAttribute("aria-label",this.t("close"));head.append(heading,close);form.append(head,body);const read=build(body);const error=this.node("p",null,"warning");error.hidden=true;error.setAttribute("role","alert");form.append(error);
   const actions=this.node("div",null,"dialog-actions"),cancel=this.node("button",this.t("cancel")),ok=this.node("button",actionLabel,"primary");
   cancel.type="button";ok.type="submit";actions.append(cancel,ok);form.append(actions);d.append(form);
   const finish=value=>{this._dialogCancel=null;d.close();d.remove();resolve(value);};
   this._dialogCancel=()=>finish(null);cancel.onclick=()=>finish(null);close.onclick=()=>finish(null);d.addEventListener("cancel",e=>{e.preventDefault();finish(null)});
   form.addEventListener("submit",e=>{e.preventDefault();const value=read();const valid=validate(value);if(valid!==true){error.textContent=valid;error.hidden=false;return;}finish(value)});
   this.shadowRoot.append(d);try{d.showModal()}catch(e){finish(null)}
  });
 }
 confirm(message,description="",actionLabel=this.t("apply")){return this.dialog(message,body=>{if(description)body.append(this.node("p",description));return ()=>true;},()=>true,actionLabel)}
 field(body,label,type,value=""){const l=this.node("label",label),input=this.node("input");input.type=type;input.value=value;l.append(input);body.append(l);return input}
 absenceFields(body){const l=this.node("label",this.t("optionalReason")),reason=this.node("select");const blank=this.node("option",this.t("none"));blank.value="";reason.append(blank);for(const key of ["illness","vacation","closure","other"]){const opt=this.node("option",this.t(key));opt.value=this.t(key);reason.append(opt);}l.append(reason);body.append(l);const n=this.node("label",this.t("optionalNote")),note=this.node("textarea");note.maxLength=2000;n.append(note);body.append(n);return ()=>({reason:reason.value,note:note.value});}
 async absence(day,row,remove=false){
  let data={reason:null,note:""};
  if(remove){if(!await this.confirm(this.t("remove")))return;}
  else{data=await this.dialog(this.t("absenceTitle"),body=>{const child=this._data.children.find(c=>c.id===row.child_id),head=this.node("div",null,"dialog-person"),details=this.node("div");details.append(this.node("strong",child.name),this.node("p",new Date(day.date+"T12:00:00").toLocaleDateString(this._hass.language||"en",{dateStyle:"full"}),"muted"));head.append(this.avatar(child),details);body.append(head);const read=this.absenceFields(body);if(row.status==="pickup")body.append(this.node("p",this.t("absenceConfirm"),"dialog-info"));return read},()=>true,this.t("record"));if(!data)return;}
  return this.write("absence",{from:day.date,to:day.date,confirmed:true,...data,targets:[{child_id:row.child_id,date:day.date,expected:row.fingerprint}]});
 }
 async range(){
  const data=await this.dialog(this.t("absenceTitle"),body=>{
   const from=this.field(body,this.t("from"),"date",this._week),to=this.field(body,this.t("to"),"date",shift(this._week,4));const children=[];
   for(const c of this._data.children){const l=this.node("label",null,"check-label"),input=this.node("input");input.type="checkbox";input.checked=this._data.children.length===1;l.append(input,this.node("span",c.name));body.append(l);children.push([c.id,input]);}
   const read=this.absenceFields(body);body.append(this.node("p",this.t("absenceConfirm"),"muted"));return ()=>({from:from.value,to:to.value,selected:children.filter(x=>x[1].checked).map(x=>x[0]),...read()});
  },v=>!v.selected.length?this.t("selectChild"):!v.from||!v.to||v.from>v.to||(Date.parse(v.to)-Date.parse(v.from))/86400000>365?this.t("invalidRange"):true);
  if(!data)return;const {from,to,selected,reason,note}=data;this._busy=true;this.render();
  try{const targets=[];let w=monday(new Date(from+"T12:00:00")),count=0;
   while(w<=to){if(++count>54)throw Error(this.t("invalidRange"));const week=await this.rpc("week",{monday:w});if(week.revision!==this._data.revision)throw Error("stale_settings");
    for(const d of week.days)if(d.date>=from&&d.date<=to&&!d.holidays.length)for(const r of d.children)if(selected.includes(r.child_id)){if(!["open","pickup","absence"].includes(r.status))throw Error(this.t("unknown"));targets.push({child_id:r.child_id,date:d.date,expected:r.fingerprint});}w=shift(w,7);}
   this._busy=false;if(targets.length)await this.write("absence",{from,to,reason,note,confirmed:true,targets});else this.render();
  }catch(e){this._busy=false;this._notice=this.t("error")+": "+e.message;this.render();}
 }
 async editTime(day,row,time){const value=await this.dialog(this.t("time"),body=>{const input=this.field(body,this.t("time"),"time",time);input.required=true;input.step="60";return ()=>input.value;},v=>/^([01]\d|2[0-3]):[0-5]\d$/.test(v)||this.t("error"));if(value)this.assign(day,[row],row.caregiver_id,value,true);}
 async travelOverride(day){
  const value=await this.dialog(this.t("travelOverride"),body=>{
   const label=this.node("label",this.t("travelOverride")),person=this.node("select");
   for(const p of this._data.caregivers){const option=this.node("option",p.name);option.value=p.id;person.append(option);}
   label.append(person);body.append(label);
   const input=this.field(body,this.t("travelMinutes"),"number");input.min="0";input.max="1440";input.step="1";
   const fill=()=>{const row=day.children.find(r=>["open","pickup"].includes(r.status)&&(r.actual_time||r.regular_time));const result=row&&this._availability[this.slotKey(day.date,row.actual_time||row.regular_time,person.value)];input.value=result?.travel_override??"";};person.onchange=fill;fill();
   return ()=>({caregiver_id:person.value,minutes:input.value===""?null:Number(input.value)});
  },v=>v.minutes===null||(Number.isFinite(v.minutes)&&v.minutes>=0&&v.minutes<=1440)||this.t("error"));
  if(value)await this.write("travel_override",{date:day.date,...value});
 }
 async absenceOverview(){
  const today=dayISO(new Date()),end=shift(today,180),revision=this._data.revision;
  let result;try{result=await this.rpc("absence_overview",{from:today,to:end});}catch(e){this._notice=this.t("error")+": "+(e.code||e.message);this.render();return;}
  if(!this.isConnected||this._busy||this._data?.revision!==revision||result.revision!==revision)return;
  const chosen=await this.dialog(this.t("absenceOverview"),body=>{
   const select=this.node("select");for(const [i,r] of result.results.entries()){const child=this._data.children.find(c=>c.id===r.child_id);const opt=this.node("option",r.date+" · "+child?.name+" · "+r.summary);opt.value=String(i);select.append(opt);}
   if(result.unavailable.length)body.append(this.node("p",this.t("unknown"),"warning"));
   if(result.results.length)body.append(select);else body.append(this.node("p",this.t("noneFound")));
   return ()=>result.results[Number(select.value)]||null;
  },()=>true,this.t("remove"));
  if(chosen&&await this.confirm(this.t("remove"),chosen.date+" · "+chosen.summary,this.t("remove")))await this.write("absence",{from:chosen.date,to:chosen.date,reason:null,note:"",confirmed:true,targets:[{child_id:chosen.child_id,date:chosen.date,expected:chosen.fingerprint}]});
 }
 actionMenu(label,items,menuIcon=false){
  const button=this.btn("⋯",async()=>{
   if(this._dialogCancel||this._busy)return;
   const choice=await new Promise(resolve=>{
    const d=this.node("dialog"),heading=this.node("h2",label),head=this.node("div",null,"dialog-heading"),close=this.node("button","×","dialog-close"),body=this.node("div",null,"action-list");
    heading.id="pickup-action-title";d.setAttribute("aria-labelledby",heading.id);close.type="button";close.setAttribute("aria-label",this.t("close"));head.append(heading,close);d.append(head,body);
    const finish=value=>{this._dialogCancel=null;d.close();d.remove();resolve(value);};
    this._dialogCancel=()=>finish(null);close.onclick=()=>finish(null);d.addEventListener("cancel",e=>{e.preventDefault();finish(null)});
    for(const [i,item] of items.entries()){
     const action=this.node("button",null,"action-item");action.type="button";
     if(item[2]){const icon=document.createElement("ha-icon");icon.setAttribute("icon",item[2]);icon.setAttribute("aria-hidden","true");action.append(icon);}
     action.append(this.node("span",item[0]));const arrow=document.createElement("ha-icon");arrow.setAttribute("icon","mdi:chevron-right");arrow.setAttribute("aria-hidden","true");arrow.classList.add("action-arrow");action.append(arrow);
     action.onclick=()=>finish(i);body.append(action);
    }
    this.shadowRoot.append(d);try{d.showModal()}catch(e){finish(null)}
   });
   if(choice!==null)await items[choice]?.[1]();
  });
  if(menuIcon){button.textContent="";const icon=document.createElement("ha-icon");icon.setAttribute("icon","mdi:menu");icon.setAttribute("aria-hidden","true");button.append(icon);button.classList.add("week-menu");}button.classList.add("more");button.setAttribute("aria-label",label);button.title=label;return button;
 }
 dayCard(day){
  const box=this.node("section",null,"day"),lang=this._hass.language||"en";
  const header=this.node("div",null,"day-header");header.append(this.node("h3",new Date(day.date+"T12:00:00").toLocaleDateString(lang,{weekday:"short",day:"numeric",month:"numeric"})));box.append(header);
  const content=this.node("div",null,"day-content"),footer=this.node("div",null,"day-footer");box.append(content,footer);
  if(day.holidays.length){content.append(this.node("p",day.holidays.join(", "),"muted"));return box;}
  const eligible=[],actions=[],warnings=[],conflicts=new Map();
  for(const row of day.children){
   const child=this._data.children.find(c=>c.id===row.child_id),time=row.actual_time||row.regular_time;
   const line=this.node("div",null,"child"),name=this.node("strong",child.name);line.append(this.avatar(child),name);
   const item=this.node("div",null,"child-item");item.append(line);content.append(item);
   if(row.status==="unrecognized"||row.status==="unavailable"){
    item.append(this.node("p",this.t("unknown"),"warning"));
    continue;
   }
   if(row.status==="absence"){line.append(this.node("span",this.t("absence"),"muted"));actions.push([child.name+" · "+this.t("remove"),()=>this.absence(day,row,true)]);continue;}
   if(time){
    eligible.push(row);
    const times=this.node("div",null,"pickup-times");
    if(row.status==="pickup"&&row.caregiver_id){const edit=this.btn(time,()=>this.editTime(day,row,time));edit.classList.add("time-edit");edit.setAttribute("aria-label",child.name+" · "+this.t("time"));times.append(edit);}
    else times.append(this.node("span",time,"time"));
    if(row.differs_from_profile&&row.regular_time&&row.actual_time!==row.regular_time)times.append(this.node("span",this.t("regularTime")+": "+row.regular_time,"regular-time"));
    line.append(times);
    actions.push([child.name+" · "+this.t("absenceNew"),()=>this.absence(day,row)]);
   }else item.append(this.node("p",this.t(row.profile_configured===false?"missingProfile":"noCare"),"muted"));
   if(row.differs_from_profile&&row.regular_time&&row.caregiver_id)actions.push([child.name+" · "+this.t("useRegular")+" ("+row.regular_time+")",()=>this.assign(day,[row],row.caregiver_id,row.regular_time)]);
   if(row.status==="pickup"&&!row.caregiver_id)warnings.push(child.name+" · "+this.t("unknown"));
   const check=this._checks[day.date+row.child_id];
   if(check&&["conflict","unknown"].includes(check.status)){
    const person=this._data.caregivers.find(p=>p.id===row.caregiver_id),label=(person?.name||child.name)+" · "+this.t(check.status==="conflict"?"busyPerson":"checkUnknown");
    const key=JSON.stringify([row.caregiver_id,check.status]);if(!conflicts.has(key))conflicts.set(key,{label,status:check.status,reasons:new Map()});const group=conflicts.get(key);for(const w of check.warnings||[]){const reason=this.t(w.code)+(w.arrival?" · "+new Date(w.arrival).toLocaleTimeString(lang,{hour:"2-digit",minute:"2-digit",timeZone:this._hass.config.time_zone}):"");if(!group.reasons.has(reason))group.reasons.set(reason,[]);group.reasons.get(reason).push({name:child.name,time});}
   }
  }
  const status=this.node("div",null,"day-status");
  if(warnings.length||conflicts.size){for(const warning of [...new Set(warnings)])status.append(this.node("div",warning,"warning"));const differentTimes=new Set(eligible.map(r=>r.actual_time||r.regular_time)).size>1;for(const group of conflicts.values()){const block=this.node("div",null,"warning"+(group.status==="conflict"?" hard-warning":""));block.append(this.node("strong",group.label));if(this._config?.show_conflict_reasons!==false)for(const [reason,affected] of group.reasons){const prefix=differentTimes?affected.map(x=>x.name+", "+x.time).join(" / ")+" – ":"";block.append(this.node("div",prefix+reason));}status.append(block);}}
  else if(eligible.some(r=>r.status==="open")&&eligible.some(r=>r.status==="pickup"))status.append(this.node("span",this.t("partial"),"muted"));
  if(status.childElementCount)content.append(status);
  if(eligible.length){
   const different=new Set(eligible.map(r=>r.actual_time||r.regular_time)).size>1,mixed=new Set(eligible.map(r=>r.caregiver_id||null)).size>1;
   const separate=different&&this._forceShared!==day.date&&(this._split.has(day.date)||mixed);
   if(different)actions.unshift([separate?this.t("shared"):this.t("split"),()=>{if(separate){this._split.delete(day.date);this._forceShared=day.date;}else{this._split.add(day.date);this._forceShared=null;}this.render()}]);
   if(separate){const groups=new Map();for(const r of eligible){const k=r.actual_time||r.regular_time;if(!groups.has(k))groups.set(k,[]);groups.get(k).push(r);}for(const [time,rows] of groups){footer.append(this.node("p",time+" · "+rows.map(r=>this._data.children.find(c=>c.id===r.child_id).name).join(", "),"group-label"),this.picker(day,rows));}}
   else footer.append(this.picker(day,eligible));
  }
  if(eligible.length)actions.push([this.t("travelOverride"),()=>this.travelOverride(day)]);
  if(actions.length){const menu=this.actionMenu(this.t("more"),actions);header.append(menu);}
  return box;
 }
 render(){if(!this.shadowRoot||this._dialogCancel)return;const css=this.node("style");css.textContent=`
 :host{display:block;min-width:0;container-type:inline-size} ha-card{padding:16px;color:var(--primary-text-color)} h2,h3,p{margin:0 0 8px}.heading{display:flex;align-items:center;gap:10px}.heading img{width:32px;height:32px;object-fit:contain;flex-shrink:0} .toolbar,.child,.actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px}.toolbar{justify-content:space-between}.days{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px}.day{border:1px solid var(--divider-color);border-radius:12px;padding:12px;min-width:0}.child strong{flex:1}.time{font-variant-numeric:tabular-nums}.people{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin:8px 0}.people button{display:flex;align-items:center;gap:5px;flex-wrap:wrap;justify-content:center;overflow-wrap:anywhere;min-width:0}.open{grid-column:1/-1}button{font:inherit;color:inherit;background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:8px;min-height:36px;cursor:pointer}button:disabled{opacity:.45;cursor:default}button.quiet-disabled:disabled{opacity:1}button.selected{border:2px solid var(--primary-color);background:var(--secondary-background-color)}.avatar{width:28px;height:28px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;background:var(--secondary-background-color);overflow:hidden;flex-shrink:0;font-size:12px}.avatar img{width:100%;height:100%;object-fit:cover}.warning{border-left:3px solid var(--warning-color,#d97706);padding:6px;margin:8px 0;font-size:12px}.muted{color:var(--secondary-text-color);font-size:12px;margin:8px 0}.actions button{font-size:11px;padding:4px;min-height:26px}dialog{box-sizing:border-box;width:min(440px,calc(100vw - 32px));max-height:85dvh;overflow:auto;border:0;border-radius:20px;padding:24px;color:var(--primary-text-color);background:var(--card-background-color,#fff);box-shadow:0 12px 40px #0005}dialog::backdrop{background:#0007}.dialog-body{display:grid;gap:12px;margin:16px 0}.dialog-body label{display:grid;gap:6px}.dialog-body .check-label{display:flex;align-items:center}.dialog-body input:not([type=checkbox]),.dialog-body select,.dialog-body textarea{box-sizing:border-box;width:100%;font:inherit;color:inherit;background:var(--secondary-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:10px;color-scheme:light dark}.dialog-actions{display:flex;justify-content:flex-end;gap:8px}.dialog-actions .primary{background:var(--primary-color);color:var(--text-primary-color,#fff);border:0}.day{display:flex;flex-direction:column;gap:8px}.day-content{flex:1;min-width:0}.day-footer{display:flex;flex-direction:column;justify-content:flex-end;gap:4px}.day-header{display:flex;align-items:center;justify-content:space-between;gap:4px;min-height:32px}.day-header h3{margin:0;min-width:0}.day-header .more{width:32px;min-width:32px;min-height:32px;padding:0;flex-shrink:0;border-color:transparent;background:transparent}.day-header .more:hover{background:var(--secondary-background-color)}.more{min-width:36px;padding:2px 8px;font-size:20px;line-height:1}.child-item{min-height:44px;margin-bottom:8px}.child{margin-bottom:2px;gap:5px}.child .avatar{width:24px;height:24px}.child strong{overflow-wrap:anywhere;min-width:0}.child .muted{margin:0}.pickup-times{display:flex;flex-direction:column;align-items:flex-end;text-align:right;flex-shrink:0;gap:0}.pickup-times .time-edit{padding-right:0}.regular-time{font-size:11px;line-height:1.3;color:var(--secondary-text-color);white-space:nowrap;font-variant-numeric:tabular-nums}.time-edit{min-height:30px;padding:2px 4px;border:0;text-decoration:underline;text-underline-offset:3px;background:transparent;font-variant-numeric:tabular-nums}.day-status{font-size:12px;min-height:24px}.day-status .warning{margin:3px 0}.clear{color:var(--success-color,#16803c);font-size:20px;font-weight:bold}.people{grid-template-columns:1fr;margin:0;gap:4px}.people button{justify-content:flex-start;padding:6px;min-height:40px}.people .open{justify-content:center}.group-label{font-size:12px;margin:4px 0}.navigation{display:grid;grid-template-columns:1fr minmax(0,auto) 1fr;justify-items:center;text-align:center;gap:4px}.navigation>button:first-child{justify-self:start}.week-nav-actions{display:flex;align-items:center;gap:4px;justify-self:end}.week-menu ha-icon{--mdc-icon-size:20px;display:block}.navigation strong{min-width:0;overflow-wrap:normal}.toolbar:not(.navigation){justify-content:center;gap:6px}.toolbar button{min-height:34px;padding:4px 9px}.person-name{flex:1;text-align:left}.availability-icon{font-size:14px;font-weight:bold;flex-shrink:0}.availability-icon.clear{color:var(--success-color,#16803c)}.availability-icon.conflict{color:var(--error-color,#dc2626)}.availability-icon.unknown{color:var(--warning-color,#d97706)}.availability-icon.pending,.availability-icon.not_configured{color:var(--secondary-text-color)}.people button.availability-conflict{border-color:var(--error-color,#dc2626)}.people button.availability-unknown{border-color:var(--warning-color,#d97706)}.people button.selected.availability-conflict{background:color-mix(in srgb,var(--error-color,#dc2626) 10%,var(--card-background-color));border-color:var(--error-color,#dc2626)}.people button.selected.availability-unknown{background:color-mix(in srgb,var(--warning-color,#d97706) 10%,var(--card-background-color));border-color:var(--warning-color,#d97706)}.people button.partial{border-style:dashed;border-width:2px}.hard-warning{border-color:var(--error-color,#dc2626);color:var(--error-color,#dc2626)}.day-status:empty{display:none}.availability-icon svg{display:block;width:18px;height:18px}.action-list{display:grid;margin-top:12px;gap:0}.action-list .action-item{display:flex;align-items:center;text-align:left;gap:12px;width:100%;min-height:48px;padding:10px 4px;border:0;border-bottom:1px solid var(--divider-color);border-radius:0;background:transparent}.action-list .action-item:last-child{border-bottom:0}.action-item:hover,.action-item:focus-visible{background:var(--secondary-background-color)}.action-item span{flex:1;min-width:0;overflow-wrap:anywhere}.action-item ha-icon{--mdc-icon-size:20px;flex-shrink:0}.action-arrow{color:var(--secondary-text-color)}.dialog-heading{display:flex;align-items:center;justify-content:space-between;gap:12px}.dialog-heading h2{margin:0;font-size:20px}.dialog-close{border:0;background:transparent;font-size:24px;padding:0 8px}.dialog-person{display:flex;align-items:center;gap:12px}.dialog-person .avatar{width:36px;height:36px}.dialog-person p{margin:2px 0}.dialog-info{font-size:13px;color:var(--secondary-text-color);line-height:1.5}.dialog-body input:not([type=checkbox]),.dialog-body select,.dialog-body textarea{background:var(--card-background-color);color-scheme:normal}.dialog-actions button:not(.primary){border:0;background:transparent}@container (max-width: 760px){.days{grid-template-columns:repeat(2,minmax(0,1fr))}}@container (max-width: 480px){.days{grid-template-columns:1fr;gap:8px}ha-card{padding:10px}.heading{gap:7px;margin-bottom:4px}.heading h2,.heading{font-size:18px}.heading img{width:26px;height:26px}.toolbar{margin-bottom:6px;gap:4px}.toolbar button{min-height:44px;padding:4px 8px;font-size:12px}.navigation{grid-template-columns:auto minmax(0,1fr) auto;gap:4px}.navigation strong{font-size:12px}.week-nav-actions{gap:3px}.navigation button{min-width:32px;padding:4px 6px}.week-menu{min-width:44px!important}.day{padding:9px;gap:4px}.day-header{min-height:44px}.day-header h3{font-size:15px}.day-header .more{min-width:44px;min-height:44px}.child-item{min-height:0;margin-bottom:4px}.child{margin-bottom:0;min-height:28px;gap:5px}.child-item p{margin:2px 0}.day-status{min-height:0;margin:3px 0}.day-status .warning{padding:4px 6px;margin:2px 0}.people{grid-template-columns:repeat(auto-fit,minmax(min(126px,100%),1fr));gap:4px}.people button{min-height:44px;padding:5px;flex-wrap:nowrap}.people .person-name{font-size:13px}.people .avatar{width:24px;height:24px}.people .open{min-height:44px}.group-label{margin:3px 0}.day-footer:empty{display:none}.day-content{flex:initial}.time-edit{min-height:44px}}
 `;const card=this.node("ha-card");if(this._config?.show_title===true){const heading=this.node("h2",null,"heading");if(this._config.show_logo!==false){const logo=this.node("img");logo.src="/family_pickup_planner/icon.png";logo.alt="";logo.width=32;logo.height=32;logo.addEventListener("error",()=>logo.remove(),{once:true});heading.append(logo);}heading.append(this.node("span",typeof this._config.title==="string"&&this._config.title.trim()?this._config.title.trim():this.t("title")));card.append(heading);}const top=this.node("div",null,"toolbar navigation");const lang=this._hass.language||"en",fmt=new Intl.DateTimeFormat(lang,{day:"numeric",month:"short",year:"numeric"});top.append(this.btn("‹",()=>this.navigate(shift(this._week,-7))),this.node("strong",fmt.formatRange(new Date(this._week+"T12:00:00"),new Date(shift(this._week,4)+"T12:00:00"))+" · "+this.t("weekLabel")+" "+isoWeek(this._week)),this.btn("›",()=>this.navigate(shift(this._week,7))));const next=top.lastElementChild;const right=this.node("div",null,"week-nav-actions");right.append(next);
 const menu=this.actionMenu(this.t("more"),[[this.t("copy"),async()=>{if(await this.confirm(this.t("copyTitle"),this.t("copyText"),this.t("takeOver")))this.write("copy_week",{monday:this._week,confirmed:true,targets:this._data.days.flatMap(d=>d.children.map(r=>({date:d.date,child_id:r.child_id,expected:r.fingerprint})))})},"mdi:content-copy"],[this.t("range"),()=>this.range(),"mdi:calendar-remove"],[this.t("absenceOverview"),()=>this.absenceOverview(),"mdi:calendar-clock"]],true);menu.disabled=this._busy||!this._data;right.append(menu);top.append(right);card.append(top);
 if(this._notice){const alert=this.node("p",this._notice,"warning");alert.setAttribute("role","alert");card.append(alert);}if(this._busy&&!this._data&&!this._notice)card.append(this.node("p",this.t("loading")));
 if(this._data&&this._loadedWeek===this._week){const days=this.node("div",null,"days");for(const day of this._data.days){this._renderDay=day.date;days.append(this.dayCard(day));}this._renderDay=null;card.append(days);}
 this.shadowRoot.replaceChildren(css,card);}
}
class FamilyPickupPlannerCardEditor extends HTMLElement {
 setConfig(config){this._config={...config};this.render();}
 set hass(value){const language=value?.language||"en";const changed=this._language!==language;this._hass=value;this._language=language;if(changed||!this.firstChild)this.render();}
 update(key,value){
  const next={...this._config,[key]:value};
  this._config=next;
  this.dispatchEvent(new CustomEvent("config-changed",{detail:{config:next},bubbles:true,composed:true}));
  if(key!=="title")this.render();
 }
 render(){
  if(!this._config)return;
  const de=(this._language||"en").startsWith("de");
  const style=document.createElement("style");
  style.textContent=".fpp-editor{display:grid;gap:14px;padding:8px 0}.fpp-editor label{display:flex;align-items:center;gap:8px}.fpp-editor .fpp-title{display:grid;gap:6px}.fpp-editor input[type=text]{box-sizing:border-box;width:100%;padding:10px;font:inherit;color:var(--primary-text-color);background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:8px}.fpp-editor p{margin:0;color:var(--secondary-text-color);font-size:13px}";
  const form=document.createElement("div");form.className="fpp-editor";
  const toggle=(key,label,checked,disabled=false)=>{
   const row=document.createElement("label"),input=document.createElement("input");input.type="checkbox";input.checked=checked;input.disabled=disabled;input.addEventListener("change",()=>this.update(key,input.checked));row.append(input,document.createTextNode(label));return row;
  };
  const enabled=this._config.show_title===true;
  form.append(toggle("show_title",de?"Titel anzeigen":"Show title",enabled));
  if(enabled){
   const label=document.createElement("label");label.className="fpp-title";label.textContent=de?"Titel":"Title";
   const input=document.createElement("input");input.type="text";input.placeholder=de?"Abholplanung":"Pickup planner";input.value=typeof this._config.title==="string"?this._config.title:"";input.addEventListener("change",()=>this.update("title",input.value));label.append(input);form.append(label,toggle("show_logo",de?"Logo anzeigen":"Show logo",this._config.show_logo!==false));
  }
  form.append(toggle("show_conflict_reasons",de?"Konfliktbegründungen anzeigen":"Show conflict reasons",this._config.show_conflict_reasons!==false));
  const info=document.createElement("p");info.textContent=de?"Die Integration wird automatisch erkannt. Weitere Einstellungen unter Geräte & Dienste.":"Integration is discovered automatically. Configure it in Devices & services.";form.append(info);this.replaceChildren(style,form);
 }
}
if(!customElements.get("family-pickup-planner-card-editor"))customElements.define("family-pickup-planner-card-editor",FamilyPickupPlannerCardEditor);
if(!customElements.get("family-pickup-planner-card"))customElements.define("family-pickup-planner-card",FamilyPickupPlannerCard);
window.customCards=window.customCards||[];
window.customCards.push({type:"family-pickup-planner-card",name:"Family Pickup Planner",description:"Calendar-based childcare pickup planning"});

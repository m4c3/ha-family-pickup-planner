// Measure the real card against the deterministic, read-only demo.
const {chromium}=require("playwright");
const {pathToFileURL}=require("node:url");
const path=require("node:path");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const repetitions=20;
const url=pathToFileURL(path.resolve("docs/demo/index.html")).href;
function stats(values){
 const sorted=[...values].sort((a,b)=>a-b);
 const round=v=>Number(v.toFixed(3));
 return {median_ms:round((sorted[Math.floor((sorted.length-1)/2)]+sorted[Math.floor(sorted.length/2)])/2),p95_ms:round(sorted[Math.ceil(sorted.length*.95)-1]),max_ms:round(sorted.at(-1))};
}
async function measure(browser,viewport,query){
 const page=await browser.newPage({viewport,deviceScaleFactor:1});
 const errors=[];page.on("pageerror",error=>errors.push(String(error)));
 const card=page.locator("family-pickup-planner-card");
 const samples={initial:[],navigation:[],refresh:[]};
 try{
  for(let i=0;i<repetitions+3;i++){
   const start=performance.now();
   await page.goto(url+query);
   await card.locator(".day").nth(4).waitFor();
   await card.locator(".availability-icon.clear").first().waitFor();
   await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
   if(i>=3)samples.initial.push(performance.now()-start);
  }
  const result=await card.evaluate(async(el,count)=>{
   const frame=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
   const original=el.render;
   let renders=0;
   el.render=function(){renders++;return original.call(this);};
   const navigation=[],refresh=[];
   try{
    for(let i=0;i<count+3;i++){
     const target=i%2===0?"2027-01-18":"2027-01-11";
     const start=performance.now();
     el.navigate(target);
     await frame();
     if(el._loadedWeek!==target||el._busy||!Object.keys(el._availability).length||el.shadowRoot.querySelectorAll(".day").length!==5||el._data.days[0].date!==target)throw Error("Navigation did not settle on requested week");
     if(i>=3)navigation.push(performance.now()-start);
     const before=renders;
     const node=el.shadowRoot.querySelector(".day");
     const t=performance.now();
     await el.load(true,true);
     await frame();
     if(el._refreshError||el._refreshing||renders!==before||el.shadowRoot.querySelector(".day")!==node)throw Error("Unchanged refresh caused redraw or failed");
     if(i>=3)refresh.push(performance.now()-t);
    }
    return {navigation,refresh,render_calls:renders};
   }finally{el.render=original;}
  },repetitions);
  assert.deepEqual(errors,[]);
  return {viewport,repetitions,initial:stats(samples.initial),navigation:stats(result.navigation),unchanged_refresh:stats(result.refresh),render_calls:result.render_calls,unchanged_refresh_redraws:0};
 }finally{await page.close();}
}
(async()=>{
 const browser=await chromium.launch({headless:true});
 try{
  const result={chromium:browser.version(),note:"Synthetic RPC; navigation and refresh include two animation frames. Not live HA latency.",desktop:await measure(browser,{width:1440,height:950},"?theme=light&lang=en"),mobile:await measure(browser,{width:390,height:844},"?theme=dark&lang=de")};
  const json=JSON.stringify(result,null,2);
  fs.writeFileSync("browser-benchmark.json",json+"\n");
  console.log(json);
 }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});

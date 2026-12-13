// Render the shipped card in Chromium with an isolated fake HA connection.
const {chromium}=require("playwright");
const fs=require("node:fs");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
(async()=>{
 const browser=await chromium.launch({headless:true});
 const output=path.resolve("docs/screenshots");
 fs.mkdirSync(output,{recursive:true});
 const url=pathToFileURL(path.resolve("docs/demo/index.html")).href;
 async function render(name,viewport,query){
  const page=await browser.newPage({viewport,deviceScaleFactor:1});
  const errors=[];page.on("pageerror",error=>errors.push(String(error)));
  await page.goto(url+query);
  const card=page.locator("family-pickup-planner-card");
  await card.locator(".day").nth(4).waitFor({timeout:10000}).catch(async error=>{throw Error(`${error.message}\nBrowser errors: ${errors.join("; ")}\nCard: ${await card.evaluate(el=>el.shadowRoot?.innerText||"no shadow root").catch(()=> "missing")}`)});
  await card.locator(".availability-icon.clear").first().waitFor();
  await card.locator(".regular-time").waitFor();
  await card.locator(".hard-warning").first().waitFor();
  await page.evaluate(()=>document.fonts.ready);
  if(errors.length)throw Error(errors.join("\n"));
  await card.screenshot({path:path.join(output,name+".png"),animations:"disabled"});
  return {page,card};
 }
 try {
  const desktop=await render("desktop",{width:1440,height:950},"?theme=light&lang=en");
  await desktop.page.close();
  const mobile=await render("mobile",{width:390,height:844},"?theme=dark&lang=de");
  await mobile.card.locator(".day").nth(3).screenshot({path:path.join(output,"conflict.png"),animations:"disabled"});
  await mobile.page.close();
 }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1});

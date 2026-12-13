// Exercise the real card in a browser using only the synthetic demo.
const assert = require("node:assert/strict");
const { chromium } = require("playwright");
const { pathToFileURL } = require("node:url");
const path = require("node:path");
const fs = require("node:fs");
const coverage = [];

(async () => {
 const browser = await chromium.launch({headless:true});
 try {
  for (const viewport of [{width:320,height:640},{width:390,height:844},{width:1920,height:1080},{width:1440,height:950}]) {
   const page = await browser.newPage({viewport});
   try {
    const errors = [];
    page.on("pageerror", e => errors.push(String(e)));
    await page.coverage.startJSCoverage({resetOnNavigation:false});
    await page.goto(pathToFileURL(path.resolve("docs/demo/index.html")).href + "?lang=en");
    const card = page.locator("family-pickup-planner-card");
    await card.locator(".day").nth(4).waitFor();
    await card.locator(".availability-icon.clear").first().waitFor();
    assert.equal(await card.locator(".day").count(), 5);
    await card.locator(".navigation button").filter({hasText:"›"}).click();
    await page.waitForFunction(() => {
     const el = document.querySelector("family-pickup-planner-card");
     return el._loadedWeek === "2027-01-18" && !el._busy;
    });
    await card.locator(".navigation button").filter({hasText:"‹"}).click();
    await page.waitForFunction(() => {
     const el = document.querySelector("family-pickup-planner-card");
     return el._loadedWeek === "2027-01-11" && !el._busy;
    });
    await card.locator(".week-menu").click();
    await card.locator("dialog[open]").waitFor();
    await page.keyboard.press("Escape");
    await card.locator("dialog[open]").waitFor({state:"detached"});
    // Disconnect and reconnect the same element: cached data must refresh.
    await card.evaluate(el => {
     const original = el._hass.callWS.bind(el._hass);
     window.reconnectReads = 0;
     el._hass.callWS = async request => {
      if(request.type.endsWith("/week")) window.reconnectReads++;
      return original(request);
     };
     el.remove();
     document.body.append(el);
    });
    await page.waitForFunction(() => window.reconnectReads > 0);
    await card.locator(".day").nth(4).waitFor();
    // Repeated menu dismissal must not leave stale dialogs or block navigation.
    for (let attempt = 0; attempt < 3; attempt++) {
     await card.locator(".week-menu").click();
     await card.locator("dialog[open]").waitFor();
     await page.keyboard.press("Escape");
     await card.locator("dialog[open]").waitFor({state:"detached"});
    }
    await card.locator(".navigation button").filter({hasText:"›"}).click();
    await page.waitForFunction(() => {
     const el = document.querySelector("family-pickup-planner-card");
     return el._loadedWeek === "2027-01-18" && !el._busy;
    });
    assert.equal(await card.locator(".day").count(), 5);
    assert.deepEqual(errors, []);
    coverage.push(...(await page.coverage.stopJSCoverage()).filter(entry => entry.url.endsWith("/pickup-planner-card.js")));
   } finally { await page.close(); }
  }
  assert.ok(coverage.length, "No frontend coverage collected");
  // Playwright exposes raw V8 functions and nested ranges, not Puppeteer ranges.
  const source = coverage[0].source;
  assert.ok(typeof source === "string" && source.length > 0, "Missing frontend source");
  assert.ok(coverage.every(entry => entry.source === source), "Frontend source changed between runs");
  const union = new Uint8Array(source.length);
  for (const entry of coverage) {
   const mask = new Uint8Array(source.length);
   const ranges = entry.functions.flatMap(fn => fn.ranges)
    .sort((a,b) => (b.endOffset-b.startOffset)-(a.endOffset-a.startOffset));
   // Outer executed ranges must not hide unexecuted nested functions or blocks.
   for (const range of ranges) {
    assert.ok(range.startOffset >= 0 && range.endOffset <= source.length);
    mask.fill(range.count > 0 ? 1 : 0, range.startOffset, range.endOffset);
   }
   for (let i=0; i<mask.length; i++) union[i] |= mask[i];
  }
  const merged = [];
  for (let i=0; i<union.length;) {
   if (!union[i]) { i++; continue; }
   const start = i;
   while (i<union.length && union[i]) i++;
   merged.push({start,end:i});
  }
  const covered = merged.reduce((sum, range) => sum + range.end-range.start, 0);
  const report = {metric:"V8 executed source characters (not line or branch coverage)", covered, total:source.length, percent:Number((100*covered/source.length).toFixed(2)), ranges:merged};
  fs.writeFileSync("browser-coverage.json", JSON.stringify(report,null,2)+"\n");
  console.log("Frontend source coverage:", report.percent+"%");
 } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });

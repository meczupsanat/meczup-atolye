// Await the value of each asynchronous page probe before polling again.
// Playwright 1.56 waitForFunction tests the Promise object itself for truthiness.
const {setTimeout:delay}=require('node:timers/promises');
const {performance}=require('node:perf_hooks');
async function waitForPageState(page,predicate,arg,{timeout=20000,interval=50}={}){
 const deadline=performance.now()+timeout;
 do{
  const value=await page.evaluate(predicate,arg);
  if(value===true)return;
  const remaining=deadline-performance.now();
  if(remaining<=0)break;
  await delay(Math.min(interval,remaining));
 }while(performance.now()<deadline);
 throw new Error('Page state did not become true within '+timeout+' ms: '+String(predicate));
}
module.exports={waitForPageState};

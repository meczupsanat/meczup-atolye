// Exercise false Promise values and a true result, not Promise truthiness.
const assert=require('node:assert/strict');
const {waitForPageState}=require('./browser_wait.cjs');
const fs=require('node:fs'),path=require('node:path');
(async()=>{
 let calls=0;const values=[];
 const page={async evaluate(predicate,arg){calls++;const value=await predicate({attempt:calls,...arg});values.push(value);return value;}};
 await waitForPageState(page,async({attempt,target})=>attempt===target,{target:3},{timeout:1000,interval:1});
 assert.equal(calls,3);assert.deepEqual(values,[false,false,true]);
 await assert.rejects(waitForPageState({evaluate:async()=>false},()=>false,null,{timeout:10,interval:1}),/did not become true/);
 const failure=new Error('HTTP probe failed');
 await assert.rejects(waitForPageState({evaluate:async()=>{throw failure;}},()=>false),error=>error===failure);
 // M3-T: Playwright waitForFunction, async koşulun Promise'ini doğru sayıp beklemeden geçer (integrated_production
 // bu yüzden aralıklı düşüyordu). Tarayıcı testlerinde sunucu yoklayan koşul yalnız waitForPageState ile beklenir.
 const promiseProbe=/waitForFunction\(\s*(?:async\b|[^;]*?\b(?:api|fetch)\()/;
 assert.ok(promiseProbe.test('await page.waitForFunction(async work=>(await api(1)).ok)'));
 assert.ok(promiseProbe.test("page.waitForFunction(()=>api('/x').then(r=>r.ok))"));
 assert.ok(!promiseProbe.test("page.waitForFunction(()=>document.title==='x')"));
 const offenders=[];
 for(const name of fs.readdirSync(__dirname).filter(name=>/\.c?js$/.test(name)&&name!=='test_browser_wait.cjs')){
  fs.readFileSync(path.join(__dirname,name),'utf8').split('\n').forEach((line,index)=>{if(promiseProbe.test(line))offenders.push(name+':'+(index+1));});
 }
 assert.deepEqual(offenders,[],'waitForFunction ile async/sunucu yoklaması: waitForPageState kullan');
 console.log('PASS: asynchronous false results are polled until actual true; bounded timeout and probe errors remain failures; no browser test waits on a Promise with waitForFunction.');
})().catch(error=>{console.error(error);process.exitCode=1;});

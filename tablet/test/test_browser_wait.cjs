// Exercise false Promise values and a true result, not Promise truthiness.
const assert=require('node:assert/strict');
const {waitForPageState}=require('./browser_wait.cjs');
(async()=>{
 let calls=0;const values=[];
 const page={async evaluate(predicate,arg){calls++;const value=await predicate({attempt:calls,...arg});values.push(value);return value;}};
 await waitForPageState(page,async({attempt,target})=>attempt===target,{target:3},{timeout:1000,interval:1});
 assert.equal(calls,3);assert.deepEqual(values,[false,false,true]);
 await assert.rejects(waitForPageState({evaluate:async()=>false},()=>false,null,{timeout:10,interval:1}),/did not become true/);
 const failure=new Error('HTTP probe failed');
 await assert.rejects(waitForPageState({evaluate:async()=>{throw failure;}},()=>false),error=>error===failure);
 console.log('PASS: asynchronous false results are polled until actual true; bounded timeout and probe errors remain failures.');
})().catch(error=>{console.error(error);process.exitCode=1;});

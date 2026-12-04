'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync('cloud/static/cloud.js','utf8');
const start=source.indexOf('async function analyzeBatch(');
const end=source.indexOf("bind('analyzeButton'",start);
assert(start>=0&&end>start);
async function scenario(failures,retryable){
 const calls=[],waits=[];
 const context={api:async path=>{
  calls.push(path);
  if(calls.length<=failures){const error=Error('synthetic');error.retryable=retryable;throw error;}
  return {completed:10,remaining:0};
 },status:()=>{},setTimeout:(resolve,delay)=>{waits.push(delay);resolve();}};
 vm.createContext(context);
 vm.runInContext(source.slice(start,end),context);
 let result,error;
 try{result=await context.analyzeBatch('SYNTHETIC');}catch(value){error=value;}
 return {calls,waits,result,error};
}
(async()=>{
 const recovered=await scenario(2,true);
 assert.equal(recovered.result.completed,10);
 assert.deepEqual(recovered.waits,[3000,6000]);
 assert(recovered.calls.every(path=>path==='/api/sessions/SYNTHETIC/analyze'));
 const exhausted=await scenario(20,true);
 assert.equal(exhausted.calls.length,4);
 assert.deepEqual(exhausted.waits,[3000,6000,12000]);
 assert(exhausted.error);
 const permanent=await scenario(20,false);
 assert.equal(permanent.calls.length,1);
 assert.equal(permanent.waits.length,0);
 assert(permanent.error);
 console.log('PASS: transient recovery, capped retries, permanent errors and same-session continuation.');
})().catch(error=>{console.error(error);process.exitCode=1;});

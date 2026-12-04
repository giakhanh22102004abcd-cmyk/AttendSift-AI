const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync('cloud/static/cloud.js','utf8');
const code=source.slice(source.indexOf('async function createFreshAttendanceSession('),source.indexOf('async function analyzeBatch('));
async function check(fail){
 const calls=[];
 const context={month:()=>({month:11,year:2026}),$:()=>({checked:true}),
  globalThis:{personnelUI:{confirmRoster:async()=>({})}},status:()=>{},messageDataLoaded:true,
  api:async(path,data)=>{calls.push(path);if(fail&&path==='/api/sync')throw Error('sync unavailable');
   if(path==='/api/sessions'){assert.equal(data.month,11);return {session_id:'fresh-13'};}}};
 vm.createContext(context);vm.runInContext(code,context);
 if(fail){await assert.rejects(context.createFreshAttendanceSession());assert.deepEqual(calls,['/api/sync']);}
 else{assert.equal((await context.createFreshAttendanceSession()).session_id,'fresh-13');assert.deepEqual(calls,['/api/sync','/api/sessions']);assert.equal(context.messageDataLoaded,false);}
}
(async()=>{await check(false);await check(true);console.log('PASS: sync before snapshot; failed sync prevents stale export.');})().catch(e=>{console.error(e);process.exitCode=1;});

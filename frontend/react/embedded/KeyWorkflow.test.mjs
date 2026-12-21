// SPDX-License-Identifier: EPL-2.0
import test from "node:test";
import assert from "node:assert/strict";
import { backupId, intentKey, parseFlow, parseIntent, persist, terminal, workflowKey } from "./keyWorkflow.ts";
import { ids, inspect, preparing, reopen } from "./generation.ts";

const original = crypto.randomUUID();
const fingerprint = "a".repeat(64);
const backup = (id=original, generation=false) => JSON.stringify({
  format: generation ? "yofc-kura-gateway-key-generations-v1" : "yofc-kura-gateway-master-key-v1",
  operationId: id, encrypted:"YQ=="
});
const restore = { schema:intentKey, operationId:original, action:"restore",expectedKeySha256:fingerprint };
const source = { state:"SOURCE_RECORDED", resultSource:"ROOT_READ", sourceKeySha256:fingerprint };
test("legacy operation IDs and successful results are checked against the correct action and fingerprint",()=>{
  assert.deepEqual(parseIntent(JSON.stringify(restore)),restore);
  assert.throws(()=>parseIntent(JSON.stringify({...restore, token:"unexpected"})));
  assert.throws(()=>parseIntent(JSON.stringify({...restore, expectedKeySha256:""})));
  const record = {operationId:original,action:"restore",state:"SUCCEEDED",resultSource:"ROOT_ORIGINAL", keySha256:fingerprint};
  assert(terminal(restore, record));
  for (const bad of [{operationId:crypto.randomUUID()},{keySha256:"b".repeat(64)},{action:"backup-create"},
      {state:"UNKNOWN"},{resultSource:"SERVER_PREFLIGHT"}]) assert.equal(terminal(restore,{...record,...bad}),false);
  assert(!terminal(restore));
  const intent = {...restore,action:"backup-create",expectedKeySha256:""};
  assert(terminal(intent,{...record,action:intent.action,backupJson:backup()}));
  assert(!terminal(intent,{...record,action:intent.action,backupJson:backup(crypto.randomUUID())}));
  assert.throws(()=>backupId(backup(),true));
});
test("an unknown step cannot be replaced, only a proved pre-dispatch closure can reopen it",()=>{
  const flow = preparing(source);
  assert.deepEqual(parseFlow(JSON.stringify(flow)),flow);
  assert.throws(()=>parseFlow(JSON.stringify({...flow, issuanceSent:true})));
  assert.throws(()=>parseFlow(JSON.stringify({...flow, handoffId:flow.verificationId})));
  const prepared = {...source, operationId:flow.preparationId, action:"generation-prepare",state:"UNKNOWN"};
  assert.throws(()=>reopen(flow,{prepared},"preparationId"));
  assert.throws(()=>preparing(source,flow));
  const next=reopen(flow,{prepared:{...prepared,state:"NOT_ADMITTED",resultSource:"ROOT_ADMISSION_CLOSED",
    error:"ORIGINAL_ADMISSION_CLOSED"}},"preparationId");
  assert.notEqual(next.preparationId,flow.preparationId);
  assert.equal(next.closedAttempts[0].preparationId,flow.preparationId);
  assert.deepEqual(parseFlow(JSON.stringify(next)),next);
});
test("generation authorization requires every retained ID and original evidence",()=>{
  const flow={...preparing(source),verificationSent:true,issuanceSent:true};
  const common={resultSource:"ROOT_ORIGINAL",state:"SUCCEEDED",preparationId:flow.preparationId,ringSha256:fingerprint,backupSha256:fingerprint};
  const prepared={...common,sourceKeySha256:fingerprint,operationId:flow.preparationId,action:"generation-prepare",backupJson:backup(flow.preparationId,true)};
  const verified={...common,operationId:flow.verificationId,action:"generation-backup-verify"};
  const plan={...ids(flow),state:"PUBLICATION_PLAN",ringSha256:fingerprint,cohortSha256:fingerprint};
  const grant={...plan,state:"GRANT_RECORDED",resultSource:"ROOT_ORIGINAL",scope:"ORIGINAL_AUTHORIZATION_ONLY",startupAuthorized:false};
  assert(inspect(flow,{prepared,verified,grant},plan).signed);
  for(const mismatch of [{startOperationId:crypto.randomUUID()},{scope:"other"},{startupAuthorized:true},
    {ringSha256:"c".repeat(64)},{cohortSha256:"b".repeat(64)}]) {
    assert(!inspect(flow,{prepared,verified,grant:{...grant,...mismatch}},plan).signed);
  }
  assert(!inspect(flow,{prepared,grant},plan).signed);
});
test("browser storage is locked, compare-and-set and cannot persist backup or secret properties",async t=>{
  const saved = new Map();
  const setup = (name,value)=>{
    const old=Object.getOwnPropertyDescriptor(globalThis,name);
    Object.defineProperty(globalThis,name,{configurable:true,value});
    t.after(()=>old ? Object.defineProperty(globalThis,name,old) : delete globalThis[name]);
  };
  setup("localStorage",{getItem:k=>saved.get(k)??null,setItem:(k,v)=>saved.set(k,v),removeItem:k=>saved.delete(k)});
  const locks={request:(_k,opts,fn)=>{assert(opts.ifAvailable);return fn({})}};
  setup("navigator",{locks});
  await persist(intentKey,null,restore);
  await assert.rejects(()=>persist(intentKey,null,restore));
  const raw=saved.get(intentKey);
  await assert.rejects(()=>persist(intentKey,raw,{...restore,passphrase:"not allowed"}));
  assert.equal(saved.get(intentKey),raw);
  await persist(intentKey,raw,null);
  locks.request=(_k,_opts,fn)=>fn(null);
  await assert.rejects(()=>persist(workflowKey,null,preparing(source)));
  assert.equal(saved.size,0);
});

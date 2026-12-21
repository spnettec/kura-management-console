// SPDX-License-Identifier: EPL-2.0
import test from "node:test";
import assert from "node:assert/strict";
import { channelCsv, channelDraft } from "./ChannelFile.ts";
import { graphFile, layoutDraft } from "./GraphFile.ts";

const channel = (name, value) => ({ name, fields: [
  { id:name+"#+name", type:"STRING", value:"display", writable:false, options:[] },
  { id:name+"#+desc", type:"STRING", value, writable:true, options:[] },
  { id:name+"#register", type:"INTEGER", value:"7", writable:true, options:[] },
]});
const asset = { pid:"asset1", revision:"v1", channels:[
  channel("constructor","  =SUM(1,2)"), channel("__proto__", "'quoted"), channel("CH-3", '中,文"\r\nnext')
]};
test("asset CSV round trips formula prefixes, multiline Unicode, malicious-looking identifiers and display names", () => {
  const csv = channelCsv(asset);
  assert(csv.includes("\"'  =SUM(1,2)\""));
  assert.equal(channelDraft(asset,csv).size,0);
  assert.deepEqual([...channelDraft(asset,csv.replaceAll('"7"','"8"'))], asset.channels.map(c=>[c.name+"#register","8"]));
  const rows=csv.split("\r\n");
  assert.equal(channelDraft(asset,[rows[0],rows[1]].join("\n")).size,0);
  assert.throws(()=>channelDraft(asset,[rows[0],rows[1],rows[1]].join("\n")));
});
test("a CSV cannot mutate a stale or foreign asset, change a read-only field or split an oversized patch", () => {
  const csv = channelCsv(asset);
  for (const bad of [csv.replace('"v1"','"v0"'),csv.replace("asset1","other"),csv.replace("display","new"),
      csv.replace('"7"','"2147483648"'),csv.replace("register","extra"),csv.replace('"asset"','"asset"x'),
      csv+'"unfinished',csv+"more,data"]) assert.throws(()=>channelDraft(asset,bad));
  const large = { ...asset, channels:Array.from({length:400},(_,i)=>channel("ch"+i,"ok")) };
  const file = channelCsv(large);
  assert.throws(()=>channelDraft(large,file.replaceAll('"ok"','"edit"')));
  assert.equal(channelDraft(large,file.replace('"ok"','"edit"')).size,1);
});
const graph = {revision:"v",layoutDelta:true,nodes:Array.from({length:1000},(_,i)=>({
  pid:"id"+i,x:i,y:20,inputs:1,outputs:1,extra:"never-export"})),
  edges:Array.from({length:750},(_,i)=>({emitter:"id"+i,receiver:"id"+(i+1),emitterPort:0,receiverPort:0}))};
test("only coordinates and topology are transferable, change size follows the delta",()=>{
  const raw=graphFile(graph);
  assert(!raw.includes("never-export"));
  const copy=JSON.parse(raw);
  copy.nodes[999].x+=42;
  copy.edges.shift();
  const draft=layoutDraft(graph,JSON.stringify(copy));
  assert.deepEqual([...draft.moves],[["id999",{x:1041,y:20}]]);
  assert.equal(draft.edges.length,749);
});
test("mismatched topology, duplicate wires, missing ports, secret fields and oversized positions are rejected",()=>{
  for(const mutate of [
    v=>v.nodes.pop(), v=>v.nodes[0].pid="foreign", v=>v.nodes[0].x=1000001,
    v=>v.edges[0].receiverPort=2, v=>v.edges[0].receiver="id0", v=>v.edges.push(v.edges[0]),
    v=>v.nodes[1]=v.nodes[0], v=>delete v.edges[0].receiverPort, v=>v.revision="stale",
    v=>v.nodes[0].properties={},v=>v.nodes[0].x=null
  ]) {
    const v=JSON.parse(graphFile(graph)); mutate(v);
    assert.throws(()=>layoutDraft(graph,JSON.stringify(v)));
  }
});

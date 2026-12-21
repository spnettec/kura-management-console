// SPDX-License-Identifier: EPL-2.0
import test from 'node:test';
import assert from 'node:assert/strict';
import { edgeKey, readEvents } from './Activity.ts';

const link={emitter:'源',emitterPort:1,receiver:'目标',receiverPort:0};
test('same source, different destinations and ports remain distinct',()=>{
  assert.notEqual(edgeKey(link),edgeKey({...link,receiverPort:1}));
  assert.notEqual(edgeKey(link),edgeKey({...link,receiver:'其他'}));
  assert.notEqual(edgeKey({...link,emitter:'a:b',receiver:'c'}),edgeKey({...link,emitter:'a',receiver:'b:c'}));
});
test('preserves coalesced counts, UTF-8 and line boundaries across arbitrary SSE chunks',async()=>{
  const packet={pulses:[{link,count:7}],dropped:2};
  const data='data: '+JSON.stringify(packet);
  const bytes=new TextEncoder().encode(': ready\n\n'+data+'\r\n\r\n: heartbeat\n\n'+data+'\n\ndata: {"incomplete"');
  const stream=new ReadableStream({start(ctrl){
    for(let i=0;i<bytes.length;++i) ctrl.enqueue(bytes.slice(i,i+1));
    ctrl.close();
  }});
  const events=[];
  await readEvents(new Response(stream,{headers:{'Content-Type':'text/event-stream;charset=utf-8'}}),p=>events.push(p));
  assert.deepEqual(events,[packet,packet]);
});
test('refuses an HTML login response and invalid JSON frames',async()=>{
  await assert.rejects(readEvents(new Response('<html/>'),()=>{}));
  await assert.rejects(readEvents(new Response('data: {\n\n',{headers:{'Content-Type':'text/event-stream'}}),()=>{}));
});
test('a planned rotation hands off the SSE id without creating a pulse', async()=>{
  const id='67193457-1234-4321-1234-123456789abc';
  const stream=new Response('id: '+id+'\n\n',{headers:{'Content-Type':'text/event-stream'}});
  assert.equal(await readEvents(stream,()=>assert.fail('unexpected pulse')),id);
});

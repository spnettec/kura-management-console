// SPDX-License-Identifier: EPL-2.0
import test from 'node:test';
import assert from 'node:assert/strict';
import { edgeChanges, matchesLayout } from './Layout.ts';

const nodes = Array.from({length:1000}, (_,i) => ({
  pid: 'node'+i, x: i, y: i/7, outputs:2, inputs:2
}));
const edges = nodes.slice(1).map((n,i) => ({
  emitter:nodes[i].pid, receiver:n.pid, emitterPort:0, receiverPort:0
}));
const current = {nodes,edges,revision:'new'};

test('reordering or moving nodes does not retransmit any of the links', () => {
  assert.deepEqual(edgeChanges(edges,[...edges].reverse()),{added:[],removed:[]});
  assert.deepEqual(edgeChanges(edges,edges),{added:[],removed:[]});
});
test('changing a port transmits exactly the old and new link', () => {
  const last = edges.at(-1);
  const next = {...last, receiverPort:1};
  assert.deepEqual(edgeChanges(edges,[...edges.slice(0,-1), next]), {added:[next],removed:[last]});
});
test('save confirmation requires the new revision and the whole expected layout', () => {
  assert.ok(matchesLayout({...current,edges:[...edges].reverse()},'old',nodes,edges));
  assert.ok(!matchesLayout(current,'new',nodes,edges));
  for (const diff of [{revision:null},{edges:edges.slice(1)},
    {edges:[...edges.slice(1),edges[1]]},
    {nodes:[...nodes.slice(1),{...nodes[0],x:400}]},
    {nodes:[...nodes.slice(1),{...nodes[0],inputs:1}]}]) {
    assert.ok(!matchesLayout({...current,...diff},'old',nodes,edges));
  }
});

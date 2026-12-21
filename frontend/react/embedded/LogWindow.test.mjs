// SPDX-License-Identifier: EPL-2.0
import test from "node:test";
import assert from "node:assert/strict";
import { appendWindow } from "./maintenance/LogWindow.ts";

const page = (last, n = 200, size = 24) => ({
  before: last > n ? "at" + (last - n) : null,
  after:"at" + last, catchingUp:false,
  rows:Array.from({length:n},(_,i) => ({id:String(last-i),text:"x".repeat(size),details:"",stack:""})),
});
const ids = state => state.pages.flatMap(part => part.rows.map(row => Number(row.id)));

test("long-lived tail polling evicts only complete pages and retains an exact older cursor", () => {
  let state = appendWindow(undefined,page(400),"latest");
  for (let id = 401; id <= 3200; id += 7) state = appendWindow(state,page(id+6,7),"newer");
  const items = ids(state);
  assert.equal(state.after,"at3200");
  assert.equal(state.before,"at" + (items.at(-1)-1));
  assert.ok(items.length <= 2000);
  assert.equal(state.awayFromHead,false);
  assert.ok(items.every((id,index) => id === 3200-index));
  const same = appendWindow(state,page(3200,0),"newer");
  assert.deepEqual(ids(same),items);
  assert.equal(same.before,state.before);
});

test("scrolling past 5,000 lines keeps a bounded moving window and exact positions", () => {
  let state = appendWindow(undefined,page(5000),"latest");
  for (let id = 4800; id > 0; id -= 200) {
    assert.equal(state.before,"at" + id);
    state = appendWindow(state,page(id),"older");
  }
  assert.equal(state.before,null);
  assert.equal(state.awayFromHead,true);
  assert.equal(ids(state).length,2000);
  assert.ok(ids(state).every((id,index) => id === 2000-index));
  const fresh = appendWindow(state,page(7000),"latest");
  assert.equal(fresh.awayFromHead,false);
  assert.equal(fresh.after,"at7000");
  assert.equal(ids(fresh).length,200);
});

test("oversize records evict by text budget before the row limit", () => {
  let state = appendWindow(undefined,page(250,10,32000),"latest");
  for (let id = 240; id >= 100; id -= 10) state = appendWindow(state,page(id,10,32000),"older");
  assert.ok(ids(state).length <= 100);
  assert.equal(state.before,"at90");
});

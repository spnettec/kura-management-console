// SPDX-License-Identifier: EPL-2.0
import test from 'node:test';
import assert from 'node:assert/strict';
import { DetailPages } from './DetailPages.ts';

const detail = (pid, page, revision) => ({ item: { pid }, page, revision });
test('PID, search, revision, reload and expiry partition display data', async () => {
  let t = 0, count = 0, rev = 'a';
  const pages = new DetailPages(async (pid, page) => {
    count++;
    return detail(pid, page, rev);
  }, () => t);
  await pages.read('A', 0, '');
  await pages.read('A', 0, '');
  assert.equal(count, 1);
  assert.equal(pages.peek('A', 0, 'q'), undefined);
  assert.equal(pages.peek('B', 0, ''), undefined);
  await pages.read('A', 1, 'q');
  rev = 'b';
  await pages.read('A', 2, '');
  assert.equal(pages.peek('A', 1, 'q'), undefined);
  assert.equal(pages.peek('A', 0, ''), undefined);
  await pages.read('A', 2, '', true);
  assert.equal(count, 4);
  t = 8001;
  assert.equal(pages.peek('A', 2, ''), undefined);
  rev = undefined;
  await pages.read('A', 1, '');
  assert.equal(pages.peek('A', 1, ''), undefined);
});
test('click joins prefetch, late response cannot restore data from an older revision or session', async () => {
  let finish;
  const pages = new DetailPages((pid, page) => page === 0
    ? new Promise(resolve => finish = () => resolve(detail(pid, page, 'a')))
    : Promise.resolve(detail(pid, page, 'b')));
  const a = pages.read('p', 0, '');
  assert.equal(a, pages.read('p', 0, ''));
  await pages.read('p', 1, '');
  finish();
  await assert.rejects(a);
  assert.equal(pages.peek('p', 1, '').revision, 'b');
  const pending = pages.read('p', 0, '');
  pages.clear();
  finish();
  await assert.rejects(pending, { name: 'AbortError' });
  assert.equal(pages.peek('p', 1, ''), undefined);
});
test('bounded LRU prefers the most recently consulted pages', async () => {
  const pages = new DetailPages(async (pid, page) => detail(pid, page, 'r'));
  for (let i=0;i<32;i++) await pages.read('p', i, '');
  await pages.read('p', 0, '');
  await pages.read('p', 32, '');
  assert.ok(pages.peek('p', 0, ''));
  assert.equal(pages.peek('p', 1, ''), undefined);
});

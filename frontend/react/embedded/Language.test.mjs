// SPDX-License-Identifier: EPL-2.0
import assert from "node:assert/strict";
import { readdir } from "node:fs/promises";
import test from "node:test";
import { chooseLanguage, initLanguage, metadataLocale, tr } from "./language.ts";
import { driversText } from "./i18n/drivers.ts";
import { DetailPages } from "./DetailPages.ts";

test("each resource has two texts with the same named parameters", async () => {
  const parameters = text => [...text.matchAll(/\{(\w+)\}/g)].map(match => match[1]).sort();
  const files = await readdir(new URL("./i18n/", import.meta.url));
  assert.ok(files.includes("drivers.ts"));
  for (const file of files.filter(file => file.endsWith(".ts"))) {
    const module = await import("./i18n/" + file);
    for (const group of Object.values(module)) {
      for (const [key, pair] of Object.entries(group)) {
        const name = file + "/" + key;
        assert.equal(pair.length, 2, name);
        assert.ok(pair.every(text => typeof text === "string" && text.trim()), name);
        assert.deepEqual(parameters(pair[0]), parameters(pair[1]), name);
      }
    }
  }
});

test("embedded preference, in-flight prefetch and cache are isolated by language", async t => {
  const saved = new Map([["yofc.console.locale", "en-US"]]);
  const previous = Object.getOwnPropertyDescriptor(globalThis,"localStorage");
  Object.defineProperty(globalThis, "localStorage", { configurable:true, value:{
    getItem:key=>saved.get(key), setItem:(key,value)=>saved.set(key,value) } });
  globalThis.document = {documentElement:{}};
  t.after(() => {
    chooseLanguage("zh-CN");
    delete globalThis.document;
    if (previous) Object.defineProperty(globalThis,"localStorage",previous);
    else delete globalThis.localStorage;
  });
  assert.equal(initLanguage(),"zh-CN");
  assert.equal(metadataLocale(),"zh");
  assert.equal(tr(driversText.totalItems, {count: 30}), "共 30 项");
  const requests = [];
  const pages = new DetailPages((pid,page,q,signal,fresh,locale) =>
    new Promise(resolve => requests.push({locale, resolve:()=>resolve({item:{pid}, page, revision:"1", locale})})));
  const zh = pages.read("A",1,"");
  chooseLanguage("en-US");
  assert.equal(tr(driversText.totalItems, {count: 30}), "30 items");
  const en = pages.read("A",1,"");
  assert.deepEqual(requests.map(x => x.locale),["zh","en"]);
  requests[1].resolve();
  assert.equal((await en).locale,"en");
  requests[0].resolve();
  await zh;
  assert.equal(pages.peek("A",1,"").locale,"en");
  chooseLanguage("zh-CN");
  assert.equal(pages.peek("A",1,"").locale,"zh");
  assert.equal(saved.get("yofc.console.locale"),"en-US");
  assert.equal(saved.get("kura.embedded.language"),"zh-CN");
});

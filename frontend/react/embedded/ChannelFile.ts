// SPDX-License-Identifier: EPL-2.0
import { driversText } from "./i18n/drivers.ts";
import type { Field } from "./api";
import { tr } from "./language.ts";

export type ChannelFile = {
  pid: string; revision?: string; channels: { name: string; fields: Field[] }[];
};
const fixed = ["asset", "revision", "channel"];
const bytes = (value: string) => new TextEncoder().encode(value).length;
const invalid = () => new Error(tr(driversText.invalidCsvOrColumnsUseTheUtf8));
const tooLarge = () => new Error(tr(driversText.csvExceeds4MibOr4096Channels));

// Quote every cell, including line breaks. Protect spreadsheet formulas reversibly.
// A leading apostrophe is also escaped so a literal apostrophe survives a round trip.
const unsafe = /^(?:'|[\t\r\n]|\s*[=+\-@\uFF1D\uFF0B\uFF0D\uFF20])/u;
function quote(value: string) {
  return '"' + (unsafe.test(value) ? "'" : "") + value.replaceAll('"', '""') + '"';
}
function rows(text: string) {
  if (!text || bytes(text) > 4 * 1024 * 1024 || text.includes("\0")) throw invalid();
  const result: string[][] = [];
  let record: string[] = [], cell = "", quoted = false, after = false;
  let count = 0;
  function finish() {
    if (++count > 150000 || cell.length > 65536 || record.length >= 256) throw tooLarge();
    record.push(cell[0] === "'" && unsafe.test(cell.slice(1)) ? cell.slice(1) : cell);
    cell = ""; after = false;
  }
  for (let i = text.charCodeAt(0) === 0xfeff ? 1 : 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c !== '"') cell += c;
      else if (text[i + 1] === '"') { cell += '"'; i++; }
      else { quoted = false; after = true; }
    } else if (c === ",") finish();
    else if (c === "\r" || c === "\n") {
      finish();
      if (result.push(record) > 4097) throw tooLarge();
      record = [];
      if (c === "\r" && text[i + 1] === "\n") i++;
    } else if (after) throw invalid();
    else if (c === '"') { if (cell) throw invalid(); quoted = true; }
    else cell += c;
    if (cell.length > 65536) throw tooLarge();
  }
  if (quoted) throw invalid();
  if (cell || after || record.length) { finish(); if (result.push(record) > 4097) throw tooLarge(); }
  if (result.length < 2) throw invalid();
  return result;
}

function index(asset: ChannelFile) {
  const table = new Map<string, Map<string, Field>>();
  const columns = new Set<string>();
  if (asset.channels.length > 4096) throw tooLarge();
  for (const { name, fields } of asset.channels) {
    if (!name || table.has(name)) throw invalid();
    const row = new Map<string, Field>();
    for (const f of fields) {
      if (f.type === "PASSWORD" || !f.id.startsWith(name + "#")) throw invalid();
      const key = f.id.slice(name.length + 1);
      if (!key || fixed.includes(key) || row.has(key)) throw invalid();
      row.set(key, f); columns.add(key);
    }
    table.set(name, row);
  }
  if (columns.size + fixed.length > 256 || (table.size + 1) * (columns.size + fixed.length) > 150000) throw tooLarge();
  return { table, fields: [...columns] };
}

export function channelCsv(asset: ChannelFile) {
  const { table, fields } = index(asset);
  const csv = [[...fixed, ...fields].map(quote).join(",")];
  for (const [id, row] of table) {
    csv.push([asset.pid, asset.revision ?? "", id, ...fields.map(key => row.get(key)?.value ?? "")].map(quote).join(","));
  }
  const result = "\ufeff" + csv.join("\r\n") + "\r\n";
  if (bytes(result) > 4 * 1024 * 1024) throw tooLarge();
  return result;
}

function valid(f: Field, value: string) {
  if (!f.writable || bytes(value) > 16384 || (f.options.length && !f.options.includes(value))) return false;
  switch (f.type) {
    case "BOOLEAN": return value === "true" || value === "false";
    case "SHORT": case "INTEGER": case "BYTE": case "LONG": {
      if (!/^-?\d{1,19}$/.test(value)) return false;
      const width = { SHORT: 16, INTEGER: 32, BYTE: 8, LONG: 64 }[f.type];
      return BigInt.asIntN(width, BigInt(value)) === BigInt(value);
    }
    case "DOUBLE": case "FLOAT": return !!value.trim() && Number.isFinite(Number(value)) &&
        (f.type !== "FLOAT" || Number.isFinite(Math.fround(Number(value))));
    case "STRING": return true;
    default: return false;
  }
}

// Rows may be omitted or reordered. The operation cannot add or delete channels.
export function channelDraft(asset: ChannelFile, csv: string) {
  const { table, fields } = index(asset);
  const [header, ...records] = rows(csv);
  if (!asset.revision || new Set(header).size !== header.length || fixed.some((key, i) => header[i] !== key) ||
      header.length !== fields.length + fixed.length || fields.some(key => !header.includes(key))) throw invalid();
  const changes = new Map<string, string>();
  for (const record of records) {
    const [pid, revision, id] = record;
    if (pid !== asset.pid || record.length !== header.length) throw invalid();
    if (revision !== asset.revision) throw new Error(tr(driversText.reloadAndExportTheCurrentAssetRevision));
    const row = table.get(id);
    if (!row) throw invalid();
    table.delete(id);
    for (let i = fixed.length; i < header.length; i++) {
      const field = row.get(header[i]), value = record[i];
      if (value === (field?.value ?? "")) continue;
      if (!field || !valid(field, value)) throw new Error(
        tr(driversText.readOnlyFieldOrInvalidValue) + " · " + id + " / " + header[i]);
      changes.set(field.id, value);
    }
  }
  if (changes.size > 64 || bytes(JSON.stringify({ pid: asset.pid, revision: asset.revision,
      changes: Object.fromEntries(changes) })) > 128 * 1024) {
    throw new Error(tr(driversText.limitEachChangeTo64FieldsAnd128));
  }
  return changes;
}

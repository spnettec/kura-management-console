// SPDX-License-Identifier: EPL-2.0
export type Language = "zh-CN" | "en-US";
const storageKey = "kura.embedded.language";
let language: Language = "zh-CN";

export function initLanguage(): Language {
  try {
    if (localStorage.getItem(storageKey) === "en-US") language = "en-US";
  } catch { /* Local preference is optional. */ }
  document.documentElement.lang = language;
  return language;
}

export function chooseLanguage(value: Language) {
  language = value;
  document.documentElement.lang = value;
  try { localStorage.setItem(storageKey, value); } catch { /* In memory only. */ }
  return value;
}
// A remote workspace follows the center locale without changing gateway preferences.
export function useCenterLocale(value: Language) { language = value; }
export function metadataLocale() { return language === "zh-CN" ? "zh" : "en"; }
// Feature-specific resources ship with the page that uses them. OSGi metadata
// is already localized by the gateway and must never be passed through here.
type Message = readonly [zh: string, en: string];
type Parameter<S extends string> = S extends `${string}{${infer Name}}${infer Tail}`
  ? Name | Parameter<Tail> : never;
export function tr<const M extends Message>(message: M,
  ...args: Parameter<M[number]> extends never ? [] : [Record<Parameter<M[number]>, number | string>]
) {
  const text = message[language === "zh-CN" ? 0 : 1];
  const params: Record<string, number | string> | undefined = args[0];
  return params ? text.replace(/\{(\w+)\}/g, (_, slot: string) => String(params[slot])) : text;
}
export function dateTime(value: number | string | undefined) {
  if (value == null) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "—" : new Intl.DateTimeFormat(language, {
    dateStyle: "medium", timeStyle: "medium", hourCycle: "h23",
  }).format(date);
}
export function amount(value: number | undefined) {
  return value === undefined ? "—" : value.toLocaleString(language);
}

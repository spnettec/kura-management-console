// SPDX-License-Identifier: EPL-2.0
/** YOFC metatype hints configure editors. Keep them on the model and out of the visible help. */
export function displayDescription(value?: string) {
  return value?.replace(/(?:\|(?:TextArea|Editor:[a-zA-Z0-9$_.+-]+|code))+\s*$/i, "").trimEnd();
}

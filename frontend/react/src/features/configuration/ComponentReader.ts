// SPDX-License-Identifier: EPL-2.0
import type { Configuration, ConfigurationUpdate } from "./model";

export type Language = "zh" | "en";
export type Receipt = {
  state: "accepted" | "submitted" | "verified" | "conflict" | "unknown" | "failed";
  view?: Configuration;
  id?: string;
  error?: string;
};
export type ReadOptions = { page?: number; revision?: string; field?: string };

/** Bound to a single authenticated target by the entry point. No credentials or addresses in the form. */
export interface ComponentReader {
  readonly canList: boolean;
  readonly canRead: boolean;
  readonly historical?: boolean;
  readonly autoList?: boolean;
  readonly canEdit: boolean;
  listPids(signal: AbortSignal): Promise<string[]>;
  read(pid: string, language: Language, signal: AbortSignal, options?: ReadOptions): Promise<Configuration>;
  /** Optional for local sessions. Remote readers must not schedule tasks on a language change. */
  relabel?(view: Configuration, language: Language, signal: AbortSignal): Promise<Configuration>;
  preview?(file: File, view: Configuration, signal: AbortSignal): Promise<Configuration>;
  submit(patch: ConfigurationUpdate, language: Language, signal: AbortSignal,
    observe: (receipt: Receipt) => void, page?: number): Promise<Receipt>;
  check?(id: string, pid: string, revision: string, signal: AbortSignal): Promise<Receipt>;
}

export function dedicated(pid: string) {
  return /(^|[._-])(net|nm|vpn|dns|dhcp|wifi|nat|ppp|ipsec|iptables|nftables|modem|wire|wires)([._-]|$)|network|firewall|ethernet|portforward|masquerade|useradmin|identity|keystore|security|management\.bridge/i.test(pid);
}

export function canWriteComponent(reader: ComponentReader, view: Configuration) {
  return reader.canEdit && !reader.historical && !dedicated(view.pid) &&
    view.writable === true && view.updateEnabled === true && !!view.revision;
}

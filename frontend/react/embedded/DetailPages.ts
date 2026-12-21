// SPDX-License-Identifier: EPL-2.0
import { driversText } from "./i18n/drivers.ts";
import { metadataLocale, tr } from "./language.ts";
import type { Detail } from "./api";

type FetchPage = (
  pid: string, page: number, q: string, signal: AbortSignal, fresh: boolean, locale: "zh" | "en",
) => Promise<Detail>;
type Page = { data: Detail; expires: number; request: number };
type Flight = { promise: Promise<Detail>; controller: AbortController };

// One instance per authenticated workspace. Never persist channel values or drafts.
export class DetailPages {
  private sequence = 0;
  private generation = 0;
  private readonly pages = new Map<string, Page>();
  private readonly pending = new Map<string, Flight>();

  private readonly fetchPage: FetchPage;
  private readonly now: () => number;

  constructor(fetchPage: FetchPage, now = () => performance.now()) {
    this.fetchPage = fetchPage;
    this.now = now;
  }

  evict() {
    this.generation++;
    this.pages.clear();
  }

  clear() {
    this.evict();
    for (const job of this.pending.values()) job.controller.abort();
    this.pending.clear();
  }

  peek(pid: string, page: number, q: string, locale = metadataLocale()) {
    const entry = this.pages.get(JSON.stringify([pid, page, q, locale]));
    return entry && this.now() < entry.expires ? entry.data : undefined;
  }

  read(pid: string, page: number, q: string, fresh = false): Promise<Detail> {
    if (fresh) this.clear();
    const locale = metadataLocale();
    const key = JSON.stringify([pid, page, q, locale]);
    const cached = this.peek(pid, page, q, locale);
    if (cached) {
      const entry = this.pages.get(key)!;
      this.pages.delete(key);
      this.pages.set(key, entry);
      return Promise.resolve(cached);
    }
    const flight = this.pending.get(key);
    if (flight) return flight.promise;
    const request = ++this.sequence;
    const generation = this.generation;
    const controller = new AbortController();
    const promise = this.fetchPage(pid, page, q, controller.signal, fresh, locale)
      .then((data) => {
        controller.signal.throwIfAborted();
        if (data.item.pid !== pid || data.page !== page) throw new Error(tr(driversText.unexpectedDetailPage));
        if (generation !== this.generation) return data;
        // A delayed prefetch must never displace a more recent revision.
        for (const old of this.pages.values()) {
          if (old.data.item.pid === pid && old.request > request && old.data.revision !== data.revision)
            throw new Error(tr(driversText.configurationChangedReloadBeforeEditing));
        }
        // A changed revision invalidates all pages, including other search results.
        for (const [k, old] of this.pages) {
          if (old.data.item.pid === pid && old.data.revision !== data.revision) {
            this.pages.delete(k);
          }
        }
        if (data.revision) {
          this.pages.set(key, { data, expires: this.now() + 8000, request });
          while (this.pages.size > 32)
            this.pages.delete(this.pages.keys().next().value!);
        }
        return data;
      })
      .finally(() => {
        if (this.pending.get(key)?.controller === controller) this.pending.delete(key);
      });
    this.pending.set(key, { promise, controller });
    return promise;
  }
}

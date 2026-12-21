// SPDX-License-Identifier: EPL-2.0
export type LogRow = {
  id: string; text: string; priority: string; timestamp: number | null; details: string; stack: string; truncated: boolean;
};
export type Chunk = { rows: LogRow[]; before: string | null; after: string; catchingUp: boolean };
export type Direction = "latest" | "older" | "newer";
type Page = Pick<Chunk, "rows" | "before"> & { length: number };
export type WindowState = {
  pages: Page[]; before: string | null; after: string; catchingUp: boolean; awayFromHead: boolean;
};

// Keep complete page boundaries so an evicted page can be fetched again without losing any lines.
// Evict from the opposite end of the window to the user's current direction of travel.
export function appendWindow(previous: WindowState | undefined, data: Chunk, direction: Direction): WindowState {
  const older = direction === "older";
  const pages = direction === "latest" ? [] : previous?.pages.slice() ?? [];
  const incoming = { rows:data.rows, before:data.before, length:data.rows.reduce((size,row) =>
    size + row.text.length + row.details.length + row.stack.length,0) };
  if (data.rows.length) {
    if (older) pages.push(incoming);
    else pages.unshift(incoming);
  }
  let size = 0, count = 0;
  let awayFromHead = older && !!previous?.awayFromHead;
  for (const page of pages) { size += page.length; count += page.rows.length; }
  while (pages.length > 1 && (count > 2000 || size > 3 * 1024 * 1024)) {
    const drop = older ? pages.shift()! : pages.pop()!;
    count -= drop.rows.length;
    size -= drop.length;
    if (older) awayFromHead = true;
  }
  return { pages, before:older ? data.before : pages.at(-1)?.before ?? null,
    after:older ? previous!.after : data.after, catchingUp:data.catchingUp, awayFromHead };
}

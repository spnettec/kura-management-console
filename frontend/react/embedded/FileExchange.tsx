// SPDX-License-Identifier: EPL-2.0
import { configurationText } from "./i18n/configuration.ts";
import { useEffect, useRef, useState } from "react";
import { download, fileFrom, useAction } from "./actions";
import { tr } from "./language.ts";

type Props = {
  format: "CSV" | "JSON";
  help: string;
  filename: string;
  disabled: boolean;
  writable: boolean;
  read: (signal: AbortSignal) => Promise<string>;
  preview: (text: string, signal: AbortSignal) => Promise<() => boolean>;
};

// File input is local. The only write path remains the editor's normal guarded Save button.
export function FileExchange({ format, help, filename, read, preview, disabled, writable }: Props) {
  const action = useAction();
  const [open, show] = useState(false);
  const form = useRef<HTMLFormElement>(null);
  const csv = format === "CSV";
  const current = useRef({ disabled, writable });
  useEffect(() => { current.current = { disabled, writable }; }, [disabled, writable]);
  return <div className="file-exchange">
    <button type="button" aria-expanded={open} disabled={action.busy} onClick={() => { action.reset(); show(!open); }}>
      {format} {tr(configurationText.files)} {open ? "−" : "+"}
    </button>
    {open && <div>
      <p>{help}</p>
      <form ref={form} className="actions" onSubmit={e => {
        e.preventDefault();
        if (disabled || !writable) return;
        const input = new FormData(e.currentTarget);
        action.run(async signal => {
          const file = fileFrom(input, "source", (csv ? 4 : 2) * 1024 * 1024, csv ? /\.csv$/i : /\.json$/i);
          const text = new TextDecoder("utf-8", { fatal: true }).decode(await file.arrayBuffer());
          signal.throwIfAborted();
          if (!current.current.writable || current.current.disabled) return;
          const apply = await preview(text, signal);
          signal.throwIfAborted();
          if (!current.current.writable || current.current.disabled) return;
          const changed = apply();
          form.current?.reset();
          return changed ? tr(configurationText.draftLoadedReviewChangesBeforeSaving) :
            tr(configurationText.theFileMatchesTheGateway);
        }, false);
      }}>
        <button type="button" disabled={disabled || action.busy} onClick={() => action.run(async signal => {
          const text = await read(signal);
          signal.throwIfAborted();
          download(new Blob([text], { type: csv ? "text/csv;charset=utf-8" : "application/json" }), filename);
        }, false)}>{tr(configurationText.export)}{format}</button>
        {writable && <>
          <input aria-label={tr(configurationText.chooseFile)} name="source" type="file" accept={csv ? ".csv" : ".json"} required
            disabled={disabled || action.busy} />
          <button type="submit" disabled={disabled || action.busy}>{tr(configurationText.previewImport)}</button>
        </>}
      </form>
      {action.notice}
    </div>}
  </div>;
}

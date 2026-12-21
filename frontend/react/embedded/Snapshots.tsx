// SPDX-License-Identifier: EPL-2.0
import { commonText } from "./i18n/common.ts";
import { configurationText } from "./i18n/configuration.ts";
import { I18nProvider } from "../src/i18n/I18n";
import { SnapshotPanel, type SnapshotReader } from "../src/features/snapshots/SnapshotPanel";
import { ConfigurationPanel } from "../src/features/configuration/ConfigurationPanel";
import { ApiError } from "../src/api/errors";
import type { LocalSession } from "./api";
import { tr, type Language } from "./language";
import { localReader, localResult } from "./localReader";
import { useAction, download } from "./actions";
import { Page } from "./ui";
import { useState } from "react";
import { Launch, type Management } from "./ChangeReview";
import { LegacyFiles, SelectionDownload } from "./LegacyFiles";

function snapshots(api: LocalSession, admin: boolean): SnapshotReader {
  return {
    canList: true, canEdit: admin, autoList: true,
    async list(signal) {
      const response = await localResult(api.request<{ ids: number[] }>("configuration/v2/snapshots", { signal }));
      if (!Array.isArray(response.ids) || response.ids.some(id => !Number.isSafeInteger(id)))
        throw new ApiError("PROTOCOL_MISMATCH", 0);
      return response.ids.map(String);
    },
    async submit(action, latest, target, signal) {
      if (!admin) throw new ApiError("FORBIDDEN", 403);
      const query = new URLSearchParams({ expectedLatest: latest });
      if (action === "rollback" && target) query.set("id", target);
      const response = await localResult(api.request<{ id: string; action: string; previous: string }>(
        "local/v1/snapshot/" + action + "?" + query, { signal, method: "POST" }));
      if (response?.action !== action || response.previous !== latest ||
          (action === "rollback" ? response.id !== target : BigInt(response.id) <= BigInt(latest)))
        throw new ApiError("PROTOCOL_MISMATCH", 0);
      api.clearDetails();
      return { state: "completed", id: response.id };
    },
  };
}

function SnapshotDownload({ api, id, pid, exchange }: { exchange?: boolean; api: LocalSession; id: string; pid?: string }) {
  const action = useAction();
  function save(format: "xml" | "json") {
    if (!confirm(tr(configurationText.theExportMayContainSensitiveSettingsKeepThe))) return;
    void action.run(async signal => {
      const url = "local/v1/snapshot/files/download?" + new URLSearchParams({ id, format, ...(pid ? { pid } : {}) });
      const value = await api.request<Blob>(url, { signal, response: "blob", timeout: 90000 });
      if (!value.size || value.size > 24 * 1024 * 1024 || !value.type.startsWith("application/octet-stream"))
        throw new ApiError("PROTOCOL_MISMATCH", 0);
      download(value, "configuration-" + id + (pid ? "-" + pid.slice(0,80) : "") + "." + format);
    }, false);
  }
  return <div className="stack">
    <div className="controls">
      {!pid && exchange && <Launch label={tr(configurationText.exportSelection)} icon="transfer">
        {close => <SelectionDownload api={api} snapshot={id} close={close}/>}
      </Launch>}
      <button disabled={action.busy} onClick={() => save("xml")}>{pid ? tr(configurationText.exportComponentXml) : tr(configurationText.exportXml)}</button>
      <button disabled={action.busy} onClick={() => save("json")}>{pid ? tr(configurationText.exportComponentJson) : tr(configurationText.exportJson)}</button>
    </div>
    {!pid && <p className="muted">{tr(configurationText.forConfigurationExchangeExcludesTheUserStoreAnd)}</p>}
    {action.notice}
  </div>;
}

export default function Snapshots({ api, language, admin, files, access }: { access?: Management; files: boolean; api: LocalSession; language: Language; admin: boolean }) {
  const [generation, bump] = useState(0);
  return <Page title={tr(commonText.snapshots)} tools={access?.exchange &&
    <LegacyFiles scope="device" api={api} reload={() => bump(n => n+1)}/>}><div className="surface">
    <I18nProvider embeddedLocale={language}>
      <SnapshotPanel key={generation} reader={snapshots(api, admin)}
        details={id => <div className="stack" key={id}>
          {admin && files && <SnapshotDownload exchange={access?.exchange} api={api} id={id}/>}
          <ConfigurationPanel reader={localReader(api, false, id)}
            detailActions={admin && files ? view => <SnapshotDownload key={view.pid} api={api} id={id} pid={view.pid}/> : undefined}/>
        </div>}/>
    </I18nProvider>
  </div></Page>;
}

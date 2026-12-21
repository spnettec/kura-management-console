// SPDX-License-Identifier: EPL-2.0
import { RequestError, type LocalSession } from "./api";
import { ApiError } from "../src/api/errors";
import { dedicated, type ComponentReader, type Receipt } from "../src/features/configuration/ComponentReader";
import { configuration, configurationPids, type ConfigurationUpdate } from "../src/features/configuration/model";

const invalid = () => new ApiError("PROTOCOL_MISMATCH", 0);
const userStore = "org.eclipse.kura.internal.useradmin.store.RoleRepositoryStoreImpl";

export async function localResult<T>(reply: Promise<T>) {
  try { return await reply; }
  catch (error) {
    if (error instanceof RequestError) throw new ApiError(error.code, error.status);
    throw error;
  }
}

function decode({ value }: ConfigurationUpdate["properties"][number]) {
  if ("boolean" in value) return value.boolean;
  if ("text" in value) return value.text;
  if ("textArray" in value) return value.textArray.values;
  if ("booleanArray" in value) return value.booleanArray.values;
  throw invalid();
}

export type CloudScope = { root:string; factory:string; channel?:string };
export function localReader(api: LocalSession, admin: boolean, snapshot?: string, files = false, cloud?:CloudScope): ComponentReader {
  const scope = cloud ? new URLSearchParams(cloud).toString() : "";
  if (cloud && (snapshot!==undefined || files || !admin)) throw invalid();
  const current = snapshot === undefined;
  const history = "local/v1/snapshot?id=" + encodeURIComponent(snapshot ?? "");
  const reader: ComponentReader = {
    canList: true, canRead: true, autoList: true, canEdit: admin && current, historical: !current,
    async listPids(signal) {
      const data = await localResult(api.request<{ pids: unknown; id?: number }>(
        cloud ? "local/v1/cloud/scope?" + scope : current ? "configuration/v2/configurableComponents" : history, { signal }));
      if (!current && String(data?.id) !== snapshot) throw invalid();
      return configurationPids(data?.pids).filter(pid => pid !== userStore);
    },
    async read(pid, locale, signal, options) {
      if (pid === userStore) throw new ApiError("FORBIDDEN", 403);
      const query = new URLSearchParams({ pid, locale });
      if (options?.field) query.set("field", options.field);
      if (options?.page) query.set("page", String(options.page));
      if (options?.revision) query.set("revision", options.revision);
      const raw = await localResult(api.request<{ snapshot?: number }>(
        (cloud ? "local/v1/cloud/configuration?" + scope + "&" : current ? "local/v1/configuration?" : history + "&") + query, { signal }));
      const data = configuration(raw, pid);
      if (data.locale !== locale || (!current && (String(raw.snapshot) !== snapshot || data.writable || data.updateEnabled))
          || (options?.revision && data.revision !== options.revision)
          || data.fieldPage !== (options?.page ?? 0)
          || (options?.field && (data.properties.length !== 1 || data.properties[0].id !== options.field))) throw invalid();
      return data;
    },
    async relabel(view, language, signal) {
      // Re-read only this page, using the existing revision guard. Keep the loaded values,
      // deferred fields, permissions and the editor's current draft exactly as they were.
      const next = await reader.read(view.pid, language, signal, { page: view.fieldPage, revision: view.revision });
      if (next.revision !== view.revision || next.fieldCount !== view.fieldCount ||
          next.properties.length !== view.properties.length) throw invalid();
      const fields = new Map(next.properties.map(p => [p.id, p]));
      const properties = view.properties.map(property => {
        const field = fields.get(property.id);
        if (!field || field.type !== property.type ||
            (property.editable && !field.editable && !field.deferred)) throw invalid();
        const options = property.options?.map(option => {
          const item = field.options?.find(item => item.value === option.value);
          if (!item) throw invalid();
          return { ...option, label: item.label };
        });
        return { ...property, name: field.name, description: field.description, options };
      });
      return { ...view, locale: language, name: next.name, description: next.description, properties };
    },
    preview: admin && current && files ? async (file, view, signal) => {
      if (!file.size || file.size > 24 * 1024 * 1024 || file.name.length > 200 || !/\.(xml|json)$/i.test(file.name) ||
          /[\/\\\x00-\x1f]/.test(file.name) || file.name.includes("..")) throw new ApiError("INVALID_ARGUMENT", 400);
      const query = new URLSearchParams({ pid: view.pid, locale: view.locale, format: file.name.split(".").pop()!.toLowerCase() });
      const raw = await localResult(api.request("local/v1/snapshot/files/preview?" + query,
        { signal, method: "POST", body: file.slice(0, file.size, "application/octet-stream"), mutation: false }));
      return configuration(raw, view.pid);
    } : undefined,
    async submit(patch, locale, signal, observe, page): Promise<Receipt> {
      if (!admin || !current || dedicated(patch.pid)) throw new ApiError("FORBIDDEN", 403);
      const { pid, expectedRevision } = patch;
      const properties = Object.fromEntries(patch.properties.map(field => [field.id, decode(field)]));
      const result = await localResult(api.request<{ submitted: boolean; pid: string; previousRevision: string }>(
        cloud ? "local/v1/cloud/update?" + scope : "local/v1/configuration/update", { signal, body: { pid, expectedRevision, properties, locale } }));
      if (!result?.submitted || result.pid !== pid || result.previousRevision !== expectedRevision) throw invalid();
      observe({ state: "submitted" });
      // Read exactly the target. A submitted password or an unavailable read can never be claimed as verified.
      try {
        const view = await reader.read(pid, locale, signal, { page: page ?? 0 });
        if (view.revision && view.revision !== expectedRevision && patch.properties.every(item => {
          const field = view.properties.find(p => p.id === item.id);
          return field && !field.redacted && field.present && JSON.stringify(field.value) === JSON.stringify(decode(item));
        })) return { state: "verified", view };
        return { state: "submitted", view };
      } catch { return { state: "submitted" }; }
    },
  };
  return reader;
}

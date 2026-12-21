import { ApiError } from "../../api/errors";
import type { components } from "../../api/schema";

export type Configuration = Omit<components["schemas"]["KuraConfigurationView"], "properties"> & {
  properties: Property[];
  fieldCount?: number;
  fieldPage?: number;
  fieldPageSize?: number;
};
export type Property = components["schemas"]["KuraConfigurationProperty"] & { deferred?: boolean; bytes?: number };
export type ConfigurationUpdate = components["schemas"]["KuraConfigurationUpdate"];
const types = new Set(["STRING", "BOOLEAN", "BYTE", "SHORT", "INTEGER", "LONG", "FLOAT", "DOUBLE", "CHAR", "PASSWORD", "UNKNOWN"]);
const object = (v: unknown): v is Record<string, unknown> => !!v && typeof v === "object" && !Array.isArray(v);
const scalar = (v: unknown) => v === null || typeof v === "string" || typeof v === "boolean";
const invalid = () => new ApiError("PROTOCOL_MISMATCH", 0);
const readOnlyReasons = new Set(["NO_METATYPE", "LOCALIZATION_MISMATCH", "SECRET_OPTIONS", "UNSUPPORTED_CONTRACT"]);

export function isArrayProperty(field: Property): boolean {
  if (field.valueShape !== undefined) return field.valueShape !== "SCALAR";
  if (field.present && !field.redacted && field.value !== null && field.value !== undefined) return Array.isArray(field.value);
  return field.cardinality !== undefined && field.cardinality !== 0;
}

export function configuration(value: unknown, pid: string): Configuration {
  if (!object(value) || value.pid !== pid || !["en", "zh"].includes(String(value.locale)) ||
      !Array.isArray(value.properties) || value.properties.length > 512 ||
      [value.name, value.description].some(v => v !== undefined && typeof v !== "string")) throw invalid();
  if ((value.revision !== undefined && (typeof value.revision !== "string" || !/^[0-9a-f]{64}$/.test(value.revision))) ||
      [value.writable, value.updateEnabled].some(v => v !== undefined && typeof v !== "boolean")) throw invalid();
  if (value.componentKind !== undefined && !["CONFIGURABLE", "SELF_CONFIGURING"].includes(String(value.componentKind))) throw invalid();
  if (value.conditionalWrite !== undefined && !["PROVIDER_MONITOR", "COMPONENT_VIEW"].includes(String(value.conditionalWrite))) throw invalid();
  if (value.directConfigAdminCas !== undefined && value.directConfigAdminCas !== false) throw invalid();
  if (value.fieldCount !== undefined && (!Number.isSafeInteger(value.fieldCount) || Number(value.fieldCount) < value.properties.length ||
      Number(value.fieldCount) > 8192 || !Number.isSafeInteger(value.fieldPage) || Number(value.fieldPage) < 0 ||
      ![128, 512].includes(Number(value.fieldPageSize)))) throw invalid();
  const keys = new Set<string>();
  for (const field of value.properties) {
    if (!object(field) || typeof field.id !== "string" || keys.has(field.id) || !types.has(String(field.type)) ||
        typeof field.present !== "boolean" || typeof field.redacted !== "boolean" ||
        (field.editable !== undefined && typeof field.editable !== "boolean") ||
        (field.readOnlyReason !== undefined && (!readOnlyReasons.has(String(field.readOnlyReason)) || field.editable !== false)) ||
        [field.name, field.description, field.min, field.max].some(v => v !== undefined && typeof v !== "string") ||
        (field.options !== undefined && (!Array.isArray(field.options) || field.options.length > 64 ||
          field.options.some((option: unknown) => !object(option) || typeof option.value !== "string" ||
            (option.label !== undefined && typeof option.label !== "string"))))) throw invalid();
    if (field.cardinality !== undefined && (!Number.isInteger(field.cardinality) ||
        Number(field.cardinality) < -2147483648 || Number(field.cardinality) > 2147483647)) throw invalid();
    if (field.valueShape !== undefined) {
      if (!["SCALAR", "ARRAY", "COLLECTION"].includes(String(field.valueShape)) || field.cardinality === undefined ||
          (field.valueShape === "SCALAR" && Math.abs(Number(field.cardinality)) > 1) ||
          (field.valueShape === "ARRAY" && Number(field.cardinality) <= 0) ||
          (field.valueShape === "COLLECTION" && Number(field.cardinality) >= 0) ||
          (field.present && !field.redacted && field.value !== null &&
            Array.isArray(field.value) !== (field.valueShape !== "SCALAR"))) throw invalid();
    }
    if (field.deferred !== undefined && (field.deferred !== true || field.redacted !== true ||
      field.redaction !== "UNSUPPORTED" || field.editable !== false || !Number.isSafeInteger(field.bytes))) throw invalid();
    keys.add(field.id);
    if (field.redacted) {
      if (Object.hasOwn(field, "value") || !["SECRET", "UNSUPPORTED"].includes(String(field.redaction))) throw invalid();
    } else if (!Object.hasOwn(field, "value") || !(scalar(field.value) ||
        (Array.isArray(field.value) && field.value.length <= 256 && field.value.every(scalar)))) throw invalid();
  }
  return value as Configuration;
}


function enforce(field: Property, text: string) {
  const array = isArrayProperty(field);
  if (array) {
    let values: unknown;
    try { values = JSON.parse(text); } catch { throw new ApiError("INVALID_ARGUMENT", 0); }
    if (!Array.isArray(values)) throw new ApiError("INVALID_ARGUMENT", 0);
    for (const value of values) enforceScalar(field, String(value));
    return;
  }
  enforceScalar(field, text);
}

function enforceScalar(field: Property, text: string) {
  if (field.options?.length && !field.options.some(option => option.value === text)) throw new ApiError("INVALID_ARGUMENT", 0);
  if (field.type === "STRING" || field.type === "PASSWORD") {
    if (field.min !== undefined && text.length < Number(field.min)) throw new ApiError("INVALID_ARGUMENT", 0);
    if (field.max !== undefined && text.length > Number(field.max)) throw new ApiError("INVALID_ARGUMENT", 0);
  } else if (field.type === "CHAR") {
    if (field.min !== undefined && text < field.min) throw new ApiError("INVALID_ARGUMENT", 0);
    if (field.max !== undefined && text > field.max) throw new ApiError("INVALID_ARGUMENT", 0);
  } else if (["BYTE", "SHORT", "INTEGER", "LONG"].includes(field.type)) {
    if (!/^[-+]?\d+$/.test(text)) throw new ApiError("INVALID_ARGUMENT", 0);
    const value = BigInt(text);
    if (field.min !== undefined && value < BigInt(field.min)) throw new ApiError("INVALID_ARGUMENT", 0);
    if (field.max !== undefined && value > BigInt(field.max)) throw new ApiError("INVALID_ARGUMENT", 0);
  } else if (field.type === "FLOAT" || field.type === "DOUBLE") {
    const value = Number(text);
    if (!Number.isFinite(value)) throw new ApiError("INVALID_ARGUMENT", 0);
    if (field.min !== undefined && value < Number(field.min)) throw new ApiError("INVALID_ARGUMENT", 0);
    if (field.max !== undefined && value > Number(field.max)) throw new ApiError("INVALID_ARGUMENT", 0);
  }
}

export function configurationPatch(view: Configuration, selected: Record<string, string>): ConfigurationUpdate {
  if (!view.writable || !view.updateEnabled || !view.revision || !/^[0-9a-f]{64}$/.test(view.revision)) throw invalid();
  const properties: ConfigurationUpdate["properties"] = [];
  for (const [id, text] of Object.entries(selected)) {
    const field = view.properties.find(p => p.id === id);
    if (!field?.editable || field.type === "UNKNOWN" || new TextEncoder().encode(text).length > 16384) throw invalid();
    enforce(field, text);
    const array = isArrayProperty(field);
    const boolean = field.type === "BOOLEAN";
    if (array) {
      let values: unknown;
      try { values = JSON.parse(text); } catch { throw new ApiError("INVALID_ARGUMENT", 0); }
      if (!Array.isArray(values) || values.length > Math.min(256, Math.abs(field.cardinality!)) ||
          values.some(v => typeof v !== (boolean ? "boolean" : "string")) || (field.required && values.length === 0)) {
        throw new ApiError("INVALID_ARGUMENT", 0);
      }
      properties.push({ id, value: boolean ? { booleanArray: { values: values as boolean[] } } : { textArray: { values: values as string[] } } });
    } else if (boolean) {
      if (text !== "true" && text !== "false") throw new ApiError("INVALID_ARGUMENT", 0);
      properties.push({ id, value: { boolean: text === "true" } });
    } else {
      if (field.required && text === "") throw new ApiError("INVALID_ARGUMENT", 0);
      properties.push({ id, value: { text } });
    }
  }
  if (!properties.length || properties.length > 64) throw new ApiError("INVALID_ARGUMENT", 0);
  const patch = { pid: view.pid, expectedRevision: view.revision, properties };
  if (new TextEncoder().encode(JSON.stringify(patch)).length > 12000) throw new ApiError("RESOURCE_EXHAUSTED", 0);
  return patch;
}

export function configurationPids(value: unknown): string[] {
  if (!Array.isArray(value) || value.length > 10000 || value.some(v => typeof v !== "string" || !v || v.length > 512)) throw invalid();
  return [...new Set(value as string[])].sort();
}

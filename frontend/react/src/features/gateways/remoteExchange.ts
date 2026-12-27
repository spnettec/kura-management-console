// SPDX-License-Identifier: EPL-2.0
import { failure, type ExchangeClient, type RequestOptions } from "../../../embedded/api";

type Send = <T>(body: object, signal: AbortSignal) => Promise<T>;
type Apply = (id: string, fingerprint: string, signal: AbortSignal) => Promise<unknown>;
const chunk = 384 * 1024;
function encode(bytes: Uint8Array) {
  let text = "";
  for (let i=0;i<bytes.length;i+=8192) text+=String.fromCharCode(...bytes.subarray(i,i+8192));
  return btoa(text);
}

export function remoteExchange(send: Send, apply: Apply, confirmTarget: (id: string) => void, key: string): ExchangeClient {
  async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
    const signal = options.signal ?? new AbortController().signal;
    const [endpoint,query] = path.split("?");
    const args = new URLSearchParams(query);
    const invoke = async <V>(action: string, params: object = {}) => {
      signal.throwIfAborted();
      const result = await send<V & {problem?:string}>({kind:"exchange",request:{action,...params}},signal);
      if (result?.problem) throw failure(result.problem,422);
      return result;
    };
    switch (endpoint) {
      case "local/v1/exchange/snapshots":
        return invoke<T>("snapshots");
      case "local/v1/exchange/selection":
        return invoke<T>("selection",{snapshot:args.get("snapshot")});
      case "local/v1/components/receipt":
        return invoke<T>("receipt",{id:args.get("id")});
      case "local/v1/exchange/download": {
        const {token,size,sha256}=await invoke<{token:string; size:number; sha256:string}>("download",options.body as object);
        if (!token || !Number.isInteger(size) || size<=0 || size>48*1024*1024) throw failure("RESOURCE_EXHAUSTED");
        const file = new Uint8Array(size);
        for (let offset=0;offset<size;offset+=chunk) {
          const part = await invoke<{data:string;offset:number}>("fetch",{token,offset});
          const bytes = atob(part.data);
          if (bytes.length!==Math.min(size-offset,chunk) || part.offset!==offset+bytes.length) throw failure("READ_FAILED");
          for (let i=0;i<bytes.length;i++) file[offset+i]=bytes.charCodeAt(i);
        }
        const digest=await crypto.subtle.digest("SHA-256",file);
        if (Array.from(new Uint8Array(digest), n=>n.toString(16).padStart(2,"0")).join("")!==sha256) throw failure("READ_FAILED");
        return new Blob([file],{type:"application/octet-stream"}) as T;
      }
      case "local/v1/exchange/import": {
        if (options.review) {
          const {operationId, fingerprint}=options.review;
          return await apply(operationId,fingerprint,signal) as T;
        }
        const file=options.body;
        if (!(file instanceof Blob) || !file.size || file.size>48*1024*1024) throw failure("INVALID_ARGUMENT");
        const {token}=await invoke<{token:string}>("begin",{size:file.size});
        for(let offset=0;offset<file.size;offset+=chunk) {
          const data=encode(new Uint8Array(await file.slice(offset,offset+chunk).arrayBuffer()));
          const part=await invoke<{offset:number}>("append",{token,offset,data});
          if(part.offset!==Math.min(offset+chunk,file.size)) throw failure("READ_FAILED");
        }
        return invoke<T>("preview",{token,scope:args.get("scope"),format:args.get("format"),pid:args.get("pid")??"",
          inspect:args.has("inspect"),replace:args.has("replace"),empty:args.has("emptyStrings"),selection:options.selection??""});
      }
      default: throw failure("UNSUPPORTED");
    }
  }
  return { request, clearDetails() {}, confirmTarget, receiptKey: key };
}

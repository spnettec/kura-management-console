// SPDX-License-Identifier: EPL-2.0
// Keep the reference and lock compatible with RemoteIdentityRequestJournal in Web2.
// This is a same-origin storage key. Neither the page nor a GWT RPC is requested.
export const csrKey = "yofc.kura.remote-csr.reference.v1:" + location.origin + "/admin/denali/";
export const validId = (s:unknown):s is string => typeof s==="string"
  && /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/.test(s);
const validGateway = (s:unknown):s is string => typeof s==="string" && /^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$/.test(s);

export type CsrIntent = {context:string;request:string;gateway:string};
type RecordState = {intent?:CsrIntent;observed?:boolean;blocked?:boolean};
type RecordList = {context?:string|null;requests:Record<string,string>[]};

function encode(item:CsrIntent, observed:boolean) {
  if (!validId(item.context) || !validId(item.request) || !validGateway(item.gateway)) throw Error();
  return ["yofc-csr-reference-v1",item.context,item.request,item.gateway,observed?"OBSERVED":"UNKNOWN",""].join("\n");
}

function stored(oldKey:string):RecordState {
  const entry=localStorage.getItem(csrKey), old=localStorage.getItem(oldKey);
  let intent:CsrIntent|undefined, observed=false;
  if (entry!==null) {
    if (entry.length>512) throw Error();
    const [,context,request,gateway,state]=entry.split("\n");
    intent={context,request,gateway};
    observed=state==="OBSERVED";
    if (encode(intent,observed)!==entry) throw Error();
  }
  // Early React builds used a per-account JSON reference. Never discard a competing original.
  if (old!==null) {
    if (old.length>512) throw Error();
    const item:CsrIntent=JSON.parse(old);
    const previous=encode(item,false);
    if (old!==JSON.stringify({context:item.context,request:item.request,gateway:item.gateway})
        || (intent && previous!==encode(intent,false))) throw Error();
    intent=item;
    observed=false;
  }
  return {intent,observed};
}

export function readCsr(oldKey:string):RecordState {
  try {
    return {...stored(oldKey),blocked:!window.isSecureContext || !navigator.locks || !crypto.randomUUID};
  } catch {
    return {blocked:true};
  }
}

export function foundOriginal(data:RecordList|undefined, intent?:CsrIntent) {
  if (!intent || !data || data.context!==intent.context) return false;
  const rows=data.requests.filter(r=>r.requestId===intent.request);
  const row=rows[0];
  return rows.length===1 && row.gatewayId===intent.gateway && row.stageState!=="RECOVERY_REQUIRED"
    && /^[a-f0-9]{64}$/.test(row.publicKeySha256)
    && typeof row.csrPem==="string"
    && /^-----BEGIN CERTIFICATE REQUEST-----\r?\n[A-Za-z0-9+/=\r\n]+\r?\n-----END CERTIFICATE REQUEST-----\s*$/.test(row.csrPem);
}

export async function changeCsr(oldKey:string,item:CsrIntent,action:"reserve"|"observe"|"acknowledge",signal:AbortSignal) {
  if (!window.isSecureContext || !navigator.locks || !crypto.randomUUID) throw Error();
  await navigator.locks.request(csrKey,{ifAvailable:true}, lock=>{
    signal.throwIfAborted();
    if (!lock) throw Error();
    const {intent,observed}=stored(oldKey);
    if (action==="reserve") {
      if (intent) throw Error();
    } else if (!intent || encode(intent,false)!==encode(item,false)) throw Error();
    if (action==="acknowledge") {
      if (!observed) throw Error();
      localStorage.removeItem(csrKey);
      if (stored(oldKey).intent) throw Error();
      return;
    }
    const next=encode(item,action==="observe");
    localStorage.setItem(csrKey,next);
    if (localStorage.getItem(csrKey)!==next) throw Error();
    if (action==="observe" && localStorage.getItem(oldKey)!==null) {
      localStorage.removeItem(oldKey);
      if (!stored(oldKey).observed) throw Error();
    }
  });
}

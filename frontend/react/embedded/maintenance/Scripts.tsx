// SPDX-License-Identifier: EPL-2.0
import { commonText } from "../i18n/common.ts";
import { scriptsText } from "../i18n/scripts.ts";
import { useLayoutEffect, useId, useRef, useState } from "react";
import { type LocalSession, useResource } from "../api";
import { tr } from "../language";
import { Feedback, Icon, Page } from "../ui";

type Problem = { line: number; column: number; severity: "warning" | "error"; message: string };
type Report = { language: string; status: "valid" | "warning" | "invalid" | "unavailable"; errors: Problem[]; total: number };
type Engines = { languages: string[]; maxBytes: number };
const aliases = new Map([["javascript","js"],["ecmascript","js"],["py","python"]]);
const labels: Record<string,string> = {
  js: "JavaScript", javascript: "JavaScript", ecmascript: "JavaScript", groovy: "Groovy", python: "Python",
  py: "Python", wasm: "WebAssembly", "camel-java": "Camel Java", "camel-xml": "Camel XML", "camel-yaml": "Camel YAML",
};
export const scriptLanguageName = (lang: string) => Object.hasOwn(labels,lang) ? labels[lang] : lang;

// Kura metatype descriptions use |Editor:$language and |Editor:camel-$file.extension.
// Older providers may only expose the field ID, so keep fallbacks for known script handles.
export function scriptMode(id: string, description: string | undefined, read: (id: string) => string | undefined) {
  let mode = description?.match(/\|Editor:([a-zA-Z0-9$_.+-]+)/i)?.[1];
  if (!mode) {
    if (id === "script" || id === "condition" && read("language")) mode = "$language";
    else if (id === "initCode") mode = "$scriptEngineName";
    else if (id === "xml.data" && read("file.extension")) mode = "camel-$file.extension";
    else if (description?.includes("|code")) mode = "$language";
    else return;
  }
  return mode.replace(/\$([\w.-]+)/g,(_,key: string) => read(key) ?? "").toLowerCase().trim();
}

type EditorProps = {
  api: LocalSession; value: string; change: (value: string) => void; name: string;
  language?: string; disabled?: boolean;
};
export function ScriptEditor({ api, value, change, name, language, disabled }: EditorProps) {
  const standalone = language === undefined;
  const engines = useResource("validators",signal => api.request<Engines>("local/v1/scripts/languages",{signal}));
  const [selected, choose] = useState("");
  const [result, report] = useState<Report>();
  const [error, fail] = useState("");
  const [busy, setBusy] = useState(false);
  const text = useRef<HTMLTextAreaElement>(null);
  const numbers = useRef<HTMLDivElement>(null);
  const active = useRef<AbortController | undefined>(undefined);
  const input = useId();
  const languages = engines.data?.languages ?? [];
  const options = languages.filter(id => !languages.includes(aliases.get(id) ?? ""));
  const requested = language || (selected || (options.includes("js") ? "js" : options[0]));
  const current = languages.includes(requested) ? requested : languages.find(id =>
    (aliases.get(id) ?? id) === (aliases.get(requested) ?? requested));
  const limit = engines.data?.maxBytes ?? 262144;
  const bytes = new Blob([value]).size;
  const lines = value.split(/\r\n?|\n/).length;
  const tooLarge = bytes > limit;
  useLayoutEffect(() => {
    report(undefined); fail(""); setBusy(false);
    return () => { active.current?.abort(); active.current = undefined; };
  }, [current,value,language]);

  async function validate() {
    if (active.current || !current || disabled || tooLarge || !value.trim()) return;
    const controller = new AbortController();
    active.current = controller;
    const { signal } = controller;
    setBusy(true); fail(""); report(undefined);
    try {
      const reply = await api.request<Report>("local/v1/scripts/validate?language=" + encodeURIComponent(current), {
        body:new Blob([value], { type:"application/octet-stream" }), signal, mutation:false, timeout:60000,
      });
      if (reply.language !== current || !["valid","invalid","warning","unavailable"].includes(reply.status)
          || !Array.isArray(reply.errors)) throw new Error(tr(scriptsText.invalidValidationResponse));
      if (!signal.aborted) report(reply);
    } catch (e) { if (!signal.aborted) fail((e as Error).message); }
    finally { if (!signal.aborted) { active.current = undefined; setBusy(false); } }
  }

  function locate(issue: Problem) {
    const editor = text.current;
    if (!editor || issue.line < 1 || issue.line > lines) return;
    const source = editor.value.split("\n");
    const first = source.slice(0,issue.line - 1).reduce((count,s) => count + s.length + 1,0);
    const last = first + source[issue.line - 1].length;
    const start = Math.min(last,first + Math.max(0,issue.column - 1));
    editor.focus();
    editor.setSelectionRange(start,issue.column > 0 ? Math.min(start+1,last) : last);
    editor.scrollTop = Math.max(0,(issue.line - 3) * 22);
  }
  const statuses = {
    valid:tr(scriptsText.syntaxCheckPassed), warning:tr(scriptsText.checkedWithWarnings),
    invalid:tr(scriptsText.syntaxErrors), unavailable:tr(scriptsText.theEngineCouldNotValidateThisScript),
  };
  return <div className={"script-editor" + (standalone ? " standalone" : " inline")}>
    <div className="script-toolbar">
      {standalone || !language ? <label>{tr(scriptsText.language)}
        <select value={current ?? ""} disabled={!options.length || disabled} onChange={e => choose(e.target.value)}>
          {options.map(id => <option key={id} value={id}>{scriptLanguageName(id)}</option>)}
        </select>
      </label> : <span>{scriptLanguageName(language)}</span>}
      <button type="button" className="primary with-icon" disabled={!current || busy || tooLarge || !value.trim() || disabled}
        onClick={() => void validate()}>
        {busy ? <i className="spinner"/> : <Icon name="check" size={16}/>}
        {busy ? tr(scriptsText.checking) : tr(scriptsText.validateScript)}
      </button>
    </div>
    {current?.startsWith("camel-") && <p className="maint-warning">
      {tr(scriptsText.camelLoadsRouteDefinitionsInATemporaryContext)}</p>}
    {engines.error && <Feedback {...engines}/>}
    {!current && engines.data && <p className="maint-warning">{tr(scriptsText.thisValidatorIsNotInstalledOnTheGateway)}</p>}
    <div className="script-code">
      <div className="script-numbers" aria-hidden="true" ref={numbers}>
        {Array.from({length:Math.min(10000,lines)},(_,i) => i+1).join("\n")}
      </div>
      <textarea spellCheck={false} autoCapitalize="off" autoComplete="off" wrap="off" ref={text}
        id={input} aria-label={name} value={value} disabled={disabled} placeholder={tr(scriptsText.pasteCodeHere)}
        onChange={e => change(e.target.value)}
        onScroll={e => { if (numbers.current) numbers.current.scrollTop = e.currentTarget.scrollTop; }}
        onKeyDown={e => {
          if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); void validate(); }
        }}/>
    </div>
    <div className="script-meta"><span>{lines.toLocaleString()} {lines === 1 ? tr(scriptsText.line) : tr(commonText.lines)} · {bytes < 1024 ? bytes + " B" : (bytes/1024).toFixed(1) + " KiB"} / {limit/1024} KiB</span>
      {standalone && <span>{tr(scriptsText.validate)} ⌘ / Ctrl + Enter</span>}</div>
    {tooLarge && <p className="maint-warning" role="alert">{tr(scriptsText.scriptExceedsTheValidationLimit)}</p>}
    {error && <p className="maint-warning" role="alert">{error}</p>}
    {result && <div className={"script-result " + result.status}>
      <strong role="status">{statuses[result.status]}{result.total > 0 && " · " + result.total}</strong>
      {result.errors.map((issue,index) => <div className="script-issue" key={index}>
        {issue.line > 0 && <button type="button" onClick={() => locate(issue)} disabled={disabled}>
          {tr(scriptsText.lineNumber, { count: issue.line })}{issue.column > 0 && tr(scriptsText.columnNumber, { count: issue.column })}
        </button>}
        <pre>{issue.severity === "warning" && tr(scriptsText.warning)}{issue.message}</pre>
      </div>)}
      {result.total > result.errors.length && <p>{tr(scriptsText.showingTheFirst)}{result.errors.length}{tr(scriptsText.issues)}</p>}
    </div>}
  </div>;
}

export default function Scripts({ api }: { api: LocalSession }) {
  const [value, change] = useState("");
  return <Page title={tr(commonText.scriptValidation)}
    description={tr(scriptsText.checkSyntaxWithTheGatewaysLanguageServicesValidation)}
    tools={<button type="button" disabled={!value} onClick={() => {
      if (window.confirm(tr(scriptsText.clearTheCurrentScript))) change("");
    }}>{tr(commonText.clear)}</button>}>
    <section className="surface" data-dirty={!!value}>
      <ScriptEditor api={api} value={value} change={change} name={tr(scriptsText.scriptSource)}/>
    </section>
  </Page>;
}

// SPDX-License-Identifier: EPL-2.0
import { shellText } from "../i18n/shell.ts";
import {createContext,useContext,useEffect,useState,type ReactNode} from "react";
import {metadataLocale,tr} from "../language";
import type {LocalSession} from "../api";

type Theme={brand?:string;"title.zh"?:string;"title.en"?:string;logo?:string;favicon?:string;accent?:string;navigation?:string};
const Context=createContext<Theme>({});
const image=(url?:string)=>typeof url==="string" && /^data:image\/(png|jpeg|gif|x-icon);base64,[a-zA-Z0-9+/]+=*$/.test(url)?url:undefined;

export function ThemeProvider({children}:{children:ReactNode}) {
  const [theme,apply]=useState<Theme>({});
  useEffect(()=>{
    const controller=new AbortController();
    fetch("/console/skin/theme.json",{credentials:"omit",mode:"same-origin",redirect:"error",cache:"no-store",
      signal:AbortSignal.any([controller.signal,AbortSignal.timeout(4000)])})
      .then(r=>r.ok && r.headers.get("content-type")?.includes("application/json")?r.json():undefined)
      .then((data:Theme|undefined)=>{
        if (!data || controller.signal.aborted || typeof data!=="object") return;
        for(const [key,name] of [["accent","--green"],["navigation","--navy"]] as const) {
          const v=data[key];
          if (typeof v==="string" && /^#[0-9a-f]{6}$/i.test(v)) document.documentElement.style.setProperty(name,v);
        }
        const favicon=image(data.favicon);
        if (favicon) document.querySelector('link[rel="icon"]')?.setAttribute("href",favicon);
        apply(data);
      }).catch(()=>{ /* Optional branding has no effect on sign-in availability. */ });
    return ()=>controller.abort();
  },[]);
  return <Context.Provider value={theme}>{children}</Context.Provider>;
}
export function useBranding() {
  const theme=useContext(Context);
  const text=(name:keyof Theme,limit:number)=>typeof theme[name]==="string"?theme[name]?.slice(0,limit):"";
  const brand=text("brand",16) || "YOFC";
  const title=text(metadataLocale()==="zh"?"title.zh":"title.en",48)||tr(shellText.gatewayConsole);
  return {brand,title,logo:image(theme.logo)};
}

export function ComponentIcon({api,pid,factory}:{api:LocalSession;pid?:string;factory?:string}) {
  const [value,set]=useState<string>();
  useEffect(()=>{
    set(undefined);
    const query:Record<string,string>|undefined=factory?{factory}:pid?{pid}:undefined;
    if(!query)return;
    const controller=new AbortController();
    const {signal}=controller;
    api.request<{image?:string}>("local/v1/icons?"+new URLSearchParams(query),{signal})
      .then(x=>{if(!signal.aborted)set(image(x.image));}).catch(()=>{});
    return ()=>controller.abort();
  },[api,pid,factory]);
  return value?<img width="32" height="32" className="component-icon" alt="" src={value}/>:null;
}

import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type MouseEvent,
} from "react";

export function gatewayUrl(id: string, view = "resources") {
  return "/gateways?" + new URLSearchParams({ gateway: id, view });
}

function current() {
  const params = new URLSearchParams(location.search);
  return {
    id: location.pathname === "/gateways" ? params.get("gateway") : null,
    view: params.get("view") || "resources",
  };
}

// The server already serves /gateways. Query parameters keep deep links
// reloadable and leave the authenticated event stream running during navigation.
export function useGatewayRoute() {
  const [route, setRoute] = useState(current);
  const origin = useRef<{ element: HTMLElement; scroll: number } | null>(null);
  useEffect(() => {
    const update = () => setRoute(current());
    window.addEventListener("popstate", update);
    return () => window.removeEventListener("popstate", update);
  }, []);
  useLayoutEffect(() => {
    if (route.id) {
      window.scrollTo(0, 0);
    } else if (origin.current) {
      const { element, scroll } = origin.current;
      window.scrollTo(0, scroll);
      const target = element.isConnected
        ? element
        : document.querySelector<HTMLElement>(".fleet-search input");
      target?.focus({ preventScroll: true });
    }
  }, [route]);

  function follow(event: MouseEvent<HTMLAnchorElement>) {
    if (
      event.defaultPrevented ||
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    )
      return;
    event.preventDefault();
    const link = event.currentTarget;
    if (link.href === location.href) return;
    const depth = route.id ? (history.state?.gatewayDepth ?? 0) : 0;
    if (!link.search) {
      if (origin.current && depth > 0 && depth < history.length) {
        history.go(-depth);
        return;
      }
      history.replaceState(null, "", link.href);
    } else {
      if (!route.id) origin.current = { element: link, scroll: window.scrollY };
      history.pushState({ gatewayDepth: depth + 1 }, "", link.href);
    }
    setRoute(current());
  }
  return { ...route, follow };
}
export type GatewayRoute = ReturnType<typeof useGatewayRoute>;

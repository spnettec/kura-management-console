import type { Gateway } from "../../api/client";
export type Metric = "cpu" | "memory" | "heap";
export const metrics: Metric[] = ["cpu", "memory", "heap"];
export type Filter = "all" | "attention" | "off" | "unknown" | "good";
export const thresholds = { cpu: 85, memory: 85, heap: 90 };

export function reading(g: Gateway, key: Metric): number | undefined {
  if (g.enabled === false || !g.online || !g.health) return;
  const { cpuBasisPoints, memory, jvm } = g.health;
  const heap = jvm?.hotspot;
  if (key === "cpu")
    return cpuBasisPoints == null ? undefined : cpuBasisPoints / 100;
  if (key === "memory" && memory?.totalBytes)
    return (
      (100 * (memory.totalBytes - memory.availableBytes)) / memory.totalBytes
    );
  if (key === "heap" && heap?.heapCommittedBytes)
    return (100 * heap.heapUsedBytes) / heap.heapCommittedBytes;
}

export function healthOf(g: Gateway): Exclude<Filter, "all"> {
  if (g.enabled === false || !g.online) return "off";
  if (!g.kuraAvailable && g.health?.bridgeStatus === "DISCONNECTED")
    return "attention";
  if (metrics.some((k) => (reading(g, k) ?? 0) >= thresholds[k]))
    return "attention";
  if (reading(g, "cpu") == null || reading(g, "memory") == null)
    return "unknown";
  return "good";
}

export function pct(value?: number) {
  return value == null ? "—" : value.toFixed(1) + "%";
}
export function bytes(n?: number) {
  if (n == null) return "—";
  return n >= 2 ** 30
    ? (n / 2 ** 30).toFixed(2) + " GiB"
    : (n / 2 ** 20).toFixed(1) + " MiB";
}

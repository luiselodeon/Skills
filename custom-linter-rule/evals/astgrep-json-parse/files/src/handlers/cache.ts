import { safeJsonParse } from "../lib/json";

const myJSON = { parse: (s: string) => s.split(",") };

export function readCached(raw: string) {
  const parsed = safeJsonParse<{ ids: string[] }>(raw);
  return parsed.ok ? parsed.value.ids : myJSON.parse(raw);
}

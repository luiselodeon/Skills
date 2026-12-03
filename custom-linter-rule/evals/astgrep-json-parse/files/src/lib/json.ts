export type Result<T> = { ok: true; value: T } | { ok: false; error: Error };

export function safeJsonParse<T = unknown>(raw: string): Result<T> {
  try {
    return { ok: true, value: JSON.parse(raw) as T };
  } catch (e) {
    return { ok: false, error: e as Error };
  }
}

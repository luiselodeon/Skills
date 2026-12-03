// Module-level heartbeat for the whole app; intentionally lives for the page lifetime.
export function startHeartbeat(send) {
  return setInterval(() => send({ type: "heartbeat", at: Date.now() }), 30000);
}

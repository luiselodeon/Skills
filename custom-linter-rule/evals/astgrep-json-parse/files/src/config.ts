import { readFileSync } from "node:fs";

// Loaded once at boot. A broken config file must stop the process before it serves traffic.
export const config = JSON.parse(readFileSync(new URL("../config.json", import.meta.url), "utf8"));

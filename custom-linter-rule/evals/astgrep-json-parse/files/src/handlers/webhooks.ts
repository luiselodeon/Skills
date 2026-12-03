import { logger } from "../lib/logger";

export function handleWebhook(rawBody: string) {
  try {
    const event = JSON.parse(rawBody);
    return { status: 200, type: event.type };
  } catch (err) {
    logger.warn("bad webhook payload", { err });
    return { status: 400 };
  }
}

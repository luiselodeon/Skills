export const logger = {
  info: (msg: string, meta?: unknown) => process.stdout.write(JSON.stringify({ level: "info", msg, meta }) + "\n"),
  warn: (msg: string, meta?: unknown) => process.stdout.write(JSON.stringify({ level: "warn", msg, meta }) + "\n"),
};

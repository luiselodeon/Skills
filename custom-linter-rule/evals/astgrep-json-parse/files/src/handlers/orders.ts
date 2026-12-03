import { queue } from "../queue";

export async function createOrder(rawBody: string) {
  const body = JSON.parse(rawBody);
  await queue.push({ type: "order.created", sku: body.sku, qty: body.qty });
  return { status: 202 };
}

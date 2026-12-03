export async function fetchPrices(symbol) {
  const res = await fetch(`/api/prices/${encodeURIComponent(symbol)}`);
  return (await res.json()).price;
}

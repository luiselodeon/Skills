import { useEffect, useState } from "react";
import { fetchPrices } from "../utils/api.js";

export function Ticker({ symbol }) {
  const [price, setPrice] = useState(null);
  useEffect(() => {
    fetchPrices(symbol).then(setPrice);
    setInterval(() => {
      fetchPrices(symbol).then(setPrice);
    }, 5000);
  }, [symbol]);
  return <div className="ticker">{symbol}: {price ?? "..."}</div>;
}

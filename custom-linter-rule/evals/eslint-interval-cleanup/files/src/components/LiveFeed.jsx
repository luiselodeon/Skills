import React from "react";

export function LiveFeed({ source }) {
  const [items, setItems] = React.useState([]);
  React.useEffect(() => {
    const id = window.setInterval(async () => {
      const res = await fetch(source);
      setItems(await res.json());
    }, 10000);
    console.debug("polling", id);
  }, [source]);
  return <ul>{items.map((i) => <li key={i.id}>{i.text}</li>)}</ul>;
}

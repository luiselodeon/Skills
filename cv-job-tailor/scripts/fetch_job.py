#!/usr/bin/env python3
"""
fetch_job.py
Descarga una vacante de LinkedIn/Indeed y la guarda como texto. Normaliza la URL de LinkedIn a /jobs/view/<id>/
y detecta muros de login/captcha. Código de salida 3 = bloqueada: pide al usuario que pegue el texto.
Uso:
  python fetch_job.py --url "<url>" --out vacante.md
"""

import argparse
import html
import re
import sys
import urllib.request


def normalize(url):
    m = re.search(r"(?:currentJobId=|/jobs/view/(?:[^/?]*-)?)(\d{6,})", url)
    return f"https://www.linkedin.com/jobs/view/{m.group(1)}/" if "linkedin.com" in url and m else url


def to_text(raw):
    raw = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", raw)
    raw = re.sub(r"(?i)<(br|/p|/li|/h\d|/div)[^>]*>", "\n", raw)
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return re.sub(r"\n\s*\n+", "\n\n", re.sub(r"[ \t]+", " ", text)).strip()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    url = normalize(a.url)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "es,en;q=0.8"})
        with urllib.request.urlopen(req, timeout=20) as r:
            text = to_text(r.read().decode("utf-8", "ignore"))
    except Exception as e:
        print(f"BLOQUEADA: {e}", file=sys.stderr)
        sys.exit(3)
    if len(text) < 400 or re.search(r"authwall|captcha|sign in to|inicia sesión|verify you are human", text, re.I):
        print("BLOQUEADA: muro de login/captcha o contenido insuficiente; pide el texto pegado.", file=sys.stderr)
        sys.exit(3)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(f"<!-- fuente: {url} -->\n\n{text}\n")
    print(f"Vacante guardada en {a.out} ({len(text)} caracteres) desde {url}")


if __name__ == "__main__":
    main()

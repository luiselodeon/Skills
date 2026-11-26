#!/usr/bin/env python3
"""
init_application.py
Resuelve rutas, calcula el slug de LinkedIn, crea la carpeta de la postulación y detecta archivos nuevos
en la carpeta del perfil (posteriores a sources.updated). Imprime JSON.
Uso:
  python init_application.py --linkedin https://www.linkedin.com/in/usuario/ --company "Acme" [--base RUTA] [--date AAAA-MM-DD]
"""

import argparse
import datetime
import json
import os
import re
import sys

SOURCE_EXT = {".pdf", ".docx", ".md", ".txt", ".json"}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--linkedin", required=True)
    p.add_argument("--company", required=True)
    p.add_argument("--base", help="Carpeta del perfil; por defecto ~/cv-job-tailor/<slug>")
    p.add_argument("--date", default=datetime.date.today().isoformat())
    a = p.parse_args()

    m = re.search(r"linkedin\.com/in/([^/?#]+)", a.linkedin)
    if not m:
        sys.exit("URL de LinkedIn no válida: se esperaba linkedin.com/in/<usuario>")
    slug = m.group(1)
    profile_dir = os.path.abspath(os.path.expanduser(a.base or os.path.join("~", "cv-job-tailor", slug)))
    profile_path = os.path.join(profile_dir, "profile.json")
    company = re.sub(r"[^\w-]+", "-", a.company.strip()).strip("-") or "empresa"
    app_dir = os.path.join(profile_dir, "aplicaciones", f"{a.date}_{company}")
    os.makedirs(app_dir, exist_ok=True)

    sources, updated = {}, None
    if os.path.exists(profile_path):
        with open(profile_path, encoding="utf-8") as f:
            sources = json.load(f).get("sources", {})
        updated = sources.get("updated")
    cutoff = datetime.datetime.fromisoformat(updated).timestamp() if updated else 0

    candidates = []
    if os.path.isdir(profile_dir):
        for name in os.listdir(profile_dir):
            full = os.path.join(profile_dir, name)
            if (os.path.isfile(full) and name != "profile.json" and os.path.splitext(name)[1].lower() in SOURCE_EXT
                    and os.path.getmtime(full) > cutoff):
                candidates.append(full)

    print(json.dumps({
        "slug": slug, "profile_dir": profile_dir, "profile_path": profile_path,
        "profile_exists": os.path.exists(profile_path),
        "linkedin_checked": bool(sources.get("linkedin_checked")), "pdf_cv_checked": bool(sources.get("pdf_cv_checked")),
        "sources_updated": updated, "new_source_files": candidates, "app_dir": app_dir,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

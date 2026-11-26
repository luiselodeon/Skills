# Formato de `profile.json`

Mismo esquema de `cv_template.json` (sin `section_order`), con **todo** el historial (no solo lo relevante a una vacante), más:

```json
"additional_experience": [{"title": "", "issuer": "", "date": "", "description": ""}],
"volunteering": [],
"facts": ["Datos confirmados por el usuario que no están en su CV: p. ej. 'El chatbot de Cimiento atendía ~300 conversaciones/semana'"],
"github_cache": {"usuario/repo": {"pushed": "AAAA-MM-DD", "readme": "extracto"}},
"sources": {
  "linkedin": "<url>",
  "github": "<url>",
  "linkedin_checked": true,
  "pdf_cv_checked": true,
  "updated": "AAAA-MM-DD"
}
```

- `linkedin_checked`: `true` solo si se extrajo información del perfil de LinkedIn (vía web o PDF exportado); `false` si bloqueó o no se ha revisado.
- `pdf_cv_checked`: `true` si se leyó e integró al menos un CV en PDF del usuario.
- `github_cache`: lo escribe `fetch_github.py --cache`; no lo edites a mano.
- `sources.updated`: fecha de la última integración; `init_application.py` la usa para detectar archivos nuevos.

## Fusionar fuentes
Combina todas las fuentes (archivos de la carpeta, PDF de CV, PDF de LinkedIn, lectura web) conservando el historial completo y sin duplicar registros. Si hay discrepancias de fechas o puestos, confírmalas con el usuario antes de asumir. Si no hay nada legible, pide que pegue su experiencia o comparta el PDF; no inventes un perfil a partir de la URL.

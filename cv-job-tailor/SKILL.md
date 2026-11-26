---
name: cv-job-tailor
description: Adapta un CV a una vacante concreta y entrega un PDF de una página optimizado para ATS y reclutadores, más un reporte de compatibilidad. Pide LinkedIn, GitHub y el link de la vacante (LinkedIn o Indeed), guarda un perfil persistente para reutilizarlo en futuras postulaciones y genera el CV en español o inglés. Usa esta skill siempre que alguien comparta una vacante, oferta, job posting o link de LinkedIn/Indeed jobs, o pida "adaptar/hacer/optimizar mi CV", "CV para este puesto", "resume for this job", "aplicar a", "postularme", "ajustar mi currículum", "carta de presentación", quiera saber qué tan bien encaja en un puesto o traducir su CV, aunque no mencione la skill.
---

# CV Job Tailor

Objetivo: un CV de **una página**, en **PDF**, que un reclutador entienda en 10 segundos y que un ATS puntúe alto para *esta* vacante, sin afirmar nada que la persona no pueda defender en una entrevista.

## Archivos

- **Perfil** (persistente, fuente de verdad): `~/cv-job-tailor/<slug>/profile.json` (o la ruta indicada), con `<slug>` = usuario de LinkedIn. Esquema en `references/profile-schema.md`.
- **Cada postulación**: `<perfil>/aplicaciones/<AAAA-MM-DD>_<empresa>/` con `vacante.md` (los anuncios se borran), `vacante.json`, `cv.json`, `reporte.md`, `CV_<Nombre>_<Empresa>.pdf` y el `.docx` intermedio. Si el usuario da una sola ruta base, guarda ahí `profile.json` y lo exportado.
- `references/`: `cv_template.json` (esquema de `cv.json`), `vacante_template.json`, `reporte_template.md`, `profile-schema.md`, `writing-guide.md` (redacción y carta de presentación).
- `scripts/`: `init_application.py`, `fetch_job.py`, `fetch_github.py`, `check_keywords.py`, `export_cv.py`. Ejecútalos con `python scripts/<x>.py --help` si dudas de los argumentos.

## Principio rector: verdad antes que keywords

Un CV con logros inventados se cae en la primera entrevista técnica y quema la candidatura. Por eso:
- No inventes métricas, tecnologías, roles, fechas ni certificaciones. Si una cifra haría más fuerte un bullet y no la tienes, pregúntala (paso 4).
- Puedes **reformular** (mejores verbos, el término exacto de la vacante para algo que la persona sí hizo) y **reordenar/priorizar**. No puedes **añadir** hechos.
- Un requisito sin evidencia va al reporte de brechas, no al CV.

## Flujo

### 1. Pedir los datos (un solo mensaje)
Si el usuario no los dio ya, pide de una vez: (1) link de **LinkedIn**; (2) **GitHub** (opcional); (3) link de la **vacante** (LinkedIn/Indeed) o su texto; (4) ruta donde guardar perfil y PDF (opcional; por defecto `~/cv-job-tailor/<slug>/`); (5) PDF de un CV anterior (opcional); (6) idioma si no quiere el de la vacante.

Avisa que LinkedIn e Indeed suelen bloquear la lectura automática, así que conviene compartir **el PDF de su perfil de LinkedIn** (*Más → Guardar en PDF*) y tener a la mano el texto de la vacante. Pedirlo desde el inicio ahorra una vuelta.

### 2. Cargar o crear el perfil
```bash
python scripts/init_application.py --linkedin <url> --company "<Empresa>" [--base <ruta>]
```
Devuelve JSON: carpeta y ruta del perfil, si existe, `linkedin_checked`/`pdf_cv_checked`, `sources_updated`, `new_source_files` (archivos posteriores a la última actualización) y `app_dir` (ya creada).

- **`profile_exists` y ambos checks `true` y `new_source_files` vacío y nada nuevo del usuario**: usa `profile.json` tal cual, **sin volver a buscar en la web** al usuario. Dile la fecha de `sources_updated` y pregunta solo si hay algo nuevo (empleo, certificación, proyecto).
- **Algún check `false` o hay archivos nuevos**: extrae solo las fuentes faltantes/nuevas e intégralas sin duplicar; actualiza los booleanos y `sources.updated`.
- **No existe**: constrúyelo combinando todas las fuentes (archivos de la carpeta, PDF de CV/LinkedIn, lectura web de LinkedIn si es legible; no insistas ante el muro de login). Reglas de fusión y esquema en `references/profile-schema.md`.

Guárdalo antes de seguir y di dónde quedó: la próxima vez solo hará falta el link de la vacante.

### 3. Leer y analizar la vacante
```bash
python scripts/fetch_job.py --url "<url>" --out "<app_dir>/vacante.md"
```
Normaliza la URL de LinkedIn y detecta login/captcha (código 3 → pide el texto pegado y guárdalo tú en `vacante.md`).

Extrae a `vacante.json` (esquema en `references/vacante_template.json`): **must-have**, **nice-to-have**, **keywords exactas** tal como están escritas (el ATS compara cadenas: "Power BI", "scikit-learn", "LLMs"), seniority, idioma, empresa y puesto.

### 4. Cruce con el perfil y preguntas
Para cada must-have y keyword busca evidencia en `profile.json` y GitHub. Clasifica: ✅ cubierto · 🟡 parcial/transferible · ❌ sin evidencia.

```bash
python scripts/fetch_github.py --user <url-github> --readme --top 6 --cache "<profile.json>" python flask "machine learning"
```
`--cache` reutiliza READMEs ya leídos (se guardan en `github_cache`) y respeta el límite de la API; con `GITHUB_TOKEN` en el entorno el límite sube. Lee el README antes de elegir proyectos.

Si hay 🟡/❌ en must-haves o bullets clave sin resultado medible, haz **una sola ronda** de máximo 3–4 preguntas concretas. Guarda cada respuesta útil en `facts` de `profile.json`. Si el usuario quiere ir directo, sigue sin esos datos y anótalos en el reporte.

### 5. Redactar el CV
Construye `cv.json` con el esquema de `references/cv_template.json`, seleccionando del perfil solo lo que sirve a esta vacante. Sigue `references/writing-guide.md` (headline, summary, bullets, skills, orden de secciones, idioma, longitud).

### 6. Revisión antes de exportar
```bash
python scripts/check_keywords.py --cv "<app_dir>/cv.json" --vacante "<app_dir>/vacante.json"
```
- [ ] Cada must-have ✅ aparece con la keyword exacta (el script lo mide; `exact_case: false` = revisa la escritura).
- [ ] Ningún dato que no esté en `profile.json` o en lo que respondió el usuario.
- [ ] Ningún bullet repite verbo inicial ni pasa de dos líneas.
- [ ] Idioma y fechas consistentes.
- [ ] ≈ 450–550 palabras (el script reporta `words`).

### 7. Exportar a PDF
Dependencias: `pip install python-docx docx2pdf pypdf` (`docx2pdf` usa Word; sin Word, el script usa LibreOffice).

```bash
python scripts/export_cv.py --data "<app_dir>/cv.json" --format pdf --output "<ruta>/CV_<Nombre>_<Empresa>.pdf"
```
Usa la ruta que indicó el usuario (un `.pdf` tal cual) o `<app_dir>/CV_<Nombre>_<Empresa>.pdf`. El script imprime `PAGINAS: N` y **termina con error si pasa de una página**: recorta `cv.json` y reexporta. Revisa visualmente que no haya texto cortado. Si la conversión falla, entrega el `.docx` y di qué falta instalar.

### 8. Entregar
Escribe `reporte.md` en `app_dir` con `references/reporte_template.md` y respóndelo al usuario (ruta del PDF, compatibilidad, keywords incluidas, brechas, cómo cerrarlas, datos que mejorarían el CV, ruta del perfil). El reporte vale tanto como el CV: dice dónde está fuerte, qué le van a preguntar y qué no conviene afirmar. Si pide carta de presentación, sigue la sección correspondiente de `references/writing-guide.md`.

# custom-linter-rule-gemini

Versión para **Gemini CLI / Antigravity CLI** de [`custom-linter-rule`](../custom-linter-rule/). Convierte una regla de tu equipo ("no hagas X en el código") en una revisión automática que se ejecuta en cada cambio.

---

## Para todos: ¿qué es esto y para qué sirve?

### La idea en una frase

Un **linter** es un programa que lee el código y avisa cuando algo está mal, igual que el corrector ortográfico de Word subraya una palabra mal escrita. Esta skill le enseña a Gemini a **crear correctores nuevos** para los errores que *tu* equipo comete una y otra vez.

### ¿Por qué no basta con escribirlo en un documento?

Las reglas escritas en un documento (un manual, un `GEMINI.md` o un `AGENTS.md`) se olvidan. Las personas y los agentes de IA las pasan por alto o encuentran pretextos para saltárselas. Una regla automática no se olvida: si alguien comete el error, el sistema lo marca **antes** de que llegue a producción.

**Ejemplo real:** un equipo tuvo dos fallas en un mes por el mismo descuido en el código. Cada vez alguien lo señalaba en la revisión, y aun así se volvía a colar. Con esta skill, Gemini crea una regla que detecta ese descuido de forma automática y explica cómo corregirlo.

### ¿Qué hace Gemini por ti?

1. **Entiende el problema**: qué error quieres evitar, de dónde viene (un incidente, un comentario que se repite) y dónde aplica.
2. **Busca la solución más simple**: a veces no hace falta programar nada, basta con activar una opción que tu herramienta ya tiene.
3. **Prepara ejemplos de prueba**: casos buenos que **no** deben marcarse y casos malos que **sí**.
4. **Crea la regla** y comprueba que pase todas las pruebas.
5. **Escribe un mensaje de error claro**: qué está mal, por qué importa y qué hacer en su lugar.
6. **La prueba primero solo como aviso**: la corre sobre todo el proyecto sin bloquear a nadie, revisa cada alerta y solo después recomienda volverla obligatoria.

### ¿Cómo la uso?

Basta con pedírselo a Gemini (Gemini CLI o Antigravity CLI) con tus propias palabras. No necesitas usar términos técnicos. Por ejemplo:

- *"Cada semana alguien sube código que llama a la base de datos directamente desde la pantalla. ¿Puedes hacer que eso se detecte solo?"*
- *"En las revisiones siempre repetimos 'no uses `console.log`, usa el logger'. Automatízalo."*
- *"Tuvimos una caída porque un dato mal formado tiró el servidor. Quiero que eso no vuelva a pasar."*

También puedes llamarla directamente escribiendo `/custom-linter-rule-gemini`.

### ¿Qué recibo al final?

- La regla funcionando en tu proyecto.
- Sus pruebas automáticas.
- Un breve documento con ejemplos de código **incorrecto** y **correcto**.
- Un resumen: cuántos problemas encontró en el código actual, cuáles eran reales y si recomienda activarla como **aviso** o como **bloqueo**.

### Preguntas frecuentes

- **¿Va a romper mi proyecto?** No de entrada. La regla empieza en modo aviso, y Gemini solo propone volverla obligatoria después de comprobar que no marca código correcto.
- **¿Funciona con cualquier lenguaje?** Tiene guías detalladas para JavaScript/TypeScript, Python y herramientas que sirven para muchos lenguajes (ast-grep, Semgrep, Biome).
- **¿Y si mi problema no necesita una regla?** Gemini te lo dirá. A veces la mejor solución es cambiar el diseño del código o configurar algo que ya existe.

---

## Para personas técnicas

### Instalación

| Alcance | Destino |
|---|---|
| Personal (todos tus proyectos) | `~/.gemini/config/skills/custom-linter-rule-gemini/` |
| Solo un proyecto (se comparte vía git) | `<proyecto>/.agents/skills/custom-linter-rule-gemini/` |

```bash
# macOS / Linux / Git Bash, desde la raíz del repositorio Skills
mkdir -p ~/.gemini/config/skills
cp -r custom-linter-rule-gemini ~/.gemini/config/skills/
```

```powershell
# Windows PowerShell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.gemini\config\skills" | Out-Null
Copy-Item -Recurse custom-linter-rule-gemini "$env:USERPROFILE\.gemini\config\skills\"
```

También puedes registrar la carpeta del clon sin copiarla mediante `entries` en `~/.gemini/config/skills.json` o `<proyecto>/.agents/skills.json`. Al iniciar `agy` la skill se descubre sola; se activa según su `description` o con `/custom-linter-rule-gemini`.

**Dependencias:** ninguna propia. Usa el linter que ya tenga el proyecto (ESLint 9, Ruff/Flake8/pytest, `@ast-grep/cli`, Semgrep o Biome 2.x). Semgrep en Windows requiere WSL o Docker.

### Flujo que sigue

| Paso | Qué produce |
|---|---|
| 0. Detectar stack | Motor elegido según lo que ya corre en CI (`eslint.config.*`, `pyproject.toml`, `sgconfig.yml`, `biome.json`…) |
| 1. Especificar invariante | Spec con id, invariante, origen, alcance, violaciones y *look-alikes*. Recorre la escalera **tipos/API → configurar regla existente → patrón declarativo → regla AST propia** y se detiene en el primer escalón suficiente |
| 2. Fixtures (TDD) | Casos `valid`/`invalid` que fijan `messageId`/código, línea, columna y `output` del fix; se ven fallar antes de implementar |
| 3. Implementación | Selectores AST angostos, resolución de alias/scope, por archivo, sin I/O |
| 4. Diagnóstico | Mensaje `qué → por qué → qué hacer`; `fix` solo si preserva semántica, si no `suggestion` |
| 5. Calibración | Ejecución en `warn` sobre todo el repo, triage TP/FP (cada FP pasa a fixture `valid`), medición de tiempo y plan warn → error o baseline |

Las reglas y sus tests se colocan fuera del código de aplicación (`eslint-rules/`, `tools/lint_rules/`, `lint/`), para que un cambio de producto no pueda debilitar la verificación que lo juzga.

### Motores soportados

| Motor | Referencia | Cubre |
|---|---|---|
| ESLint (JS/TS) | [`references/eslint.md`](references/eslint.md) | `no-restricted-syntax`/`no-restricted-imports`, plugin local en flat config, `RuleTester` con `node:test`, scope y alias, `fix`/`suggest`, reglas con tipos, `TIMING=1` |
| Python | [`references/python-ast.md`](references/python-ast.md) | Ruff `TID251` (banned-api) con `per-file-ignores`, checker `ast.NodeVisitor` con mapa de imports, plugin Flake8, CLI standalone con `# noqa`, pytest |
| Declarativos | [`references/declarative.md`](references/declarative.md) | ast-grep (`sg test` + snapshots, `ast-grep-ignore`), Semgrep (`--test` con `ruleid:`/`ok:`), GritQL en Biome |

### Estructura

```text
custom-linter-rule-gemini/
├── README.md                 # Este archivo
├── SKILL.md                  # Instrucciones que carga Gemini (en inglés)
└── references/               # Se leen bajo demanda, solo la del motor elegido
    ├── eslint.md
    ├── python-ast.md
    └── declarative.md
```

### Evaluación

Las instrucciones son las mismas que las de la versión para Claude, así que esta versión no tiene casos de evaluación propios. Los casos y resultados están en [`custom-linter-rule/`](../custom-linter-rule/). Ahí la detección fue igual con y sin la skill (27/27 frente a 23/27 aserciones); la diferencia estuvo en la calidad del proceso: tests que fijan línea y columna, mensajes de causa raíz y documentación de la regla.

### Limitaciones conocidas

- Esta versión no se ha evaluado directamente en Gemini CLI.
- Las guías de Semgrep y GritQL/Biome no tienen casos de evaluación propios todavía.
- La API de plugins GritQL de Biome es reciente; verifica la versión instalada antes de usarla.
- Ruff no admite plugins: si su configuración no alcanza, la skill propone un checker aparte que corre junto a Ruff.

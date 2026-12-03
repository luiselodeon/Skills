# custom-linter-rule

Convierte una regla de tu equipo ("no hagas X en el código") en una revisión automática que se ejecuta en cada cambio.

---

## Para todos: ¿qué es esto y para qué sirve?

### La idea en una frase

Un **linter** es un programa que lee el código y avisa cuando algo está mal, igual que el corrector ortográfico de Word subraya una palabra mal escrita. Esta skill le enseña a Claude a **crear correctores nuevos** para los errores que *tu* equipo comete una y otra vez.

### ¿Por qué no basta con escribirlo en un documento?

Las reglas escritas en un documento (un manual o un `CLAUDE.md`) se olvidan. Las personas y los agentes de IA las pasan por alto o encuentran pretextos para saltárselas. Una regla automática no se olvida: si alguien comete el error, el sistema lo marca **antes** de que llegue a producción.

**Ejemplo real:** un equipo tuvo dos fallas en un mes por el mismo descuido en el código. Cada vez alguien lo señalaba en la revisión, y aun así se volvía a colar. Con esta skill, Claude crea una regla que detecta ese descuido de forma automática y explica cómo corregirlo.

### ¿Qué hace Claude por ti?

1. **Entiende el problema**: qué error quieres evitar, de dónde viene (un incidente, un comentario que se repite) y dónde aplica.
2. **Busca la solución más simple**: a veces no hace falta programar nada, basta con activar una opción que tu herramienta ya tiene.
3. **Prepara ejemplos de prueba**: casos buenos que **no** deben marcarse y casos malos que **sí**.
4. **Crea la regla** y comprueba que pase todas las pruebas.
5. **Escribe un mensaje de error claro**: qué está mal, por qué importa y qué hacer en su lugar.
6. **La prueba primero solo como aviso**: la corre sobre todo el proyecto sin bloquear a nadie, revisa cada alerta y solo después recomienda volverla obligatoria.

### ¿Cómo la uso?

Basta con pedírselo a Claude Code con tus propias palabras. No necesitas usar términos técnicos. Por ejemplo:

- *"Cada semana alguien sube código que llama a la base de datos directamente desde la pantalla. ¿Puedes hacer que eso se detecte solo?"*
- *"En las revisiones siempre repetimos 'no uses `console.log`, usa el logger'. Automatízalo."*
- *"Tuvimos una caída porque un dato mal formado tiró el servidor. Quiero que eso no vuelva a pasar."*

También puedes llamarla directamente escribiendo `/custom-linter-rule` en Claude Code.

### ¿Qué recibo al final?

- La regla funcionando en tu proyecto.
- Sus pruebas automáticas.
- Un breve documento con ejemplos de código **incorrecto** y **correcto**.
- Un resumen: cuántos problemas encontró en el código actual, cuáles eran reales y si recomienda activarla como **aviso** o como **bloqueo**.

### Preguntas frecuentes

- **¿Va a romper mi proyecto?** No de entrada. La regla empieza en modo aviso, y Claude solo propone volverla obligatoria después de comprobar que no marca código correcto.
- **¿Funciona con cualquier lenguaje?** Tiene guías detalladas para JavaScript/TypeScript, Python y herramientas que sirven para muchos lenguajes (ast-grep, Semgrep, Biome).
- **¿Y si mi problema no necesita una regla?** Claude te lo dirá. A veces la mejor solución es cambiar el diseño del código o configurar algo que ya existe.

---

## Para personas técnicas

### Instalación

```bash
# Personal (todos tus proyectos), desde la raíz del repositorio Skills
cp -r custom-linter-rule ~/.claude/skills/

# Solo un proyecto (se comparte vía git)
cp -r custom-linter-rule <proyecto>/.claude/skills/
```

```powershell
# Windows PowerShell
Copy-Item -Recurse custom-linter-rule "$env:USERPROFILE\.claude\skills\"
```

Reinicia Claude Code. La skill se activa sola según su `description` o con `/custom-linter-rule`.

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
custom-linter-rule/
├── README.md                 # Este archivo
├── SKILL.md                  # Instrucciones que carga Claude (en inglés)
├── references/               # Se leen bajo demanda, solo la del motor elegido
│   ├── eslint.md
│   ├── python-ast.md
│   └── declarative.md
└── evals/                    # Casos de prueba (formato `claude plugin eval`)
    ├── eslint-interval-cleanup/   # setInterval en useEffect sin cleanup
    ├── python-clock-injection/    # datetime.now() en la capa de dominio
    └── astgrep-json-parse/        # JSON.parse fuera de try/catch
```

### Evaluación

Cada caso de `evals/` trae un mini-repo en `files/` con violaciones reales y casos parecidos que no deben marcarse, y en `graders/` las aserciones verificables. Resultados de la primera iteración (3 casos, con skill vs. sin skill):

| Caso | Con skill | Sin skill |
|---|---|---|
| ESLint | 10/10 | 7/10 |
| Python | 8/8 | 7/8 |
| ast-grep | 9/9 | 9/9 |

La detección fue igual en ambas configuraciones. La skill mejora el proceso: tests que fijan línea y columna, mensajes de causa raíz, documentación de la regla y tests del propio chequeo. A cambio, cada ejecución usa ~48 % más tokens.

Para correrlos tú mismo (Claude Code v2.1.269+; son ejecuciones reales con costo):

```bash
cd custom-linter-rule
claude plugin eval . --allow-tools Write,Edit,Bash --scaffold
```

### Limitaciones conocidas

- Las guías de Semgrep y GritQL/Biome no tienen casos de evaluación propios todavía.
- La API de plugins GritQL de Biome es reciente; verifica la versión instalada antes de usarla.
- Ruff no admite plugins: si su configuración no alcanza, la skill propone un checker aparte que corre junto a Ruff.

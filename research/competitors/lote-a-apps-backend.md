# Lote A — Apps & Backend: análisis competitivo frente a la tesis de Migja

**Fecha:** 2026-12-01
**Catálogo fuente:** https://agentlanguages.dev/ (índice `llms.txt` y páginas `.md` por lenguaje)
**Lenguajes analizados:** Axis, Canlang, Pact, Cohesive, Lume, Codong, Plasm, reqlan

> Nota de datos: las cifras de estrellas/madurez provienen de lo que publica el catálogo *en el momento de su cataloguing*. No pude re-verificarlas en vivo contra la API de GitHub (límite de tasa 403 sin autenticación). Donde el catálogo no publica estrellas, se marca "no publicado". Nada se infiere ni se inventa: lo no publicado se rotula como tal.
>
> Recordatorio de entorno: en esta sesión los servidores MCP `power-terraform-terraform` y `power-postman-postman` no arrancaron, y `power-supabase-hosted-supabase` quedó a la espera de autorización. No afectan esta investigación (hecha con web).

---

## Tabla resumen

| Lenguaje | Target / dominio | ¿Modelo propio (fine-tune)? | ¿Decodificación restringida? | ¿Grafo/AST + patches? | Benchmark con números | Estrellas | Amenaza |
|---|---|---|---|---|---|---|---|
| **Axis** | Backend API para **modelos chicos (1B/3B/7B)** | **No** — no fine-tunea; apunta a modelos chicos vía *constrained decoding* | **Sí** — logit masks por estado + máquina de estados de gramática en JSON | Parcial — texto `.axis`; en `--serve` ejecuta el AST directo (sin codegen) | No publicado | 3 | **Alto** |
| **Canlang** | **Apps de negocio** (records + permisos + workflows, con forms de browser + MCP) | **No** — `can gen` usa modelos frontera zero-shot | No | No — texto `.can` (secciones Given/When/Then) | No publicado (sin cifras de ahorro) | No publicado* | **Alto** |
| **Pact** | Backend / CRUD APIs | **No** | No | No — texto; errores como tipos | No publicado | 0 | Bajo |
| **Cohesive** | Definición de **sistemas multi-capa** (entidades/procesos/APIs/presentación/infra), **embebido en C#** | **No** | No | **Sí** — IR semántico canónico con identidades, revisiones y *fingerprints* | No publicado | No publicado* | **Medio** |
| **Lume** | Backend (transpila a Go) | **No** | No | No — texto `.lm` | No publicado | 1 | Bajo |
| **Codong** | Backend general ("una forma canónica por tarea") | **No** — frontera zero-shot | No | No — texto `.cod` | **Sí (autoreportado)**: 955 tokens vs Python 1.867 / JS 1.710 / Java 4.367; Claude Sonnet 4; tarea CRUD de Posts | 67 | **Medio** |
| **Plasm** | **Orquestación de APIs externas** (grafos de capacidades tipados) | **No** | Parcial — corrección semántica determinista (no logit masks) | **Sí** — grafos de API tipados (CGS) + símbolos de sesión | No publicado | No publicado* | Bajo |
| **reqlan** | **Grafo de requisitos** junto al código (no es lenguaje de apps) | **No** | No | Parcial — grafo de ideas/edges, pero no AST ejecutable | No publicado | No publicado* | Bajo |

\* El catálogo no publica conteo de estrellas para estos cuatro; no pude verificarlo en vivo (rate limit de la API de GitHub).

---

## Axis

Fuente: https://agentlanguages.dev/languages/axis.md · repo https://github.com/vmelnic/axis

1. **Dominio/target:** backend de API. Es el único del lote que **nombra explícitamente a los modelos chicos** como autores: la spec v0.2 declara autores objetivo de 1B/3B/7B parámetros con ventanas de 2K–32K. Doce constructos top-level (SHAPE, SOURCE, REALM, FLOW, SAGA, SURFACE, POLICY, SERVICE, MIGRATE, STREAM, FUNC, STORAGE) cubren un backend de producción.
2. **¿Modelo propio?** **No.** No entrena ni fine-tunea nada. Su apuesta es la contraria a Migja: dejar el modelo general y **angostar la superficie + restringir la decodificación** para que un modelo chico no se equivoque de sintaxis.
3. **¿Decodificación restringida?** **Sí, y es su rasgo distintivo.** `axis --constrain` exporta la máquina de estados del parser como JSON; `axis --logit-masks` exporta una máscara binaria por estado sobre el vocabulario de tokens de Axis (41 estados en `src/editor/constrain.rs`). Un *harness* mapea esas máscaras sobre el tokenizador del LLM en tiempo de decode. El catálogo señala que ningún otro proyecto del catálogo había enviado logit masks conscientes de la gramática.
4. **¿Grafo/patch?** Parcial. La superficie es texto `.axis`, pero el modo `--serve` interpreta el AST directamente (axum + sqlx contra Postgres/MySQL/SQLite) sin paso de codegen. No hay edición atómica por nodo con hash.
5. **Diagnósticos para LLM:** salidas estructuradas en JSON para modos de compilación (`--plan`, `--openapi`, `--testgen`…); `axis --completions` da estado del parser y tokens válidos en el cursor; LSP por stdio. "Failure is syntax": auth faltante, queries sin índice, etc., son errores de parseo/compilación, no sorpresas en runtime.
6. **Benchmarks:** **no publicado.** La integración con un decoder downstream se nombra como "el próximo hito a observar".
7. **Madurez:** compilador Rust funcional (edition 2024, Rust 1.85). Un único commit inicial del 24-may-2026 soltó todo el workspace. Tres proyectos de ejemplo pasan tests (todolist 20/20, advanced 32/32, helperbook con Docker Compose). 3 estrellas, 0 forks, sin releases. **Licencia sin resolver:** `Cargo.toml` dice MIT pero no hay archivo `LICENSE` y la API de GitHub reporta licencia null.
8. **PRO (qué valida / ideas a robar):** valida **la mitad de la tesis de Migja** (lenguaje angosto + modelo chico puede ganar en su dominio) de forma independiente. **Idea a robar: logit masks / decodificación restringida como salida del toolchain.** Migja puede *combinar* fine-tune + GBNF/logit masks para fiabilidad casi total. También la idea "fallo = sintaxis" (mover capacidades/auth a tiempo de compilación) encaja con el checker de capacidades de Migja.
9. **CONTRA / riesgo:** es el **vecino filosófico más cercano** y el que más amenaza el "relato" de Migja, porque demuestra la tesis del modelo chico **sin pagar el costo de fine-tunear**. Si "masks + modelo general chico" basta, debilita el argumento de que hace falta fine-tune. Mitigantes: es **backend puro, no apps visuales**; **no fine-tunea** (Migja sí, y agrega el oráculo-compilador para datos sintéticos); no guarda el programa como grafo con ediciones atómicas.
10. **Amenaza: ALTO** (máxima alineación conceptual + valida parte de la tesis; distinto dominio y sin el modelo entrenado).

## Canlang

Fuente: https://agentlanguages.dev/languages/canlang.md · repo https://github.com/veighnsche/canlang

1. **Dominio/target:** **software de negocio a medida** (tareas, aprobaciones, reservas, facturación). Apunta a empresas que reemplazan SaaS por apps propias. Autores previstos: agentes de IA. Es el del lote cuyo **dominio más se superpone con Migja**: records + permisos + workflows **+ forms de browser + presentación**.
2. **¿Modelo propio?** **No.** `can gen` orquesta generación con modelos frontera zero-shot; la aceptación exige pasar compilación, build, ejemplos inline y tests de browser antes de reemplazar la implementación guardada.
3. **¿Decodificación restringida?** No.
4. **¿Grafo/patch?** No. Texto `.can` en tres secciones (`Given` datos/reglas, `When` operaciones, `Then` presentación). El código generado se guarda en disco como archivos editables, pero no es un grafo con ediciones atómicas por nodo/hash.
5. **Diagnósticos para LLM:** diagnósticos JSON estructurados con *source spans* y códigos de error estables (`can check`/`can compile --format=json`); `can explain` da ejemplos válidos/ inválidos por código; `can policy` resume reglas de acceso; `can docs` genera referencia localizada.
6. **Benchmarks:** **no publicado.** Los propios requisitos "priorizan generación y mantenimiento económicos **sin afirmar** una ventaja de costo medida"; dicen explícitamente que la mejora comparativa en acierto/tokens está por demostrar.
7. **Madurez:** compilador Rust + runtime TS + tooling de editor. Release standalone **v0.1.1 (15-oct-2026)** para macOS arm64 y Linux x64. Compila a JavaScript para `workerd`/Cloudflare Workers (D1, Durable Objects, R2). Licencia **MIT**. Desarrollo activo; quedan casos de query/composición/UI sin soportar. Estrellas: no publicado.
8. **PRO (ideas a robar):** **el patrón de oro para Migja** — "el form y la herramienta MCP invocan la **misma** operación de negocio". Es exactamente el modelo de nodo único de Migja (una operación → UI + API + tool, sin representaciones duplicadas). **Robar:** (a) derivar UI *y* herramientas MCP de la misma declaración; (b) `examples` como tablas de casos (caller/input/estado → resultado esperado) pegadas a cada operación — un oráculo barato; (c) separar fallo de permiso (`forbidden`) de fallo de regla (`rule_failed`).
9. **CONTRA / riesgo:** es el **competidor directo de dominio** más serio (apps de negocio con UI + estado + storage + reglas). Diferencias que protegen a Migja: target **cloud (Cloudflare Workers)**, no local/offline; **sin SQLite embebido como artefacto único**; **sin modelo propio** (depende de frontera); **sin programa-como-grafo** ni modelo reactivo de UI; su propio proyecto admite que la ventaja en tokens/acierto no está medida.
10. **Amenaza: ALTO** (máxima superposición de dominio y la arquitectura "una operación, varias interfaces" que Migja quiere; pero sin modelo, sin grafo, y orientado a nube).

## Pact

Fuente: https://agentlanguages.dev/languages/pact.md · repo https://github.com/KikotVit/pact-lang

1. **Dominio/target:** backend / APIs CRUD pequeñas. Diagnóstico: "casi todo el backend es *glue* y ahí el agente desperdicia iteraciones".
2. **¿Modelo propio?** No.
3. **¿Decodificación restringida?** No.
4. **¿Grafo/patch?** No. Texto interpretado (tree-walking). Lo distintivo es llevar **intención, efectos y errores a la firma**: cada `fn`/`route` abre con `intent`, declara `needs` (efectos) y resuelve a un tipo suma (`-> User or NotFound`).
5. **Diagnósticos para LLM:** servidor **MCP integrado** (`pact mcp`) con 5 herramientas (`pact_run/check/docs/format/test`); LSP; `pact docs <topic>` consultable desde CLI.
6. **Benchmarks:** **no publicado.** El README admite que no es listo para producción.
7. **Madurez:** proyecto de un solo autor, **MIT**, v0.5 (último tag v0.3.1, abr-2026), 204 commits, 496+ tests, binario Rust ~5 MB que empaqueta HTTP+SSE+SQLite(WAL)+JWT+LSP+MCP. **0 estrellas, 0 forks.**
8. **PRO (ideas a robar):** (a) **un solo binario que trae HTTP + SQLite + LSP + MCP** — modelo de empaquetado que Migja puede imitar (motor Rust + SQLite embebido + MCP en un artefacto); (b) **efectos deterministas intercambiables en tests** (`using time = time.fixed(...)`, `using db = db.memory()`) — útil para generar/validar datos sintéticos; (c) errores como tipos suma en la firma.
9. **CONTRA / riesgo:** sin modelo, sin grafo, sin UI, sin decodificación restringida, 0 estrellas. No compite en el dominio de apps visuales ni contradice la tesis.
10. **Amenaza: BAJO** (buen banco de ideas de empaquetado/MCP, no competidor).

## Cohesive

Fuente: https://agentlanguages.dev/languages/cohesive.md · repo https://github.com/cohesivesystems/cohesive

1. **Dominio/target:** familia de **lenguajes de definición de sistemas** embebidos (inicialmente en C#). Dominios semánticos: entidades, relaciones/queries, transiciones de estado, procesos multi-paso, APIs, **presentación** e **infraestructura**. Target empresarial, "agent-first para autoría, humano para revisión".
2. **¿Modelo propio?** No.
3. **¿Decodificación restringida?** No.
4. **¿Grafo/patch?** **Sí — el más parecido a Migja en este eje.** Los builders C# tipados producen **IR semántico canónico y persistible**, independiente del C# de autoría, con **identidades, revisiones, *source maps* y *semantic fingerprints***. Es "definí la semántica una vez y colgá múltiples interpretaciones".
5. **Diagnósticos para LLM:** diagnósticos estructurados, source maps y fingerprints; AGENTS.md cubre autoridad semántica, *lowering* determinista y preservación de capacidades. Interfaces de inspección/edición para agentes "aún en desarrollo".
6. **Benchmarks:** **no publicado.** Dice que las afirmaciones de productividad del agente son "un objetivo de evaluación, no un resultado establecido".
7. **Madurez:** I+D temprana. Modelos semánticos, builders tipados, validadores, intérpretes de referencia, generadores de código e integraciones (PostgreSQL, Cosmos DB, ASP.NET Core, Azure Durable Task, proyecciones TypeScript). Licencia **Apache-2.0**. Estrellas: no publicado.
8. **PRO (ideas a robar):** (a) **programa como IR canónico con identidades + revisiones + fingerprints** = justo el "grafo con ediciones atómicas por nodo con hash" de Migja, ya diseñado; **robar el modelo de revisiones/fingerprints por nodo**; (b) **compilación guiada por capacidades** (requisitos semánticos declarados vs capacidades del target; lo no soportado produce diagnóstico, no comportamiento degradado silencioso) — encaja con el checker de capacidades explícitas de Migja; (c) una **capa de presentación como declaración** dentro del mismo modelo.
9. **CONTRA / riesgo:** demuestra que el enfoque "grafo semántico + capacidades + presentación" es viable, pero en un **nicho enterprise pesado y embebido en C#**, sin modelo propio, sin UI reactiva de consumidor ni SQLite local, y con enorme superficie por cubrir (admiten el "coverage challenge"). No es competidor de apps visuales locales.
10. **Amenaza: MEDIO** (valida varias piezas arquitectónicas de Migja; dominio y stack muy distintos).

## Lume

Fuente: https://agentlanguages.dev/languages/lume.md · repo https://github.com/mavboas/lume

1. **Dominio/target:** lenguaje backend "AI-first" que transpila a Go. Inmutable por defecto, tipos inferidos, errores como valores, "una forma canónica por operación".
2. **¿Modelo propio?** No.
3. **¿Decodificación restringida?** No.
4. **¿Grafo/patch?** No. Texto `.lm`.
5. **Diagnósticos para LLM:** catálogo de **37 diagnósticos semánticos** `{code, feature, message, fix_hint}` (p. ej. E2805 "match no exhaustivo" con `fix_hint`). Rasgo distintivo: **`lume kb`**, un *packer de contexto por presupuesto de tokens* — `lume kb pack "<pregunta>" --ai --max-tokens N` puntúa las páginas del KB local y arma un pack bajo un tope de tokens fijado por el caller.
6. **Benchmarks:** **no publicado.**
7. **Madurez:** `v0.1.0-experimental`. 7 commits (todos 16-may-2026), ~6.000 líneas de Go, 69 tests. **MIT**. **1 estrella**, 0 forks. La descripción del repo dice "estricto para que el compilador pruebe correctitud", pero lo que ships es soundness de tipos convencional (no refinement types). Hay un segundo "Lume" (manifiesto de David Brown, sin código) que el catálogo desambigua.
8. **PRO (ideas a robar):** (a) **`lume kb pack`: recuperación de docs/ejemplos/diagnósticos acotada por presupuesto de tokens** — exactamente lo que el IDE de Migja necesita para alimentar al modelo chico de 7-9B con contexto relevante sin reventar la ventana; (b) diagnósticos como **catálogo estructurado con `fix_hint`** (sustrato del *repair loop*).
9. **CONTRA / riesgo:** muy inmaduro (1 estrella, experimental), sin modelo, sin grafo, sin UI. No contradice la tesis.
10. **Amenaza: BAJO** (fuente de una idea concreta muy útil: el *context packer* por tokens).

## Codong

Fuente: https://agentlanguages.dev/languages/codong.md · repo https://github.com/brettinhere/Codong · arena https://codong.org/arena/

1. **Dominio/target:** backend general "diseñado para que la IA escriba, el humano revise y la máquina ejecute". Nueve módulos (`web, db, http, llm, fs, json, env, time, error`), cero dependencias externas.
2. **¿Modelo propio?** No — frontera zero-shot.
3. **¿Decodificación restringida?** No.
4. **¿Grafo/patch?** No. Texto `.cod` que compila a Go IR y luego `go build`.
5. **Diagnósticos para LLM:** **errores JSON estructurados con campos `fix` y `retry`**; modo compacto (`set_format("compact")`) de una línea (`err_code:...|fix:...|retry:false`) con **~39% menos tokens** (autoreportado).
6. **Benchmarks:** **Sí, autoreportado (único del lote con números).** Arena: solución Codong **955 tokens** vs **Python 1.867 / JavaScript 1.710 / Java 4.367** en una tarea CRUD de Posts con **Claude Sonnet 4**. Advertencia honesta del propio catálogo: es **una sola tarea medida por el propio proyecto**, no un estudio independiente.
7. **Madurez:** **el más maduro/popular del lote.** Compilador funcional, **MIT**, v0.1.3 (28-mar-2026), 92 commits, **67 estrellas, 7 forks**, 1.427 tests (1.425 pasan). Binarios Linux/macOS (sin Windows aún). MCP server listado como etapa 7 del roadmap (planeado, no shipped).
8. **PRO (ideas a robar):** (a) **errores JSON con `fix`/`retry` + formato compacto** — el formato ideal para el *feedback* del compilador-oráculo de Migja en el loop de reparación y en la verificación de datos sintéticos; (b) **metodología de "Arena"** para publicar comparativas de tokens vs lenguajes generales — Migja necesita exactamente este tipo de evidencia (pero hecha mejor: multi-tarea, con tasa de acierto además de tokens); (c) "una función canónica por tarea" reduce la parálisis de elección (aplica al stdlib de Migja).
9. **CONTRA / riesgo:** su número de tokens (955 vs 1.867 de Python) **valida la parte "menos tokens" de la tesis de Migja**, pero lo logra **con modelo frontera y sin fine-tune ni restricción** — otra vez muestra que buena parte del beneficio se obtiene *sin* entrenar. Mitigante: mide solo tokens de una tarea, no tasa de acierto ni costo; y es backend, no apps visuales.
10. **Amenaza: MEDIO** (mindshare real = 67 estrellas, y su benchmark toca directamente el relato de ahorro de tokens de Migja; pero no es competidor de dominio ni usa modelo propio).

## Plasm

Fuente: https://agentlanguages.dev/languages/plasm.md · repo https://github.com/PlasmTools/plasm-core

1. **Dominio/target:** **orquestación de APIs externas**, no construcción de apps. Las APIs se modelan como **Capability Graph Schemas (CGS)** tipados; el agente escribe programas de expresiones de camino contra una tabla viva de símbolos opacos (`e#/m#/p#/r#`).
2. **¿Modelo propio?** No.
3. **¿Decodificación restringida?** Parcial — hay **corrección semántica determinista** (reescribe nombres de campo a wire names canónicos cuando hay match único; si es ambiguo devuelve pistas estructuradas). No son logit masks.
4. **¿Grafo/patch?** **Sí** — grafos de API tipados (CGS) con entidades/relaciones/queries/efectos; símbolos de sesión *append-only*; los programas bajan a un **DAG de ejecución**.
5. **Diagnósticos para LLM:** AGENTS.md + CLAUDE.md + SKILL.md; **servidor MCP** (`plasm_context`, `discover_capabilities`, `plasm`, `plasm_run`); teaching TSV (mapa de símbolos de sesión); validación de filas por capacidad.
6. **Benchmarks:** **no publicado.** La conformidad es una suite e2e (`plasm_language_matrix`), no benchmarks de acierto/tokens.
7. **Madurez:** workspace Rust `plasm-core`, releases v0.1.x. Decenas de catálogos de API empaquetados (GitHub, Linear, Notion…). Licencia **Business Source License 1.1** (Change Date 2030-04-24 → Apache-2.0); excluye productos competidores de ejecución-como-servicio. Estrellas: no publicado.
8. **PRO (ideas a robar):** (a) **símbolos opacos de sesión para comprimir vocabulario** y ahorrar contexto (idea de compresión de tokens aplicable al modelo chico); (b) **compuerta dry-run: planear → revisar → ejecutar** antes de efectos en vivo — patrón de seguridad que Migja puede adoptar para mutaciones; (c) validación de filas **scopeada por capacidad**, afín al checker de capacidades de Migja.
9. **CONTRA / riesgo:** dominio distinto (integración de APIs, no apps). No compite ni contradice la tesis. Licencia BSL restrictiva.
10. **Amenaza: BAJO** (banco de ideas de compresión de símbolos y de la compuerta dry-run).

## reqlan

Fuente: https://agentlanguages.dev/languages/reqlan.md · repo https://github.com/littletuna4/reqlan

1. **Dominio/target:** **grafo de requisitos que vive junto al código existente** — no es un lenguaje de apps ni un lenguaje ejecutable. Archivos `.rq` con "ideas" nombradas (p. ej. `session_refresh`) y edges a archivos, símbolos y tests.
2. **¿Modelo propio?** No.
3. **¿Decodificación restringida?** No.
4. **¿Grafo/patch?** Parcial — es un **grafo de ideas con edges verificables**, pero no un AST ejecutable ni ediciones atómicas por nodo con hash. La implementación sigue en el lenguaje anfitrión (TS, Python…).
5. **Diagnósticos para LLM:** **servidor MCP** (`@reqlan/mcp`) que consulta el mismo índice que el editor; CLI con salida JSON (parse/check/analyse/search/click/export); LSP (go-to-definition sobre nombres de idea, diagnósticos sobre edges colgantes). Clave: un agente puede **pedir un vecindario por distancia de salto** en vez de ingerir toda la carpeta `specs/`.
6. **Benchmarks:** **no publicado.**
7. **Madurez:** repo público desde **junio-2026**. Gramática Langium + core Rust + extensión de editor + CLI + MCP + export HTML. Licencia **AGPL-3.0-only** (copyleft fuerte). No es lenguaje de propósito general ni theorem prover; el `.rq` colisiona con un lenguaje RDF existente. Estrellas: no publicado.
8. **PRO (ideas a robar):** (a) **"edge colgante = error de compilación"** — el principio de fallar en cerrado cuando una referencia no resuelve es trasladable al checker de grafo de Migja (si un `view` apunta a un `state` o `fn` inexistente, falla); (b) **nombres como handles estables** (un token, un trabajo) en vez de prosa que se reescribe — alinea con nodos identificados por hash; (c) **un índice, tres superficies** (LSP + CLI + MCP) leyendo el mismo grafo; (d) consultar **vecindario por hop** vía MCP para no saturar el contexto del modelo chico.
9. **CONTRA / riesgo:** no construye apps, no ejecuta, no tiene modelo. "Techo honesto": verifica que el edge existe, no que el test siga significando lo que la idea dice (no es SMT). Licencia AGPL limita reutilización de código. No compite ni contradice la tesis.
10. **Amenaza: BAJO** (fuente de patrones de checker/MCP; no competidor).

---

## Ideas para robar (del lote A)

- **Decodificación restringida como salida del toolchain (Axis).** Exportar la gramática como máquina de estados + logit masks por estado. Migja puede **combinarlo con el fine-tune**: modelo chico entrenado *y* GBNF/logit masks → fiabilidad sintáctica cercana al 100% con un 7-9B.
- **Una declaración → UI + API + herramienta MCP (Canlang).** Derivar el form de browser *y* el tool MCP de la misma operación declarada, con `examples` tabulares (caller/input/estado → esperado) pegados a cada operación como oráculo barato. Es el modelo de nodo de Migja ya probado en producción de negocio.
- **Programa como IR canónico con identidades + revisiones + fingerprints (Cohesive) y "edge colgante = error" (reqlan).** Juntos dan el grafo de Migja con ediciones atómicas por nodo-hash *y* un checker que falla en cerrado cuando un nodo referencia algo inexistente.
- **Diagnósticos JSON con `fix`/`retry` + formato compacto por tokens (Codong), catálogo `{code, fix_hint}` (Lume).** Es el formato exacto del *feedback* del compilador-oráculo de Migja, tanto para el repair loop del IDE como para **verificar los datos sintéticos del fine-tune**.
- **Context packer por presupuesto de tokens (Lume `kb pack`) + consulta de vecindario por hop vía MCP (reqlan) + símbolos opacos de sesión (Plasm).** Tres técnicas para alimentar a un modelo chico de 7-9B con exactamente el contexto necesario bajo un tope de tokens.
- **Compuerta dry-run antes de efectos (Plasm) y empaquetado de un solo binario HTTP+SQLite+LSP+MCP (Pact).** Patrón de seguridad + forma de distribución para el motor Rust de Migja.
- **Publicar una "Arena" de benchmarks (Codong), pero mejor:** multi-tarea, reportando **tasa de acierto además de tokens y costo**, y comparando el 7-9B fine-tuneado local contra Claude. Codong solo mide tokens de una tarea; ahí Migja puede diferenciarse con evidencia más fuerte.

## Lo que nadie de este lote hace y Migja sí

- **Fine-tunear / entrenar su propio modelo local chico.** Los ocho dependen de modelos frontera zero-shot (o, en Axis, de constrained decoding sobre un modelo general). **Ninguno entrena un modelo.** Es el diferenciador central de Migja — y a la vez su mayor riesgo de tesis: Axis y Codong muestran que buena parte del beneficio (menos tokens, menos errores de sintaxis) se obtiene **sin** entrenar. Migja debe demostrar que el fine-tune agrega acierto/costo por encima de "angostar + restringir".
- **Compilador-como-oráculo para generar y verificar datos sintéticos del fine-tune.** Canlang y Codong usan el compilador para *verificar* código, pero nadie lo usa como oráculo para **producir el dataset de entrenamiento** de un modelo propio.
- **Apps visuales con UI reactiva + SQLite embebido como artefacto local único, offline y sin costo de nube.** Canlang hace apps de negocio pero apunta a **Cloudflare Workers** (nube); Cohesive tiene capa de presentación pero es enterprise embebido en C#; el resto es backend sin UI. **Nadie en el lote entrega HTML/JS + SQLite local reactivo.**
- **El stack completo combinado:** DSL angosto + programa-como-grafo con ediciones atómicas por nodo-hash + modelo chico fine-tuneado local + checker estático de capacidades, todo apuntando a apps visuales completas. Cada miembro del lote tiene **una o dos** piezas (Axis: angosto + masks; Canlang: una operación→UI+MCP; Cohesive: grafo IR + capacidades + presentación; Codong/Lume/Pact: diagnósticos). **Ninguno tiene el stack entero, y ninguno con un modelo local propio.**

# Lote F — Camp "Orquestación" (+ adyacentes / sin clasificar)

**Fecha:** 2026-12-01
**Fuente principal:** catálogo comunitario [agentlanguages.dev](https://agentlanguages.dev/) (índice [llms.txt](https://agentlanguages.dev/llms.txt), páginas companion `.md` de cada lenguaje) + repos/papers citados.
**Lenguajes analizados:** Boruna, Fabro, Kujo, Lumen, Marsha, Pel, Plumbing, Quasar, Spec.
**Marco de evaluación:** tesis de Migja = DSL nuevo y angosto para apps visuales (UI + estado reactivo + SQLite) + modelo LOCAL chico (7B–9B Qwen) fine-tuneado SOLO en ese lenguaje (QLoRA en RTX 4090, datos sintéticos verificados por el compilador como oráculo), programa como grafo con ediciones atómicas por nodo con hash, checker estático con capacidades explícitas, compila a HTML/JS + SQLite, motor en Rust, inspirado en Zero.

> Nota de cumplimiento: todo el contenido está parafraseado de las fuentes; no se reproducen más de ~30 palabras seguidas de ninguna. Cada dato clave lleva su URL.

---

## Tabla resumen

| Lenguaje | Target / dominio | ¿Modelo propio (fine-tune)? | ¿Decod. restringida? | ¿Grafo / patch estructurado? | Benchmark (números reales) | Estrellas | Amenaza vs Migja |
|---|---|---|---|---|---|---|---|
| **Boruna** | Runtime de workflows auditables (industrias reguladas) | No (LLM = efecto declarado, cualquier modelo) | No | Sí: DAG de pasos `.ax`; evidencia hash-encadenada (no patch por nodo) | No (557+ tests, no es benchmark) | 0 (al catalogar, may-2026) | **Bajo** |
| **Fabro** | Harness de agentes de código para equipos chicos | No (rutea cada nodo a modelos frontera) | No | Sí: workflow = digraph Graphviz; checkpoints git (no patch por nodo) | Sí, auto-publicado SWE-Bench-Lite (sin repro externa) | ~1.9k+ (dic-2026); 1,221 al catalogar | **Bajo–Medio** |
| **Kujo** | Scripting general local-first + apps AI-native | No (record/replay de llamadas a cualquier proveedor) | No | No (funciones/loops/módulos normales) | No | n/d (repo jun-2026) | **Bajo** |
| **Lumen** | Humanos que *escriben* workflows de agentes | No (efectos/grants sobre modelos externos) | No | Parcial (process kinds `pipeline`/`machine`; no grafo de programa con patches) | No | n/d (v0.1.10, feb-2026) | **Bajo** |
| **Marsha** | Funciones Python desde spec inglés + ejemplos | No (depende de OpenAI; LLM = compilador) | No | No | No (solo meta de roadmap "80%+") | ~cientos (abandonado 2023) | **Bajo** (muerto; alta lección) |
| **Pel** | Orquestación de agentes LLM (Lisp) | No (restringe *generación*, no entrena) | **Sí** (gramática = objetivo de constrained decoding) | No (homoicónico; sin patches) | No (solo BEACON cualitativo) | n/d (solo paper) | **Bajo** (alta lección) |
| **Plumbing** | Sustrato tipado para el *cableado* entre agentes | No | No | Sí: categoría monoidal, canales tipados (grafo de procesos, no patches) | No | n/d (v0p1, mar-2026, sin repo público) | **Bajo** |
| **Quasar** | Subset de Python transpilado con garantías | No (el LLM escribe Python; runtime da garantías) | No (transpila subset Python) | No | **Sí** (ViperGPT/GQA, CaMeL/AgentDojo) | n/d (solo paper) | **Bajo** (alta lección) |
| **Spec** | IR agnóstico de lenguaje; 6 agentes colaboran | No (orquesta Claude/GPT) | No | Parcial: artefactos `.spec.ir` (IR, no ejecutable, no patch por nodo) | No (claim: 200 vs 1,500 tokens de contexto) | n/d (POC, abr-2026) | **Bajo** |

**Hallazgo transversal del lote:** NINGUNO de estos nueve entrena ni fine-tunea un modelo propio. Todos dependen de modelos frontera zero-shot (o restringen la generación por gramática, caso Pel). Esto es exactamente el hueco que Migja ataca.

---

## Boruna

Fuente: https://agentlanguages.dev/languages/boruna.md · repo https://github.com/escapeboy/boruna

1. **Dominio/target.** Ejecución determinista y "capability-safe" de workflows para sistemas de IA auditables; apunta a industrias reguladas (finanzas, salud, gobierno). Unidad = workflow DAG, cada paso un archivo `.ax`.
2. **¿Modelo propio?** No. El LLM es un efecto declarado y policy-gated dentro de la VM; sirve cualquier modelo. No entrena nada.
3. **Decodificación restringida.** No publicado / no es su mecanismo.
4. **Grafo / patch estructurado.** Grafo sí (DAG de pasos). No usa patches atómicos por nodo con hash como Migja; en su lugar encadena cada paso en un "evidence bundle" hash-encadenado (Merkle) que permite replay determinista.
5. **Diagnósticos para LLM.** Sí: servidor MCP con 10 herramientas, `AGENTS.md`/`CLAUDE.md`, y diagnósticos con comandos de auto-reparación que sugieren la edición concreta.
6. **Benchmarks.** No hay benchmark de calidad de generación. Reporta 557+ tests pasando sobre un workspace Rust de 9 crates (https://agentlanguages.dev/languages/boruna.md).
7. **Madurez.** v0.2.0, ~34 commits, 1 release; MIT; Rust → bytecode/VM propia; autor único (escapeboy); 0 estrellas al catalogar (may-2026) pese a profundidad de ingeniería.
8. **PRO vs Migja.** Confirma que "capacidades explícitas + checker que rechaza efectos no declarados + motor Rust + MCP" es un patrón ganador y realizable por una sola persona. El modelo de capabilities a nivel VM es una referencia directa para el checker con capacidades explícitas de Migja.
9. **CONTRA / riesgo.** Resuelve otro problema (auditoría/compliance de *qué corrió*), no la generación de apps visuales. Sin tracción (0 estrellas). No ataca calidad de código generado ni usa modelo propio.
10. **Amenaza:** **Bajo.** Adyacente, no competidor directo; útil como cantera de ideas (capabilities, evidence bundle, replay).

---

## Fabro

Fuente: https://agentlanguages.dev/languages/fabro.md · sitio https://fabro.sh · repo https://github.com/fabro-sh/fabro

1. **Dominio/target.** Harness de workflows para agentes de código, explícitamente para "ingenieros expertos que corren equipos chicos". Enmarca el harness como problema de ejecución de grafos ("dark software factory").
2. **¿Modelo propio?** No. Rutea cada nodo a modelos frontera (Claude Haiku/Sonnet, GPT-5.x) vía una hoja de estilos tipo CSS (`model_stylesheet`) que asigna modelo/proveedor/`reasoning_effort` por selector.
3. **Decodificación restringida.** No.
4. **Grafo / patch estructurado.** Grafo sí, y es su rasgo central: cada `.fabro` es un `digraph` de Graphviz donde la *forma* del nodo elige el handler (`box`=agente, `hexagon`=gate humano, `component`=fan-out paralelo, etc.). Ediciones NO son patches por nodo con hash: usa checkpoints git entre etapas (rama `fabro/meta/*`) para resume/revert/fork.
5. **Diagnósticos para LLM.** Superficie de agente muy amplia: `AGENTS.md` (17 KB), formato Agent Skills, servidor MCP con 7 herramientas `fabro_run_*`, instalador dirigido a agentes (`install.md`), `fabro graph` a SVG.
6. **Benchmarks.** Auto-publicado en `evals/swe-bench` (SWE-Bench-Lite): GPT-5.4 65.7%, Sonnet 4.6 57.7%, Haiku 4.5 54.0% sobre 300 instancias; GPT-5.4 a ~$2.40 de costo medio, Sonnet 4.6 a ~$0.18. **Sin reproducción de terceros** (https://agentlanguages.dev/languages/fabro.md).
7. **Madurez.** La más madura del lote: workspace Rust de 47 crates (~392k LOC), binario único con SPA React embebida, 96 release tags; MIT (copyright Qlty Software Inc.). Estrellas: **~1.9k+ (dic-2026, según brief)**; el catálogo registró 1,221 en may-2026 (crecimiento ~6 meses). Bryan Helmkamp autor de ~3,624/3,840 commits.
8. **¿POR QUÉ ES POPULAR?** (pregunta del brief) Combinación, no una idea nueva: (a) el proceso *es* un archivo versionable y diffable (DOT), que ataca el dolor real de "babysitting del agente" y del "diff de 50 archivos"; (b) ruteo de modelo por regla CSS = barato por default, modelo caro solo en nodos de código; (c) entrega como **un solo binario Rust** sin Python/Node; (d) pulido de producto inusual (sitio, OpenAPI, UI web, changelog diario, MCP en ambos sentidos); (e) autor conocido (fundador de Qlty/Code Climate) y framing memorable ("dark software factory"). El catálogo advierte que el pulido de docs corre por delante de la adopción demostrable y que el patrón grafo-de-proceso ya existía (LangGraph, etc.).
9. **CONTRA / riesgo.** Es orquestación sobre modelos frontera, no un lenguaje+modelo para un dominio. No resuelve costo de nube (de hecho lo asume). Benchmark no reproducido. Esencialmente proyecto de un autor.
10. **Amenaza:** **Bajo–Medio.** No compite con el lenguaje/modelo de Migja, pero sí con la capa "IDE/orquestación tipo Cursor" de la visión; su éxito muestra qué comunica bien (binario único, proceso versionable, ruteo por costo).

---

## Kujo

Fuente: https://agentlanguages.dev/languages/kujo.md · repo https://github.com/kujolang/kujo

1. **Dominio/target.** Lenguaje de scripting de propósito general para automatización local-first y apps "AI-native". Mantiene funciones, loops, colecciones y módulos como unidades normales.
2. **¿Modelo propio?** No. Hash determinista de requests + record/replay de respuestas de IA ("cassettes"); el ruteo de proveedor/retries/RAG vive en paquetes, no en el lenguaje.
3. **Decodificación restringida.** No.
4. **Grafo / patch estructurado.** No.
5. **Diagnósticos para LLM.** Sí: contrato CLI machine-readable (salida JSON, exit codes para check/format/lint/diagnóstico), `AGENTS.md`, repo de skills aparte, LSP, y `kujo mcp make` que genera servidores MCP por repo.
6. **Benchmarks.** No publicado; explícitamente no afirma resultados de eficiencia de tokens.
7. **Madurez.** Implementación Rust funcionando, binarios macOS/Linux/Windows, VM de bytecode por default (intérprete tree-walking para compat; JIT experimental); repo público desde jun-2026; MIT.
8. **PRO vs Migja.** El record/replay determinista de llamadas a IA y el contrato CLU/JSON para el loop author→check→repair son buenas ideas para el bucle de generación verificada de Migja (reproducibilidad offline de tests).
9. **CONTRA / riesgo.** Propósito general ≠ DSL angosto; la propia doc dice que **no es un sandbox**; controles de capacidad en runtime, no prueba estática de efectos. No ataca el dominio de apps visuales ni usa modelo propio.
10. **Amenaza:** **Bajo.** Fuente de ideas (cassettes de IA, contratos CLI JSON), no competidor.

---

## Lumen

Fuente: https://agentlanguages.dev/languages/lumen.md · repo https://github.com/alliecatowo/lumen

1. **Dominio/target.** Lenguaje para que *humanos* escriban workflows de agentes (no para que agentes escriban código general). Entra al catálogo por el criterio de efectos de primera clase para llamadas a modelo.
2. **¿Modelo propio?** No. Efectos algebraicos + `grant` para herramientas/modelo con caps explícitos; usa proveedores externos (HTTP, MCP, Gemini, etc.).
3. **Decodificación restringida.** No.
4. **Grafo / patch estructurado.** No como grafo de programa con patches; sí tiene 3 "process kinds" de primera clase: `pipeline`, `machine` (grafos de estados), `memory`.
5. **Diagnósticos para LLM.** Superficie elaborada: `AGENTS.md` (equipo multi-agente), `CLAUDE.md`, LSP con búsqueda semántica, extensión VS Code, grammar tree-sitter, crate provider MCP, `lumen emit` (bytecode como JSON).
6. **Benchmarks.** No publicado (reporta ~5,300 tests internos, no benchmark de generación).
7. **Madurez.** v0.1.10 (feb-2026), 352 commits; MIT; Rust (96.5%) → bytecode LIR → VM de registros (~100 opcodes) + WebAssembly; autor humano único (alliecatowo), commits vía su propio equipo multi-agente.
8. **PRO vs Migja.** Valida "efectos/capacidades en la *sintaxis*", `@deterministic` en tiempo de compilación (análogo estático al replay de Boruna) y **source markdown-native** (código + doc en un artefacto `.lm.md`) — interesante para empaquetar ejemplos/doc junto al código para el modelo.
9. **CONTRA / riesgo.** Es para humanos, no para que el agente genere; no hay modelo propio ni dominio de apps visuales; tracción baja.
10. **Amenaza:** **Bajo.**

---

## Marsha  ⭐ (clave del brief: "LLM como compilador")

Fuente: https://agentlanguages.dev/languages/marsha.md · repo https://github.com/alantech/marsha · Show HN https://news.ycombinator.com/item?id=36864021

1. **Dominio/target.** Lenguaje funcional basado en inglés. Un `.mrsh` es una spec con 3 secciones por función: declaración tipada, descripción en inglés, y lista de ejemplos entrada/salida (incluyendo errores esperados).
2. **¿Modelo propio?** No — y es el punto. Su framing (anterior a casi todo el catálogo, 2023) es **"el LLM es el compilador"**: prompteá a un LLM para generar Python que satisfaga la declaración, sintetiza un pytest a partir de los ejemplos, corre los tests y **itera con feedback correctivo hasta que pasan o se agota el presupuesto de intentos**. Dependía de `OPENAI_ORG`/`OPENAI_SECRET_KEY`; soporte de LLM local estaba planeado y nunca se implementó.
3. **Decodificación restringida.** No.
4. **Grafo / patch estructurado.** No.
5. **Diagnósticos para LLM.** El propio loop de tests es el feedback; CLI con flags para intentos (`-a`), threads (`-n`), modo rápido (`-q`); wrapper CLI y modo REST auto-adjuntos.
6. **Benchmarks.** Ninguno real. El único número es su meta de roadmap: ~80%+ de acierto en sus propios ejemplos, aspirando a 90%+ (https://agentlanguages.dev/languages/marsha.md).
7. **Madurez.** Alpha / Pre-Alpha (clasificador PyPI), MIT, Python. Alcanzó cientos de estrellas tras el Show HN del 1-ago-2023. **Última actividad de mantenedor: 1–8 ago-2023** (PRs #159–#164, issue #165). Abandonado.
8. **PRO vs Migja.** Es el ancestro directo de la idea "LLM como framework/compilador". Su patrón **spec+ejemplos → código → tests como oráculo → iterar** es EXACTAMENTE el bucle de "datos sintéticos verificados por el compilador como oráculo" de Migja, aplicado en inferencia.
9. **¿POR QUÉ SE ABANDONÓ? (pregunta del brief)** Lectura basada en las fuentes (parte inferida, marcada):
   - **Momento/modelos (2023):** con GPT-3.5/4 de 2023 el acierto zero-shot era bajo e inestable; necesitaba muchos reintentos → lento y caro por el loop de compilación (su CI cronometraba compilaciones). El salto de los modelos 2024-2025 licuó parte de su propuesta.
   - **Dependencia de nube propietaria:** sin modelo local (el PR #164 "Embed Llama.cpp" y el issue #165 quedaron abiertos sin merge), cada compilación costaba tokens de OpenAI; no había foso ni control de costo.
   - **Sin oráculo fuerte:** los tests salen de los *mismos ejemplos* que escribe el usuario; no hay verificador independiente del dominio → techo de calidad bajo (de ahí la meta modesta de 80%).
   - **Equipo:** ambos fundadores (David Ellis, Luis de Pombo / Alan Technologies) se movieron a otros proyectos (IaSQL, Alan-lang).
   - **Inferido:** el framing llegó 2 años antes de que el ecosistema (agentes que escriben código) lo hiciera mainstream; ventaja de "primero" sin tracción sostenida.
10. **Amenaza:** **Bajo** (proyecto muerto), pero **la lección más alta del lote**: valida el bucle de Migja Y muestra sus trampas — sin modelo local ni oráculo independiente del dominio, "LLM-como-compilador" queda caro, lento y con techo de calidad.

---

## Pel  ⭐ (relevante a "capacidad = gramática" + decodificación restringida)

Fuente: https://agentlanguages.dev/languages/pel.md · paper https://arxiv.org/abs/2505.13453

1. **Dominio/target.** Lenguaje tipo Lisp, homoicónico, de gramática mínima, para orquestar agentes LLM. Sustrato de BEACON (framework multi-agente para pymes).
2. **¿Modelo propio?** No entrena; **restringe la generación**: la gramática es tan chica que sirve de objetivo de constrained decoding, así el LLM no puede emitir una acción que la gramática no exprese.
3. **Decodificación restringida.** **Sí** — es su tesis central: la superficie sintáctica *es* la superficie de capacidades. (Único del lote con esto explícito.)
4. **Grafo / patch estructurado.** No (homoicónico; sin patches por nodo).
5. **Diagnósticos para LLM.** REPeL: Read-Eval-Print-Loop con restarts estilo Common Lisp + agentes ayudantes que proponen opciones de recuperación cuando se señala un error → recuperación como feature del lenguaje.
6. **Benchmarks.** Ninguno propio; BEACON (SSRN 5191583) reporta ventajas cualitativas (retrieval, costo, interpretabilidad) sin números reproducibles públicos.
7. **Madurez.** Solo preprint arXiv (v1 abr-2025, v2 jun-2025), autor único (Behnam Mohammadi, CMU→UT Dallas). Sin implementación/repo público. Sin licencia de software.
8. **PRO vs Migja.** Respaldo académico a dos pilares de Migja: **(a) decodificación restringida por gramática** y **(b) capacidad controlada a nivel de gramática** (en vez de sandbox en runtime). Argumenta por qué "DSL angosto + constrained decoding" es más seguro que "Python + sandbox".
9. **CONTRA / riesgo.** Paper sin código; no hay evaluación independiente; no usa modelo fine-tuneado; orquestación, no apps visuales.
10. **Amenaza:** **Bajo**, pero **munición conceptual alta** para justificar la decodificación restringida y la gramática-como-capacidad de Migja.

---

## Plumbing

Fuente: https://agentlanguages.dev/languages/plumbing.md · blog https://johncarlosbaez.wordpress.com/2026/03/11/a-typed-language-for-agent-coordination/ · paper https://arxiv.org/abs/2602.13275

1. **Dominio/target.** Lenguaje tipado para el *cableado* ENTRE agentes — el sustrato sobre el que corren los lenguajes de orquestación. Objetos = canales tipados (streams `!A`); morfismos = procesos.
2. **¿Modelo propio?** No.
3. **Decodificación restringida.** No.
4. **Grafo / patch estructurado.** Grafo categórico (categoría monoidal simétrica copy-discard; 4 morfismos estructurales + 2 utilitarios). Verifica tipos del cableado antes de correr. No es grafo de programa con patches por nodo.
5. **Diagnósticos para LLM.** Solo servidor MCP (sin `AGENTS.md`/`SKILL.md`): su framing es que el lenguaje *es* el tooling de agentes para todo lo de arriba.
6. **Benchmarks.** No publicado.
7. **Madurez.** v0p1, mar-2026, binarios Linux x86_64 / macOS Apple Silicon; **sin repo público**; licencia gratis para uso educativo/personal, comercial a pedido (Leith Document Company); autor William Waites (U. Strathclyde).
8. **PRO vs Migja.** Confirma el valor del **type-checking del grafo antes de ejecutar** y de particiones de información garantizadas por tipos (no por prompt) — alineado con el checker estático de Migja.
9. **CONTRA / riesgo.** Capa equivocada (coordinación entre agentes, no generación en un dominio); muy académico; sin repo abierto; licencia restrictiva.
10. **Amenaza:** **Bajo.**

---

## Quasar  ⭐ (relevante a benchmarks reales + garantías de confiabilidad)

Fuente: https://agentlanguages.dev/languages/quasar.md · paper https://arxiv.org/abs/2506.12202

1. **Dominio/target.** Lenguaje para agentes LLM que actúan escribiendo código. Acepta un subset de Python transpilado a un lenguaje propio con 3 propiedades: paralelización automática de llamadas externas independientes, conformal prediction composicional (cotas de incertidumbre) y gates de aprobación del usuario en invocaciones sensibles.
2. **¿Modelo propio?** No. La apuesta: el LLM sigue escribiendo el Python que ya sabe; el runtime aporta las garantías que Python no tiene.
3. **Decodificación restringida.** No (transpila subset Python, no constrained decoding).
4. **Grafo / patch estructurado.** No.
5. **Diagnósticos para LLM.** Gates de aprobación que aparecen solo cuando el análisis estático no puede descartar un efecto sensible.
6. **Benchmarks.** **Sí, números reales:** sobre ViperGPT (VQA, dataset GQA), emitir Quasar en vez de Python mantiene performance y reduce tiempo de ejecución ~42% y aprobaciones de usuario ~52% (cuando es posible), con conformal prediction logrando la cobertura objetivo; la revisión OpenReview (id TvpaeQVTGQ) extiende a CaMeL sobre AgentDojo y sube a "hasta 56%" tiempo y "hasta 53%" aprobaciones (https://agentlanguages.dev/languages/quasar.md).
7. **Madurez.** Solo paper (arXiv v1 jun-2025), en revisión; sin implementación/repo público. Autores de Penn (Stephen Mell et al., con Osbert Bastani, Steve Zdancewic). Baselines ViperGPT/GQA y CaMeL/AgentDojo son públicos y reproducibles.
8. **PRO vs Migja.** Modelo de cómo **medir** un lenguaje agent-first con números defendibles (reducción de tiempo y de aprobaciones humanas, cobertura conformal). Útil para diseñar los benchmarks de Migja. La paralelización automática por análisis de dependencias es idea transferible.
9. **CONTRA / riesgo.** Sin código; mantiene Python (no DSL angosto); garantías de confiabilidad son probabilísticas (conformal), no verificación dura.
10. **Amenaza:** **Bajo**, pero **referencia metodológica alta** para benchmarking.

---

## Spec  ⭐ (clave del brief: "IR agnóstico con agentes")

Fuente: https://agentlanguages.dev/languages/spec.md · repo https://github.com/mronus/spec · POC https://mronus.github.io/spec

1. **Dominio/target.** Propuesta de diseño (v0.2) de un **IR agnóstico de lenguaje** para desarrollo dirigido por agentes. Dos dominios: Spec Domain (agnóstico: 6 agentes — Product, Architect, Scrum, Developer, Tester, DevOps — producen artefactos `.spec.ir`) y External Agents Domain (agentes por lenguaje: Java, Go, Terraform… consumen el IR y generan código).
2. **¿Modelo propio?** No. Orquesta Claude/GPT desde el navegador (API keys en el browser).
3. **Decodificación restringida.** No.
4. **Grafo / patch estructurado.** Parcial: 10 tipos de artefacto IR (`contract`, `module`, `data`, `types`, `interfaces`, `functions`, `events`, `tests`, `pipeline`, `infrastructure`), cada uno "dueño" de un rol de agente. Es IR, no ejecutable, y no patch por nodo con hash.
5. **Diagnósticos para LLM.** POC React/TS que orquesta el pipeline multi-agente con feedback loops, persistencia de estado y resume.
6. **Benchmarks.** Ninguno medido. Claim sin verificar: modificación incremental con ~200 tokens de contexto vs ~1,500 de un cambio Java comparable (https://agentlanguages.dev/languages/spec.md).
7. **Madurez.** "Thought experiment" / borrador para discusión; TypeScript (POC); MIT; los agentes de traducción a código real están en future-work, **sin implementar**.
8. **PRO vs Migja.** Su claim central — que **editar sobre un IR/grafo cuesta mucho menos contexto que editar texto** (200 vs 1,500 tokens) — es el mismo argumento económico detrás del grafo con patches atómicos por nodo de Migja. Separar "qué hace el sistema" (IR) de "en qué lenguaje" valida la idea de IR/grafo como fuente de verdad.
9. **CONTRA / riesgo.** Solo propuesta; el claim de tokens no está medido; multi-agente pesado (6 roles) añade complejidad; depende de modelos frontera.
10. **Amenaza:** **Bajo**, pero **valida la economía de tokens del grafo** de Migja (aunque con número sin verificar — usar con cautela).

---

## Ideas para robar

- **Bucle "spec+ejemplos → código → tests como oráculo → iterar" de Marsha**, pero arreglando sus dos fallas: usar el **compilador/checker de Migja como oráculo independiente del dominio** (no los ejemplos del usuario) y un **modelo local fine-tuneado** (no API de nube) para matar costo y latencia del loop.
- **Gramática = superficie de capacidades + constrained decoding (Pel):** la gramática angosta de Migja debería ser directamente un objetivo de decodificación restringida, y las capacidades explícitas deberían ser inexpresables fuera de la gramática (seguridad por generación, no por sandbox).
- **Ruteo de modelo por regla declarativa (hoja de estilos de Fabro):** pensar en que el IDE de Migja pueda rutear tareas al modelo chico local por default y escalar a frontera solo donde haga falta — barato por default.
- **Evidence bundle hash-encadenado + replay determinista (Boruna) y cassettes de IA (Kujo):** para reproducibilidad de los datos sintéticos y de los tests del pipeline de entrenamiento de Migja.
- **Economía de tokens del IR/grafo (Spec) y type-check del grafo antes de ejecutar (Plumbing):** reforzar que las ediciones por nodo con hash cuestan poco contexto, y verificar el grafo completo antes de compilar.

## Lecciones para la idea "LLM-como-framework + IDE tipo Cursor"

- **El foso de Migja es justo lo que falta en todo el lote:** ninguno de los 9 fine-tunea un modelo propio; todos dependen de frontera zero-shot o de restringir la generación. Un modelo local chico especializado + oráculo-compilador es territorio sin ocupar en "orquestación".
- **Marsha probó que "LLM-como-compilador" sin modelo local ni oráculo fuerte muere** (caro, lento, techo de calidad ~80%). La versión defendible es: oráculo = compilador del dominio, modelo = local y entrenado en el DSL.
- **Fabro muestra qué hace popular a un proyecto agent-first:** binario único (Rust), el proceso como archivo versionable/diffable, ruteo por costo, y pulido de producto — más que la novedad técnica. Para el IDE de Migja: distribución simple y artefactos versionables pesan tanto como el modelo.
- **Mide como Quasar:** define benchmarks con números defendibles (calidad en el dominio vs Claude, reducción de intervención humana, costo por tarea), no metas de roadmap como Marsha.
- **El IDE tipo Cursor de Migja debería operar sobre el grafo/IR, no sobre texto** (Spec, Plumbing): ediciones atómicas por nodo = menos contexto por edición y verificación estática del grafo antes de compilar. La clasificación del catálogo sugiere que el verdadero diferenciador no es "lenguaje para que el agente escriba" sino "IR/grafo sobre el que el agente coordina".

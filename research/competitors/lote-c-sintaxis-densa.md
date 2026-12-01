# Lote C — Camp sintáctico: densidad de tokens y sintaxis simplificada

**Fuente primaria:** catálogo [agentlanguages.dev](https://agentlanguages.dev/) (índice `llms.txt`, páginas de detalle `.md` por lenguaje).
**Fecha de análisis:** 2026-12-01.
**Lenguajes del lote:** B-IR, Faber Romanus, ilo, Laze, LLMLang, Mog, NERD, Sever, With, Valea, Koru.
**Pregunta clave del lote:** ¿hay evidencia *medida* de que una sintaxis más densa/rara ahorre tokens o mejore el acierto del modelo, o la evidencia apunta a lo contrario?

> Nota de método: las cifras de madurez (estrellas, commits) son las que publica el catálogo "al momento de catalogación". No pude confirmarlas en vivo contra la API de GitHub en esta sesión (respondió 403 rate-limit sin autenticar). Donde un dato no está publicado escribo "no publicado". No se copian más de 30 palabras seguidas de ninguna fuente.
>
> **Servidores MCP no disponibles en esta sesión** (reportado por el runtime, dato no accionable): `power-terraform-terraform` y `power-postman-postman` (failed to start), `power-supabase-hosted-supabase` (awaiting authorization). No se usaron; no afectan esta investigación web.

---

## Tabla resumen

| Lenguaje | Target / dominio | ¿Modelo propio? | ¿Decod. restringida? | ¿Grafo/patch estructurado? | Benchmark con números | Estrellas | Amenaza |
|---|---|---|---|---|---|---|---|
| **B-IR** (Loom) | Experimento IR para LLM | No (usa Gemini/Claude) | No | No (Loom añade error codes estables) | Ninguno (narrativa) | no publicado | **Bajo** |
| **Faber Romanus** | Cómputo tipado + tensores; agentes escriben, humanos leen | No (frontera zero-shot) | No | No (texto `.fab`, HIR interno) | "pass rate" por target vs reference runner; **no** tokens/acierto LLM | no publicado (compilador real) | **Medio** |
| **ilo** | Lenguaje token-minimal, propósito general/backend | No | No (verificador estático previo) | No | **Sí** — 13 personas, Haiku 4.5: 1 ok / 1 parcial / 11 fail; spec ≈16k tokens | dígito único | **Medio** |
| **Laze** | Experimento de fin de semana, surface por indentación | No (Claude Opus 4.7) | No | No | Ninguno (demo emulador NES) | no publicado (4 commits) | **Bajo** |
| **LLMLang** | Backend denso; AST prefix, De Bruijn | No ("vibecoded") | No (pero MCP `patch_symbol`) | **Sí** (MCP, AST, `patch_symbol`, fingerprint) | Ninguno | 0 | **Bajo-Medio** |
| **Mog** | Lenguaje embebido tipado para que lo escriban LLMs | No | No (capabilities estáticas) | No | Ninguno (spec = 3.200 tokens) | 0 | **Medio** |
| **NERD** | Operadores-palabra; primitivas MCP/LLM | No | No | No | **Sí, autoreportado** — 32 tokens vs 70 JS / 96 TS / 273 Java | 135 | **Medio** |
| **Sever** | Experimento/arte de densidad extrema | No (todo Claude-generado) | No | **Sí, "claimed"** (SEV/SIRS AST, MCP 29 tools) | Ninguno | no publicado | **Bajo** |
| **With** | Lenguaje de sistemas, ownership sin lifetimes | No | No | No | Ninguno | no publicado (self-hosted, CI multiplataforma) | **Medio** |
| **Valea** | "AI-native systems language" | No | No | Parcial (export AST JSON, diagnósticos JSON) | Ninguno | no publicado (24 commits) | **Bajo** |
| **Koru** | Superset de Zig, continuations de eventos | No (Claude Opus/Sonnet) | No | No | Ninguno | no publicado (pre-alpha) | **Bajo** |

**Patrón transversal:** *ninguno de los 11 entrena ni fine-tunea un modelo propio.* Todos dependen de modelos frontera generales en zero-shot. Esto es exactamente el hueco que ataca Migja.

---

## B-IR (Loom) — Jason Hall

- **(1) Dominio/target:** no es un producto; es un post de blog que narra tres intentos de diseñar un lenguaje "optimizado para LLM". Target implícito: IR de propósito general compilable. [b-ir.md](https://agentlanguages.dev/languages/b-ir.md)
- **(2) ¿Modelo propio?** No. Usa Gemini (B-IR) y Claude Opus (TBIR→Loom) como diseñadores; cero entrenamiento. [fuente](https://agentlanguages.dev/languages/b-ir.md)
- **(3) Decodificación restringida:** no mencionada.
- **(4) Grafo/AST con patches:** no. La tercera iteración (Loom) añade scope no ambiguo, pre/postcondiciones obligatorias y **códigos de error estables** que el modelo debe consultar en vez de releer prosa. [fuente](https://articles.imjasonh.com/llm-programming-language.md)
- **(5) Diagnósticos para LLM:** sí en concepto (códigos de error estables en Loom).
- **(6) Benchmarks:** ninguno numérico. Es evidencia cualitativa.
- **(7) Madurez:** "thought experiment", enero 2026; licencia desconocida; repo `imjasonh/loom` (antes `imjasonh/b-ir`); `l1-compiler.tbir` ≈700 líneas. [fuente](https://agentlanguages.dev/languages/b-ir.md)
- **(8) PRO frente a Migja:** confirma la mitad de la tesis de Migja: el modelo *solo* gravitó hacia scope claro + códigos de error estables, justo lo que Migja planea (checker + diagnósticos con códigos). Refuerza que densidad extrema no es el camino.
- **(9) CONTRA / riesgo:** ninguno; no compite, es un artefacto narrativo.
- **(10) Amenaza: BAJO.** Pero es la **mejor munición teórica** del lote: el propio Claude abandonó los opcodes crípticos.

---

## Faber Romanus — Ian Zepp

- **(1) Dominio/target:** lenguaje de cómputo tipado con fuerte foco en tensores/GPU; "los agentes lo escriben, los humanos lo leen". Lowering a Rust/TS/Go/Swift/LLVM/WASM/Metal/CUDA. [faber.md](https://agentlanguages.dev/languages/faber.md)
- **(2) ¿Modelo propio?** No. Depende de modelos frontera emitiendo el surface; *no* entrena.
- **(3) Decodificación restringida:** no. Confía en que la sintaxis mecánica (type-first, keywords selladas) reduce la invención del modelo.
- **(4) Grafo/AST con patches:** no como patch estructurado; el programa es HIR interno, pero el agente edita texto `.fab`.
- **(5) Diagnósticos para LLM:** sí — `faber explain` para glifos, keywords y códigos de diagnóstico; `llms.txt`, SKILL.md, guía `/agents/`.
- **(6) Benchmarks:** el README reporta "pass rate medido" de cada backend contra el reference runner, **pero no hay números de tokens ni de acierto del LLM** publicados. "no publicado" para la métrica de densidad/acierto.
- **(7) Madurez:** compilador real; CLI `faber` en releases (macOS arm64, Linux x64); front-end + MIR runner + stdlib abiertos (Apache-2.0 OR MIT) desde oct 2026; v1.19.0 (8 nov 2026). Explícitamente experimental hasta v1. [fuente](https://agentlanguages.dev/languages/faber.md)
- **(8) PRO frente a Migja:** **dato clave para densidad** — Faber afirma que sus keywords en inglés fueron elegidas palabra por palabra por un "concilio" de varios modelos buscando el token de *mayor probabilidad/estabilidad* por concepto. Es evidencia (aunque autoreportada) de que la elección de keywords importa y de que conviene alinear el surface con lo que el modelo ya quiere emitir — método robable para Migja.
- **(9) CONTRA / riesgo:** honestidad declarada: el surface de tensores/inferencia es grande pero la residencia en GPU no está enviada; experimental, breaking changes en minors. Dominio (tensores/cómputo) distinto al de Migja (apps UI+estado+SQLite).
- **(10) Amenaza: MEDIO.** Compilador maduro y multi-target, pero dominio divergente y sin modelo propio.

---

## ilo — Daniel Morris

- **(1) Dominio/target:** lenguaje token-minimal de propósito general con backend/HTTP/streaming; premisa: el coste de un programa es su conteo de tokens (generación + reintentos + carga de contexto). [ilo.md](https://agentlanguages.dev/languages/ilo.md)
- **(2) ¿Modelo propio?** No. Se mide contra Haiku 4.5; no entrena.
- **(3) Decodificación restringida:** no; verificador estático de ~13.000 líneas que corre antes de ejecutar (atrapa errores = reintentos ahorrados).
- **(4) Grafo/AST con patches:** no.
- **(5) Diagnósticos para LLM:** sí — códigos estables ILO-P/T/R, AGENTS.md, SKILL.md (13 KB) como contexto por tarea.
- **(6) Benchmarks — EL MÁS IMPORTANTE DEL LOTE:**
  - Baseline de CI (agosto 2026): **13 personas agénticas** intentando tareas reales con **Haiku 4.5 → 1 código funcional, 1 parcial, 11 fallidos**, y 12/13 agotaron el techo de 3 intentos. [fuente](https://agentlanguages.dev/languages/ilo.md)
  - Su propio documento de estrategia (mayo 2026) midió el spec en **≈16.000 tokens vs 4.300 de Zero** y concluyó que **la carga del spec domina el coste por tarea**, y que el ahorro de ~600 tokens por generación frente a Python **se lo come el overhead de contexto** en sesiones cortas.
  - `SPEC.md` creció a 179 KB (≈51k tokens). Mitigación: skills modulares (~13.800 tokens bajo tope de 14.000 en CI).
- **(7) Madurez:** compilador real (Rust, Cranelift), 2.700+ commits, 8.700+ tests, 369 ejemplos; adopción mínima (estrellas de dígito único, pocos cientos de descargas en crates.io). [fuente](https://agentlanguages.dev/languages/ilo.md)
- **(8) PRO frente a Migja:** valida dos pilares de Migja: (a) medir cada decisión contra coste de tokens; (b) el bucle empírico de "correr agentes, archivar cada fallo como bug del lenguaje". Método directamente robable.
- **(9) CONTRA / riesgo:** es la **refutación más fuerte de la densidad ingenua**: comprimir el surface ahorró ~600 tokens/generación pero el spec gigante los anuló, y aun así 11/13 tareas fallaron con un modelo chico zero-shot. Exactamente el muro que Migja pretende saltar *con fine-tuning* (quitar el spec del contexto metiéndolo en los pesos).
- **(10) Amenaza: MEDIO.** Comparte tesis con Migja y tiene la mejor telemetría pública; pero sin modelo propio choca contra el mismo techo que documenta.

---

## Laze — kerv

- **(1) Dominio/target:** experimento; surface por indentación, sin puntuación, operadores infijos. Compila a C en memoria y lo pipea a `cc -O2`. [laze.md](https://agentlanguages.dev/languages/laze.md)
- **(2) ¿Modelo propio?** No. El README dice literalmente que pidió a Claude Opus 4.7 diseñar el lenguaje. Cero entrenamiento.
- **(3) Restringida:** no. **(4) Grafo/patch:** no. **(5) Diagnósticos LLM:** no.
- **(6) Benchmarks:** ninguno numérico. Demo: `nes.laze` (emulador NES 6502+PPU+APU, 2.000+ líneas); autor reporta Super Mario Bros. jugable.
- **(7) Madurez:** early, abril 2026; 4 commits, 2 ejemplos; licencia desconocida. [fuente](https://agentlanguages.dev/languages/laze.md)
- **(8) PRO frente a Migja:** corrobora la hipótesis "optimizar el surface para lo que el LLM genera más fácil", pero sin medición.
- **(9) CONTRA / riesgo:** anécdota de un solo autor; nada medido; sin diagnósticos ni grafo.
- **(10) Amenaza: BAJO.**

---

## LLMLang — Paul Williams

- **(1) Dominio/target:** backend/propósito general con primitivas de producción (Money, service bindings). Surface = AST prefix-arity con operadores ASCII de un carácter (`+ - > $ ~ ? . # :`) y variables por índice De Bruijn (`^0`, `^1`); ownership afín en tiempo de compilación. [llmlang.md](https://agentlanguages.dev/languages/llmlang.md)
- **(2) ¿Modelo propio?** No. "vibecoded" (humano como product owner, LLM como dev). No entrena.
- **(3) Decodificación restringida:** no, pero el `patch_symbol` por MCP reescribe vía el pretty-printer del propio compilador, así que las ediciones quedan sintácticamente válidas por construcción.
- **(4) Grafo/AST con patches: SÍ — el más Migja-like del lote.** Servidor MCP `llm-mcp` con 7 tools: `analyze_codebase`, `search_symbols`, `get_definition`, `get_diagnostics`, `find_callers`, `structural_search` (fingerprint SHA-256 de la forma del cuerpo, ignora nombres/literales) y **`patch_symbol`** (acepta AST JSON, intercambia el nodo y reescribe).
- **(5) Diagnósticos para LLM:** sí — códigos estables E000–E018, W001 en DIAGNOSTICS.md, mismos códigos en compilador/MCP/spec.
- **(6) Benchmarks:** ninguno. Afirma la apuesta opuesta a NERD (cada símbolo ASCII = 1 token) **sin datos que la respalden**.
- **(7) Madurez:** v0.4.0; 16 releases comprimidos en ~1 semana (mayo 2026); ~13.300 líneas Rust/C; **0 estrellas, 0 forks** al catalogar; GPL-3.0 con Runtime Exception. [fuente](https://agentlanguages.dev/languages/llmlang.md)
- **(8) PRO frente a Migja:** su MCP (fingerprint estructural + `patch_symbol` que preserva validez) es casi un prototipo de lo que Migja quiere con ediciones atómicas por nodo con hash. Idea robable.
- **(9) CONTRA / riesgo:** apuesta de densidad sin evidencia; De Bruijn + ASCII cripticos es justo lo que B-IR mostró que el modelo rechaza; adopción nula.
- **(10) Amenaza: BAJO-MEDIO.** Interesante en patches estructurados; irrelevante en tracción y en la apuesta de densidad.

---

## Mog — Voltropy

- **(1) Dominio/target:** lenguaje embebido, estáticamente tipado, "Lua tipado diseñado para que lo escriban LLMs"; sin runtime standalone, el host provee toda capacidad. [mog.md](https://agentlanguages.dev/languages/mog.md)
- **(2) ¿Modelo propio?** No; pero la primera versión fue *autoescrita* por el agente Volt (Claude Opus 4.6, Kimi k2.5, GLM-4.7) en una sesión continua de 3 semanas. No fine-tunea.
- **(3) Decodificación restringida:** no; capabilities estáticas (`requires`/`optional`) + operadores planos sin precedencia (`a + b * c` es error de compilación).
- **(4) Grafo/AST con patches:** no.
- **(5) Diagnósticos para LLM:** `docs/context.md` compacto; sin SKILL.md/MCP/llms.txt (apuesta: un spec chico basta).
- **(6) Benchmarks:** ninguno de acierto/tokens. El dato de densidad es el **spec completo en 3.200 tokens** (el más pequeño del lote; cf. ilo ≈16k).
- **(7) Madurez:** 128 commits, sin release tagueado, 1.146+ tests compilador + 186 rqbe; **0 estrellas** al catalogar; MIT; seguridad autodeclarada "sin auditar". [fuente](https://agentlanguages.dev/languages/mog.md)
- **(8) PRO frente a Migja:** prueba viviente del lado opuesto a ilo — minimizar el *spec* (no el surface) para que quepa en contexto. Migja, al meter el lenguaje en los pesos del modelo fine-tuneado, no necesita ni spec en contexto ni comprometer la legibilidad.
- **(9) CONTRA / riesgo:** sin benchmark que valide que "3.200 tokens" mejora el acierto; embebido, no genera apps UI; sin modelo propio.
- **(10) Amenaza: MEDIO.** Diseño limpio y spec mínimo bien ejecutado; dominio distinto y sin evidencia medida.

---

## NERD — Guru Sattanathan

- **(1) Dominio/target:** lenguaje donde todo operador es una palabra inglesa (`plus`, `minus`, `eq`, `gt`, `mod`); primitivas MCP/HTTP/LLM de primera clase. "Las máquinas lo escriben y lo leen; los humanos observan". [nerd.md](https://agentlanguages.dev/languages/nerd.md)
- **(2) ¿Modelo propio?** No.
- **(3) Decodificación restringida:** no; sin sistema de tipos, sin checker más allá del parser.
- **(4) Grafo/AST con patches:** no.
- **(5) Diagnósticos para LLM:** `llms.txt` en la raíz (corpus de enseñanza para ingestión de una sola fetch).
- **(6) Benchmarks — dato central de densidad (autoreportado):** benchmark de 4 funciones matemáticas: **32 tokens NERD vs 70 JavaScript (−54%), 96 TypeScript (−67%), 273 Java (−80%)**. Es un solo workload con un solo tokenizador, no un estudio independiente. Tesis explícita: los tokenizadores BPE fragmentan la puntuación pero tratan palabras inglesas comunes como un solo token → **las palabras ganan a los símbolos**. [fuente](https://agentlanguages.dev/languages/nerd.md)
- **(7) Madurez:** compilador real (C→LLVM IR), Apache-2.0, **135 estrellas** (el más popular del lote al catalogar), 2 contribuidores, 30 commits, v0.1.4 (ene 2026), "🚧 Early days".
- **(8) PRO frente a Migja:** su benchmark y su tesis BPE son la evidencia (débil, autoreportada) de que **densidad vía palabras > densidad vía símbolos**. Convergente con B-IR y con el "concilio de keywords" de Faber. Migja debería inclinarse por keywords legibles, no por opcodes.
- **(9) CONTRA / riesgo:** la medición es solo tokens, **no acierto**; sin tipos ni verificación ("audit, not verify"); el propio ejemplo muestra condicionales de 124 caracteres que scrollean. Mide lo fácil, no lo que importa (corrección).
- **(10) Amenaza: MEDIO.** Tiene la mayor visibilidad y la tesis de densidad mejor empaquetada, pero la evidencia es flaca y no mide corrección.

---

## Sever — Avital Tamir

- **(1) Dominio/target:** experimento de densidad extrema / pieza de arte; dos surfaces sobre un AST: SEV (opcodes de un carácter P/D/L/R/C) y SIRS (JSON legible). [sever.md](https://agentlanguages.dev/languages/sever.md)
- **(2) ¿Modelo propio?** No. El README declara que *todo* el repo fue generado por Claude y el autor no responde por su exactitud.
- **(3) Restringida:** no publicado.
- **(4) Grafo/AST con patches:** sí, "claimed" — conversión bidireccional SEV↔SIRS (AST) y servidor MCP que reporta 29 tools (compilación, manipulación de AST, análisis de dependencias, distribuciones probabilísticas). Sin verificación de que compile/corra.
- **(5) Diagnósticos para LLM:** vía el MCP "claimed".
- **(6) Benchmarks:** ninguno.
- **(7) Madurez:** "thought experiment", feb 2026, Zig (Claude-generado), licencia desconocida. [fuente](https://agentlanguages.dev/languages/sever.md)
- **(8) PRO frente a Migja:** la idea de **dos surfaces front de un mismo AST** (uno denso para máquina, uno legible JSON) encaja con el modelo de grafo de Migja.
- **(9) CONTRA / riesgo:** nada verificado; el propio autor lo desautoriza; densidad extrema que el lote (B-IR/NERD) sugiere contraproducente.
- **(10) Amenaza: BAJO.**

---

## With — Eric Hartford

- **(1) Dominio/target:** lenguaje de sistemas self-hosted, LLVM-native, con seguridad de memoria por ownership *sin* anotaciones de lifetime; import/migración de C de primera clase. "agentes y humanos lo escriben por igual". [with.md](https://agentlanguages.dev/languages/with.md)
- **(2) ¿Modelo propio?** No. El compilador lo desarrollan agentes bajo un mantenedor humano; no entrena un modelo.
- **(3) Decodificación restringida:** no. Su regla es "no escribir el carácter que el programa ya determina; explicitar solo donde quedan dos significados" — menos densidad/ceremonia dirigida, no compresión.
- **(4) Grafo/AST con patches:** no.
- **(5) Diagnósticos para LLM:** `with init` genera `AGENTS.md` + `CLAUDE.md` en cada proyecto nuevo (primer de sintaxis/ownership/errores comunes).
- **(6) Benchmarks:** ninguno numérico de tokens/acierto.
- **(7) Madurez:** compilador real self-hosting, CI en Linux/macOS/Windows (x86_64 y aarch64), nightly + LSP; spec versionado por delante de la implementación; MIT. [fuente](https://agentlanguages.dev/languages/with.md)
- **(8) PRO frente a Migja:** valida el concepto de **guía de agente generada dentro del proyecto** (como Migja podría emitir contexto por nodo). También la idea "si los creadores pueden filtrar por accidente, el diseño está mal" — útil para el checker con capabilities de Migja.
- **(9) CONTRA / riesgo:** no es densidad: es un lenguaje de sistemas legible por humanos; dominio (systems) lejos de apps UI+SQLite; sin modelo propio.
- **(10) Amenaza: MEDIO.** Compilador sólido y multiplataforma, pero fuera del dominio y de la tesis de densidad de Migja.

---

## Valea — Hans Voetsch

- **(1) Dominio/target:** "AI-native systems programming language" (anunciado en Hacker News, marzo 2026). Cinco principios: sintaxis determinista, semántica explícita (sin asignaciones/excepciones ocultas), diagnósticos legibles por máquina, formato canónico, surface pequeño. [valea.md](https://agentlanguages.dev/languages/valea.md)
- **(2) ¿Modelo propio?** No.
- **(3) Restringida:** no.
- **(4) Grafo/AST con patches:** parcial — `valea ast --json` exporta AST; no hay patches estructurados.
- **(5) Diagnósticos para LLM:** sí — `valea check --json` con códigos estables (p.ej. E001); AGENTS.md y CLAUDE.md en el repo.
- **(6) Benchmarks:** ninguno.
- **(7) Madurez:** early, MVP en Rust con 4 subcomandos (`check`, `ast`, `fmt`, `emit-c`→C); 24 commits; MIT. "Clasificación: Unclassified". [fuente](https://agentlanguages.dev/languages/valea.md)
- **(8) PRO frente a Migja:** su "vocabulario de diseño" (diagnósticos JSON, AST JSON, formato canónico, surface chico) es el mismo que Migja — señal de que la categoría se está estandarizando; Migja debe diferenciarse por el modelo propio.
- **(9) CONTRA / riesgo:** mucho manifiesto, poco código; sin benchmarks; dominio systems genérico.
- **(10) Amenaza: BAJO.** Es, según el propio catálogo, parte del "noise floor" de la categoría.

---

## Koru — autor anónimo (korulang)

- **(1) Dominio/target:** superset de Zig para sistemas; todo `.kz` es Zig válido, constructos Koru marcados con `~`; event continuations con manejo obligatorio de ramas, phantom typing, tracking de pureza; compilador metacircular (Koru→Zig). [koru.md](https://agentlanguages.dev/languages/koru.md)
- **(2) ¿Modelo propio?** No; el compilador fue autoescrito con Claude Opus 4.1–4.5 y Sonnet 4.5. No fine-tunea.
- **(3) Restringida:** no.
- **(4) Grafo/AST con patches:** no. El protocolo agente-facing (CCP) es "soon", interno, y *no* es MCP.
- **(5) Diagnósticos para LLM:** no envía SKILL.md/AGENTS.md/MCP/diagnósticos JSON.
- **(6) Benchmarks:** ninguno.
- **(7) Madurez:** pre-alpha; "solo se ha compilado en una sola computadora"; dic 2025; licencia desconocida. El claim "AI-First" es arquitectónico (las fronteras de eventos ayudan al razonamiento del modelo) y el tagline es sátira deliberada. [fuente](https://agentlanguages.dev/languages/koru.md)
- **(8) PRO frente a Migja:** la idea de **fronteras de contexto acotadas** (eventos con ramas explícitas) como ayuda al razonamiento del modelo se parece a los nodos acotados del grafo de Migja.
- **(9) CONTRA / riesgo:** pre-alpha de un solo equipo; sin tooling de agente ni evidencia; "AI-First" explícitamente irónico.
- **(10) Amenaza: BAJO.**

---

## Veredicto sobre densidad de sintaxis

**La evidencia *medida* del lote apunta en contra de la densidad extrema (opcodes/símbolos crípticos) y a favor de keywords legibles + spec pequeño. La corrección casi nunca se mide; lo que se mide son tokens.**

1. **El experimento más revelador es negativo.** En B-IR, Claude Opus *por iniciativa propia* abandonó los caracteres de control ilegibles y los sustituyó por keywords inglesas cortas (init, fetch, emit, print, loop, exit); la iteración final (Loom) terminó pareciéndose a un lenguaje normal con mejores códigos de error y scope no ambiguo. El modelo "rechazó" la densidad extrema. [b-ir.md](https://agentlanguages.dev/languages/b-ir.md)

2. **El único benchmark de densidad con números es de tokens, no de acierto, y favorece palabras sobre símbolos.** NERD autoreporta 32 vs 70/96/273 tokens (−54% a −80% frente a JS/TS/Java) con la tesis BPE: las palabras inglesas comunes son 1 token, la puntuación se fragmenta. Faber lo corrobora de forma independiente: eligió sus keywords con un "concilio" de modelos buscando el token de mayor probabilidad por concepto. Dos fuentes → **evidencia moderada de que keywords legibles ahorran tokens; LLMLang apuesta lo contrario (ASCII de 1 carácter) pero no aporta datos.** [nerd.md](https://agentlanguages.dev/languages/nerd.md), [faber.md](https://agentlanguages.dev/languages/faber.md)

3. **El dato más duro sobre *acierto* es demoledor para la densidad ingenua.** ilo midió su propio bucle: comprimir el surface ahorró ~600 tokens/generación frente a Python, **pero el spec de ≈16.000 tokens se comió ese ahorro**, y con un modelo chico zero-shot (Haiku 4.5) **11 de 13 tareas fallaron** y 12/13 agotaron 3 intentos. La densidad del surface no compró corrección. [ilo.md](https://agentlanguages.dev/languages/ilo.md)

4. **El coste dominante es el contexto/spec, no el surface.** ilo (≈16k→51k tokens de spec) vs Mog (spec de 3.200 tokens) delimitan el eje real: lo que mueve la aguja es cuánto hay que cargar en contexto, no cuántos símbolos tiene una línea. **Esto es exactamente el argumento a favor del fine-tuning de Migja:** si el lenguaje vive en los *pesos* del modelo local, el spec sale del contexto y el ahorro de tokens de generación deja de anularse.

5. **Nadie entrena un modelo propio.** Los 11 dependen de modelos frontera zero-shot. La densidad es su única palanca contra el coste/acierto, y el lote muestra que esa palanca sola no basta. **El foso de Migja (modelo chico fine-tuneado + oráculo del compilador) es un espacio vacío en este lote.**

**Implicación para Migja:** no comprimir hacia opcodes/símbolos crípticos (el modelo los rechaza y la corrección no mejora). Preferir keywords legibles y "una sola forma canónica", mantener el surface chico, y confiar la verdadera compresión al fine-tuning (lenguaje en los pesos) + diagnósticos con códigos estables, no a un surface denso.

### Ideas para robar

- **Bucle empírico de ilo:** correr personas agénticas contra tareas reales y archivar *cada* confusión del modelo como un bug del lenguaje, con test de regresión + ejemplo (el ejemplo es contexto que el agente reaprende). Tunear el lenguaje contra el error observado, no contra principios a priori.
- **"Concilio de keywords" de Faber:** elegir cada keyword de Migja con varios modelos midiendo cuál es el token de mayor probabilidad/estabilidad por concepto, para que el surface sea el que el modelo ya quiere emitir.
- **`patch_symbol` + fingerprint estructural de LLMLang:** ediciones que aceptan un AST JSON y reescriben por el pretty-printer del compilador (válidas por construcción), más búsqueda por huella estructural "¿qué más hace lo mismo?" ignorando nombres. Encaja con las ediciones atómicas por nodo con hash de Migja.
- **Códigos de error estables + `explain` (B-IR/Loom, Faber, ilo, Valea):** diagnósticos JSON con códigos que el modelo *consulta* en vez de releer prosa; un `migja explain <código>` para glifos/keywords/diagnósticos.
- **Guía de agente dentro del proyecto (With/Valea):** `migja init` que escribe un primer de sintaxis/capabilities/errores comunes por proyecto (y por nodo del grafo), para dar contexto acotado al modelo.
- **Spec con tope de tokens en CI (Mog 3.200 / ilo con cap de 14k):** aun con fine-tuning, mantener un spec compacto bajo presupuesto de tokens verificado en CI, para el modo zero-shot de respaldo.

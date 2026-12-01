# Lote D — Camp de Verificación (1)

**Análisis competitivo para la tesis de Migja**
Fuente primaria: catálogo [agentlanguages.dev](https://agentlanguages.dev/) (companion `.md` de cada lengua) + repos/papers de cada proyecto.
Fecha de análisis: 2026-12-01. Datos de madurez tomados del catálogo a su fecha de publicación; donde no hay dato publicado se escribe **no publicado**.

> Recordatorio de la tesis de Migja contra la que se mide cada lengua: DSL **nuevo, angosto y de propósito específico** para apps visuales (UI + estado reactivo + SQLite), con un **modelo LOCAL chico (7B–9B, Qwen) fine-tuneado SOLO en ese lenguaje** (QLoRA en RTX 4090, datos sintéticos verificados por el **propio compilador como oráculo**), programa guardado como **grafo** (nodos db/state/fn/view/route) con **ediciones atómicas por nodo con hash**, checker estático con capacidades, compila a HTML/JS + SQLite embebido, motor en Rust. Costo de nube = 0.

---

## Tabla resumen

| Lenguaje | Target / dominio | ¿Modelo propio? | ¿Decod. restringida? | ¿Grafo / patch estructurado? | Benchmark (números) | Estrellas | Amenaza |
|---|---|---|---|---|---|---|---|
| **AILANG** | Backend funcional, efectos por capacidad | **No** (frontera zero-shot / self-repair / agentic) | No (logit-masks: no; LL(1) no aplica) | No (AST sí, patches no) | Dashboard 33 tareas × 8 modelos frontera × 3 modos, por release (sin cifra pública citable aquí) | 26 | **Media** |
| **Aver** | Cómputo verificable, reviewer-first | **No** — explícitamente *"zero LLM training data"* | No | No (mantiene nombres; sin patches) | Baseline en VeraBench; sin cifras propias publicadas | no publicado | **Media-baja** |
| **BHC / hx** | Haskell para agentes (tooling, no lenguaje nuevo) | **No** | No | No | Ninguno verificable (claim 5.6× build sin metodología) | hx 23 · BHC 11 | **Baja** |
| **Codex** (Tedrow) | Lenguaje literate self-hosting en bare-metal x86-64 | **No** (equipo de agentes sobre modelos frontera) | No | Parcial: fixed-point byte-idéntico + protocolo de repo content-addressed; sin patches por-nodo de UI | Solo micro-benchmarks propios vs GCC/MSVC | no publicado | **Baja** |
| **Gooo** | Metaprogramación → generación de Go | **No** (modelo local **opcional** que *rankea*, no genera ni se entrena) | Parcial: espacio de construcción declarado en el código acota qué puede rankear el modelo | Parcial: identidades semánticas de entidad/actividad + interfaces JSON; genera Go | Ninguno con cifras | no publicado | **Baja-media** |
| **Intent** | Contratos obligatorios, Z3 SMT; → Rust/JS/WASM | **No** | No (Z3 estático + checks runtime) | No (contratos, no grafo de nodos) | Ninguno (v0.2, showcase 4-targets) | 5 | **Baja** |
| **Lom** | Lenguaje dinámico *repair-loop-native* | **No** (frontera + loop de reparación) | No (pero fix engine graduado por confianza) | No (AST; acciones de fix estructuradas sí) | **RepairLoopBench: pass@1 98.3% / 98.5%, 2 modelos frontera, 10 muestras c/u** | no publicado | **Media-alta** |
| **Modula-9** | Lenguaje Wirth tipado, data science/finanzas, → C | **No** (agent-authored bajo revisión) | No | No (grafo no; oráculo diferencial sí) | Ejecución diferencial: FLEXPART bit-idéntico, LPJ-GUESS byte-idéntico (28 archivos, ~1.4× CPU de C++); overhead checks 3–7% | no publicado | **Baja-media** |
| **MoonBit** | Lenguaje general AI-friendly, 4 backends | **No** (sampler semántico sobre modelos frontera; **no re-entrena**) | **Sí** — sampler semántico en tiempo real a nivel de token (ICSE 2024) | No (tipado convencional; sin patches por-nodo) | **SWE-AGI (2026): gpt-5.3-codex 86.4% (19/22), claude-opus-4.6 68.2% (15/22)** | 2.115+ | **ALTA** |

---

## 1. AILANG

1. **Dominio/target.** Sustrato puramente funcional, efecto-tipado, para código generado por IA; librería estándar de backend (`std/io`, `std/fs`, `std/http`, `std/net`, etc.). Hindley-Milner con row-polimorfismo; efectos por capacidad (`IO, FS, Net, Clock, AI`) otorgados en CLI con `--caps`. Sin loops: solo lambda cálculo, pattern matching y ADTs. [ailang.md](https://agentlanguages.dev/languages/ailang.md)
2. **¿Modelo propio?** **No.** No entrena ni fine-tunea. Su dashboard corre modelos **frontera** en tres modos (zero-shot, self-repair, full-agentic). El compilador en cambio *sí* es escrito autónomamente por agentes. [ailang.md](https://agentlanguages.dev/languages/ailang.md)
3. **Decodificación restringida.** No. Confía en tipos + trazas por-efecto para el siguiente intento del agente, no en logit-masks durante la generación.
4. **Grafo/AST con patches.** No hay grafo de programa ni ediciones atómicas por nodo con hash. AST convencional.
5. **Diagnósticos para LLM.** CLI emite **trazas estructuradas por-efecto** pensadas para la siguiente iteración del agente; MCP server remoto con tools tipadas sobre stdlib/ejemplos/benchmarks; plugin Claude Code y extensión Gemini CLI. [ailang.md](https://agentlanguages.dev/languages/ailang.md)
6. **Benchmarks con números.** Dashboard de 33 tareas sobre 8 modelos frontera en 3 modos, ejecutado en cada release. El companion no cita la tasa de acierto concreta; ver el [dashboard](https://ailang.sunholo.com/docs/benchmarks/performance) para cifras vivas. **Cifra puntual: no publicada en el companion.**
7. **Madurez.** v0.20.1, 110 releases, 2.958 commits, **26 estrellas**, Apache-2.0, impl. en Go (85,5%). Binarios nativos macOS/Linux + target WASM. Estado: *working compiler*. First seen sep-2025. [ailang.md](https://agentlanguages.dev/languages/ailang.md)
8. **PRO frente a Migja.** Valida dos piezas de la tesis: (a) el valor de un **benchmark por-release multi-modelo multi-modo** como disciplina, y (b) un compilador mantenido por agentes. Capacidades explícitas (`IO/FS/Net/Clock/AI`) refuerzan el checker-con-capacidades de Migja.
9. **CONTRA / riesgo.** Depende de modelos frontera (costo de nube), no de un modelo local chico. Dominio backend, no apps visuales. Sin grafo/patch. Ecosistema aún chico (26★) y la apuesta "stdlib escrita por agentes" sin probar a escala.
10. **Nivel de amenaza: MEDIA.** Cercano en espíritu (lengua angosta + tooling de agente + benchmark riguroso) pero no toca el diferenciador clave de Migja (modelo local fine-tuneado + grafo + dominio visual).

## 2. Aver

1. **Dominio/target.** Cómputo verificable orientado **al reviewer, no al generador**. Cada función lleva intención en prosa (`?`), efectos declarados (`!`) y un bloque `verify` colocado junto al cuerpo. [aver.md](https://agentlanguages.dev/languages/aver.md)
2. **¿Modelo propio?** **No, y explícitamente lo contrario:** el README de VeraBench la describe como lengua *"con cero datos de entrenamiento de LLM"*, usada como segundo punto de datos para la tesis zero-training-data. Es una **anti-tesis** a Migja: sostiene que una lengua bien diseñada funciona sin ningún modelo entrenado. [aver.md](https://agentlanguages.dev/languages/aver.md)
3. **Decodificación restringida.** No. La verificación es post-hoc (verify / `--hostile` / export a prueba).
4. **Grafo/AST con patches.** No. Mantiene nombres de variable (a diferencia de Vera); sin patches por-nodo. Bloques `decision` convierten ADRs en sintaxis consultable.
5. **Diagnósticos para LLM.** `llms.txt` largo con los errores comunes de LLM numerados; `aver context` exporta tipos/efectos/intenciones con **presupuesto de tokens** (`--budget 10kb`); diagnósticos con hints estructurados. [aver.md](https://agentlanguages.dev/languages/aver.md)
6. **Benchmarks con números.** Fue el primer baseline externo integrado en VeraBench junto a Python/TS; **sin cifras propias publicadas** en el companion.
7. **Madurez.** v0.21 en crates.io (`cargo install aver-lang`), MIT, impl. Rust. Tres backends (VM bytecode, Rust nativo, WASM-GC + wasip2). Demo: 7 juegos a WASM-GC (Snake 4,3 KiB, roguelike 25,6 KiB). First seen feb-2026. **Estrellas: no publicado.** [aver.md](https://agentlanguages.dev/languages/aver.md)
8. **PRO frente a Migja.** El export de pruebas a **Lean 4 / Dafny** (vía Oracle, cuantificando sobre efectos acotados) es un techo de verificación más fuerte que el checker estático de Migja. `aver context` con presupuesto de tokens es directamente robable.
9. **CONTRA / riesgo.** Su existencia como "zero training data" es un argumento *público* de que **no hace falta fine-tunear un modelo** — justo lo contrario de la apuesta central de Migja. Si esa tesis gana, el modelo local de Migja pierde su razón de ser.
10. **Nivel de amenaza: MEDIA-BAJA.** No compite en dominio ni en producto, pero es munición retórica contra el pilar "modelo propio" de Migja.

## 3. BHC / hx

1. **Dominio/target.** **No es lenguaje nuevo:** apuesta a que la pureza y densidad semántica de **Haskell** ya sirven al LLM, y que lo que falta es quitar fricción de toolchain. `hx` envuelve GHC/Cabal/GHCup/HLS en un binario Rust; BHC es un compilador clean-slate Haskell 2026 con runtimes por perfil. [bhc-hx.md](https://agentlanguages.dev/languages/bhc-hx.md)
2. **¿Modelo propio?** **No.** Ningún entrenamiento. El argumento es que el sustrato tipado ya es correcto; lo que falta es infraestructura, no lingüística.
3. **Decodificación restringida.** No.
4. **Grafo/AST con patches.** No.
5. **Diagnósticos para LLM.** **Ninguna superficie agent-specific** todavía (sin SKILL.md/AGENTS.md/MCP/llms.txt). Explícitamente downstream. [bhc-hx.md](https://agentlanguages.dev/languages/bhc-hx.md)
6. **Benchmarks con números.** **Ninguno verificable.** El claim de "5.6× speedup de build en frío sobre Cabal" no tiene metodología, suite, versiones ni hardware publicados — tratado por el catálogo como marketing, no medición.
7. **Madurez.** Temprana. hx v0.6.0 (feb-2026), 12 releases, 129 commits, **23★**, MIT. BHC v0.2.1 (ene-2026), 389 commits, 3 releases, **11★**, BSD-3, un solo contribuidor. [bhc-hx.md](https://agentlanguages.dev/languages/bhc-hx.md)
8. **PRO frente a Migja.** Valida la premisa de que un **sustrato tipado** ayuda al LLM (apoya el checker estático de Migja). Advertencia útil: la fricción de toolchain mata la adopción — Migja debe priorizar DX de un solo binario.
9. **CONTRA / riesgo.** Argumenta que **no hace falta un lenguaje nuevo** — contrario al punto de partida de Migja. Pero es un esfuerzo de una persona, pre-1.0, sin tooling de agente y sin números.
10. **Nivel de amenaza: BAJA.** Apuesta ortogonal, inmadura, sin superficie de agente; no toca el dominio visual ni el modelo local.

## 4. Codex (Damian Tedrow — NO el producto de OpenAI)

1. **Dominio/target.** Lenguaje **literate self-hosting en bare-metal x86-64** (sin OS, libc ni GC): tipos dependientes, lineales y de efecto, bloques de prueba, tiempo-real duro (`punctual`), y un **punto fijo byte-idéntico** como gate de aceptación de todo cambio. Autoría end-to-end por un equipo de agentes. [codex.md](https://agentlanguages.dev/languages/codex.md)
2. **¿Modelo propio?** **No.** El "equipo de agentes IA" mantiene el compilador; no hay modelo entrenado propio documentado — opera sobre modelos frontera bajo proceso gateado.
3. **Decodificación restringida.** No a nivel de sampler. El control está en los **gates de build** (round-trip de texto + byte-identidad CDX) y el verificador de 5 fases.
4. **Grafo/AST con patches.** Parcial y conceptualmente afín: el arco largo reemplaza el hosting tipo-Git por un **protocolo content-addressed de hechos/propuestas/veredictos sobre una lattice de confianza**. Pero no hay patches por-nodo de UI; es código literate en texto.
5. **Diagnósticos para LLM.** Fuerte: **registro central de diagnósticos numerados** por rangos (0xxx–9xxx) que dicen *qué, dónde y el fix*; diagnósticos tratados como feature con su propia regla de diseño. `CLAUDE.md` como contrato operativo. [codex.md](https://agentlanguages.dev/languages/codex.md)
6. **Benchmarks con números.** Solo **micro-benchmarks propios**: codegen iguala/supera GCC -O0 en 4 casos, menos instrucciones que MSVC /O2 en un loop (14 vs 23). Un solo workload hecho a mano, no suite independiente. Sin tasa de acierto de LLM.
7. **Madurez.** *Working compiler*: ~28.000 líneas de Codex, binario CDX self-sostenido de 2,3 MB, self-host ~1 semana desde el primer commit, totalmente autosostenido en 41 días. 377 módulos de librería, 53 "plugs" transpiladores, 630 módulos de app. **Licencia: no publicada.** First seen mar-2026. **Estrellas: no publicado.** [codex.md](https://agentlanguages.dev/languages/codex.md)
8. **PRO frente a Migja.** La idea más robable del lote: **el punto fijo / gate byte-idéntico como oráculo de aceptación** y los **diagnósticos numerados con fix**. Ambos encajan con el "compilador como oráculo" de Migja para verificar datos sintéticos. `punctual` (presupuesto de ejecución en compilación) es inspirador para límites de recursos.
9. **CONTRA / riesgo.** Dominio totalmente distinto (sistemas bare-metal), scope gigantesco de una persona+agentes, sin licencia publicada, sin modelo local, sin apps visuales. No pone a prueba la tesis del modelo chico.
10. **Nivel de amenaza: BAJA.** No compite en el dominio de Migja ni en la hipótesis del modelo local; su valor es como **cantera de ideas** (gate de punto fijo, diagnósticos numerados).

## 5. Gooo

1. **Dominio/target.** Metaprogramación ("Go Of Ontology"): la **construcción del programa es una operación del lenguaje**. Archivos declaran entidades/actividades con identidad semántica estable; un bloque `assembling` declara los cambios tipados permitidos, su intención, ejemplos finitos y un presupuesto de intentos. Genera Go. [gooo.md](https://agentlanguages.dev/languages/gooo.md)
2. **¿Modelo propio?** **No.** Un **modelo local compatible es OPCIONAL** y solo **rankea** las alternativas declaradas; el mismo camino funciona con orden determinista y sin modelo. No se entrena ni fine-tunea nada. Es el único del lote que menciona un modelo *local*, pero en rol de ranking, no de generación ni entrenamiento. [gooo.md](https://agentlanguages.dev/languages/gooo.md)
3. **Decodificación restringida.** Parcial y conceptualmente relevante: la **fuente posee el espacio de búsqueda** — el modelo no puede añadir una opción fuera de la ruta declarada. Es restricción a nivel de diseño, no de logits.
4. **Grafo/AST con patches.** Parcial: identidades estables de entidad/actividad enlazan declaraciones, interfaces de paquete JSON y los límites de Go generado; la identidad sobrevive a la proyección. No son patches por-nodo con hash.
5. **Diagnósticos para LLM.** `AGENTS.md`; el compilador exporta **interfaces JSON de paquete** y reportes de construcción/completitud; ejecución y replay con resultados estructurados; **recibos de replay** que reutilizan el programa sin nueva inferencia. [gooo.md](https://agentlanguages.dev/languages/gooo.md)
6. **Benchmarks con números.** **Ninguno con cifras.** Hay un "Go ports lab" que ejercita programas generados contra referencias de Go independientes, pero sin tasas publicadas.
7. **Madurez.** Compilador Go experimental, starters y ejemplos ejecutables. MIT, impl. Go. First seen ago-2026. Estado: *working compiler* experimental. **Estrellas: no publicado.** [gooo.md](https://agentlanguages.dev/languages/gooo.md)
8. **PRO frente a Migja.** Idea robable fuerte: **acotar el espacio de construcción en la propia fuente + evidencia del compilador** (qué se seleccionó, qué matcheó los casos, qué queda sin observar). Encaja con la generación restringida de Migja y con "compilador como oráculo". Separar selección vs ejecución (dos registros) es limpio.
9. **CONTRA / riesgo.** Experimental, sin benchmarks, genera Go (no HTML/JS+SQLite), identidades ≠ grafo editable de UI. El modelo local solo rankea.
10. **Nivel de amenaza: BAJA-MEDIA.** Comparte la intuición de "espacio de construcción restringido + feedback mecánico", pero inmaduro y en otro dominio. Vale como validación de enfoque.

## 6. Intent

1. **Dominio/target.** Contratos obligatorios: cada función `requires`/`ensures`, cada entidad `invariant`, cada loop `invariant`/`decreases`. Un bloque `intent` liga metas en lenguaje natural a referencias concretas de contrato (`verified_by`). Un `.intent` compila a **Rust, JavaScript y WebAssembly**. [intent.md](https://agentlanguages.dev/languages/intent.md)
2. **¿Modelo propio?** **No.** Premisa: "los humanos auditan contratos, no implementaciones". Sin entrenamiento de modelo.
3. **Decodificación restringida.** No. Z3 SMT estático (`intentc verify`) + checks runtime como piso en los 3 backends.
4. **Grafo/AST con patches.** No. Hay una IR explícita (~30 tipos de nodo, contratos como nodos de primera clase), pero sin grafo editable por-nodo con hash.
5. **Diagnósticos para LLM.** Tres documentos a agentes: `AGENTS.md`, `CLAUDE.md`, `INTENT.md` (~26 KB, abre *"You are generating code in Intent"*). **Diagnósticos textuales, no JSON estructurado; sin LSP todavía** (en roadmap). [intent.md](https://agentlanguages.dev/languages/intent.md)
6. **Benchmarks con números.** **Ninguno.** Showcase de 4 targets (CLI, dashboard browser, Node, WASM 155 bytes) corriendo sobre salida sin modificar, pero sin tasa de acierto de LLM.
7. **Madurez.** v0.2.0 (16-feb-2026), 45 commits, **5★**, Apache-2.0, impl. Go. Milestones 1–6 completos; DESIGN.md de 1.764 líneas; traits/generics/async landed. Último commit 25-mar-2026. LSP/REPL pendientes. [intent.md](https://agentlanguages.dev/languages/intent.md)
8. **PRO frente a Migja.** El **intent block que resuelve a referencias de contrato y falla la compilación si queda colgado** es un patrón anti-drift directamente robable para ligar intención↔nodo en Migja. `intentc test-gen` (tests property-based desde contratos) también.
9. **CONTRA / riesgo.** Muy temprano (5★), sin benchmarks, diagnósticos no estructurados, sin grafo, sin modelo local. Dominio de cómputo general con contratos, no apps visuales.
10. **Nivel de amenaza: BAJA.** Útil como referencia de diseño (intent↔contrato), no como competidor real de la tesis.

## 7. Lom

1. **Dominio/target.** Lenguaje dinámico pequeño **nativo del repair-loop**: su razón de existir es el bucle de reparación. Superficie congelada (20 keywords, 43 builtins), intérprete tree-walking + WASM (backends byte-idénticos), subset self-hosted que regenera un quine de 272.925 bytes. [lom.md](https://agentlanguages.dev/languages/lom.md)
2. **¿Modelo propio?** **No.** Usa **modelos frontera** + loop de reparación. No entrena.
3. **Decodificación restringida.** No a nivel de sampler, pero el **fix engine gradúa sugerencias por confianza** (high/medium/low) y un **axioma de seguridad escrito**: auto-apply solo para acciones no-hint de alta confianza; los avisos cognitivos (colisión de nombres, captura de closure) nunca se auto-reescriben. [lom.md](https://agentlanguages.dev/languages/lom.md)
4. **Grafo/AST con patches.** No grafo, pero las **acciones de fix son estructuradas** (`action: replace at 3:13..3:14 text="x"`) — patches de texto graduados. Canales de reparación cross-compiler (`l2-fix/v2`, posiciones estructuradas).
5. **Diagnósticos para LLM.** El plato fuerte: códigos de diagnóstico estables en 9 namespaces + 8 familias L2, JSON `lom-diag/v1`, `fix --plan`/`fix --apply` (`lom-fix/v1`), registro de 46 códigos (`lom codes --json`), `SPEC_FOR_AI.md`, y **ACRI v0.1** (spec abierta de interfaz agente-compilador de reparación, con Lom como implementación de referencia). [lom.md](https://agentlanguages.dev/languages/lom.md)
6. **Benchmarks con números.** **Sí, los mejores del lote en metodología. RepairLoopBench: pass@1 full-set de 98.3% / 98.5% a través de dos modelos frontera, 10 muestras cada uno.** Disciplina anti-contaminación: las tareas embeben diagnósticos capturados *verbatim* del compilador vivo, re-chequeados en CI contra la salida viva. La ficha advierte lo que NO es (no repo-scale, no comparable a SWE-bench) y que las salidas crudas del modelo no se archivan (sí las matrices pass por-tarea y la metodología). [eval/README](https://github.com/lom-lang/lom/blob/main/eval/README.md)
7. **Madurez.** *Working compiler*: dual backends, formatter, LSP, package manifests, fix CLI, playground browser (toolchain a WASM). CI: gate de cero crates de terceros, 368 casos de self-compilation, bootstrap de 3 capas (14 casos), 621 tests Rust, cero `unsafe`. Apache-2.0, impl. Rust, co-autoría LLM. First seen ago-2026. **Estrellas: no publicado.** [lom.md](https://agentlanguages.dev/languages/lom.md)
8. **PRO frente a Migja.** Tres ideas robables de primera: (a) **metodología de benchmark contamination-safe con diagnósticos verbatim** — exactamente el tipo de eval que Migja necesita y rara vez se hace bien; (b) **fix engine graduado por confianza + axioma de auto-apply** (seguridad para ediciones automáticas por-nodo); (c) la spec **ACRI** como estándar de interfaz agente↔compilador.
9. **CONTRA / riesgo.** Es un contra-argumento fuerte: **modelos frontera + buen loop de reparación llegan a ~98% sin modelo fine-tuneado**. Eso cuestiona si Migja necesita un modelo local entrenado, o si bastaría frontera + diagnósticos excelentes. Atenuante: el bench es deliberadamente pequeño y no repo-scale.
10. **Nivel de amenaza: MEDIA-ALTA.** No por dominio (lenguaje dinámico de propósito general, no apps visuales) sino por **metodología y por la hipótesis que ataca**: demuestra rendimiento alto *sin* modelo propio. Migja debe tener respuesta a "¿y si frontera + repair ya alcanza?".

## 8. Modula-9

1. **Dominio/target.** Lenguaje tipado de linaje Wirth para **data science y finanzas**, gramática pequeña y estricta, emite C y bootstrapea con solo gcc. Chequeo de rango/overflow **obligatorio sin flag para desactivarlo** (3–7% de runtime). [m9.md](https://agentlanguages.dev/languages/m9.md)
2. **¿Modelo propio?** **No.** Agent-authored bajo dirección y revisión del autor; sin modelo entrenado. 1.343 de 1.388 commits llevan trailer de co-autoría de agente (cuenta del proyecto, no verificable en el mirror).
3. **Decodificación restringida.** No.
4. **Grafo/AST con patches.** No grafo editable; pero su mecanismo central es relevante: **ejecución diferencial como gate de aceptación** — una implementación se valida ejecutándola contra el código que reemplaza (Fortran/Python/C), con referencias en lenguaje ajeno.
5. **Diagnósticos para LLM.** Interfaces JSON de módulo (`m9c --json`), referencia de módulo generada (`--doc`), **tabla de diagnósticos message/cause/fix por cada refusal del checker**, LSP (`m9lsp`), página de review (`--review`: qué probó el checker, qué decidió una persona, qué se confía), skills de Claude Code (`m9`, `m9-lookup`). **Diagnósticos en texto, sin códigos de error estables, sin MCP.** [m9.md](https://agentlanguages.dev/languages/m9.md)
6. **Benchmarks con números.** De **ejecución diferencial**, no de tasa de acierto LLM: FLEXPART-M9 bit-idéntico vs Fortran; LPJ-GUESS byte-idéntico (28 archivos + log idénticos en 1.024 celdas, ~1.4× el CPU de C++); lectura de CSV de 207 MB en 0,70 s (vs polars 0,67 s a 1 hilo). Overhead de checks 3–7% (aislado por hand-editing). Paridad con C en mandelbrot (0,73 s). [m9.md](https://agentlanguages.dev/languages/m9.md)
7. **Madurez.** Self-hosting v0.27.0 (5-nov-2026), 33ª release, GPL-3.0-or-later, impl. en M9 (oráculo Object Pascal retenido). Librería ~103.000 líneas / 66 módulos con referencia generada; LSP, formatter, kernel Jupyter. Sin package registry. First seen ago-2026. **Estrellas: no publicado.** [m9.md](https://agentlanguages.dev/languages/m9.md)
8. **PRO frente a Migja.** Validación directa del pilar "**compilador/oráculo como verificador**": la ejecución diferencial contra una referencia confiable es prima hermana de "datos sintéticos verificados por el compilador". También: **checks que no se pueden desactivar** (el código que shippea es el que se chequeó) y **diagnósticos message/cause/fix generados desde el corpus de "no debe compilar"**.
9. **CONTRA / riesgo.** Dominio numérico/científico, no apps visuales; sin modelo local; el oráculo diferencial requiere que ya exista una implementación de referencia (Migja genera dominio nuevo donde no la hay). Sin códigos de error estables (Migja los quiere, al estilo Zero).
10. **Nivel de amenaza: BAJA-MEDIA.** No compite en dominio ni en modelo, pero su metodología de oráculo es la más alineada del lote con la verificación por compilador de Migja — **cantera de ideas más que amenaza**.

## 9. MoonBit — *el más relevante para la tesis*

1. **Dominio/target.** Lenguaje de **propósito general AI-friendly**, el más maduro del catálogo. Cuatro backends (WASM GC, JavaScript, nativo vía C codegen, LLVM), registro de paquetes (mooncakes.io), cloud IDE, plugins VS Code/IntelliJ, debugger. Respaldado por IDEA (Shenzhen), liderado por Hongbo Zhang (creador de ReScript, contribuyó a OCaml). [moonbit.md](https://agentlanguages.dev/languages/moonbit.md)
2. **¿Modelo propio? — ANÁLISIS DETALLADO (clave para Migja).** **No entrena ni fine-tunea un modelo bespoke para generar.** Su jugada técnica distintiva es lo contrario:
   - El **paper de ICSE 2024** (en rigor el *1st Intl. Workshop on LLMs for Code*, ACM, 2024) describe un **sampler semántico en tiempo real** que guía la **inferencia** de modelos de lenguaje: mientras el modelo genera, un type-checker rápido **poda las continuaciones mal tipadas a nivel de token**. El propio paper lo plantea como la sinergia entre inteligencia de código tradicional y capacidades de LLM, e **introduce ese sampler para guiar la inferencia**, no para re-entrenar. [ACM/LLM4Code 2024](https://dl.acm.org/doi/10.1145/3643795.3648376)
   - La postura pública de MoonBit, citada por el catálogo: *el modelo no necesita re-entrenarse; el sampler necesita conocer el sistema de tipos.* [moonbit.md](https://agentlanguages.dev/languages/moonbit.md)
   - **"Tres años de datos de entrenamiento":** es una ventaja de **acumulación de datos** desde 2023 (profundidad de ecosistema y ejemplos), *disponibles para condicionar/entrenar*, no un modelo propio entrenado que MoonBit publique. El catálogo lo enmarca como "mientras todos corren a generar ejemplos, MoonBit ya los tiene". [moonbit.md](https://agentlanguages.dev/languages/moonbit.md)
   - **Implicación para la tesis de Migja:** MoonBit es la **anti-tesis mejor financiada**. Donde Migja apuesta a *fine-tunear un modelo local chico*, MoonBit apuesta a *modelos frontera + sampler type-aware + datos acumulados*. Si la decodificación restringida sobre un modelo grande basta, el fine-tune local de Migja pierde ventaja — salvo por el **costo de nube cero** y la **privacidad/latencia local**, que MoonBit no ofrece.
3. **Decodificación restringida.** **Sí — y es el único del lote que la tiene de forma central y publicada:** sampler semántico en tiempo real que participa en la generación del token, no solo check post-hoc. Esto es *exactamente* lo que Migja querría para su modelo local; MoonBit demuestra que funciona sobre modelos frontera.
4. **Grafo/AST con patches.** No. Tipado convencional, sin grafo editable por-nodo con hash ni patches estructurados. Keyword `declare` para especificación AI-native de intención. [moonbit.md](https://agentlanguages.dev/languages/moonbit.md)
5. **Diagnósticos para LLM.** `moon doc` (lookup de símbolos AI-friendly), **MoonBit Pilot** (agente de código específico de MoonBit), keyword `declare`. Apuesta: un agente que *conoce* la lengua supera a uno que lee instrucciones sobre ella. [moonbit.md](https://agentlanguages.dev/languages/moonbit.md)
6. **Benchmarks con números (reales, con modelos nombrados).** **SWE-AGI (arXiv 2602.09447, 2026):** primer benchmark open-source de construcción de software spec-driven end-to-end en MoonBit; cada tarea implementa 10³–10⁴ líneas de lógica. Resultados en modelos **frontera zero/few-shot**: **gpt-5.3-codex 86.4% (19/22 tareas)**, **claude-opus-4.6 68.2% (15/22)**, kimi-2.5 el mejor open-source. Minimiza data leakage usando el ecosistema naciente de MoonBit (fuerza razonamiento arquitectónico, no retrieval). [arXiv:2602.09447](https://arxiv.org/abs/2602.09447v2)
7. **Madurez.** **El más maduro del lote por amplio margen. 2.115+ estrellas** (segundo tras Zero). Toolchain completo, 4 backends en producción, IDEs, debugger. Lanzado público ago-2023; compilador open-sourced bajo **SSPL en dic-2024** (los artefactos generados el usuario los licencia como quiera). [moonbit.md](https://agentlanguages.dev/languages/moonbit.md) · [blog MoonBit](https://www.moonbitlang.com/blog/compiler-opensource)
8. **PRO frente a Migja.** Robable y validante: (a) **sampler semántico type-aware** a nivel de token — prueba de concepto de decodificación restringida que Migja puede aplicar a su modelo local (donde el beneficio se multiplica porque el modelo es chico); (b) la disciplina de benchmark con **ecosistema naciente para minimizar contaminación** (SWE-AGI) — Migja, al ser lenguaje nuevo, tiene esa misma ventaja natural anti-leakage; (c) `declare` como especificación AI-native.
9. **CONTRA / riesgo.** El competidor más serio: mejor financiado (IDEA Shenzhen), más maduro, con paper, ecosistema y agente propio. Su tesis pública ("no re-entrenar, mejor samplear") contradice el pilar del modelo fine-tuneado de Migja. Atenuantes para Migja: MoonBit es **general-purpose** (no angosto a apps visuales), sus números usan **modelos frontera de nube** (costo), no toca el grafo editable por-nodo ni SQLite embebido, y su licencia SSPL del compilador es restrictiva.
10. **Nivel de amenaza: ALTA.** Único del lote con decodificación restringida real, respaldo industrial, madurez y benchmarks con modelos frontera nombrados. Es el punto de comparación obligado — y el que más directamente desafía "¿hace falta fine-tunear un modelo local?".

---

## Ideas para robar (del lote)

- **Benchmark por-release, multi-modelo, multi-modo** (AILANG: 33 tareas × 8 modelos × zero-shot/self-repair/agentic) + **metodología contamination-safe con diagnósticos capturados verbatim del compilador vivo y re-chequeados en CI** (Lom RepairLoopBench, 98.3–98.5% pass@1). Migja, al ser lenguaje nuevo, hereda la misma ventaja anti-leakage que MoonBit explota en SWE-AGI.
- **Decodificación restringida a nivel de token con type-checker rápido podando continuaciones mal tipadas** (MoonBit, ICSE 2024). En un modelo *local chico* el payoff es mayor: compensa la menor capacidad del 7–9B. Es la pieza que une el "compilador como oráculo" de Migja con la inferencia.
- **Oráculo de aceptación mecánico:** gate de **punto fijo byte-idéntico** (Codex) y **ejecución diferencial contra una referencia confiable** (Modula-9). Reutilizable para verificar datos sintéticos de entrenamiento con el propio compilador.
- **Diagnósticos como feature:** registro central de **códigos estables numerados con qué/dónde/fix** (Codex) + tabla **message/cause/fix generada desde el corpus de "no debe compilar"** (Modula-9) + **fix engine graduado por confianza con axioma de auto-apply** y spec de interfaz **ACRI** (Lom). Directo para las ediciones atómicas por-nodo de Migja.
- **Intent blocks que resuelven a referencias de contrato y fallan la compilación si quedan colgados** (Intent) y **espacio de construcción declarado en la fuente que acota qué puede proponer el modelo** (Gooo): dos formas de anti-drift entre intención y nodo del grafo.

## Lo que nadie de este lote hace y Migja sí

- **Fine-tunear un modelo LOCAL chico (7–9B, QLoRA en 4090) específico del lenguaje.** Ninguno entrena un modelo bespoke: AILANG/Codex/Lom usan **frontera**; Aver presume *"zero training data"*; MoonBit **samplea en vez de re-entrenar**; Gooo solo deja a un modelo local *rankear* opciones declaradas. El modelo local propio es **espacio en blanco genuino** de Migja — con la ventaja añadida de **costo de nube cero, privacidad y latencia local** que ningún líder del lote ofrece.
- **Programa guardado como GRAFO con nodos tipados (db/state/fn/view/route) y ediciones atómicas por-nodo con hash.** El lote tiene puntos fijos (Codex), identidades de ontología (Gooo) e IR de contratos (Intent), pero **ninguno un grafo de programa editable por-nodo** pensado para apps visuales.
- **Dominio de apps VISUALES: UI + estado reactivo + SQLite embebido, compilando a HTML/JS.** Todo el lote es backend / sistemas / numérico / propósito general — **nadie apunta a frontend reactivo visual**.
- **Combinar las tres cosas (modelo local + grafo por-nodo + dominio visual) en un solo stack agent-first con motor en Rust.** Cada competidor toca a lo sumo *una* pieza adyacente; la integración completa es el diferenciador de Migja.

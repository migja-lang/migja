# Lote B — Grafo / estructura como fuente de verdad

> Análisis competitivo para la tesis de **Migja** (lenguaje agent-first para apps visuales: UI + estado reactivo + SQLite, con modelo local chico fine-tuneado y programa guardado como grafo con ediciones atómicas por nodo).
>
> Lenguajes analizados del catálogo [agentlanguages.dev](https://agentlanguages.dev/): **Zero** (inspiración principal, analizado a fondo), **X07**, **Tacit**, **SEMAPRAX**, **Hale**, **Separan**, **Jacquard**, **Magpie**.
>
> Fuentes: páginas companion `.md` del catálogo (una por lenguaje) + `llms.txt`. Fecha de análisis: 2026-12-01. Las estrellas y versiones son "al momento de catalogación" según cada ficha; no se consultaron los repos en vivo salvo que se indique. Donde un dato no está publicado se escribe **no publicado**.

---

## Hallazgo transversal (leer primero)

Los ocho lenguajes de este lote comparten una apuesta y los ocho dejan **vacío el espacio exacto de Migja**:

- **Ninguno de los ocho entrena ni fine-tunea un modelo propio.** Todos dependen de modelos frontera zero-shot (Claude, etc.) y apuestan por *rediseñar el lenguaje* para que el modelo acierte. Migja es el único que mete el modelo local chico (7-9B, QLoRA) como pieza del producto.
- **Ninguno de los ocho usa decodificación restringida** (GBNF / logit masks) según su ficha. (En el catálogo sí lo hace *Axis*, que NO está en este lote.) Migja podría combinar gramática restringida + modelo fine-tuneado.
- **Ninguno apunta al dominio de Migja** (apps visuales FE: UI + estado reactivo + SQLite embebido). Son lenguajes de sistemas, backend o propósito general.
- Varios **sí validan** la idea estructural de Migja (programa como grafo/AST, ediciones por patch estructurado, identidad de nodo por hash, capacidades explícitas): X07, SEMAPRAX, Tacit y Jacquard son la mejor evidencia de que esa parte de la tesis es sólida y "robable".

---

## Tabla resumen

| Lenguaje | Target / dominio | ¿Modelo propio? | ¿Decod. restringida? | ¿Grafo / patch estructurado? | Benchmarks (números) | Estrellas | Amenaza p/ Migja |
|---|---|---|---|---|---|---|---|
| **Zero** | Sistemas / backend (Vercel Labs) | No (frontera zero-shot) | No publicado | Parcial: fuente es texto; `zero graph --json` solo inspección | Sin benchmark de acierto; binarios <10 KiB (claim de diseño) | ~3.3k | **Media** |
| **X07** | Propósito general (nativo vía C, WASM) | No | No | **Sí**: AST JSON canónico + JSON Patch RFC 6902 | Repo perf-compare: paridad nativa con C/Rust (sin tokens/acierto) | ~7 | **Media** |
| **Tacit** | Sistemas (LLVM, x86_64 Linux) | No | No | **Sí**: AST autoritativo, hash BLAKE3, DeBruijn | No publicado | ~3 | Baja |
| **SEMAPRAX** | Sistemas (C11 + Core WASM) | No | No | **Sí**: grafo semántico + IDs persistentes + patches ligados a revisión | No publicado (contratos = runtime, no SMT) | No publicado | **Media** |
| **Hale** | Propósito general / sistemas / orquestación | No | No | Hipergrafo de arquitectura (no patch por nodo) | hale bench vs Go/Node/Python @ v0.22.0 (números reales) | No publicado | Baja-Media |
| **Separan** | Propósito general (Python + C) | No | No | Parcial: identidades de AST + verificación de alcance de edición | No publicado | No publicado | Baja |
| **Jacquard** | Propósito general / orquestación (OCaml) | No | No | **Sí**: definiciones direccionadas por hash (SHA-256) | 1.194 casos de test (no es benchmark de acierto LLM) | No publicado | Baja |
| **Magpie** | Propósito general (LLVM, WASM) | No | No | Parcial: SSA como superficie de texto (no grafo en disco) | ~2.3× tokens/op; ratio vocab 0.107; compila 155 ms | ~3 | Baja |

---

## Zero (análisis a fondo — inspiración principal)

Fuente: https://agentlanguages.dev/languages/zero.md · Repo: https://github.com/vercel-labs/zerolang · Sitio: https://zerolang.ai

1. **Dominio / target.** Lenguaje de sistemas agent-first de Vercel Labs. Camp "verification" que también abarca "syntactic". Compila a binarios nativos (emisores directos ELF/Mach-O/PE, **sin LLVM**) y a WebAssembly. No apunta a apps visuales ni FE.
2. **¿Modelo propio?** **No.** No entrena ni fine-tunea nada. La apuesta explícita es que el cuello de botella no es el modelo sino el *canal* entre el compilador y el agente; por eso invierten en salida estructurada, no en el modelo.
3. **¿Decodificación restringida?** No publicado. La estrategia es reducir la superficie del lenguaje ("un camino obvio") para que el modelo no necesite ayuda al generar, no enmascarar logits.
4. **¿Grafo / patch estructurado?** Parcial. La fuente canónica es **texto**, no un grafo. Existe `zero graph --json` pero como comando de inspección, no como formato de almacenamiento ni unidad de edición. Las reparaciones vienen como *typed repair plans* (`zero fix --plan --json`): un plan de edición estructurado que el agente aplica sin parsear prosa — esto es lo más cercano a "patch estructurado", pero sobre texto, no sobre nodos de grafo con hash.
5. **Diagnósticos para LLM.** Es su núcleo: `zero check --json` emite **código de error estable** (`NAM003` = identificador desconocido, contractualmente estable entre versiones), mensaje humano, línea y objeto `repair` tipado. `zero explain <code>` da explicaciones ligadas a la versión instalada del compilador. `zero skills get zero --full` entrega guía (sintaxis, build, stdlib, testing, edit-loop) *fijada a la versión del compilador*, no scrapeada de una web. Lema del proyecto: los humanos leen el mensaje, los agentes leen el JSON.
6. **Benchmarks.** **Sin benchmarks de tasa de acierto o tokens.** El único número duro es de diseño: binarios **sub-10 KiB** (presupuesto de tamaño como restricción de diseño, no claim de marketing). No hay comparación medida contra Claude/otros en acierto.
7. **Madurez.** v0.1.1, Apache-2.0, release 15 may 2026, **~3.3k estrellas** al catalogar (el más popular del lote por lejos). Es el proyecto mejor financiado del catálogo junto con MoonBit. README/home lo marcan como "pre-1 experiment": sin contrato de API, breaking changes esperados, recomiendan correrlo solo en entornos aislados. Dos compiladores: `zero-c` (bootstrap en C) y `compiler-zero` (self-hosted en Zero, en progreso). Sin registry de paquetes aún. Autores: Chris Tate y Matt Van Horn.
8. **PRO para la tesis de Migja (qué valida / qué robar).** Valida con respaldo industrial la pieza "canal estructurado compilador↔agente": **códigos de error estables + planes de reparación tipados + skills fijadas a la versión servidas por el propio CLI**. Que Vercel apueste a esto es evidencia fuerte de que esa capa es "table stakes". Idea a robar directa: toda la superficie `--json` unificada (`check/run/build/graph/size/routes/skills/explain/fix/doctor`). También valida "un camino obvio" para reducir la ambigüedad.
9. **CONTRA / riesgo.** Es el competidor con más tracción y mejor financiado del espacio agent-first. Si expande hacia FE/apps, el riesgo sube. Pero hoy: dominio distinto (sistemas), **no fine-tunea modelo** (deja intacta la tesis central de Migja) y su fuente es texto, no grafo. Su existencia *sube la vara* de lo que un compilador agent-first debe ofrecer.
10. **Nivel de amenaza: MEDIA.** Alta en mindshare y en "estándar de facto" de diagnósticos; baja como competidor de dominio y nula en la apuesta de modelo local.

---

## X07

Fuente: https://agentlanguages.dev/languages/x07.md · Repo: https://github.com/x07lang/x07 · Sitio: https://x07lang.org

1. **Dominio / target.** Propósito general, camp syntactic. Compila a nativo (vía C) y WebAssembly.
2. **¿Modelo propio?** No. Depende de agentes frontera que consumen sus entrypoints JSON.
3. **¿Decodificación restringida?** No. Usa esquemas JSON versionados (`x07.x07ast@0.4.0`) pero no logit masks.
4. **¿Grafo / patch estructurado? — EL MÁS CERCANO A MIGJA.** Elimina el texto: la fuente canónica es un **AST en JSON** (`*.x07.json`, el x07AST) con esquema versionado; las ediciones son **JSON Patch RFC 6902**; los quickfixes son a su vez JSON Patch que el toolchain aplica determinísticamente (`x07 fix --write`, `x07 ast apply-patch`). Efectos vía "capability worlds" (`run-os`, `run-os-sandboxed`).
5. **Diagnósticos para LLM.** `x07 lint` emite `x07diag` JSON con código estable + patch opcional. Portal `/agent` con entrypoints JSON versionados (`manifest.json`, `schemas/index.json`, `skills/index.json`, etc.) pensados para consumo directo del agente, no scraping. Kit MCP (`x07-mcp`) y puente `x07lang-mcp`.
6. **Benchmarks.** Repo separado `x07lang/x07-perf-compare` (snapshot v0.0.3) reporta paridad de código nativo con C/Rust y compilación más rápida en sus cargas. **Sin números de tokens ni tasa de acierto LLM.**
7. **Madurez.** Workspace Rust multi-crate, dual Apache-2.0/MIT. 471 commits, 108 releases (tag GitHub v0.1.49 mar 2026; docs citan 0.2.10). Portal `/agent`: 14 skills, 258 schemas, 410 packages, 19 módulos stdlib. **Pero señal de comunidad ínfima: ~7 estrellas, 0 forks, 0 issues; autor anónimo.** Desfase grande entre profundidad del toolchain y base de usuarios visible.
8. **PRO para Migja.** Es la **mejor validación de la arquitectura grafo+patch de Migja**: AST canónico en disco + JSON Patch como primitiva de edición atómica elimina el ruido de whitespace/formato en los diffs del agente. A robar: JSON Patch RFC 6902 como unidad de edición, esquemas versionados, portal `/agent` con entrypoints máquina.
9. **CONTRA / riesgo.** Es el competidor conceptual más directo en "AST como fuente + patch estructurado". Riesgo real = que alguien con tracción adopte el patrón. Pero: sin modelo propio, sin dominio FE, sin adopción (7 estrellas), autor anónimo. Su falta de tracción pese a un toolchain profundo es en sí una señal: el patrón solo no basta para ganar.
10. **Nivel de amenaza: MEDIA** (solapamiento conceptual alto, tracción nula).

---

## Tacit

Fuente: https://agentlanguages.dev/languages/tacit.md · Repo: https://github.com/weetster/tacit

1. **Dominio / target.** Sistemas; camp syntactic + verification. Compila a LLVM IR / nativo (x86_64 Linux).
2. **¿Modelo propio?** No.
3. **¿Decodificación restringida?** No.
4. **¿Grafo / patch estructurado?** Sí, por otra vía: **el AST es la fuente de verdad**, el texto es una proyección canónica byte-exacta. Definiciones **direccionadas por contenido con hash BLAKE3** de su forma canónica; referencias por índices DeBruijn; nodos `Hole` tipados para código malformado (en vez de fallar el parseo). Renombrar no cambia el hash; cambiar firma/cuerpo sí. Efectos explícitos en firmas (`IO`/`Alloc`/`Mut`/`Div`).
5. **Diagnósticos para LLM.** JSON estable para diagnósticos, tests (`tacit-test-v1`) y `tacit version`. `tacit primer` imprime un primer fijado por bytes con búsqueda/selección de secciones para caber en la ventana de contexto. Guía en `AGENTS.md` + `CLAUDE.md` (~20 KB).
6. **Benchmarks.** No publicado.
7. **Madurez.** Workspace Rust (5 crates), v0.7.7, release 19 may 2026, dual Apache-2.0/MIT. 237 commits, **~3 estrellas, 2 forks**. ~90 ADRs; Fase 6 congelada (2026-05-17). Debugger, registry público y FFI arbitrario fuera de alcance por ahora.
8. **PRO para Migja.** Valida la **identidad de nodo por hash** (clave para las "ediciones atómicas por nodo con hash" de Migja) y la idea de separar identidad semántica de nombre de display. A robar: content-addressing BLAKE3 para identidad estable de nodos y los nodos `Hole` tipados (seguir operando sobre programas parciales/malformados — muy útil cuando el agente edita a medias).
9. **CONTRA / riesgo.** Proyecto de un autor, 3 estrellas, dominio de sistemas. Competidor conceptual en content-addressing pero sin tracción ni solapamiento de dominio.
10. **Nivel de amenaza: BAJA.**

---

## SEMAPRAX

Fuente: https://agentlanguages.dev/languages/semaprax.md · Repo: https://github.com/wavect/semaprax · Sitio: https://wavect.io/semaprax/

1. **Dominio / target.** Lenguaje de sistemas "graph-native"; camp verification + orchestration. Backends nativo C11 y Core WebAssembly + paquetes browser/npm. Autor: Wavect GmbH (empresa).
2. **¿Modelo propio?** No.
3. **¿Decodificación restringida?** No.
4. **¿Grafo / patch estructurado? — ANÁLOGO ARQUITECTÓNICO MÁS FUERTE A MIGJA.** Dos proyecciones, una autoridad: `.spx` legible es la fuente canónica en Git; junto a ella el compilador emite un **grafo semántico determinista y versionado** (tipos, efectos, contratos, ownership, llamadas, árboles de expresión, planes de cleanup). **Identidad persistente**: cada declaración pública lleva `@id` (p.ej. `math.add`) que sobrevive al cambio de nombre de display. **Patches ligados a revisión** que fallan en cerrado ante fuente/grafo obsoletos (replay antes de aplicar). Capacidades explícitas (`permit { }` por módulo, `uses { }` por función); sin autoridad ambiente.
5. **Diagnósticos para LLM.** `check --json` con códigos estables `SPX-...` + ayuda de reparación. `query` (localiza declaraciones/llamadores), `context` (vecindario tipado con **presupuestos explícitos de bytes y nodos**), `graph` (documento completo). Loop de mutación: `impact`/`review` (read-only) → `patch` (transacción ligada a revisión) → workspace gestionado. Adaptador **MCP** + clientes TS/Python/Rust. `AGENTS.md`/`CLAUDE.md` + quick reference verificado por el compilador.
6. **Benchmarks.** No publicado. Nota honesta del propio proyecto: contratos son checks en runtime hoy, **no pruebas SMT**; el grafo completo puede ser mucho más grande que la fuente.
7. **Madurez.** Prerelease pública, compilador Rust funcional, **pre-alpha**. Sin sistema general de ownership/lifetime, sin ecosistema de paquetes, sin ABI estable. Extensión VS Code, adaptador MCP, CI multiplataforma. **Estrellas: no publicado** en la ficha. Primer repo ago 2026; prereleases sep 2026.
8. **PRO para Migja.** Es el **mapa de ruta más parecido a la arquitectura de Migja**: grafo semántico + IDs persistentes de nodo + patches ligados a revisión que fallan en cerrado + capacidades explícitas + dos proyecciones (fuente legible / grafo máquina) + export de contexto con presupuesto de tokens. Valida casi punto por punto el modelo de "grafo con ediciones atómicas por nodo con hash" y "checker con capacidades explícitas". A robar mucho: el modelo stale-safe (replay antes de staging), el presupuesto byte/nodo del `context`, el `@id` persistente separado del nombre.
9. **CONTRA / riesgo.** Es el competidor conceptual más completo y además respaldado por una empresa (Wavect GmbH), lo que sube el riesgo vs. proyectos de un autor. Pero: dominio de sistemas (no FE visual), sin modelo propio, pre-alpha, el propio proyecto admite que el protocolo semántico añade más conceptos/esquemas que un lenguaje solo-texto (fricción). No contradice la tesis del modelo local.
10. **Nivel de amenaza: MEDIA** (solapamiento arquitectónico alto + respaldo empresarial; distinto dominio y sin apuesta de modelo).

---

## Hale

Fuente: https://agentlanguages.dev/languages/hale.md · Repo: https://github.com/hale-lang/hale · Bench: https://github.com/hale-lang/bench

1. **Dominio / target.** Propósito general compilado; camp verification + orchestration. Nativo vía LLVM + WebAssembly. Autor: Riley Rook.
2. **¿Modelo propio?** No. Argumenta a favor de la autoría por modelo "por sustracción": sin async que colorear, sin lifetimes, sin locks que elegir, el modelo no tiene dónde alucinar.
3. **¿Decodificación restringida?** No.
4. **¿Grafo / patch estructurado?** Grafo **de arquitectura**, no de edición por nodo. Modelo de hipergrafo recursivo (`%DESIGN v1`): la unidad es el *locus* (clase/actor/servicio) que solo referencia a sus hijos; los hermanos coordinan por el padre o un bus de tópicos tipado. El compilador verifica reglas sobre **todo el grafo del programa** (`forbid reaches(A,B)`, `count publishers(topic) <= 1`, `bound llm <= N`). Puede volcar la topología como artefacto JSON versionado (`--dump-topology`) para diffear la arquitectura. No es patch por nodo con hash tipo X07/SEMAPRAX.
5. **Diagnósticos para LLM.** `hale check --json`, `hale doc --json`; diagnósticos de claim con **contraejemplo mínimo** ("witness") en el vocabulario del propio programa + diagnósticos secundarios en los 3 sitios donde una edición resolvería el problema. Servidor **MCP dentro del binario** (check/verify/build/run/test/bench/fmt/doc/bus graph/placement/spec search). LSP con hover de contratos. `AGENTS.md` como prompt central.
6. **Benchmarks — TIENE NÚMEROS REALES.** Grilla cross-language en `hale-lang/bench` @ v0.22.0 (una máquina): Hale más rápido que Go en dispatch de mensajes, parseo JSON y colecciones `@form`; más lento en llamadas crudas (1.5×) y en creación/churn de locus (9.9–17.5×). Son benchmarks de *rendimiento*, no de acierto LLM.
7. **Madurez.** Pre-1.0, breaks frecuentes (política sin ventana de deprecación). Compilador+LSP+formatter+MCP como binarios precompilados Linux/macOS; playground WASM. Timeline detallado may 2026 (v0.8.0) → nov 2026 (v0.33-v0.36, política de estabilidad). Mucha superficie marcada "experimental". **Estrellas: no publicado.**
8. **PRO para Migja.** Ideas a robar: **claims sobre todo el grafo del programa** (reglas de arquitectura verificadas estáticamente a costo cero en runtime) y los **witnesses de contraejemplo mínimo** como diagnóstico para el agente — encaja con el checker estático de Migja y mejora el canal de reparación. También los certificados de efectos (`@no_syscall`, `@effects(only:)`) ≈ capacidades explícitas de Migja.
9. **CONTRA / riesgo.** Propósito general/sistemas, no FE visual. Sin modelo propio. El grafo es de arquitectura, no el formato de almacenamiento/edición de Migja, así que el solapamiento es parcial.
10. **Nivel de amenaza: BAJA-MEDIA** (ideas de verificación valiosas; dominio y modelo distintos).

---

## Separan

Fuente: https://agentlanguages.dev/languages/separan.md · Repo: https://github.com/mocchii2/Separan

1. **Dominio / target.** Propósito general; camp syntactic + verification. Implementaciones en Python y C. Autor: mocchii2.
2. **¿Modelo propio?** No.
3. **¿Decodificación restringida?** No.
4. **¿Grafo / patch estructurado?** Parcial y enfocado a **alcance de edición**: bloques con fronteras nombradas (`SEP:name`/`END_SEP:name`, cierres de control etiquetados) verificados contra su cierre. La herramienta estructural deriva **identidades jerárquicas** del AST (`SEP:main#1/if:active_user#1`) y **fingerprints SHA-256** que excluyen posiciones/indentación/comentarios. `separan-structure diff` compara estructuras; `separan-structure verify` chequea que un cambio quede dentro de un alcance permitido.
5. **Diagnósticos para LLM.** JSON para CI/review; VS Code + LSP; spec de "structural AI workflow" con identidades, fingerprints, reglas de alcance y exit codes.
6. **Benchmarks.** No publicado.
7. **Madurez.** Implementaciones Python + C, runtime CLI, spec publicada. Diff/verify de alcance como capa preview. El propio proyecto aclara: estos checks limitan *dónde* ocurre un cambio, **no prueban el comportamiento**. **Estrellas: no publicado.** Primer visto ago 2026.
8. **PRO para Migja.** Idea a robar muy puntual y útil: **verificación de alcance de edición** — permitir que el agente solo edite bajo una frontera/nodo autorizado y fallar si toca fuera. Encaja directamente con "ediciones atómicas por nodo" de Migja (confinar el blast radius de una edición del LLM). Fingerprints que ignoran formato ≈ identidad estable de nodo.
9. **CONTRA / riesgo.** Alcance muy acotado, un autor, sin tracción publicada, dominio distinto.
10. **Nivel de amenaza: BAJA.**

---

## Jacquard

Fuente: https://agentlanguages.dev/languages/jacquard.md · Repo: https://github.com/jbwinters/jacquard-lang · Sitio: https://jacquardlang.org/

1. **Dominio / target.** Propósito general / orquestación; camp verification. En OCaml; compila a nativo vía C generado + intérprete OCaml. Autor: Josh Winters (FriendMachine). Lema: código que escriben modelos y revisan personas.
2. **¿Modelo propio?** No. Desarrollo "model-assisted" (reviews de Codex/Claude), pero no entrena nada.
3. **¿Decodificación restringida?** No.
4. **¿Grafo / patch estructurado?** Sí por identidad: **definiciones direccionadas por hash** de su estructura canónica resuelta (SHA-256), que *cubre todo lo que llaman* — editar un callee cambia el hash del caller. Comentarios/formato/nombres locales no cambian identidad. `jac diff` compara por estructura canónica (no texto) y reporta cambios de autoridad (`{}`→`{Net}`) y dependientes afectados. No es almacenamiento como grafo editable por patch, sino identidad por hash para review/approval.
5. **Diagnósticos para LLM.** Códigos estables con causa + próximo paso (`docs/errors.md`), JSON vía `--diagnostic-format json-v1`. `SKILL.md`, `AGENTS.md`, `llms.txt`. Framework de test **Warp** (chequeo finito exhaustivo). **Sin servidor MCP y sin efecto de llamada a modelo.**
6. **Benchmarks.** No hay benchmark de acierto LLM. El release 0.3 registra 1.194 casos Alcotest/QCheck + 78 tests de transcript (cobertura de tests, no comparación con Claude).
7. **Madurez.** Binarios Linux x86-64 y macOS + installer + release evidence pack. README: **prototipo de investigación**, no de producción. Sin adaptador de red real (ejemplos contra stubs/replay/modelos de probabilidad). Enumeración exhaustiva acotada (p.ej. ≤10.000 valores). Un solo autor humano. **Estrellas: no publicado.** Timeline jul 2026 (0.1) → oct 2026 (0.3.0).
8. **PRO para Migja.** Ideas a robar: **hash que cubre los callees** (si Migja versiona nodos por hash, propagar el cambio de hash aguas arriba da diffs semánticos y aprobaciones que caducan automáticamente al cambiar un dependiente), y **efectos/autoridad en la firma** como manifiesto que el runtime exige (`--allow`) ≈ capacidades explícitas de Migja. `jac diff` por estructura canónica (ignora reformat) refuerza el patrón.
9. **CONTRA / riesgo.** Prototipo de investigación, OCaml, dominio distinto, sin tracción publicada. Su enfoque probabilístico (handlers como mundos, `Dist`) es interesante pero ortogonal a Migja.
10. **Nivel de amenaza: BAJA.**

---

## Magpie

Fuente: https://agentlanguages.dev/languages/magpie.md · Repo: https://github.com/magpie-lang/magpie · Sitio: https://magpie-lang.com

1. **Dominio / target.** Propósito general; camp syntactic. LLVM IR / nativo + WebAssembly. Autor: "Magpie Language Developers".
2. **¿Modelo propio?** No. Apuesta filosófica opuesta a la de Migja: **eliminar ambigüedad del lenguaje en vez de entrenar un modelo**.
3. **¿Decodificación restringida?** No.
4. **¿Grafo / patch estructurado?** Parcial: la **superficie textual ya está en forma SSA** (todo valor `%`-prefijado, tipado en su definición, asignado una vez; bloques básicos `bb0:` explícitos; ownership como operaciones de primera clase). "La fuente es el IR". No hay grafo en disco ni patch por nodo; sigue siendo texto.
5. **Diagnósticos para LLM.** Códigos estables (`magpie explain MPT2014`), salida JSON/JSONL (`--output json`). `magpie mcp serve`, `magpie memory build/query`, `magpie ctx pack`. `SKILL.md` + `AGENTS.md`.
6. **Benchmarks — TIENE NÚMEROS, de tokens y rendimiento (no de acierto medido).** Publica el trade-off abiertamente: **~2.3× más tokens por operación**; ratio de complejidad de vocabulario **0.107** vs Rust 0.225 / TypeScript 0.231; compila el ejemplo en **155 ms** vs Rust 234 ms / TS 268 ms; ejecución ~32 ms (igual a Rust); memoria pico 1.6 MB vs TS 69.2 MB. **No mide tasa de acierto del LLM** — la afirmación "el LLM escribe código perfecto a la primera" no está respaldada con un benchmark de acierto.
7. **Madurez.** Workspace Rust **v0.1**: 44 commits, **~3 estrellas, 1 fork, sin releases**, MIT. Crates de lexer/parser/typecheck/ownership/MPIR/ARC/codegen. Sin stdlib grande, sin LSP/registry/IDE todavía.
8. **PRO para Migja.** Idea a robar metodológica: **publicar el costo de tokens explícitamente** (Magpie trata cada cambio de diseño como una decisión de tokens medida) y la **ratio de complejidad de vocabulario** como métrica de diseño. Útil para que Migja justifique su gramática angosta con números.
9. **CONTRA / riesgo — es el contra-argumento filosófico más claro a la tesis de Migja.** Magpie apuesta que **eliminar ambigüedad del lenguaje basta** para que el modelo acierte, sin fine-tuning. Si eso fuera suficiente, el modelo local de Migja sería innecesario. PERO: Magpie **no tiene ningún benchmark de acierto** que respalde su claim, paga 2.3× en tokens, y tiene 3 estrellas — o sea, la refutación de la tesis de Migja aún no está demostrada por nadie en este lote. Además Migja puede *combinar* ambas (lenguaje angosto + modelo fine-tuneado).
10. **Nivel de amenaza: BAJA** (como competidor); **relevancia conceptual alta** como postura rival "ambigüedad-cero sin modelo".

---

## Ideas para robar (3-5 bullets)

- **Canal estructurado compilador↔agente (de Zero, validado por Vercel):** códigos de error estables y contractuales, *typed repair plans* que el agente aplica sin parsear prosa, y **skills/guía fijadas a la versión del compilador** servidas por el propio CLI. Más una superficie `--json` unificada en cada subcomando. Esto es lo más maduro y "table stakes" del lote.
- **JSON Patch RFC 6902 sobre AST/grafo canónico (de X07) + IDs de nodo persistentes separados del nombre de display + patches ligados a revisión que fallan en cerrado ante fuente obsoleta + export de contexto con presupuesto de bytes/nodos + adaptador MCP (de SEMAPRAX).** Es casi el blueprint de la capa de almacenamiento-y-edición de Migja, ya probado por otros.
- **Identidad de nodo por hash de contenido (BLAKE3 en Tacit, SHA-256 en Jacquard) donde el hash cubre los callees:** da diffs semánticos, caché de resultados y aprobaciones que caducan solas cuando cambia un dependiente. Más nodos `Hole` tipados (Tacit) para seguir operando sobre programas que el agente dejó a medias.
- **Verificación de alcance de edición (de Separan) + claims sobre todo el grafo con witness de contraejemplo mínimo (de Hale):** confinar el blast radius de cada edición del LLM a un nodo autorizado, y diagnósticos que señalan exactamente los sitios donde una edición resolvería la violación.
- **Metodología de "costo de tokens explícito" (de Magpie):** publicar tokens/operación y una ratio de complejidad de vocabulario como métricas de diseño, para justificar con números la gramática angosta de Migja.

## Lo que NADIE de este lote hace y Migja sí

- **Entrenar / fine-tunear un modelo local chico (7-9B, QLoRA) como pieza del producto.** Los 8 dependen de modelos frontera zero-shot. Es el diferenciador central e inexplorado de Migja.
- **Compilador como oráculo generando datos sintéticos verificados para ese fine-tuning.** Nadie en el lote cierra ese loop (el compilador-como-verificador existe en otros contextos, pero no para entrenar un modelo propio del lenguaje).
- **Dominio de apps visuales FE (UI + estado reactivo + SQLite embebido, compilado a HTML/JS).** Todo el lote es sistemas / backend / propósito general; el nicho FE-visual agent-first está vacío.
- **Decodificación restringida (GBNF / logit masks) combinada con el modelo especializado.** Ninguno de los 8 la usa; podría combinarse con el modelo fine-tuneado para garantía de sintaxis válida.
- **Economía local / costo-cero de nube como propuesta de valor.** Ninguno plantea el modelo-como-framework corriendo en una 4090 sin costo de API frontera.

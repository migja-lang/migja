# Lote E — Camp de Verificación (2.ª tanda): Muro, NanoLang, Prove, Sigil, Thermite, Vera, Vow

**Fecha del análisis:** 2026-12-01
**Catálogo fuente:** https://agentlanguages.dev/ (camp "verificación")
**Para:** tesis de Migja (lenguaje agent-first angosto + modelo local chico fine-tuneado vs. frontera general)

> Nota metodológica: cada dato clave cita su URL. Donde algo no está publicado, se escribe "no publicado". Los recuentos de estrellas de GitHub **no pudieron verificarse esta sesión** (la API sin autenticar devolvió HTTP 403 rate-limit); se registran como "no verificable" y se usa en su lugar la madurez/fecha/estado/licencia que sí publica el catálogo. Servidores MCP no disponibles en esta sesión: `power-terraform`, `power-postman` (fallo de arranque) y `power-supabase-hosted` (pendiente de autorización) — no afectan a esta investigación web.

---

## Tabla resumen

| Lenguaje | Target / dominio | ¿Modelo propio? | ¿Decodificación restringida? | ¿Grafo/AST + patches? | Benchmark con números | Estrellas | Amenaza para Migja |
|---|---|---|---|---|---|---|---|
| **Muro** | Teoría de tipos dependiente afín; emite Elixir (BEAM) o C | No — el agente escribe toda prueba, sin solver ni modelo | No (checker, no logit-mask) | AST/kernel; sin patches estructurados JSON | No publicado | No verificable (repo murolang/muro, MIT, sept 2026) | **Bajo** |
| **NanoLang** | Lenguaje general multi-target (C/WASM/LLVM/PTX/RISC-V) | No — frontera zero-shot + corpus de ejemplos | No | Sintaxis prefix canónica; sin patches JSON | No publicado (sólo 193 teoremas Coq, no benchmark LLM) | No verificable (jordanhubbard/nanolang, Apache-2.0, ~2.156 commits) | **Bajo-medio** |
| **Prove** | Lenguaje intent-first, verbos de IO, tipos refinados; compila a C | No — y **prohíbe** entrenar IA con su fuente | No | tree-sitter AST; sin patches estructurados | No publicado | **No está en GitHub** (Gitea self-hosted code.botwork.se) | **Bajo** |
| **Sigil** | Lenguaje general; binario nativo (Cranelift) | No — frontera; el repo lo escriben agentes multi-modelo | No | IR (SIR) + spec JSON (`sigil spec --json`); sin patches RFC-6902 | No publicado (1.090 tests, no benchmark LLM) | No verificable (goodnasubi/sigil, MIT, oct 2026) | **Medio** |
| **Thermite** | Lenguaje contract-first; baja a Rust, nativo Linux | No — frontera; tooling de reparación `forge goal/fill` | No | Certificados/diagnósticos JSON; holes tipados, sin patches de nodo | No publicado para Thermite (sí cita baselines ajenos) | No verificable (dollspace-gay/Thermite, MIT, jun 2026) | **Medio** |
| **Vera** | Lenguaje general verificable; compila a WebAssembly | **No** — frontera zero-shot + un solo skill-file en contexto | No (Z3 estático + check en runtime, no logit-mask) | AST + 4 métodos LSP proof-delta; diagnósticos JSON con códigos estables | **Sí — VeraBench, números abajo** | No verificable (aallan/vera, MIT, ~3.270 commits) | **ALTO** |
| **Vow** | Lenguaje general; nativo (Cranelift), C sólo para verificar | No — frontera; skill empaquetado en el compilador | No | SSA IR; diagnósticos JSON con blame; sin patches de nodo | No publicado para Vow (tiene arnés vericoding con baselines) | No verificable (vow-lang/vow, MIT, feb 2026) | **Medio** |

Fuente de toda la fila: la página `.md` de cada lenguaje en `https://agentlanguages.dev/languages/<nombre>.md` (citadas en cada sección). Benchmark de Vera: `https://github.com/aallan/vera-bench` (README).

---

## Muro

Fuente: https://agentlanguages.dev/languages/muro.md · repo https://github.com/murolang/muro · sitio https://muro-lang.dev

1. **Dominio/target.** Teoría de tipos dependiente, afín y explícita. De una sola fuente emite términos "run" como `def`/`defp` de Elixir para la BEAM, o como par `.h`/`.c` vía `mix muro.emit --backend c`. No hay más backends aún. Propósito: que el **agente** cargue el coste de la verificación formal y la gente reciba programas verificados sobre un runtime establecido.
2. **¿Modelo propio / frontera?** Ni uno ni otro en el sentido habitual: Muro **no entrena ni fine-tunea** un modelo, y tampoco depende de un solver — el agente escribe a mano cada tipo, motivo y prueba (sin implicits, unificación, metavariables ni tácticas). El checker acepta o rechaza.
3. **Decodificación restringida.** No. No hay logit-masks ni gramática para muestreo restringido; la disciplina es el checker (`mix muro.check`).
4. **Grafo/AST con patches estructurados.** Parcial: el kernel está escrito en Agda y hay un AST, pero **no** hay ediciones atómicas por nodo con hash ni patches JSON tipo RFC-6902. La separación clave es el "muro" entre modos `spec`/`evidence`/`run`.
5. **Diagnósticos para LLM.** Texto plano con posiciones `line:col`; los holes (`?`) imprimen tipo esperado y contexto. **No** hay salida JSON, ni SKILL.md, ni servidor MCP. Sí ship `AGENTS.md`, `llms.txt` y `manual/manifest.yml`.
6. **Benchmarks con números.** No publicado. Hay una prueba de solidez del checker en Agda (`Muro.Soundness`, bajo `--safe`) para un fragmento, pero ningún número de acierto LLM, tokens ni modelo.
7. **Madurez.** Primer commit 18-sept-2026; publicado en Hex; backend C llegó el 1-oct-2026 y es más estrecho (rechaza `I64`/`F32`/`Tensor`, closures, `ν` crudo en `run`). CI corre tests Elixir + `make agda`. Licencia **MIT**. Estado: "early implementation". Estrellas: no verificable.
8. **PRO frente a la tesis de Migja.** Confirma la idea de "el agente paga el coste": separar spec/evidencia/run con un muro verificado es exactamente el tipo de frontera explícita que Migja quiere en su checker de capacidades. Útil como inspiración para la frontera estática.
9. **CONTRA / riesgo.** Exige que el agente escriba pruebas dependientes completas a mano — carga brutal para un modelo chico de 7-9B; es el extremo opuesto a "angosto y fácil de generar". Sin solver ni fallback, un modelo pequeño se atascaría.
10. **Nivel de amenaza: BAJO.** Dominio (teoría de tipos dependiente para BEAM/C) y filosofía (prueba manual pesada) están lejos del nicho de Migja (apps visuales UI+estado+SQLite) y de un modelo chico.

---

## NanoLang

Fuente: https://agentlanguages.dev/languages/nanolang.md · repo https://github.com/jordanhubbard/nanolang

1. **Dominio/target.** Lenguaje general "para que las máquinas escriban y los humanos lean", con codegen multi-target: C (default), WebAssembly, LLVM IR, PTX, RISC-V. Autor: Jordan Hubbard (cofundador de FreeBSD; hoy en Nvidia).
2. **¿Modelo propio / frontera?** No entrena un modelo. Depende de modelos frontera zero-shot, **apoyados por un corpus propio** (`MEMORY.md`, descrito por el proyecto como su "referencia de entrenamiento de patrones e idioms", y `spec.json`). Es "corpus en contexto", no fine-tuning.
3. **Decodificación restringida.** No. La disciplina viene de requisitos del compilador (bloques de test obligatorios) y sintaxis canónica, no de logit-masking.
4. **Grafo/AST con patches.** No en el sentido de Migja. Sintaxis dual prefix/infix con forma prefix canónica sobre la que se enuncia la semántica formal; sin patches estructurados por nodo.
5. **Diagnósticos para LLM.** Sí amplio: `AGENTS.md`, `CLAUDE.md`, `MEMORY.md`, `spec.json` (especificación formal legible por máquina), `.mcp.json`, LSP (`nanolang-lsp`) y DAP. Superficie agent-facing más amplia que la media del catálogo.
6. **Benchmarks con números.** **No hay benchmark de acierto LLM.** Lo que publica son números de **verificación formal**: NanoCore tiene 6.170 líneas de Coq, 193 teoremas/lemas, **cero axiomas**, cero `Admitted`, cubriendo preservación, progreso, determinismo y equivalencia. El propio README admite que el lenguaje "ha sido usado en producción por exactamente una persona, que además lo escribió" (parafraseado).
7. **Madurez.** v3.3.7 (abr-2026), 51 releases, ~2.156 commits, bootstrap 100% (se compila a sí mismo). Licencia **Apache-2.0**. El autor etiqueta el repo con `thought-exercise` y `vibe-coding`. Estado: compilador funcional. Estrellas: no verificable.
8. **PRO frente a Migja.** Dos ideas robables: (a) `shadow` test obligatorio por función — ningún código compila sin su test, lo que da al compilador un **oráculo de verificación barato** (exactamente lo que Migja quiere para generar datos sintéticos verificados); (b) probar el **core del lenguaje** desde abajo da garantías que un fine-tuning nunca da.
9. **CONTRA / riesgo.** El core probado (NanoCore) es un **subconjunto honesto**: efectos, async, FFI, VM y codegen quedan fuera de la prueba. No prueba nada sobre acierto de LLM. No es lenguaje de dominio angosto; es general.
10. **Nivel de amenaza: BAJO-MEDIO.** No compite en dominio ni mide LLM, pero su patrón "test obligatorio por función = oráculo del compilador" es directamente relevante para el pipeline de datos de Migja.

---

## Prove

Fuente: https://agentlanguages.dev/languages/prove.md · sitio https://prove.botwork.se · código en Gitea self-hosted code.botwork.se

1. **Dominio/target.** Lenguaje intent-first de propósito general, con verbos que codifican intención y categoría de IO en la declaración (`transforms`, `validates`, `derives`, `creates`, `matches` puros; `inputs`, `outputs`, `dispatches`, `streams` de IO; `attached`, `detached`, `listens`, `renders` de concurrencia). Compila a C (luego nativo vía gcc/clang).
2. **¿Modelo propio / frontera?** Ninguno externo: Prove **se opone activamente** a modelos externos. Su hoja de ruta menciona un modelo de generación "local y autocontenido", determinista, a partir de las propias declaraciones del proyecto — no un LLM entrenado.
3. **Decodificación restringida.** No (no logit-mask). La restricción es semántica: los verbos están "enforced" (un `transforms` no puede llamar IO — diagnósticos E361–E363), tipos refinados, `ensures`/`requires`, y "refutation challenges" (`proof check` genera mutaciones plausibles-pero-erróneas que el autor debe refutar con `why_not`).
4. **Grafo/AST con patches.** tree-sitter es el único parser desde v1.3.0, pero **no** hay patches estructurados por nodo ni grafo con hashes. En la hoja de ruta post-1.0 figuran "formato AST binario", normalización semántica y "compilación ligada a identidad" como funciones **anti-entrenamiento**.
5. **Diagnósticos para LLM.** **Ninguno de la superficie habitual**: sin `SKILL.md`, `AGENTS.md`, `llms.txt` ni MCP. La licencia prohíbe el patrón dominante de tooling. Sólo integraciones de editor (tree-sitter, pygments, chroma).
6. **Benchmarks con números.** No publicado.
7. **Madurez.** v1.3.1 (abr-2026), historial de releases claro desde v1.0.0 (feb-2026). Bootstrap en Python 3.11+, salida C; v2.0 planea compilador auto-alojado. Licencia **dual**: Prove Source License v1.0 (lenguaje y fuente `.prv`) + Apache-2.0 (tooling). **No está en GitHub** — código en Gitea self-hosted. Estrellas: N/A (no GitHub).

### Por qué Prove prohíbe usar su código para entrenar IA

La **Prove Source License v1.0** cubre el lenguaje, su especificación y toda fuente `.prv`, y prohíbe: uso como datos de entrenamiento, inclusión en datasets, vector stores, índices RAG, bases de embeddings, generación de datos sintéticos, sublicenciar para uso de IA y la propagación aguas abajo. `proof new` la aplica automáticamente a cada proyecto nuevo. El tooling del compilador va aparte bajo Apache-2.0, y el proyecto publica su razonamiento bajo "AI Transparency" (fuente: https://agentlanguages.dev/languages/prove.md).

El **por qué**, según lo que el proyecto declara:
- **Postura explícita de "AI resistance".** El proyecto enmarca su propia posición como resistencia a la IA (parafraseado por cumplimiento de licencia).
- **Apuesta de diseño:** sostiene que generar código Prove semánticamente correcto "requiere comprensión genuina, no pattern matching" (parafraseado). O sea: cree que su diseño intent-first hace que el código scrapeado sea **poco útil** como material de entrenamiento y difícil de imitar por coincidencia de patrones.
- **El mismo mecanismo sirve a su propia generación local.** La tesis del proyecto es que el diseño intent-first que **resiste** la generación de IA externa es a la vez el sustrato de su generación "local y autocontenida" determinista. Es decir: no quieren que otros entrenen con su corpus, pero sí generar deterministamente desde sus propias declaraciones.
- **Refuerzo técnico planeado:** AST binario, normalización semántica, "fragmented source" y compilación ligada a identidad como funciones anti-entrenamiento futuras.

8. **PRO frente a Migja.** Interesante como **contrapunto filosófico**: Prove demuestra que hay un campo que considera el fine-tuning/scraping algo a bloquear, no a abrazar. Útil para posicionar Migja ("nosotros SÍ generamos datos sintéticos verificados por el compilador").
9. **CONTRA / riesgo.** Casi nulo para Migja: su licencia y su rechazo al LLM lo ponen en las antípodas. El único riesgo es reputacional/legal si Migja alguna vez quisiera entrenar con corpus ajeno — recordatorio de verificar licencias de cualquier dato que recoja.
10. **Nivel de amenaza: BAJO.** No compite por el mismo usuario ni por la misma tesis; es casi su opuesto.

---

## Sigil

Fuente: https://agentlanguages.dev/languages/sigil.md · repo https://github.com/goodnasubi/sigil

1. **Dominio/target.** Lenguaje general que compila a binario nativo estático (Linux x86-64 vía Cranelift) + evaluador de referencia del IR (SIR). Autor: Takashi Ikeda.
2. **¿Modelo propio / frontera?** No entrena modelo. El compilador **lo escriben agentes multi-modelo** bajo un protocolo público en `AGENTS.md` (un agente bloquea un issue, "lanes" particionan el árbol, cambios al spec requieren aprobación humana). Depende de frontera.
3. **Decodificación restringida.** No.
4. **Grafo/AST con patches.** Parcial y muy relevante: `sigil spec --json` emite la superficie de contratos de un módulo de forma estructurada, y el LSP devuelve ese mismo spec en hover. No son patches RFC-6902, pero sí "el spec como salida del compilador" consultable.
5. **Diagnósticos para LLM.** Sí: `sigil check --json` (con campos kind, phase, position, message), `sigil spec --json`, y LSP con spec-on-hover. `AGENTS.md`.
6. **Benchmarks con números.** No publicado. Reporta 1.090 tests pasando en el hito de nov-2026, pero **no** una tasa de acierto de LLM.
7. **Madurez.** Primeros commits oct-2026; core del lenguaje completo (parser, checker de tipos y efectos, borrow checker, stdlib, evaluador SIR, `sigil build` a binario nativo). Serie de criptografía en progreso. Licencia **MIT**. Estado: compilador funcional, joven. Estrellas: no verificable.
8. **PRO frente a Migja.** **Idea muy robable:** invertir el flujo de revisión — el humano firma el **spec generado por el compilador** (`intent` + `requires`/`ensures`/`effects`), no el código. Para un IDE tipo Cursor sobre Migja, revisar specs por nodo en vez de código generado encaja perfecto. Además: **efectos por igualdad exacta** (el conjunto declarado debe ser idéntico al inferido, ni subconjunto ni superconjunto) — disciplina fuerte que un checker de capacidades de Migja podría adoptar.
9. **CONTRA / riesgo.** Lenguaje general, no de dominio angosto; sin benchmark LLM; muy joven; backend único (Linux x86-64). No apunta a apps visuales.
10. **Nivel de amenaza: MEDIO.** No compite en dominio, pero comparte el ADN "humano revisa el spec, el agente escribe el código" y lo tiene más maduro que Migja. Vigilar sus ideas de revisión.

---

## Thermite

Fuente: https://agentlanguages.dev/languages/thermite.md · repo https://github.com/dollspace-gay/Thermite

1. **Dominio/target.** Lenguaje contract-first que baja a Rust y produce ejecutables nativos Linux / librerías freestanding (`no_std`) vía rustc. Cada función lleva `req`, `ens`, `fx` obligatorios.
2. **¿Modelo propio / frontera?** No entrena modelo. Frontera, con un loop de reparación dirigido por contratos (`forge goal` inspecciona el objetivo de un hole, `forge fill` aplica un candidato).
3. **Decodificación restringida.** No. La restricción es el verificador Forge, no el muestreo.
4. **Grafo/AST con patches.** Parcial: holes tipados como workflow soportado + certificados/diagnósticos JSON, pero **no** patches de nodo con hash.
5. **Diagnósticos para LLM.** Sí: `THERMITE.skill.md` (generado desde los mismos registros del compilador, con límite de tokens), `forge skill` (variante Claude Code), y salida JSON con resultados por obligación, contraejemplos, atribución de motor y datos del certificado. `.claude/agents/`.
6. **Benchmarks con números.** **No publicado para Thermite**. Su rasgo distintivo es la "escalera de aseguramiento" por obligación: L4 (reconstrucción chequeada decidible), L3 (prueba sobre toda entrada vía Verus/Z3 o Lean), L2 (bounded model checking con el bound registrado), L1 (contrato en runtime), L0 (escape de confianza `#[slag]`); el titular del proyecto es el **mínimo** sobre las funciones en alcance. Un contraejemplo es fallo, nunca una rebaja de nivel.
7. **Madurez.** Primer release jun-2026; jul-2026 amplió la reconstrucción chequeada a bit-vectors y relaciones finitas. Stack pesado (Verus, Lean, Mathlib, Z3) probado en x86-64 Linux. Licencia **MIT**. Autores: dollspace-gay y maxinelevesque. Estrellas: no verificable.
8. **PRO frente a Migja.** **Idea robable fuerte:** verificación como **registro de evidencia por obligación** en vez de bit binario pass/fail — Migja podría exponer "qué garantía tiene cada nodo/capacidad y con qué motor". También: `fx` deriva una allowlist seccomp — modelo concreto de capacidades-a-syscalls.
9. **CONTRA / riesgo.** Toolchain muy pesado y poco portable (Verus+Lean+Z3), lo opuesto al "motor Rust liviano local" de Migja. Lenguaje general estilo Rust, no dominio angosto. Sin benchmark LLM.
10. **Nivel de amenaza: MEDIO.** No compite en dominio, pero su modelo de aseguramiento graduado y su tooling JSON para agentes son referencia obligada.

---

## Vera  ★ (la pieza de evidencia central)

Fuente: https://agentlanguages.dev/languages/vera.md · repo https://github.com/aallan/vera · benchmark https://github.com/aallan/vera-bench · sitio https://veralang.dev
Autor: **Alasdair Allan** — el mismo que mantiene el catálogo agentlanguages.dev.

1. **Dominio/target.** Lenguaje general verificable que compila a WebAssembly (core; bundle de navegador; componente WASI Preview 2 experimental con mundo servidor `wasi:http`). Contratos obligatorios en cada función.
2. **¿Modelo propio / frontera?** **No entrena ni fine-tunea ningún modelo.** La tesis es explícita: "el modelo no necesita tener razón, necesita ser chequeable" (parafraseado). Usa modelos **frontera zero-shot** con **un solo skill-file en contexto** (`SKILL.md`, servido desde veralang.dev en tiempo de ejecución). Las llamadas a LLM son además un **efecto tipado** `<Inference>` (Anthropic, OpenAI, Moonshot, Mistral, DeepSeek, xAI).
3. **Decodificación restringida.** No con logit-masks. La verificación es un esquema de tres niveles: Tier 1 (fragmento decidible de Z3, presupuesto configurable ~10 s), Tier 2 (Z3 guiado por hints — **especificado pero no implementado**), Tier 3 (check compilado en runtime). Las obligaciones degradan a Tier 3 por timeout, efecto opaco o longitud de array dinámica.
4. **Grafo/AST con patches.** Parcial, pero lo más cercano del lote al modelo de Migja: AST + **referencias de slot De Bruijn tipadas** (`@T.n`) en lugar de nombres de variable (la gramática no tiene hueco para el nombre del parámetro), y **4 métodos LSP proof-delta dirigidos a agentes** (`vera/speculativeEdit`, `vera/proposeEdit`, `vera/strengthenContract`, `vera/addEffect`) que responden si una edición mantiene, rompe o fortalece las pruebas. No son patches RFC-6902 por nodo con hash, pero la idea de "edición evaluada contra las pruebas" es la misma familia.
5. **Diagnósticos para LLM.** La superficie más completa del lote: códigos de error **estables** (E001–E912), cada diagnóstico con rationale + fix hint + spec reference, salida JSON, registros introspectables (`vera builtins/effects/errors` como JSON), `SKILL.md`, `AGENTS.md`, `CLAUDE.md`, `llms.txt`/`llms-full.txt`. SQL injection es error de compilación (efecto `<DB>` exige procedencia literal, `E207`).

6. **BENCHMARK — números exactos, modelos y metodología.**

   **VeraBench** (lo autoría, corre y califica el propio proyecto). Sweep publicado el **28-jul-2026** contra **Vera v0.1.8**, 60 problemas en 5 tiers de dificultad, **9 modelos, 3 proveedores** (Anthropic, OpenAI, Moonshot/Kimi).

   **Promedios del campo:** Vera **98,7 %** resuelto, vs Python **96,7 %** y TypeScript **99,7 %**. Seis de los nueve modelos resuelven el 100 % en Vera — un lenguaje ausente de todo set de entrenamiento. (Fuentes: https://agentlanguages.dev/languages/vera.md y https://github.com/aallan/vera-bench README.)

   **Tabla por modelo (columna "Vera" = modo full-spec: se da la firma + contratos, el modelo escribe el cuerpo; "Vera NL" = se da el problema en inglés, el modelo infiere tipos, escribe contratos y código):**

   | Modelo | Vera | Vera NL | Python | TypeScript |
   |---|---|---|---|---|
   | Claude Fable 5 | 100 % | 97 % | 97 % | 97 % |
   | GPT-5.6 Sol (pro) | 100 % | 90 % | 95 % | 100 % |
   | Claude Opus 5 | 100 % | 95 % | 95 % | 100 % |
   | Claude Opus 4.8 | 93 % | 93 % | 98 % | 100 % |
   | GPT-5.6 Sol | 98 % | 92 % | 95 % | 100 % |
   | Kimi K3 | 100 % | 92 % | 100 % | 100 % |
   | Claude Sonnet 5 | 97 % | 87 % | 98 % | 100 % |
   | GPT-5.6 Terra | 100 % | 92 % | 95 % | 100 % |
   | Kimi K2.6 | 100 % | 93 % | 97 % | 100 % |

   (Fuente: README de https://github.com/aallan/vera-bench.)

   **Comparación "cero datos de entrenamiento" (subconjunto de 5 modelos), la cifra que más importa para Migja:** sobre los mismos 5 modelos, **Vera 98,2 %**, **AILANG 96,8 %**, **Aver 92,4 %**, vs **Python 97,0 %**. Dos de los tres lenguajes zero-training-data **superan a Python**. El proyecto lo lee como evidencia de que su mayor apuesta de diseño — índices De Bruijn tipados, sin nombres de variable — "hace trabajo real" (parafraseado), porque Vera gana a Aver en los 5 modelos y es la comparación menos afectada por la saturación.

   **Métricas definidas:** % solved (pass@1, el titular: compiló, corrió y el output coincidió; refusal, fallo de compilación, crash y respuesta errónea cuentan todos como no resuelto), check@1, verify@1, fix@1, run_correct.

   **Metodología y CAVEATS (el proyecto los publica junto a los números):**
   - **Una sola corrida por modelo, sin pass@k.** Output de LLM no determinista; problemas individuales cambian entre corridas.
   - Con 60 problemas, **1 problema = 1,7 puntos porcentuales**, así que casi todas las diferencias son de uno o dos problemas de ancho.
   - **Benchmark saturado:** TypeScript saca 100 % en 8 de 9 modelos y Vera en 6; en el techo ya no diferencia lenguajes. Hace falta una versión con problemas más difíciles.
   - Para comparación cross-language se recomienda el agregado **T1–T4** (el Tier 5 prueba handlers de efectos algebraicos que otros lenguajes resuelven con idioms nativos distintos).
   - **Los ficheros de resultados NO se versionan** (`.gitignore`; son artefactos generados), así que **las cifras no son reproducibles desde el repo** — hay que re-correr pagando APIs. Sin resume: `vera-bench run` borra el output previo al arrancar.
   - Advertencia sobre el gap con Python: parte podría ser del propio grader (issue #121), por tipado estructural de TypeScript vs. constructor de Python.
   - 4 refusals en todo el run, todos en Python/TypeScript y de los dos modelos con clasificadores de ciberseguridad (probables falsos positivos); cero refusals en Vera/Aver/AILANG.
   - De 540 programas Vera escritos, 1 nunca compiló; de los 539 restantes, **6 (1,1 %) compilaron, cumplieron sus contratos y aun así dieron mal resultado** — los contratos acotan lo que un programa *puede* hacer, no todo lo que *debe* hacer.

7. **Madurez.** v0.2.6 (29-oct-2026), 218 releases, ~3.270 commits. Reporta ~48.033 tests (métrica de colección sobre toda la matriz CI, no comparable con corridas previas), 272 programas de conformance, 168 builtins, spec de 14 capítulos (9 cubiertos). Compilador de referencia en Python; target WebAssembly. Extensión VS Code en Marketplace, paquetes Vim/Neovim, PyPI `veralang`. Licencia **MIT**. Estrellas: no verificable.
8. **PRO frente a Migja.** Es el espejo más directo de la tesis de Migja en varios ejes: diagnósticos con códigos estables + JSON + rationale/fix; efectos tipados (incluido `<Inference>`); edición dirigida a pruebas vía LSP; "el modelo no necesita tener razón, necesita ser chequeable" es casi el eslogan de Migja.
9. **CONTRA / riesgo — y aquí está el núcleo para la tesis de fine-tuning:** VeraBench es **la evidencia directa más fuerte contra** la necesidad de fine-tuning... **pero con matices decisivos para Migja:**
   - Mide **modelos FRONTERA** (Claude Opus/Sonnet/Fable, GPT-5.6, Kimi K2/K3), **no** modelos locales de 7-9B. No dice nada sobre si un Qwen-7B fine-tuneado iguala a Claude; dice que *Claude et al.* ya escriben bien un lenguaje nuevo con sólo un skill-file. El vacío que Migja apuesta a llenar (modelo chico local) **no está medido aquí**.
   - El benchmark está **saturado** y son tareas de completar funciones pequeñas, no construir apps visuales enteras (UI + estado reactivo + SQLite). La generalización a "apps de dominio Migja" no está demostrada.
   - Una corrida, sin pass@k, resultados no reproducibles desde el repo, y conflicto de interés (el autor del catálogo califica su propio lenguaje). Evidencia **moderada**, no fuerte.
   - **Lectura estratégica:** Vera demuestra que un lenguaje angosto + skill-file en contexto deja a los **frontera** rendir sin fine-tuning. Eso **debilita** la mitad de la tesis de Migja ("necesitamos fine-tuning para el dominio") si el usuario está dispuesto a usar un frontera. **Fortalece** la otra mitad ("un lenguaje angosto bien diseñado rinde sin coste de nube") — pero el ahorro de nube sólo llega si el modelo chico local funciona, y eso VeraBench no lo prueba.
10. **Nivel de amenaza: ALTO.** Mismo camp, misma tesis central, más maduro, con benchmark publicado que puede citarse como "no hace falta fine-tuning". Es el competidor/antítesis que Migja debe responder explícitamente: *VeraBench mide frontera, no modelos locales chicos; Migja apuesta justo por el caso que VeraBench no cubre.*

---

## Vow

Fuente: https://agentlanguages.dev/languages/vow.md · repo https://github.com/vow-lang/vow · sitio https://vow-lang.com
Autor: Paulo Matos.

1. **Dominio/target.** Lenguaje general cuyo público declarado **no es el humano** ("la sintaxis no es para ti... sólo tuyo es el producto", parafraseado). Compila a nativo vía Cranelift; emite C **sólo** para alimentar el verificador.
2. **¿Modelo propio / frontera?** No entrena modelo. Frontera, con workflow CEGIS (escribir, compilar, verificar, leer contraejemplos, arreglar, iterar). El skill va empaquetado en el **binario del compilador**.
3. **Decodificación restringida.** No. El checker es ESBMC (bounded model checker), no muestreo restringido.
4. **Grafo/AST con patches.** Parcial: SSA IR estilo Pizlo; forma canónica como **pass del compilador** (`parse → print → parse` idempotente, una forma preferida por construcción); diagnósticos JSON con **blame** estructurado (violación `requires` culpa al Caller; `ensures`/`invariant` al Callee). Sin patches de nodo con hash.
5. **Diagnósticos para LLM.** Fuertes: todo diagnóstico emite JSON + texto humano en paralelo ("por diseño, no un flag"), con contraejemplos concretos y blame. `vowc --help` devuelve descripción JSON de capacidades por defecto. Skill auto-instalado en `.claude/skills/vow/`, o `vowc skill print --bundle` para otros arneses. `CLAUDE.md` ~20 KB.
6. **Benchmarks con números.** **No publicado para Vow todavía** (están en la hoja de ruta, no en un release). Pero el repo tiene un arnés de **vericoding** (arXiv:2509.22908): 40 problemas (15 fáciles, 15 medios, 10 difíciles) y corre modelos frontera contra baselines del paper citados como **Dafny 82 %, Verus/Rust 44 %, Lean 27 %** (esos son baselines ajenos, no resultados de Vow).
7. **Madurez.** v0.2.0 (20-may-2026), repo creado 25-feb-2026. Workspace Rust en 9 crates + compilador auto-alojado (13 módulos) que se compila a binario **byte-idéntico** bajo el test de triple bootstrap (sha256 de B y C debe coincidir). Ejemplos sustanciales: solver SAT CDCL, motor de ajedrez UCI, checker del kernel de Lean 4. El autor admite el hueco: los propios vows del compilador aún no están verificados end-to-end. Licencia **MIT**. Estrellas: no verificable.
8. **PRO frente a Migja.** Ideas robables: (a) **skill empaquetado en el compilador** que "no puede desincronizarse del toolchain que estás corriendo" (parafraseado) — resuelve la deriva skill↔compilador, problema real para Migja; (b) **blame estructurado Caller/Callee** en el JSON de error; (c) aritmética chequeada vs. wrapping como **tokens distintos de la gramática** (`+!` vs `+`); (d) forma canónica como pass, no formateador.
9. **CONTRA / riesgo.** Sin números propios de LLM. ESBMC es bounded: la solidez sólo vale hasta el `--unwind` elegido. Lenguaje general estilo Rust, no dominio angosto ni apps visuales. Muy ausente de info pública más allá del repo.
10. **Nivel de amenaza: MEDIO.** No compite en dominio, pero su empaquetado skill-en-compilador y su JSON con blame son patrones directamente aplicables y bien ejecutados.

---

## Ideas para robar (para Migja)

- **Skill empaquetado en el binario del compilador (Vow):** evita la deriva entre el "skill file"/prompt y la versión real del toolchain — crítico cuando Migja versiona grafo+checker. Un `migjac skill --bundle` que emita el contexto exacto de la versión instalada.
- **Oráculo barato por función = test obligatorio (NanoLang `shadow`):** ya es el plan de Migja para generar datos sintéticos verificados, pero NanoLang muestra cómo hacerlo *obligatorio en la gramática* (no compila sin test). Combínalo con las **refutation challenges** de Prove (mutar el cuerpo y exigir `why_not`) para endurecer el oráculo.
- **Revisión a nivel de spec, no de código (Sigil):** el humano firma el spec generado por el compilador (`intent`+contratos+efectos) por nodo. Encaja de lleno con el IDE tipo Cursor de Migja y con las ediciones atómicas por nodo con hash.
- **Verificación como registro de evidencia graduado por obligación (Thermite) + edición evaluada contra pruebas por LSP (Vera):** en vez de "pasa/no pasa", Migja puede exponer por nodo/capacidad qué garantía tiene y con qué motor, y métodos LSP que digan si una edición mantiene/rompe/fortalece las invariantes.
- **Códigos de error estables + JSON con rationale/fix/spec-ref + blame Caller/Callee (Vera + Vow):** el estándar de facto de diagnósticos legibles por LLM de este lote. Migja debería adoptarlo tal cual (códigos estables `N###`, JSON con fix hint y referencia al nodo/capacidad culpable).

## Lo que nadie de este lote hace y Migja sí

- **Modelo LOCAL chico (7-9B) fine-tuneado como pieza central.** Los 7 dependen de modelos frontera zero-shot (o de prueba manual, Muro). **Ninguno** fine-tunea un modelo propio; Vera incluso publica un benchmark para *no* necesitarlo. VeraBench, además, sólo mide frontera — el hueco de "modelo chico local sin coste de nube" está **sin ocupar y sin medir**. Es el diferenciador más fuerte de Migja.
- **Dominio angosto de apps visuales (UI + estado reactivo + SQLite).** Todos salvo el matiz de dominio son lenguajes **generales** (Muro teoría de tipos; NanoLang/Sigil/Thermite/Vera/Vow de propósito general; Prove general). Ninguno es de propósito específico para FE/apps visuales.
- **El programa COMO grafo persistente con ediciones atómicas por nodo con hash (patches estructurados).** Vera (slots De Bruijn + LSP proof-delta), Sigil (spec JSON) y Vow (SSA + canónico) se acercan por partes, pero **ninguno** modela el programa como grafo de nodos db/state/fn/view/route con edición atómica por nodo y hash. Ese es territorio de X07/Tacit (otro lote), no de éste.
- **Datos sintéticos verificados por el propio compilador como oráculo, para fine-tuning (QLoRA en una 4090).** NanoLang y Prove tienen los ingredientes (tests obligatorios; refutation challenges) pero los usan para *verificar en el momento*, no para **generar corpus de entrenamiento**. Nadie de este lote cierra ese loop compilador→datos→modelo local.
- **Compilación a HTML/JS + SQLite embebido con motor en Rust.** Los targets del lote son C, WASM, Elixir/BEAM, LLVM/PTX/RISC-V, nativo Cranelift. Ninguno apunta al stack web+SQLite embebido de apps visuales que Migja persigue.

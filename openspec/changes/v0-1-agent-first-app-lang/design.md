# Design: Migja v0.1 Architecture

## 1. Principio Rector: "Zero-for-Apps" para LLMs Locales

A diferencia de un lenguaje tradicional (texto plano → parser → ejecutable) o un DSL cerrado (JSON de formularios sin lógica arbitraria), **Migja** separa el problema en 4 capas desacopladas:

```text
[Usuario en Español]
        │
        ▼
[LLM Local en Ollama (Qwen3-Coder 30B / futuro 7B-14B LoRA)]
        │  (solo ve ~300-800 tokens por turno)
        │  Comandos atómicos: migja query / patch / check / run / explain
        ▼
[Motor Migja (Binario único en Rust: migja.exe)] ──► [Bitácora Estructurada en Inglés (JSONL + CLI)]
        │                                                   │ (si falla, vuelve al LLM o al humano)
        ▼
[Target App: HTML/JS Reactivo + SQLite Embebido] ──► [App Visual en Pantalla con Hot-Reload]
```

## 2. Elección Tecnológica del Motor (Rust + Python en Fase 0)

| Componente | Tecnología | Justificación técnica |
| :--- | :--- | :--- |
| **Motor Migja (`migja` CLI, parser, grafo, checker, compilador y servidor local)** | **Rust** (`cargo`, `serde`, `rusqlite`, `tiny_http`/`axum`) | Compila a **un único binario nativo sin dependencias** (`migja.exe` ~10 MB) con SQLite embebido. Valida grafos y tipos en **1–3 ms** (crucial en el bucle con Ollama a 220 tok/s). Sus `enum` + `match` exhaustivos son ideales para ASTs, typecheckers y códigos de diagnóstico sin bugs silenciosos. |
| **Frontend compilado (Target visual v0.1)** | **HTML + JS reactivo mínimo generado por Migja** | Renderizado visual instantáneo y multiplataforma (navegador o WebView) sin construir un motor gráfico desde cero. El LLM nunca toca HTML/CSS/JS crudo; lo emite determinísticamente el compilador Rust. |
| **Test Ácido (Fase 0) y pipeline de entrenamiento (Fase 3)** | **Python 3.12** | Máxima velocidad de experimentación para medir tokens con el tokenizador real de Qwen, orquestar Ollama y (si pasa la compuerta) entrenar QLoRA con Unsloth. |

> **Nota sobre el benchmark previo**: el tiempo de compilación de `rustc` (`1.6 s`) solo ocurre cuando *tú* compilas `migja.exe` al desarrollar el motor, **nunca** cuando el LLM genera o edita apps del usuario. En uso real, el LLM solo interactúa con `migja.exe` ya compilado, obteniendo tiempos de respuesta de milisegundos.

## 3. ¿Por qué NO es un DSL? (Núcleo Turing-Completo Compacto)

Un DSL te obliga a elegir entre piezas fijas (`{ "type": "crud_table" }`). Si quieres una regla de negocio custom (ej. aplicar descuentos escalonados por historial del cliente, recorrer lotes por fecha de vencimiento FIFO y dividir pagos en cuotas), un DSL se rompe.

En **Migja**, el grafo contiene **5 tipos de nodos de primer nivel**, donde las funciones y eventos usan un **IR Turing-completo compacto** basado en *S-expressions* tipadas (o AST plano), calibrado con tokens de 1 solo ID en Qwen:

| Tipo de Nodo | Propósito | Ejemplo conceptual compacto |
| :--- | :--- | :--- |
| `db` | Esquema relacional SQLite + índices | `db:products { id:int pk, name:str, price:f64, stock:int }` |
| `state` | Estado reactivo global o de pantalla | `state:cart { items:list<CartItem>, vip:bool = false }` |
| `fn` | **Lógica Turing-completa pura o con efectos explícitos** | `fn:calc_total(items:list<CartItem>, vip:bool)->f64 [pure]` |
| `view` | Árbol de UI reactivo que enlaza estado + eventos | `view:sales { ... }` |
| `route` | Navegación entre pantallas y parámetros | `route:/sales -> view:sales` |

### Primitivas del núcleo Turing-completo (`fn` y handlers)
Solo ~14 formas especiales fijas (suficientes para computar **cualquier algoritmo**, validadas por gramática estricta GBNF):
- **Datos y enlace**: `let`, `set`, `get`, `rec` (objeto/struct), `list`
- **Control de flujo**: `if`, `match`, `loop` / `map` / `filter` / `fold`
- **Funciones**: `fn`, `call`, `ret`
- **Errores explícitos** *(inspirado en Zero)*: `ok`, `err`, `try` (sin excepciones silenciosas)
- **Capacidades explícitas** *(solo disponibles si la firma del nodo las declara)*:
  - `db.q` (SELECT tipado contra esquema `db:*`), `db.x` (INSERT/UPDATE/DELETE transaccional)
  - `ui.nav` (navegar a ruta), `ui.toast` (notificación visual)
  - `http.req` (llamadas externas cuando la firma declara `[http]`)

### Ejemplo concreto: Función Turing-completa compacta
Regla: *"Calcular total de venta aplicando 10% si es VIP y 5% extra si supera \$1000"*.

En **Migja IR compacto** (conteo de tokens a medir con el tokenizador real de Qwen en P0-2; la estimación inicial de ~26 era baja, probablemente ronde 70–90):
```lisp
(fn calc_total ((items (list Item)) (vip bool)) f64 (pure)
  (let sub (fold items 0.0 (fn (a x) (+ a (* x.qty x.price)))))
  (let d1 (if vip (* sub 0.90) sub))
  (if (> d1 1000.0) (* d1 0.95) d1))
```
- **Sin llaves ambiguas, sin imports, sin tipos duplicados, sin puntos y coma, sin magia global.**
- Cada keyword (`fn`, `let`, `fold`, `if`, `bool`, `list`, `pure`) debe ser **1 solo token** en el tokenizador BPE de Qwen; se verifica por medición en P0-2, junto con la probabilidad que le asigna el modelo base (método "concilio de keywords" de Faber Romanus).
- Keywords legibles en inglés y no símbolos crípticos: en B-IR el propio modelo reescribió los opcodes ilegibles a palabras, y NERD midió que las palabras cuestan menos tokens que los símbolos (ver `research/competitors/lote-c-sintaxis-densa.md`).
- Es **100% verificable estáticamente** por el motor en Rust (tipos de `x.qty`, `x.price`, retorno `f64`, efecto `pure`) **antes** de tocar la app compilada.

## 4. Protocolo del Agente (Solución al límite de contexto en VRAM)

Medido el 2026-12-01 en la RTX 4090 (`benchmark/results/step-0-report.md`): `qwen3-coder:30b` solo funciona con ~8K de contexto (con flash attention y KV cache de 8 bits); Qwen3-8B llega a su máximo de 40.960 tokens usando menos de 12 GB.

En vez de inyectar 15 archivos completos al contexto del LLM local, el agente interactúa con `migja.exe` por CLI (o *tool calls*):

1. `migja query --summary`: devuelve solo el índice del grafo (IDs de nodos, firmas y relaciones — ~150 tokens incluso en una app de 15 pantallas).
2. `migja query --nodes fn:calc_total,db:products,view:sales`: devuelve el contenido exacto solo de esos 3 nodos (~300 tokens).
3. `migja patch --file patch.json`: aplica mutaciones atómicas (`add_node`, `update_node`, `delete_node`) verificando el hash del nodo. **Si hay error de tipos, referencia inexistente o violación de capacidad, el parche se rechaza antes de escribir en disco.**
4. `migja check --json`: ejecuta typechecker + validador de queries SQL contra el esquema `db:*` + validador de bindings UI en <5 ms.
5. `migja run`: compila el grafo a un bundle Web mínimo + inicia servidor local con SQLite embebido y muestra/actualiza la app visual en pantalla.
6. `migja explain --node fn:calc_total`: proyección determinista (sin usar LLM) que traduce el nodo a pseudocódigo/resumen legible para humanos.

## 5. Bitácora Estructurada en Inglés (`diagnostics-log`)

Tanto los errores de compilación (`check`) como los errores en tiempo de ejecución (SQLite, UI runtime) se registran en `logs/migja-diagnostics.jsonl` en **inglés conciso** con esquema fijo:

```json
{
  "ts": "2026-11-25T20:05:12Z",
  "phase": "check",
  "code": "E_DB_COL_NOT_FOUND",
  "node_id": "fn:checkout",
  "path": "body[2].args[0]",
  "message": "Column 'net_price' does not exist in table 'products'.",
  "available": ["id", "name", "price", "stock"],
  "repair_hint": "Replace 'net_price' with 'price' or add column 'net_price' via patch on node 'db:products'."
}
```
- **Para el LLM local**: recibe exactamente qué nodo rompió, qué columnas/campos existen y cómo arreglarlo en ~60 tokens (evita los bucles ciegos).
- **Para el humano**: puedes abrir la bitácora (o su vista en consola), entender al instante el fallo sin leer el grafo crudo, y darle una instrucción puntual al LLM si se traba en lógica de negocio.

## 6. Modelo Especialista (parte de la Fase 0, no post-MVP)

El modelo especialista es la tesis, así que se prueba desde la Fase 0 en versión mínima:
1. **Oráculo en Python**: checker + intérprete de referencia + verificadores de cada tarea. Es lo mínimo para filtrar datos y evaluar; el motor en Rust viene después.
2. **Dataset sintético verificado**: un generador local (`qwen3-coder:30b`, costo cero) produce pares `(query + task -> patch)` y `(diagnostic -> repair)`; solo se guardan los que pasan `check` y los verificadores. Mismo método y tamaño para el dataset de control en el stack convencional.
3. **QLoRA en RTX 4090** sobre Qwen3-8B: un adaptador Migja y un adaptador de control. Un 8B en 4 bits ocupa ~5–6 GB de VRAM y deja lugar para ventanas de contexto grandes.
4. **Decodificación restringida (GBNF)**: se combina con el fine-tuning. Axis y MoonBit restringen sin entrenar; Migja hace las dos cosas.
5. **Comparación C1–C7** definida en `specs/acid-test-benchmark/spec.md`, con el control C5 (8B fine-tuneado en el stack convencional) para separar el efecto del lenguaje del efecto del fine-tuning.

## 7. Posicionamiento frente a otros lenguajes agent-first

De los 52 lenguajes catalogados en agentlanguages.dev (30-nov-2026), ninguno entrena un modelo propio, ninguno usa el compilador para generar su dataset y casi ninguno apunta a apps visuales locales. Ideas adoptadas de ellos: parches estructurados por nodo con IDs persistentes (X07, SEMAPRAX; Migja usa S-expressions en vez de JSON Patch porque midió que cuestan menos tokens), hash que cubre los nodos llamados (Tacit), códigos de error estables con repair plans tipados (Zero, Vera), skill empaquetada en el binario (Vow), GBNF/logit masks (Axis, MoonBit). Detalle en `research/competitors/SINTESIS.md`.

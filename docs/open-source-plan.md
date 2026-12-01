# Plan open source

Estado: 2026-12-01. Nombre y momento de publicación ya decididos.

## 1. Qué va a cada lugar

| Contenido | Dónde | Por qué |
| :--- | :--- | :--- |
| Código (oráculo Python, harness, scripts de entrenamiento, motor Rust) | GitHub | Es lo que la gente clona y corre |
| Spec del lenguaje y gramática GBNF | GitHub | Es el "contrato" del lenguaje |
| Suite de tareas, verificadores y resultados del benchmark | GitHub | Sin esto el resultado no es reproducible ni creíble |
| Planificación (`openspec/`) y análisis de competencia (`research/`) | GitHub | Muestra el razonamiento; cuesta poco |
| Datasets sintéticos (miles de ejemplos) | Hugging Face Datasets | GitHub no es para archivos grandes; HF es gratis y es donde se buscan |
| Adaptadores QLoRA (pesos) | Hugging Face Models | Igual; además se pueden bajar directo desde Ollama/llama.cpp |

## 2. Estructura del repo (monorepo)

```text
migja/
├── README.md              # tesis, estado actual, resultados, cómo reproducir
├── LICENSE-APACHE
├── LICENSE-MIT
├── spec/                  # referencia del lenguaje, grammar-v0.1.md
├── grammars/              # migja.gbnf
├── proto/                 # oráculo Python de la fase 0 (checker, intérprete, renderer)
├── benchmark/
│   ├── apps/              # app de referencia en Migja y en HTML/JS + Python + SQLite
│   ├── tasks/             # suite de tareas + verificadores
│   ├── results/           # reportes de cada corrida (JSON + markdown)
│   └── run_acid_test.py
├── training/              # generación de datasets y QLoRA (los datos van a HF)
├── engine/                # motor Rust (fase 1)
├── openspec/              # propuesta, diseño, specs, tareas
└── research/              # análisis de competencia
```

## 3. Licencias

- **Código:** Apache-2.0 OR MIT (doble licencia, la convención del ecosistema Rust). Apache-2.0 agrega protección de patentes.
- **Spec y documentación:** CC-BY-4.0.
- **Datasets:** CC-BY-4.0.
- **Pesos:** Apache-2.0. Qwen3 y `qwen3-coder` se publican bajo Apache-2.0, así que los adaptadores pueden ir con la misma licencia.

## 4. Lo que NO se publica ni se usa

- **Salidas de Claude como datos de entrenamiento.** Los términos de Anthropic prohíben usar sus salidas para entrenar modelos. Claude se usa solo para evaluar (C6, C7), nunca para generar datasets. Los datasets salen de `qwen3-coder:30b` local.
- API keys, archivos `.env` y rutas personales: `.gitignore` desde el primer commit.
- Transcripts crudos de subagentes: se publican solo las métricas extraídas.

## 5. Nombre: **Migja** (decidido 2026-12-01)

El nombre clave anterior, "Naro", estaba ocupado en crates.io, PyPI y GitHub. Verificación de "Migja" del 2026-12-01:

| Lugar | Estado |
| :--- | :--- |
| crates.io `migja` | Libre |
| PyPI `migja` | Libre |
| npm `migja` | Libre |
| Hugging Face (autor `migja`) | Sin modelos |
| GitHub usuario `migja` | Ocupado por una cuenta personal sin repos (creada en 2018) |
| GitHub org `migja-lang` | Libre |
| Repos llamados exactamente `migja` | Ninguno |
| Búsqueda web | Sin software ni lenguaje con ese nombre |

Repo propuesto: `github.com/migja-lang/migja`. Conviene reservar pronto los nombres en crates.io y PyPI con un paquete mínimo.

## 6. Cuándo publicar: **público desde el paso 1** (decidido 2026-12-01)

Cada paso de la fase 0 queda visible. Un resultado negativo también es publicable y útil. Permite entrar al catálogo de [agentlanguages.dev](https://agentlanguages.dev/), que acepta PRs.

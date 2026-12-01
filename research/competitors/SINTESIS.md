# Síntesis: Migja frente a los 52 lenguajes de agentlanguages.dev

Fuente: catálogo [agentlanguages.dev](https://agentlanguages.dev/) al 30-nov-2026, analizado en 6 lotes (ver `lote-*.md` en esta carpeta). Fecha: 2026-12-01.

## 1. Conclusión principal

Ninguno de los 52 proyectos hace las tres cosas que definen a Migja:

1. **Entrenar un modelo propio chico y local.** Los 52 dependen de modelos frontera zero-shot. Axis apunta a modelos de 1B–7B pero vía logit masks, no fine-tuning. MoonBit poda tokens mal tipados durante la inferencia, no re-entrena.
2. **Usar el compilador como oráculo para generar el dataset de entrenamiento.** Varios usan el compilador para verificar código en el momento (Lom, NanoLang, Canlang). Nadie lo usa para producir datos de entrenamiento.
3. **Apuntar a apps visuales locales (UI reactiva + SQLite embebido).** Casi todo el catálogo es sistemas, backend o workflows. Canlang hace apps de negocio, pero sobre Cloudflare Workers (nube).

Advertencia: un espacio vacío puede significar oportunidad o que es difícil. La prueba ácida tiene que distinguir entre las dos cosas.

## 2. Evidencia que pone a prueba la tesis

| Hallazgo | Fuente | Qué implica para Migja |
| :--- | :--- | :--- |
| Modelos frontera logran 98,2% en Vera (lenguaje sin datos de entrenamiento) con un solo skill file en contexto, vs 97,0% en Python | VeraBench, lote E | Con frontera, un lenguaje nuevo no necesita fine-tuning. **No mide modelos chicos locales**: ese hueco sigue sin datos |
| En ilo, Haiku 4.5 zero-shot falló 11 de 13 tareas; el spec de ~16k tokens se comió el ahorro de ~600 tokens por generación | lote C | Los modelos chicos zero-shot sufren con lenguajes nuevos. El costo real es el spec en contexto. **Apoya meter el lenguaje en los pesos** |
| Lom logra pass@1 98,3–98,5% con frontera + loop de reparación | lote D | Diagnósticos excelentes + frontera ya funcionan. Migja tiene que ganar en costo y localidad, no solo en acierto |
| MoonBit (ICSE 2024): sampler semántico que poda tokens mal tipados en inferencia | lote D | Alternativa a entrenar. Migja puede combinarla con el fine-tuning (GBNF/logit masks) |
| Paper FORM (sep-2026): Qwen3-8B + QLoRA con 4.633 ejemplos verificados supera a modelos de hasta 756B | [arXiv 2609.23367](https://arxiv.org/pdf/2609.23367v1.pdf) | Evidencia más fuerte a favor de la tesis, en un dominio angosto |
| Marsha ("el LLM es el compilador", 2023) abandonado; techo ~80%, caro y lento | lote F | La idea de LLM-como-framework sin modelo local ni oráculo fuerte ya murió una vez |

## 3. Sintaxis: no hacerla ilegible

La evidencia medida va en contra de la densidad críptica (lote C):

- En B-IR, el propio modelo abandonó los opcodes ilegibles y los reescribió como keywords en inglés.
- NERD y Faber Romanus coinciden: con tokenizadores BPE, las palabras comunes en inglés cuestan menos tokens que los símbolos.
- Lo que mueve la aguja es cuánto spec hay que cargar en contexto (ilo 16k vs Mog 3.200 tokens), no cuántos símbolos tiene una línea.

**Decisión para Migja:** keywords legibles, una sola forma canónica por operación, superficie chica. La compresión real viene de dos lados: el lenguaje vive en los pesos del modelo (sale el spec del contexto) y el grafo permite leer y editar solo los nodos necesarios.

## 4. Amenazas

| Proyecto | Amenaza | Por qué |
| :--- | :--- | :--- |
| Axis | Alta | Angosto + modelos chicos (1B–7B) + decodificación restringida. Backend, sin modelo propio |
| Canlang | Alta | Apps de negocio: forms + estado + reglas; una operación genera UI + herramienta MCP. En la nube |
| MoonBit | Alta | La anti-tesis mejor financiada: "samplear, no re-entrenar" |
| Vera | Alta | Benchmark que muestra que frontera no necesita datos de entrenamiento |
| Zero | Media | Único con mindshare real (Vercel Labs). Lenguaje de sistemas, texto, sin modelo |
| Lom | Media-alta | Fija el estándar de benchmark de reparación |

## 5. Ideas para robar (las que entran en el plan)

- **Gramática exportada como GBNF/logit masks** (Axis, MoonBit, Pel), combinada con el fine-tuning.
- **Ediciones como JSON Patch RFC 6902** sobre el grafo, con **IDs de nodo persistentes** separados del nombre (X07, SEMAPRAX).
- **Hash de contenido que incluye a los nodos que llama** (Tacit, Jacquard): diffs semánticos y aprobaciones que caducan cuando cambia una dependencia.
- **Códigos de error estables + repair plans tipados** que el agente aplica sin leer prosa (Zero, Vera, Vow).
- **Skill/guía empaquetada en el binario**, fijada a su versión (Vow, Zero).
- **Test obligatorio por función como oráculo barato** (NanoLang `shadow`).
- **"Concilio de keywords"** (Faber): elegir cada keyword midiendo cuál emite el modelo con mayor probabilidad.
- **Bucle empírico de ilo:** cada confusión del modelo se archiva como bug del lenguaje.
- **Benchmark serio** (VeraBench, Lom, AILANG): multi-modelo, contamination-safe, reproducible, con pass@1 y pass tras reparación.
- **Ruteo de modelos por costo** (Fabro): modelo local por default, escalar a frontera solo cuando haga falta.
- **Revisión humana a nivel de spec, no de código** (Sigil): encaja con `migja explain` y el IDE.

## 6. Cómo cambia el plan

1. El fine-tuning pasa a la fase 0, en versión mínima (checker en Python + QLoRA de Qwen3-8B).
2. La métrica principal de la prueba ácida es **tokens hasta que la tarea funciona** (incluyendo reintentos y spec en contexto), contra el **control de React fine-tuneado**, que separa el efecto del lenguaje del efecto del fine-tuning. Ganarle a Claude escribiendo Migja es la meta ambiciosa, no una condición para seguir.
3. Se agrega la configuración "Claude + Migja con spec en contexto" para replicar el resultado de Vera.
4. Sintaxis legible, con keywords elegidas por medición.
5. Visión de producto: el modelo especialista actúa como "framework", con un IDE encima que opera sobre el grafo.

# Proposal: Migja v0.1 — Lenguaje + Modelo Especialista Local para Apps Visuales

## Why

Hoy, para construir software en serio con IA dependemos de modelos frontera generales y pagos (Claude, GPT). Los modelos locales se traban con el código pensado para humanos: se pierden en archivos largos, rompen referencias al editar texto y entran en bucles de corrección. Un modelo general tiene que saber de todo. Para construir apps visuales no hace falta saber de todo.

**Tesis:** un lenguaje nuevo, angosto y de propósito específico, junto con un modelo local chico (7B–9B) entrenado solo en ese lenguaje, necesita **muchos menos tokens** para construir y editar una app que un modelo escribiendo código convencional. Menos tokens significa más velocidad y mejor uso del contexto en una GPU de consumo (RTX 4090). El modelo pasa de saber de todo a saber una sola cosa muy bien.

**Criterio de éxito:** una persona puede construir una app completa y desplegarla hablando en español con un modelo en su 4090, rápido y sin gastar en modelos de nube. La app tiene que funcionar y el camino hasta ahí tiene que costar pocos tokens.

**Ambición:** que el modelo especialista sea mejor que Claude escribiendo Migja (más acierto con menos tokens). Es una meta a perseguir, no una condición para seguir adelante.

**Público:** desarrolladores con proyectos nuevos y empresas que quieran migrar lo que ya tienen; no se descarta a nadie. El foco de v0.1 son los proyectos nuevos, porque son más fáciles de demostrar. Si eso funciona, la migración viene después con una demanda ya probada.

**La analogía:** el desarrollo web pasó de HTML+JS a mano a React, Vue y Svelte. Mobile pasó de Java a Kotlin y de Objective-C a Swift. Cada salto le sacó al desarrollador algo que tenía que cargar en la cabeza. Migja aplica ese salto al modelo: el lenguaje le saca al LLM todo lo que no necesita (boilerplate, múltiples formas de hacer lo mismo, leer el programa entero) y el modelo especialista actúa como el "framework". El desarrollador habla en español, el modelo escribe Migja, y el motor lo convierte en una app andando.

**Evidencia a favor (2026):**
- Paper FORM ([arXiv 2609.23367](https://arxiv.org/pdf/2609.23367v1.pdf)): Qwen3-8B con QLoRA y 4.633 ejemplos verificados por el propio binario del lenguaje supera a modelos frontera de hasta 756B, que sacaban 0% zero-shot.
- En ilo, un modelo chico zero-shot (Haiku 4.5) falló 11 de 13 tareas en un lenguaje nuevo: el spec en contexto se come el ahorro. Meter el lenguaje en los pesos resuelve eso.

**Evidencia en contra que el experimento tiene que responder:**
- VeraBench: modelos frontera logran 98% en un lenguaje sin datos de entrenamiento, con un solo skill file. Si eso también vale para modelos chicos, el fine-tuning sobra.
- MoonBit poda tokens mal tipados en inferencia en vez de re-entrenar.
- Falta saber si el beneficio viene del lenguaje o solo del fine-tuning: un 8B fine-tuneado en React podría rendir igual.

**Espacio libre:** de los 52 lenguajes agent-first catalogados en [agentlanguages.dev](https://agentlanguages.dev/) (30-nov-2026), ninguno entrena un modelo propio, ninguno usa el compilador para generar su dataset de entrenamiento y casi ninguno apunta a apps visuales locales. Detalle en `research/competitors/SINTESIS.md`.

## What Changes

Esta propuesta define el MVP v0.1 de **Migja** con cinco capacidades:

1. **Program Graph Store (`program-graph`)**: el programa es un grafo tipado (`app.migja.json`) de nodos `table`, `type`, `state`, `fn`, `view` y `route`, con IDs persistentes, número de versión y hash de contenido. El agente opera con `migja query`, `migja patch` (parches en S-expressions con número de versión por nodo; medido 13% más barato que JSON Patch con el código como string y 34% más barato que JSON Patch con árbol JSON) y `migja check`, tocando solo los nodos necesarios.
2. **Core Turing-Complete Language (`core-language`)**: núcleo de expresiones compacto con capacidades explícitas (`pure`, `db`, `state`, `ui`, `http`). Keywords legibles en inglés, elegidas midiendo el tokenizador y la probabilidad del modelo, sin símbolos crípticos. Motor en Rust que compila a HTML/JS reactivo + SQLite embebido.
3. **Diagnostics & Human Projection (`diagnostics-log`)**: errores con códigos estables y repair plans tipados en JSON, más `migja explain` para que una persona pueda leer y depurar la lógica.
4. **Specialist Model (`specialist-model`)**: pipeline que usa el compilador como oráculo para generar datos de entrenamiento verificados, fine-tunear un modelo local de 7B–9B y restringir su salida con la gramática (GBNF).
5. **Acid Test (`acid-test-benchmark`)**: experimento controlado en Python que responde si la tesis se sostiene antes de construir el motor en Rust y el IDE.

## Product Vision (post v0.1)

- **El LLM especialista como framework:** un IDE estilo Cursor que opera sobre el grafo, no sobre texto. Modelo local por default; escala a un modelo frontera solo cuando el local falla (ruteo por costo).
- **Migración de apps existentes:** un importador que convierta una app convencional (por ejemplo React + una base SQL) al grafo Migja, para empresas que quieran pasarse.
- **Una familia de pares lenguaje + modelo:** Migja para frontend y apps visuales primero; después pares análogos para backend u otros dominios, solo si el primero demuestra la tesis.

## Non-Goals (fuera de v0.1)

- **NO** se construirá un compilador a código nativo (LLVM/Cranelift); el target es Web/WebView + SQLite.
- **NO** se inventará una sintaxis ilegible o de símbolos crípticos. La evidencia (B-IR, NERD, Faber Romanus, ilo) muestra que los modelos la rechazan y no mejora el acierto.
- **NO** se construirá el IDE ni el motor completo en Rust hasta que la prueba ácida pase.
- **NO** habrá lenguaje de backend separado en v0.1.
- **NO** habrá herramientas de migración de apps existentes en v0.1; quedan para después de demostrar la tesis con proyectos nuevos.
- **NO** será un editor no-code ni un DSL cerrado de plantillas; la lógica de negocio debe poder expresarse en forma general.
- **NO** se entrenarán modelos de más de 9B ni desde cero; solo adaptadores QLoRA sobre modelos coder abiertos.

# La revisión que corre antes de que alguien decida

> Un harness de revisión pre-merge que encuentra problemas con evidencia, mide lo que el código puede medir y mantiene el gate del merge en rojo hasta que se aprueba el commit exacto.

Canonical: https://ossavemu.github.io/agent-review/es/ · English: https://ossavemu.github.io/agent-review/index.md

## Por qué existe

Abrir una PR no termina el trabajo: el CI falla, un revisor deja comentarios, un merge crea un conflicto. El artículo [“A practical guide to shipping with Claude Code”](https://claude.dev/blog/the-work-after-you-open-a-pr/) divide ese trabajo en tres tareas: *encontrar* problemas, *resolverlos* y *decidir* si el cambio se puede mergear.

**agent-review** es un complemento pensado para la primera tarea, con una entrega estricta a la tercera. Es un harness de revisión para equipos que no pueden dejar que un modelo decida solo: datos regulados, varios lenguajes en un mismo repo y reglas que deben cumplirse igual en cada PR.

- **01 / ENCONTRAR agent-review**: Los investigadores leen el diff, los chequeos deterministas corren primero y cada hallazgo trae evidencia.
- **02 / RESOLVER Tú o tu steward (PR Steward)**: Corriges el código, o disputas un hallazgo con `/agent-review` y una razón.
- **03 / DECIDIR El gate + una persona**: El CI queda en rojo hasta que la revisión aprueba el commit exacto.

No reemplaza la revisión humana ni las herramientas de ese artículo. Es la parte del ciclo que convierte las reglas escritas de un equipo en un chequeo que corre en cada PR.

## Filosofía

1. **Nada está listo sin evidencia ejecutable.** Un hallazgo cita archivo y línea. Un hallazgo que bloquea necesita prueba en el código, no una opinión. Los principios que no se pueden señalar solo comentan.
1. **Primero lo determinista, después el modelo.** El tamaño, la complejidad y los screenshots faltantes se miden con código antes de llamar a cualquier modelo. Los modelos se usan solo donde hace falta criterio.
1. **Una PR no puede relajar sus propias reglas.** Los criterios, la lista de exclusiones y los límites se leen de la rama base. Cambiar una regla es un cambio revisado aparte.
1. **Rechazar temprano y explicar cómo partir.** Un diff demasiado grande para revisarlo bien se rechaza en segundos, con una propuesta de partición hecha desde el diff real, en vez de una revisión que se queda sin presupuesto.
1. **Las disputas son afirmaciones, no instrucciones.** Un desarrollador puede decir que un hallazgo es un falso positivo. La siguiente revisión verifica esa afirmación contra el código; nunca obedece el texto de un comentario.
1. **Los seguimientos leen solo lo que cambió.** Una segunda revisión lee el delta y vuelve a verificar cada hallazgo abierto. Nada se reporta dos veces.
1. **La calidad es un trinquete.** La complejidad solo puede bajar. Tocar una función que ya es demasiado compleja trae una sugerencia concreta de refactor, no un sermón.

## Revisión basada en decisiones

La mayoría de los revisores con IA le piden a un solo modelo que lea el diff y escriba comentarios. Ese mismo modelo arma la hipótesis, la juzga y redacta el veredicto, así que una frase segura y un defecto real se ven iguales. agent-review separa eso en roles que se vigilan entre sí, y el veredicto final lo calcula código.

**Pipeline de revisión: seis pasos en orden. El código corre primero y al final; en medio los modelos solo proponen.**

- 01 · código · **Tamaño** · mide el diff; rechaza o parte lo que es muy grande
- 02 · código · **Chequeos deterministas** · trinquete de complejidad, evidencia en screenshots
- 03 · modelo · **Investigar** · agentes pequeños escriben sondas de sí/no
- 04 · modelo · **Decidir** · un modelo independiente califica cada sonda
- 05 · modelo · **Adjudicar** · las sondas se vuelven hallazgos con evidencia
- 06 · código · **Gate** · severidad desde el id; pone el status del commit

### Seis pasos, tres de ellos decididos por código

- **Tamaño**: mide el diff exactamente como lo va a cortar el pipeline y rechaza lo que no se puede revisar bien. En la franja gris el modelo de decisión responde tres preguntas: temas mezclados, lógica riesgosa, cambio mecánico.

- **Chequeos deterministas**: miden la complejidad por función y buscan screenshots cuando cambia el aspecto. Sus hallazgos no necesitan modelo y no se pueden discutir.

- **Investigar.** Agentes pequeños leen el diff en bloques de 60k caracteres, cuatro en paralelo, con herramientas de solo lectura (leer, grep, listar, búsqueda web sobre APIs). No juzgan: cada uno escribe hasta 30 *sondas*, preguntas precisas de sí/no sobre un fragmento literal.

- **Decidir.** Un modelo de decisión independiente responde cada sonda con una sola probabilidad de que la respuesta sea *sí, es una violación*. Ve el fragmento, el contexto y los criterios, nunca la opinión del investigador.

- **Adjudicar.** Un agente final convierte las sondas en hallazgos. Puede no estar de acuerdo con el clasificador, pero toda sonda de 0.85 o más debe reportarse o descartarse con una razón basada en el código.

- **Gate.** Código puro lee los hallazgos, saca la severidad del id del hallazgo (nunca del modelo) y pone el status del commit. Todo hallazgo cuyo id no empieza por `N-` bloquea.

No todo hallazgo pasa por el modelo de decisión. El adjudicador también puede reportar un hallazgo que ninguna sonda levantó, y los hallazgos de screenshots salen de una pasada de visión, no del clasificador.

### Cómo se ve una sonda

```json
// one probe, written by an investigator agent
{
  "criterion": "B-PII-01",
  "file": "internal/contacts/classify.go", "line": 11,
  "excerpt": "+  slog.Info(\"classify contact\", \"email\", email, \"phone\", phone)",
  "context": "email and phone come from the customer record; the redaction allowlist has neither",
  "question": "Does this line write a person's personal data to a log?",
  "true_if": "a personal field reaches the log line unredacted",
  "false_if": "only ids, counts, durations or status reach the log"
}
// the decision model answers with a probability, nothing else
{ "violation": 0.93 }
```

**Cuatro manos tocan cada sonda, y ninguna puede proponer y decidir a la vez.**

- agente investigador · **Sonda** · escribe un fragmento literal, el contexto y una pregunta de sí/no · fragmento + pregunta
- independiente · **Modelo de decisión** · responde con una probabilidad de que la respuesta sea sí · p = 0.93
- agente final · **Adjudicador** · toda sonda con p ≥ 0.85 se reporta o se descarta con una razón basada en el código; 0.5–0.85 solo con prueba · hallazgo o razón
- código · **Gate** · severidad desde el id del hallazgo: todo id que no empieza por `N-` bloquea · status del commit

### Por qué decisiones y no comentarios libres

|  | revisión IA libre | revisión basada en decisiones |
|---|---|---|
| hipótesis vs juicio | el mismo modelo escribe y juzga | los investigadores proponen, otro modelo califica, un adjudicador decide; puede agregar un hallazgo que ninguna sonda levantó |
| evidencia | prosa que suena segura | fragmento literal, archivo:línea, una probabilidad o una nota de la pasada de visión, una razón |
| severidad | el tono del modelo | sale del id del hallazgo, en código: todo lo que no es `N-*` bloquea |
| silencio | un problema omitido desaparece | una sonda sin adjudicar con p ≥ 0.85 bloquea por defecto |
| cerrar un hallazgo | el modelo deja de mencionarlo | evidencia y acuerdo del clasificador, registrado por hallazgo |
| inyección de prompt | texto en el diff puede dirigirlo | el diff es dato; las instrucciones dentro se reportan como `GEN-INJECTION` |
| costo | un modelo grande sobre todo el diff | agentes pequeños y una probabilidad barata por sonda |
| auditoría | un comentario | una traza de cada llamada, sonda y probabilidad, guardada como artefacto |

Todos los valores por defecto fallan hacia el lado seguro. Un estado desconocido cuenta como abierto. Un descarte sin razón no es un descarte. Si el modelo de decisión está caído durante la clasificación por tamaño, la PR no se revisa; durante una revisión, la corrida termina como “incompleta”. En ambos casos el gate sigue en rojo. Nada pasa a verde porque un modelo se quedó callado.

## Flujos

Cinco pasos, en orden. Cada uno muestra qué hace, una imagen y qué garantiza.

### 01 Activación

La revisión no corre en cada push. Corre cuando alguien la pide.

| Activación | Quién | Qué pasa |
|---|---|---|
| label `agent-review` | quien pueda poner labels | revisión completa del commit actual; el label se consume |
| `/agent-review` | colaborador | vuelve a correr la revisión sobre el commit actual |
| `/agent-review <texto>` | colaborador | seguimiento; el texto es una afirmación que se verifica contra el código |
| `/agent-review force-large <sha>` | admin | revisa un commit exacto que el triage rechazó |
| `/agent-review accept-criteria <sha>` | admin | acepta los cambios de ese commit a `criteria.md`, `languages.md` y `config.json` |
| `/agent-review approve <sha>` | admin | aprobación humana de ese commit exacto, sin modelos: queda registrada como una revisión y el gate dice quién aprobó |

#### Qué garantiza

- El workflow de revisión corre desde la rama por defecto, así que una PR no puede cambiar a su propio revisor.
- El código de la PR se baja solo para leerlo; nada de él se ejecuta.
- El comando es una palabra con barra, no una mención con `@`: `@review` le avisaría a quien tenga ese usuario en GitHub.
- El veredicto queda como un comentario resumen, comentarios en las líneas del diff y un status `agent-review` en el commit.

### 02 Tamaño

Cinco métricas, medidas exactamente como el pipeline va a cortar el diff. Pruébalo.

Simulador interactivo en la página HTML. Límites por métrica:

| Métrica | Verde hasta | Rojo por encima de |
|---|---|---|
| Líneas cambiadas | 3,000 | 6,000 |
| Archivos | 120 | 200 |
| Hunks | 80 | 300 |
| Hunks en el bloque más denso | 40 | 80 |
| Bloques de 60k caracteres | 16 | 24 |

Todas las métricas bajo el verde: se revisa. Alguna sobre el rojo: se rechaza con propuesta de partición; no corre ningún modelo. Si no, GRIS: el modelo de decisión da p(mezcla), p(riesgo) y p(mecánico). Se revisa si mezcla y riesgo están bajo 0.50, o mecánico es al menos 0.75 y riesgo bajo 0.50; si no, se parte.

#### Qué garantiza

- ROJO se rechaza en segundos con una propuesta de partición hecha desde el diff real: primero commits coherentes, luego temas de conventional commits, luego paquetes de Go en orden de importación o workspaces de TypeScript. Los tests van con su código.
- GRIS le hace tres preguntas al modelo de decisión (mezcla, riesgo, mecánico). Si falla, la PR no se revisa.
- Un admin puede forzar un commit exacto con `/agent-review force-large <sha>`; un push nuevo lo necesita otra vez.

### 03 Chequeos deterministas

Dos reglas las decide el código, para que el modelo nunca tenga que adivinarlas.

| Condición | Resultado |
|---|---|
| función nueva por encima del umbral | **bloquea** `B-CPLX-01` |
| función cambiada por encima del umbral, el puntaje sube | **bloquea** |
| función cambiada por encima del umbral, sin empeorar | **comenta** un refactor concreto |
| el puntaje baja | **se reconoce** en el resumen |
| cambió el aspecto y no hay ningún screenshot | **bloquea** lo decide el código |
| hay screenshots | **pasada de visión** revisa pares faltantes, desajustes, regresiones y datos personales visibles |

#### Qué garantiza

- Go se mide con un contador ciclomático que coincide con gocyclo; TypeScript con la complejidad cognitiva de Biome. Ningún otro lenguaje se mide.
- Los dos chequeos se recalculan en cada corrida, así que publicar los screenshots o simplificar una función resuelve su hallazgo.
- Los archivos de test pueden quedar solo como comentario; umbrales y exclusiones salen de la rama base.

### 04 Seguimiento y disputas

La siguiente revisión lee solo el delta desde el commit revisado y vuelve a verificar cada hallazgo abierto.

**Qué puede cerrar un hallazgo en un seguimiento. Cada chip de una fila es obligatorio; si falta algo, sigue abierto.**

Start: hallazgo abierto
- evidencia del adjudicador + clasificador p < 0.85 -> **resuelto**
- disputa `/agent-review` de un colaborador + evidencia + el clasificador coincide -> **falso positivo**
- la PR edita la regla + admin `/agent-review accept-criteria <sha>` -> **sustituido por cambio de criterio**
- cualquier otra cosa: estado desconocido, sin razón, sin evidencia -> **sigue abierto**

#### Qué garantiza

- Una disputa escrita con `/agent-review` es una afirmación: solo se acepta con evidencia en el código y si el modelo de decisión coincide.
- Nada se reporta dos veces: mismo criterio, archivo y línea es el mismo hallazgo.
- Si cambiaron los criterios o se reescribió la historia, empieza de nuevo con una revisión completa.

### 05 Gate del merge

Un job de CI corre en cada push y revisa el status `agent-review` del commit exacto, más el registro de aprobación que dejó la corrida de revisión.

**Línea de tiempo del status de una PR. El gate lee el status del commit actual y el registro de aprobación de la corrida que lo puso.**

- push · **`a1b2c3`** · todavía sin revisión · gate rojo
- label · **`agent-review`** · revisión corriendo sobre a1b2c3 · gate rojo
- aprobado · **status success** · sobre a1b2c3, se re-corren los jobs fallidos · gate verde
- push nuevo · **`d4e5f6`** · el commit nuevo no tiene status · gate rojo

#### Qué garantiza

- Solo una aprobación de esta PR y de este commit pone el gate en verde: el status tiene que venir de una corrida del workflow de revisión, y el registro de aprobación de esa corrida tiene que nombrar la misma PR, el mismo commit y la misma corrida. Un status copiado de otra PR no cuenta.
- Las rutas listadas en `gated` de `config.json` necesitan revisión; una PR que no toca ninguna pasa sin ella.
- Cuando una revisión aprueba, vuelve a correr los jobs de CI que fallaron, así nadie reintenta a mano.
- Donde no se puede exigir un check (GitHub Free), una auditoría corre después de cada push a una rama protegida y abre un issue por cada merge sin aprobación. Lee las reglas del commit anterior al push y salta el push que trae la revisión por primera vez.
- La persona que mergea sigue decidiendo; el gate solo prueba que las reglas se revisaron sobre ese commit.

## Un ejemplo completo

Una PR recorrida paso a paso: una franja de tamaño, un resultado del trinquete, dos sondas, el veredicto, un push de arreglo y el seguimiento que la cierra.

**Una PR de punta a punta: la #418 agrega una exportación CSV de facturas (servicio en Go, interfaz en TypeScript).**

- Tamaño · VERDE · 612 líneas, 14 archivos, 38 hunks, 1 bloque. Todas las métricas están bajo el verde, así que se revisa.
- Trinquete · bloquea · `ExportInvoices` es nueva, complejidad 17 con umbral 15: `B-CPLX-01`, lo decide el código.
- Sonda 1 · p = 0.91 · reportada · `B-PII-01` en `export.go:58`, `log.Info("export", "email", c.Email)`: ¿esta línea escribe datos personales de una persona en un log? El adjudicador la reporta.
- Sonda 2 · p = 0.64 · descartada · `B-BIZ-02` en `csv.go:21`, `float64(cents) / 100`: ¿se maneja dinero como float? Descartada con razón: solo formatea una columna para mostrar; lo guardado sigue en centavos enteros (`invoice.go:42`).
- Veredicto · falla · Dos hallazgos que bloquean. Status `agent-review: failure` en `9f3e1a0`; el gate queda en rojo.
- Push de arreglo · sin status · El email sale de la línea de log y `ExportInvoices` se parte (complejidad máxima ahora 9). El commit nuevo `c71d2b4` no tiene status: rojo hasta volver a poner el label.
- Seguimiento · pasa · Lee solo el delta. `B-PII-01` resuelto: evidencia (línea eliminada) y sonda de resolución con p = 0.04. `B-CPLX-01` resuelto: recalculado en 9. Status `success` en `c71d2b4`; el gate pasa a verde.

## Qué revisa

Las reglas viven en un archivo markdown por repositorio. Cada una tiene un id, una línea *Detect* lo bastante precisa para evitar falsos positivos y una *Source* que apunta a una ruta real o a un artículo de ley. Las reglas N-* solo comentan. Todo hallazgo cuyo id no empieza por `N-` bloquea, incluidos los hallazgos propios del revisor: `GEN-BUG`, `GEN-SECURITY` y `GEN-INJECTION`.

| Familia | Ejemplos | Base |
|---|---|---|
| Cumplimiento | Datos personales y sensibles fuera de logs, telemetría y URLs; registros corregidos por revisión, nunca sobrescritos; auditoría en cada acceso o exportación; consentimiento en cada punto nuevo de captura. | GDPR, salvaguardas técnicas de HIPAA, ley local de protección de datos y ley sectorial de conservación de registros, escritas como chequeos de código |
| Lenguajes | Go: propagación de contexto, goroutines que terminan, nada de `any`. TypeScript/React: cleanup en effects, el cero como valor válido, sin casts inseguros ni HTML crudo. Zonas horarias y fechas. | Guía por lenguaje para los investigadores |
| Infraestructura | Actions fijadas por SHA, sin inyección de expresiones en pasos de shell, mínimo privilegio, recursos privados, secretos solo desde un vault. | Workflows, IaC, scripts de despliegue |
| Coherencia de negocio | Cambios que contradicen reglas documentadas: cobros idempotentes, dinero en enteros, límites definidos en un solo lugar, textos de usuario por i18n. | Los documentos y contratos del propio repo |
| Refactor | Trinquete de complejidad, anidación profunda, parámetros bandera, componentes gigantes, contratos duplicados entre lenguajes. | Se mide y luego se sugiere |
| Evidencia de UI | Screenshots cuando cambia el aspecto; sin datos personales visibles; regresiones y tokens de diseño. | Una pasada de visión sobre las imágenes |

## Cifras de una prueba real

```text
# revisión completa sobre una PR pequeña sembrada (3 de 8 hallazgos)
mode=full    verdict=fail  findings=8  time=41s  haiku+search=~0.013 USD
B-PII-01   una línea de log lleva email y teléfono de un cliente
B-CPLX-01  función nueva, complejidad 18 (umbral 15)
B-UI-01    cambio de estilo sin screenshots de antes/después

# seguimiento después de publicar los screenshots
mode=followup  images=2  new findings=0  time=36s  B-UI-01 resuelto
```

En una PR pequeña sembrada: 41 s y unos USD 0.013 en tokens de Haiku y búsqueda web, sin contar el modelo de decisión (se cobra aparte) ni los minutos del runner. Las revisiones grandes tardan minutos y tienen un tope de 15. El precio de Haiku citado vale para prompts de hasta 100K tokens.

## Modelos

Dos roles, dos modelos. La pareja recomendada es la que corre hoy en producción.

|  | recomendado | más barato para lo mismo |
|---|---|---|
| investigadores + adjudicador | **Claude Haiku 5.5**, effort `medium`: USD 0.10 entrada / 0.50 salida por millón de tokens (prompts de hasta 100K tokens); herramientas, búsqueda web, imágenes para screenshots | el mismo modelo, con prompt caching en el prefijo estable (entrada en caché a ~0.1x) y effort `low` para los investigadores |
| modelo de decisión | **Microsoft Decision-1.1** (Azure AI Foundry): una probabilidad por sonda de sí/no, de un modelo distinto al que la escribió; puede leer mal las negaciones, así que el adjudicador verifica los casos dudosos | Haiku 5.5 respondiendo las sondas con salida estructurada: un solo proveedor, pero probabilidades autodeclaradas |

Haiku 5.5 ya es el modelo Claude más barato, así que el ahorro sale de palancas, no de un modelo más pequeño. Evita modelos pequeños viejos: Haiku 4.5 cuesta diez veces más por token y rinde menos. Detalles en [models.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/models.md).

## Límites y modos de falla

| Cuando | Qué pasa |
|---|---|
| Se renombra o mueve una función | cuenta como función nueva para el trinquete: si pasa el umbral, bloquea |
| Biome no puede correr | se omite la complejidad de TypeScript y el resumen lo dice; Go se sigue midiendo |
| Cualquier lenguaje que no sea Go o TypeScript | no hay trinquete de complejidad; solo aplican los criterios con modelo |
| Nadie pone el label | no hay revisión: se activa con el label, no es automática, y el gate sigue en rojo |
| Un push nuevo | necesita otra revisión; una aprobación nunca pasa a otro commit |
| Modelo de decisión caído durante una revisión | la corrida termina como “incompleta” (status de falla) |
| Modelo de decisión caído durante la clasificación por tamaño | la PR no se revisa |

## Cómo encaja con las herramientas del artículo

El artículo cubre resolver y decidir; agent-review agrega una señal que esas herramientas pueden leer.

- Haz del status `agent-review` un check obligatorio junto al check de aprobaciones, para que el botón de merge necesite ambos.

- `criteria.md` referencia `REVIEW.md` y `CLAUDE.md` en vez de duplicarlos: una sola fuente por regla, citada en su línea *Source*.

- La fricción, dicha sin rodeos: cada push automático de arreglo deja el status viejo, porque pertenece al commit exacto. Vuelve a poner el label después del arreglo, o junta los arreglos antes de pedir la revisión.

### Cuándo no usarlo

- Equipos pequeños sin reglas escritas: no hay nada que los criterios puedan citar.

- Repos que ya corren un agente de revisión de código y no tienen necesidades de cumplimiento: un segundo revisor agrega ruido, no cobertura.

## Úsalo como skill

Todo lo de esta página viene empaquetado como un skill que monta la revisión en tu propio repositorio: lee el árbol, escribe los criterios y la configuración, conecta los workflows y el gate, arma evals con tu código y verifica con una prueba real antes de mergear nada.

**Motor:** el skill escribe las reglas, la configuración, los workflows, el job del gate y los evals contra el contrato de [architecture.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/architecture.md). El repositorio incluye un motor de referencia pequeño que implementa ese contrato y corre sin conexión; es material didáctico, así que adáptalo o reemplázalo para producción.

```bash
# instalar
git clone https://github.com/ossavemu/agent-review
cp -r agent-review/skill/agent-review ~/.claude/skills/

# luego, dentro del repositorio a revisar, pídele a Claude Code:
monta un agent review para este repo, con chequeos de cumplimiento y complejidad
```

- [SKILL.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/SKILL.md): el flujo de trabajo, paso a paso.

- [architecture.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/architecture.md): el contrato del pipeline, el esquema de configuración, los límites de tamaño, qué puede cerrar un hallazgo.

- [criteria-template.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/criteria-template.md): el formato de cada regla.

- [models.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/models.md): modelos recomendados y palancas más baratas.

- [Repositorio](https://github.com/ossavemu/agent-review): el skill y este sitio.

### Ejemplos

Un motor de referencia y una configuración completa, ambos ejecutables sin conexión y sin llave: un proveedor falso reproduce respuestas de modelo grabadas, así que todo el pipeline (tamaño, ratchet, regla de capturas, sondas, gate, seguimientos) corre en CI sin costo.

- [engine/README.md](https://github.com/ossavemu/agent-review/blob/main/examples/engine/README.md): agent-review-lite, un motor pequeño en la biblioteca estándar de Python que implementa el contrato, y cómo se corresponde con cada paso.

- [Criterios de pdf-insights](https://github.com/ossavemu/agent-review/blob/main/examples/pdf-insights/.github/agent-review/criteria.md): las reglas de un servicio pequeño que resume PDF, con su configuración, lista de exclusión, guía de lenguajes, evals y workflows de ejemplo.

- [Revisión del PR de ejemplo](https://github.com/ossavemu/agent-review/blob/main/examples/pdf-insights/sample-pr/expected-comment.md): el comentario que imprime el motor para un PR con fallas sembradas: texto del documento en un log, una lectura del cuerpo sin límite, una función sobre el umbral de complejidad y un cambio de estilo sin capturas.

## Cómo está hecho

- Una composite action compartida por todos los repositorios, fijada por SHA. Cada repositorio guarda solo sus reglas y su configuración.

- Agentes investigadores pequeños y rápidos con herramientas de solo lectura, más un modelo de decisión independiente que califica cada sonda.

- Un gate determinista en código convierte los hallazgos en un veredicto y un status del commit. El job de CI lee ese status y el registro de aprobación de la corrida, atado a la PR y al commit.

- Una suite de evaluación con casos etiquetados sacados de código real; cada falso positivo confirmado se vuelve un caso nuevo.

- Una traza de cada llamada al modelo y a herramientas, con credenciales ocultas, guardada como artefacto del workflow.

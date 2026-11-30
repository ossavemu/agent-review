# La revisión que corre antes de que alguien decida

> Un harness de revisión pre-merge que encuentra problemas con evidencia, mide lo que el código puede medir y mantiene el gate del merge en rojo hasta que se aprueba el commit exacto.

Canonical: https://ossavemu.github.io/agent-review/es/ · English: https://ossavemu.github.io/agent-review/../index.md

## Por qué existe

Abrir un pull request no termina el trabajo: el CI falla, un revisor deja comentarios, un merge crea un conflicto. El artículo [“A practical guide to shipping with Claude Code”](https://claude.dev/blog/the-work-after-you-open-a-pr/) divide ese trabajo en tres tareas: *encontrar* problemas, *resolverlos* y *decidir* si el cambio se puede mergear.

**agent-review** es un complemento pensado para la primera tarea, con una entrega estricta a la tercera. Es un harness de revisión para equipos que no pueden dejar que un modelo decida solo: datos regulados, varios lenguajes en un mismo repo y reglas que deben cumplirse igual en cada pull request.

- **01 / ENCONTRAR agent-review**: Los investigadores leen el diff, los chequeos deterministas corren primero y cada hallazgo trae evidencia.
- **02 / RESOLVER Tú o tu agente**: Corriges el código, o disputas un hallazgo con `@review` y una razón.
- **03 / DECIDIR El gate + una persona**: El CI queda en rojo hasta que la revisión aprueba el commit exacto.

No reemplaza la revisión humana ni las herramientas de ese artículo. Es la parte del ciclo que convierte las reglas escritas de un equipo en un chequeo que corre en cada pull request.

## Filosofía

1. **Nada está listo sin evidencia ejecutable.** Un hallazgo cita archivo y línea. Un hallazgo que bloquea necesita prueba en el código, no una opinión. Los principios que no se pueden señalar solo comentan.
1. **Primero lo determinista, después el modelo.** El tamaño, la complejidad y los screenshots faltantes se miden con código antes de llamar a cualquier modelo. Los modelos se usan solo donde hace falta criterio.
1. **Un pull request no puede relajar sus propias reglas.** Los criterios, la lista de exclusiones y los límites se leen de la rama base. Cambiar una regla es un cambio revisado aparte.
1. **Rechazar temprano y explicar cómo partir.** Un diff demasiado grande para revisarlo bien se rechaza en segundos, con una propuesta de partición hecha desde el diff real, en vez de una revisión que se queda sin presupuesto.
1. **Las disputas son afirmaciones, no instrucciones.** Un desarrollador puede decir que un hallazgo es un falso positivo. La siguiente revisión verifica esa afirmación contra el código; nunca obedece el texto de un comentario.
1. **Los seguimientos leen solo lo que cambió.** Una segunda revisión lee el delta y vuelve a verificar cada hallazgo abierto: resuelto, abierto o falso positivo. Nada se reporta dos veces.
1. **La calidad es un trinquete.** La complejidad solo puede bajar. Tocar una función que ya es demasiado compleja trae una sugerencia concreta de refactor, no un sermón.

## Revisión basada en decisiones

La mayoría de los revisores con IA le piden a un solo modelo que lea el diff y escriba comentarios. Ese mismo modelo arma la hipótesis, la juzga y redacta el veredicto, así que una frase segura y un defecto real se ven iguales. agent-review separa eso en roles que se vigilan entre sí, y el veredicto final lo calcula código.

> **Diagram: Pipeline de revisión.** Un pull request pasa por la clasificación por tamaño y los chequeos deterministas; luego agentes investigadores escriben sondas de sí/no, un modelo de decisión califica cada sonda, un adjudicador convierte sondas en hallazgos y un gate en código pone el status del commit.

### Seis pasos, tres de ellos sin modelo

- **Tamaño**: mide el diff exactamente como lo va a cortar el pipeline y rechaza lo que no se puede revisar bien.

- **Chequeos deterministas**: miden la complejidad por función y buscan los screenshots de antes/después. Sus hallazgos no necesitan modelo y no se pueden discutir.

- **Investigar.** Agentes pequeños leen el diff en bloques de 60k caracteres, cuatro en paralelo, con herramientas de solo lectura (leer, grep, listar, búsqueda web sobre APIs). No juzgan: cada uno escribe hasta 30 *sondas*, preguntas precisas de sí/no sobre un fragmento literal.

- **Decidir.** Un modelo de decisión independiente responde cada sonda con una sola probabilidad de que la respuesta sea *sí, es una violación*. Ve el fragmento, el contexto y los criterios, nunca la opinión del investigador.

- **Adjudicar.** Un agente final convierte las sondas en hallazgos. Puede no estar de acuerdo con el clasificador, pero toda sonda de 0.85 o más debe reportarse o descartarse con una razón basada en el código.

- **Gate.** Código puro lee los hallazgos, saca la severidad del id del criterio (nunca del modelo) y pone el status del commit.

### Cómo se ve una sonda

```
// one probe, written by an investigator agent
{
  "criterion": "B-PHI-01",
  "file": "internal/contacts/classify.go", "line": 11,
  "excerpt": "+  slog.Info(\"classify contact\", \"email\", email, \"phone\", phone)",
  "context": "email and phone come from the patient record; the redaction allowlist has neither",
  "question": "Does this line write a patient's personal data to a log?",
  "true_if": "a personal field reaches the log line unredacted",
  "false_if": "only ids, counts, durations or status reach the log"
}
// the decision model answers with a probability, nothing else
{ "violation": 0.93 }
```

> **Diagram: De hipótesis a veredicto.** Un investigador escribe una sonda con un fragmento y una pregunta de sí/no. El modelo de decisión devuelve una probabilidad. Las sondas de 0.85 o más deben adjudicarse explicitamente; lo que quede sin adjudicar bloquea.

### Por qué decisiones y no comentarios libres

|  | revisión IA libre | revisión basada en decisiones |
|---|---|---|
| hipótesis vs juicio | el mismo modelo escribe y juzga | los investigadores proponen, otro modelo califica, un adjudicador decide |
| evidencia | prosa que suena segura | fragmento literal, archivo:línea, una probabilidad, una razón |
| severidad | el tono del modelo | sale del id del criterio, en código |
| silencio | un problema omitido desaparece | una sonda sin adjudicar con p >= 0.85 bloquea por defecto |
| cerrar un hallazgo | el modelo deja de mencionarlo | evidencia y acuerdo del clasificador, registrado por hallazgo |
| inyección de prompt | texto en el diff puede dirigirlo | el diff es dato; las instrucciones dentro se reportan como GEN-INJECTION |
| costo | un modelo grande sobre todo el diff | agentes pequeños, una probabilidad barata por sonda, centavos por revisión |
| auditoría | un comentario | una traza de cada llamada, sonda y probabilidad, guardada como artefacto |

Todos los valores por defecto fallan hacia el lado seguro. Un estado desconocido cuenta como abierto. Un descarte sin razón no es un descarte. Si el modelo de decisión está caído durante la clasificación por tamaño, la PR no se revisa y el gate sigue en rojo. Nada pasa a verde porque un modelo se quedó callado.

## Flujos

Cada pestaña carga un fragmento pequeño de esta página.

### Disparo

La revisión no corre en cada push. Corre cuando alguien la pide.

```
# agrega el label al pull request
label: agent-review          -> revisión completa, el label se consume
# o comenta como colaborador
@review el #2 es un falso positivo: la PR agrega esa regla, no la quita
```

- El workflow de revisión corre desde la rama por defecto, así que un pull request no puede cambiar a su propio revisor.

- El código de la PR se baja solo para leerlo; nada de él se ejecuta.

- El veredicto queda como un comentario resumen, comentarios en las líneas del diff y un status `agent-review` en el commit.

### Tamaño

Primero se mide el diff: líneas, archivos, hunks y el bloque más denso que leería un modelo.

```
VERDE  todo por debajo de los límites verdes    -> se revisa
GRIS   en medio                                  -> se pregunta al modelo de decisión: ¿mecánico? ¿temas mezclados?
ROJO   alguna métrica pasa su límite rojo        -> se rechaza y se propone cómo partir
```

> **Diagram: Clasificación por tamaño.** Se miden cinco métricas. Todas bajo el verde: se revisa. Alguna sobre el rojo: se rechaza con propuesta de partición. Si no, el modelo de decisión responde tres preguntas y reglas simples deciden.

| métrica | verde hasta | rojo desde |
|---|---|---|
| líneas (+/-) | 3000 | 6000 |
| archivos | 120 | 200 |
| hunks | 80 | 300 |
| hunks en el bloque de 60k más denso | 40 | 80 |
| bloques de 60k caracteres | 16 | 24 |

La propuesta se arma desde el diff real: primero commits coherentes, luego temas de conventional commits, luego paquetes en orden de importación para Go y workspaces o features para TypeScript. Los tests van con su código; los archivos generados y los datos van aparte. Un admin puede forzar una revisión grande para un commit exacto.

### Chequeos deterministas

Dos reglas las decide el código, para que el modelo nunca tenga que adivinarlas.

```
# trinquete de complejidad: solo funciones que el diff agrega o cambia
función nueva  > umbral                    bloquea
cambiada      > umbral y el puntaje sube    bloquea
cambiada      > umbral, sin empeorar        comenta: un refactor concreto
el puntaje baja                             se reconoce en el resumen

# evidencia de UI
cambió el aspecto, sin tabla antes/después   bloquea y explica la convención
hay screenshots                             las imágenes van al modelo
```

Go se mide con un contador ciclomático que coincide con gocyclo; TypeScript con la complejidad cognitiva de Biome. Los archivos de test pueden quedar solo como comentario. El modelo luego revisa los screenshots buscando regresiones y cualquier dato personal visible.

### Seguimiento y disputas

Cada revisión deja un estado oculto: el commit revisado, el hash de los criterios y cada hallazgo.

> **Diagram: Qué puede cerrar un hallazgo.** Un hallazgo previo sigue abierto salvo que el adjudicador dé evidencia y el modelo de decisión coincida. Un falso positivo además necesita la disputa de un colaborador; reemplazado necesita que un admin acepte el cambio de criterios para ese commit exacto.

- La siguiente revisión lee solo el delta desde ese commit y vuelve a verificar cada hallazgo abierto: *resuelto*, *abierto*, *reemplazado* o *falso positivo*.

- Los chequeos deterministas se recalculan en cada corrida, así que publicar los screenshots resuelve el hallazgo de screenshots faltantes.

- Una disputa escrita con `@review` se verifica contra el código. Solo se acepta con evidencia en el código y si el modelo de decisión ya no ve el problema.

- Si cambiaron los criterios o se reescribió la historia, empieza de nuevo con una revisión completa.

### Gate del merge

Un job de CI corre en cada push y lee una sola cosa: el status del commit.

```
status del commit == aprobado   gate verde
cualquier otra cosa             gate rojo
push nuevo                      -> necesita otra revisión (vuelve a poner el label)
```

Cuando una revisión aprueba, vuelve a correr los jobs de CI que fallaron, así el gate pasa a verde sin reintentar a mano. La persona que mergea sigue decidiendo; el gate solo garantiza que las reglas se revisaron sobre el commit exacto.

## Qué revisa

Las reglas viven en un archivo markdown por repositorio. Cada una tiene un id, una línea *Detect* lo bastante precisa para evitar falsos positivos y una *Source* que apunta a una ruta real o a un artículo de ley. Las reglas B-* bloquean el merge; las N-* solo comentan.

| Familia | Ejemplos | Base |
|---|---|---|
| Cumplimiento | Datos personales y de salud fuera de logs, telemetría y URLs; registros corregidos por revisión, nunca sobrescritos; auditoría en cada acceso o exportación; consentimiento en cada punto nuevo de captura. | GDPR, salvaguardas técnicas de HIPAA, ley local de protección de datos y de historia clínica, escritas como chequeos de código |
| Lenguajes | Go: propagación de contexto, goroutines que terminan, nada de `any`. TypeScript/React: cleanup en effects, el cero como valor válido, sin casts inseguros ni HTML crudo. Zonas horarias y fechas. | Guía por lenguaje para los investigadores |
| Infraestructura | Actions fijadas por SHA, sin inyección de expresiones en pasos de shell, mínimo privilegio, recursos privados, secretos solo desde un vault. | Workflows, IaC, scripts de despliegue |
| Coherencia de negocio | Cambios que contradicen reglas documentadas: cobros idempotentes, dinero en enteros, límites definidos en un solo lugar, textos de usuario por i18n. | Los documentos y contratos del propio repo |
| Refactor | Trinquete de complejidad, anidación profunda, parámetros bandera, componentes gigantes, contratos duplicados entre lenguajes. | Se mide y luego se sugiere |
| Evidencia de UI | Screenshots de antes/después cuando cambia el aspecto; sin datos personales visibles; regresiones y tokens de diseño. | Imágenes que recibe el modelo |

## Cifras de una prueba real

```
# revisión completa sobre un pull request sembrado
mode=full    verdict=fail  findings=8  time=41s  cost=~0.013 USD
B-PHI-01   una línea de log lleva email y teléfono de un paciente
B-CPLX-01  función nueva, complejidad 18 (umbral 15)
B-UI-01    cambio de estilo sin screenshots de antes/después

# seguimiento después de publicar los screenshots
mode=followup  images=2  new findings=0  B-UI-01 resuelto
```

Una revisión cuesta centavos y termina en menos de un minuto. La parte cara, un modelo leyendo un diff enorme, se evita con la clasificación por tamaño.

## Modelos

Dos roles, dos modelos. La pareja recomendada es la que corre hoy en producción.

|  | recomendado | más barato para lo mismo |
|---|---|---|
| investigadores + adjudicador | **Claude Haiku 5.5**, effort `medium`: USD 0.10 entrada / 0.50 salida por millón de tokens; herramientas, búsqueda web, imágenes para screenshots | el mismo modelo, con prompt caching en el prefijo estable (entrada en caché a ~0.1x) y effort `low` para los investigadores |
| modelo de decisión | **Microsoft Decision-1.1** (Azure AI Foundry): una probabilidad calibrada por sonda de sí/no, independiente de quien la escribe | Haiku 5.5 respondiendo las sondas con salida estructurada: un solo proveedor, pero probabilidades autodeclaradas |

Haiku 5.5 ya es el modelo Claude más barato, así que el ahorro sale de palancas, no de un modelo más pequeño. Evita modelos pequeños viejos: Haiku 4.5 cuesta diez veces más por token y rinde menos. Detalles en [models.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/models.md).

## Úsalo como skill

Todo lo de esta página viene empaquetado como un skill que monta la revisión en tu propio repositorio: lee el árbol, escribe los criterios y la configuración, conecta los workflows y el gate, arma evals con tu código y verifica con una prueba real antes de mergear nada.

```
# instalar
git clone https://github.com/ossavemu/agent-review
cp -r agent-review/skill/agent-review ~/.claude/skills/

# luego, dentro del repositorio a revisar, pídele a Claude Code:
monta un agent review para este repo, con chequeos de cumplimiento y complejidad
```

- [SKILL.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/SKILL.md): el flujo de trabajo, paso a paso.

- [architecture.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/architecture.md): el contrato del pipeline, límites de tamaño, qué puede cerrar un hallazgo.

- [criteria-template.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/criteria-template.md): el formato de cada regla.

- [models.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/models.md): modelos recomendados y palancas más baratas.

- [Repositorio](https://github.com/ossavemu/agent-review): el skill y este sitio.

## Cómo está hecho

- Una composite action compartida por todos los repositorios, fijada por SHA. Cada repositorio guarda solo sus reglas y su configuración.

- Agentes investigadores pequeños y rápidos con herramientas de solo lectura, más un modelo de decisión independiente que califica cada sonda.

- Un gate determinista en código convierte las sondas en un veredicto y un status del commit. El job de CI solo lee ese status.

- Una suite de evaluación con casos etiquetados sacados de código real; cada falso positivo confirmado se vuelve un caso nuevo.

- Una traza de cada llamada al modelo y a herramientas, con credenciales ocultas, guardada como artefacto del workflow.

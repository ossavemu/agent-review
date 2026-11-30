"""Site content, English and Spanish. HTML is allowed in values."""

import os

import diagrams as D

BASE_URL = os.environ.get("SITE_BASE", "https://ossavemu.github.io/agent-review")
AUTHOR = "Oscar Velez"
AUTHOR_URL = "https://github.com/ossavemu"
PUBLISHED = "2026-11-30"
BLOG = "https://claude.dev/blog/the-work-after-you-open-a-pr/"
REPO = "https://github.com/ossavemu/agent-review"
SKILL = REPO + "/blob/main/skill/agent-review/SKILL.md"
REFS = REPO + "/blob/main/skill/agent-review/references/"

# Order an LLM (or a hurried human) should read the page in, with why.
LLM_ROUTE = [
    ("Decision-based review", "decisions", "the core idea: probes, probabilities, adjudication, a code gate"),
    ("Flows: Size triage", "flows", "how a diff is measured and when it is refused or split"),
    ("Flows: Deterministic checks", "flows", "complexity ratchet and screenshot evidence, decided by code"),
    ("Flows: Follow-up & disputes", "flows", "what can close a finding and what cannot"),
    ("Philosophy", "philosophy", "the seven rules behind every design choice"),
    ("What it checks", "criteria", "criteria families: compliance, languages, infrastructure, business, refactor, UI"),
    ("Numbers from a real trial", "numbers", "time and cost of a real review"),
    ("Models", "models", "recommended models and cheaper levers for the same job"),
    ("Use it as a skill", "skill", "install the skill that sets this up in any repository"),
]


def _stages(labels):
    (n1, t1, p1), (n2, t2, p2), (n3, t3, p3) = labels
    return f"""<div class="stages">
<div class="stage here"><div class="n">{n1}</div><div class="t">{t1}</div><p>{p1}</p></div>
<div class="stage"><div class="n">{n2}</div><div class="t">{t2}</div><p>{p2}</p></div>
<div class="stage"><div class="n">{n3}</div><div class="t">{t3}</div><p>{p3}</p></div>
</div>"""


def _principles(items):
    return '<ol class="principles">' + "".join(
        f"<li><strong>{a}</strong><span>{b}</span></li>" for a, b in items) + "</ol>"


def _families(rows, head):
    body = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return (f'<div class="table-wrap"><table class="data"><thead><tr><th>{head[0]}</th><th>{head[1]}</th>'
            f'<th>{head[2]}</th></tr></thead><tbody>{body}</tbody></table></div>')


PROBE_EXAMPLE = r"""<pre class="term"><span class="c">// one probe, written by an investigator agent</span>
{
  "criterion": "B-PHI-01",
  "file": "internal/contacts/classify.go", "line": 11,
  "excerpt": "+  slog.Info(\"classify contact\", \"email\", email, \"phone\", phone)",
  "context": "email and phone come from the patient record; the redaction allowlist has neither",
  "question": "Does this line write a patient's personal data to a log?",
  "true_if": "a personal field reaches the log line unredacted",
  "false_if": "only ids, counts, durations or status reach the log"
}
<span class="c">// the decision model answers with a probability, nothing else</span>
{ "violation": <span class="a">0.93</span> }</pre>"""


THRESH_ROWS = [("lines (+/-)", "3000", "6000"), ("files", "120", "200"), ("hunks", "80", "300"),
               ("hunks in densest 60k-char chunk", "40", "80"), ("60k-char chunks", "16", "24")]
THRESH_ROWS_ES = [("líneas (+/-)", "3000", "6000"), ("archivos", "120", "200"), ("hunks", "80", "300"),
                  ("hunks en el bloque de 60k más denso", "40", "80"), ("bloques de 60k caracteres", "16", "24")]


def _thresh(rows, head):
    body = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return (f'<div class="table-wrap"><table class="data"><thead><tr><th>{head[0]}</th><th>{head[1]}</th>'
            f'<th>{head[2]}</th></tr></thead><tbody>{body}</tbody></table></div>')


def _cmp(rows, head):
    body = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return (f'<div class="table-wrap"><table class="data cmp"><thead><tr><th></th><th>{head[0]}</th>'
            f'<th>{head[1]}</th></tr></thead><tbody>{body}</tbody></table></div>')


# ---------------------------------------------------------------- English

def _sections_en(flows):
    return [
        ("why", "Why it exists", f"""
<p>After you open a pull request the work is not over: CI fails, a reviewer leaves comments, a merge
creates a conflict. The post <a href="{BLOG}">&ldquo;A practical guide to shipping with Claude Code&rdquo;</a>
splits that post-PR work into three jobs: <em>find</em> issues, <em>address</em> them, and <em>decide</em>
whether the change can merge.</p>
<p><strong>agent-review</strong> is a complement built for the first job, with a strict hand-off to the
third. It is a review harness for teams that cannot let a model decide alone: regulated data, several
languages in one repo, and rules that must hold the same way on every pull request.</p>
{_stages([("01 / FIND", "agent-review", "Investigators read the diff, deterministic checks run first, every finding carries evidence."),
          ("02 / ADDRESS", "You or your steward", "Fix the code, or dispute a finding with <code>@review</code> and a reason."),
          ("03 / DECIDE", "The gate + a human", "CI stays red until the review approves the exact head commit.")])}
<div class="callout"><p>It is not a replacement for human review or for the tools in that post. It is the
part of the loop that turns a team's written rules into a check that runs on every pull request.</p></div>
"""),
        ("philosophy", "Philosophy", _principles([
            ("Nothing is done without executable evidence.",
             "A finding cites a file and a line. A blocking finding needs proof in the code, not an opinion. Principles that cannot be pointed at only comment."),
            ("Deterministic first, model second.",
             "Size, complexity and missing screenshots are measured by code before any model runs. Models are spent only where judgement is needed."),
            ("A pull request cannot relax its own rules.",
             "Criteria, ignore lists and limits are read from the base branch. Changing a rule is its own reviewed change."),
            ("Refuse early, explain how to split.",
             "A diff too large to review well is refused in seconds, with a split proposal built from the real diff, instead of a review that runs out of budget."),
            ("Disputes are claims, not instructions.",
             "A developer can say a finding is a false positive. The next review checks that claim against the code; it never obeys text in a comment."),
            ("Follow-ups read only what changed.",
             "A second review reads the delta and re-verifies each open finding as resolved, open or false positive. Nothing is reported twice."),
            ("Quality is a ratchet.",
             "Complexity may only go down. Touching a function that is already too complex earns a concrete refactor suggestion, not a lecture."),
        ])),
        ("decisions", "Decision-based review", f"""
<p>Most AI reviewers ask one model to read a diff and write comments. The same model forms the hypothesis,
judges it and phrases the verdict, so a confident sentence and a real defect look the same. agent-review
splits that into roles that check each other, and the final verdict is computed by code.</p>
{D.pipeline("en")}
<h3>Six steps, three of them without a model</h3>
<ul class="dash">
<li><strong>Size triage</strong> measures the diff exactly as the pipeline will cut it, and refuses what cannot be reviewed well.</li>
<li><strong>Deterministic checks</strong> score complexity per function and look for before/after screenshots. Their findings need no model and cannot be argued away.</li>
<li><strong>Investigate.</strong> Small agents read the diff in 60k-character chunks, four in parallel, with read-only tools (read, grep, list, web search for API behaviour). They do not judge: each writes up to 30 <em>probes</em>, precise yes/no questions about a verbatim excerpt.</li>
<li><strong>Decide.</strong> An independent decision model answers every probe with a single probability that the answer is <em>yes, this is a violation</em>. It sees the excerpt, the context and the criteria, never the investigator's opinion.</li>
<li><strong>Adjudicate.</strong> A final agent turns probes into findings. It may disagree with the classifier, but every probe at or above 0.85 must be reported or dismissed with a reason grounded in the code.</li>
<li><strong>Gate.</strong> Plain code reads the findings, derives severity from the criterion id (never from the model), and sets the commit status.</li>
</ul>
<h3>What a probe looks like</h3>
{PROBE_EXAMPLE}
{D.probe_flow("en")}
<h3>Why decisions beat free-form comments</h3>
{_cmp([
    ("hypothesis vs judgement", "the same model writes and judges", "investigators propose, a separate model scores, an adjudicator decides"),
    ("evidence", "prose that sounds sure", "verbatim excerpt, file:line, a probability, a reason"),
    ("severity", "the model's tone", "derived from the criterion id in code"),
    ("silence", "a missed issue disappears", "an unadjudicated probe at p >= 0.85 blocks by default"),
    ("closing a finding", "the model stops mentioning it", "evidence and classifier agreement, recorded per finding"),
    ("prompt injection", "text in the diff can steer it", "the diff is data; instructions inside it are reported as GEN-INJECTION"),
    ("cost", "one large model on the whole diff", "small agents, one cheap probability per probe, cents per review"),
    ("auditability", "a comment", "a trace of every request, probe and probability, kept as an artifact"),
], ("free-form AI review", "decision-based review"))}
<div class="callout"><p>The defaults all fail safe. An unknown status counts as open. A dismissal without a reason is not
a dismissal. If the decision model is down during triage, the pull request is not reviewed and the gate stays red.
Nothing turns green because a model was quiet.</p></div>
"""),
        ("flows", "Flows", '<p class="lead">Each tab loads a small fragment of this page.</p>' + flows),
        ("criteria", "What it checks", f"""
<p>Rules live in one markdown file per repository. Each has an id, a <em>Detect</em> line precise enough to
avoid false positives, and a <em>Source</em> that points at a real path or a legal article. <span class="tag b">B-*</span>
rules block the merge; <span class="tag n">N-*</span> rules only comment.</p>
{_families([
    ("Compliance", "Personal and health data out of logs, telemetry and URLs; records corrected by revision, never overwritten; audit on every access or export; consent at every new collection point.", "GDPR, HIPAA technical safeguards, local data-protection and clinical-record law, written as code checks"),
    ("Languages", "Go: context propagation, goroutines that stop, no <code>any</code>. TypeScript/React: effect cleanup, zero as a valid value, no unsafe casts or HTML sinks. Time zones and dates.", "Per-language guide given to the investigators"),
    ("Infrastructure", "Actions pinned by SHA, no expression injection in shell steps, least privilege, private resources, secrets only from a vault.", "Workflows, IaC, deploy scripts"),
    ("Business coherence", "Changes that contradict documented rules: billing idempotency, money as integers, limits defined in one place, user-facing text through i18n.", "The repo's own docs and contracts"),
    ("Refactor", "Complexity ratchet, deep nesting, flag parameters, god components, duplicated contracts across languages.", "Measured, then suggested"),
    ("UI evidence", "Before/after screenshots when the look changes; no personal data visible in them; regressions and design tokens.", "Images passed to the model"),
], ("Family", "Examples", "Basis"))}
"""),
        ("numbers", "Numbers from a real trial", """
<pre class="term"><span class="c"># full review on a seeded pull request</span>
mode=full    verdict=<span class="a">fail</span>  findings=8  time=41s  cost=~0.013 USD
<span class="no">B-PHI-01   log line carries a patient email and phone</span>
<span class="no">B-CPLX-01  new function, complexity 18 (threshold 15)</span>
<span class="no">B-UI-01    style change without before/after screenshots</span>

<span class="c"># follow-up after the screenshots were posted</span>
mode=followup  images=2  new findings=0  <span class="ok">B-UI-01 resolved</span></pre>
<p>A review costs cents and finishes in under a minute. The expensive part, a model reading a huge diff,
is avoided by the size triage.</p>
"""),
        ("models", "Models", f"""
<p>Two roles, two models. The recommended pair is the one the production setup runs today.</p>
{_cmp([
    ("investigators + adjudicator", "<strong>Claude Haiku 5.5</strong>, effort <code>medium</code>: $0.10 in / $0.50 out per million tokens; tool use, web search, images for screenshots", "same model, with prompt caching on the stable prefix (cached input about 0.1x) and effort <code>low</code> for investigators"),
    ("decision model", "<strong>Microsoft Decision-1.1</strong> (Azure AI Foundry): a calibrated probability per yes/no probe, independent from the writer", "Haiku 5.5 answering probes with structured output: one vendor, but self-reported probabilities"),
], ("recommended", "cheaper for the same job"))}
<p>Haiku 5.5 is already the cheapest Claude model, so savings come from levers, not a smaller model. Avoid older small
models: Haiku 4.5 costs ten times more per token for a weaker result. Details in
<a href="{REFS}models.md">models.md</a>.</p>
"""),
        ("skill", "Use it as a skill", f"""
<p>Everything on this page is packaged as a skill that sets up the review in your own repository: it reads the tree,
writes the criteria and config, wires the workflows and the gate, builds evals from your code, and verifies with a
live trial before you merge anything.</p>
<pre class="term"><span class="c"># install</span>
git clone {REPO}
cp -r agent-review/skill/agent-review ~/.claude/skills/

<span class="c"># then, inside the repository to review, ask Claude Code:</span>
<span class="a">set up an agent review for this repo, with compliance and complexity checks</span></pre>
<ul class="dash">
<li><a href="{SKILL}">SKILL.md</a>: the workflow, step by step.</li>
<li><a href="{REFS}architecture.md">architecture.md</a>: the pipeline contract, triage limits, what can close a finding.</li>
<li><a href="{REFS}criteria-template.md">criteria-template.md</a>: the format every rule follows.</li>
<li><a href="{REFS}models.md">models.md</a>: recommended models and cheaper levers.</li>
<li><a href="{REPO}">Repository</a>: the skill and this site.</li>
</ul>
"""),
        ("design", "How it is built", """
<ul class="dash">
<li>One composite action shared by every repository, pinned by commit SHA. Each repository keeps only its rules and config.</li>
<li>Small, fast investigator agents with read-only repository tools, plus an independent decision model that scores each probe.</li>
<li>A deterministic gate in code turns probes into a verdict and a commit status. The CI job only reads that status.</li>
<li>An evaluation suite of labelled cases taken from real code; every confirmed false positive becomes a new case.</li>
<li>A trace of every model request and tool call, with credentials redacted, kept as a workflow artifact.</li>
</ul>
"""),
    ]


T = {
    "en": {
        "path": "/",
        "flow_dir": "en/flows",
        "title": "agent-review: a pre-merge review harness for the work after you open a PR",
        "desc": "A deterministic-first AI code review harness for pull requests: size triage, complexity ratchet, screenshot evidence, compliance criteria and a CI gate. A complement to the post-PR process.",
        "eyebrow": "Playbook / Code review",
        "h1": "The review that runs before anyone decides",
        "sub": "A pre-merge review harness that finds issues with evidence, measures what code can measure, and keeps the merge gate red until the exact commit is approved.",
        "meta": [("Author", AUTHOR), ("Category", "Code review"), ("Published", "Nov 30, 2026"),
                 ("Complements", f'<a href="{BLOG}">The work after you open a PR</a>')],
        "nav": [("W", "why", "Why"), ("P", "philosophy", "Philosophy"), ("D", "decisions", "Decisions"), ("F", "flows", "Flows"), ("C", "criteria", "Checks"), ("S", "skill", "Skill")],
        "nav_label": "Sections",
        "tree": [("why", "Why it exists"), ("philosophy", "Philosophy"), ("decisions", "Decision-based review"), ("flows", "Flows"),
                 ("criteria", "What it checks"), ("numbers", "Real numbers"), ("models", "Models"), ("skill", "Use it as a skill"), ("design", "How it is built")],
        "tree_label": "On this page",
        "skip": "Skip to content",
        "flows": [("trigger", "Trigger"), ("triage", "Size triage"), ("prechecks", "Deterministic checks"),
                  ("followup", "Follow-up & disputes"), ("gate", "Merge gate")],
        "sections": _sections_en,
        "footer": f'Independent personal project by <a href="{AUTHOR_URL}">{AUTHOR}</a>. Not affiliated with Anthropic. '
                  f'Inspired by <a href="{BLOG}">&ldquo;A practical guide to shipping with Claude Code&rdquo;</a>. '
                  f'&middot; <a href="{BASE_URL}/es/" hreflang="es">Espa&ntilde;ol</a> '
                  f'&middot; for LLMs: <a href="{BASE_URL}/llms.txt">llms.txt</a> / <a href="{BASE_URL}/index.md">markdown</a>',
    },
}


# ---------------------------------------------------------------- Spanish

def _sections_es(flows):
    return [
        ("por-que", "Por qu&eacute; existe", f"""
<p>Abrir un pull request no termina el trabajo: el CI falla, un revisor deja comentarios, un merge crea un
conflicto. El art&iacute;culo <a href="{BLOG}">&ldquo;A practical guide to shipping with Claude Code&rdquo;</a>
divide ese trabajo en tres tareas: <em>encontrar</em> problemas, <em>resolverlos</em> y <em>decidir</em> si el
cambio se puede mergear.</p>
<p><strong>agent-review</strong> es un complemento pensado para la primera tarea, con una entrega estricta a la
tercera. Es un harness de revisi&oacute;n para equipos que no pueden dejar que un modelo decida solo: datos
regulados, varios lenguajes en un mismo repo y reglas que deben cumplirse igual en cada pull request.</p>
{_stages([("01 / ENCONTRAR", "agent-review", "Los investigadores leen el diff, los chequeos deterministas corren primero y cada hallazgo trae evidencia."),
          ("02 / RESOLVER", "T&uacute; o tu agente", "Corriges el c&oacute;digo, o disputas un hallazgo con <code>@review</code> y una raz&oacute;n."),
          ("03 / DECIDIR", "El gate + una persona", "El CI queda en rojo hasta que la revisi&oacute;n aprueba el commit exacto.")])}
<div class="callout"><p>No reemplaza la revisi&oacute;n humana ni las herramientas de ese art&iacute;culo. Es la parte
del ciclo que convierte las reglas escritas de un equipo en un chequeo que corre en cada pull request.</p></div>
"""),
        ("filosofia", "Filosof&iacute;a", _principles([
            ("Nada est&aacute; listo sin evidencia ejecutable.",
             "Un hallazgo cita archivo y l&iacute;nea. Un hallazgo que bloquea necesita prueba en el c&oacute;digo, no una opini&oacute;n. Los principios que no se pueden se&ntilde;alar solo comentan."),
            ("Primero lo determinista, despu&eacute;s el modelo.",
             "El tama&ntilde;o, la complejidad y los screenshots faltantes se miden con c&oacute;digo antes de llamar a cualquier modelo. Los modelos se usan solo donde hace falta criterio."),
            ("Un pull request no puede relajar sus propias reglas.",
             "Los criterios, la lista de exclusiones y los l&iacute;mites se leen de la rama base. Cambiar una regla es un cambio revisado aparte."),
            ("Rechazar temprano y explicar c&oacute;mo partir.",
             "Un diff demasiado grande para revisarlo bien se rechaza en segundos, con una propuesta de partici&oacute;n hecha desde el diff real, en vez de una revisi&oacute;n que se queda sin presupuesto."),
            ("Las disputas son afirmaciones, no instrucciones.",
             "Un desarrollador puede decir que un hallazgo es un falso positivo. La siguiente revisi&oacute;n verifica esa afirmaci&oacute;n contra el c&oacute;digo; nunca obedece el texto de un comentario."),
            ("Los seguimientos leen solo lo que cambi&oacute;.",
             "Una segunda revisi&oacute;n lee el delta y vuelve a verificar cada hallazgo abierto: resuelto, abierto o falso positivo. Nada se reporta dos veces."),
            ("La calidad es un trinquete.",
             "La complejidad solo puede bajar. Tocar una funci&oacute;n que ya es demasiado compleja trae una sugerencia concreta de refactor, no un serm&oacute;n."),
        ])),
        ("decisiones", "Revisión basada en decisiones", f"""
<p>La mayoría de los revisores con IA le piden a un solo modelo que lea el diff y escriba comentarios. Ese mismo
modelo arma la hipótesis, la juzga y redacta el veredicto, así que una frase segura y un defecto real se ven
iguales. agent-review separa eso en roles que se vigilan entre sí, y el veredicto final lo calcula código.</p>
{D.pipeline("es")}
<h3>Seis pasos, tres de ellos sin modelo</h3>
<ul class="dash">
<li><strong>Tamaño</strong>: mide el diff exactamente como lo va a cortar el pipeline y rechaza lo que no se puede revisar bien.</li>
<li><strong>Chequeos deterministas</strong>: miden la complejidad por función y buscan los screenshots de antes/después. Sus hallazgos no necesitan modelo y no se pueden discutir.</li>
<li><strong>Investigar.</strong> Agentes pequeños leen el diff en bloques de 60k caracteres, cuatro en paralelo, con herramientas de solo lectura (leer, grep, listar, búsqueda web sobre APIs). No juzgan: cada uno escribe hasta 30 <em>sondas</em>, preguntas precisas de sí/no sobre un fragmento literal.</li>
<li><strong>Decidir.</strong> Un modelo de decisión independiente responde cada sonda con una sola probabilidad de que la respuesta sea <em>sí, es una violación</em>. Ve el fragmento, el contexto y los criterios, nunca la opinión del investigador.</li>
<li><strong>Adjudicar.</strong> Un agente final convierte las sondas en hallazgos. Puede no estar de acuerdo con el clasificador, pero toda sonda de 0.85 o más debe reportarse o descartarse con una razón basada en el código.</li>
<li><strong>Gate.</strong> Código puro lee los hallazgos, saca la severidad del id del criterio (nunca del modelo) y pone el status del commit.</li>
</ul>
<h3>Cómo se ve una sonda</h3>
{PROBE_EXAMPLE}
{D.probe_flow("es")}
<h3>Por qué decisiones y no comentarios libres</h3>
{_cmp([
    ("hipótesis vs juicio", "el mismo modelo escribe y juzga", "los investigadores proponen, otro modelo califica, un adjudicador decide"),
    ("evidencia", "prosa que suena segura", "fragmento literal, archivo:línea, una probabilidad, una razón"),
    ("severidad", "el tono del modelo", "sale del id del criterio, en código"),
    ("silencio", "un problema omitido desaparece", "una sonda sin adjudicar con p >= 0.85 bloquea por defecto"),
    ("cerrar un hallazgo", "el modelo deja de mencionarlo", "evidencia y acuerdo del clasificador, registrado por hallazgo"),
    ("inyección de prompt", "texto en el diff puede dirigirlo", "el diff es dato; las instrucciones dentro se reportan como GEN-INJECTION"),
    ("costo", "un modelo grande sobre todo el diff", "agentes pequeños, una probabilidad barata por sonda, centavos por revisión"),
    ("auditoría", "un comentario", "una traza de cada llamada, sonda y probabilidad, guardada como artefacto"),
], ("revisión IA libre", "revisión basada en decisiones"))}
<div class="callout"><p>Todos los valores por defecto fallan hacia el lado seguro. Un estado desconocido cuenta como abierto.
Un descarte sin razón no es un descarte. Si el modelo de decisión está caído durante la clasificación por tamaño, la PR
no se revisa y el gate sigue en rojo. Nada pasa a verde porque un modelo se quedó callado.</p></div>
"""),
        ("flujos", "Flujos", '<p class="lead">Cada pesta&ntilde;a carga un fragmento peque&ntilde;o de esta p&aacute;gina.</p>' + flows),
        ("criterios", "Qu&eacute; revisa", f"""
<p>Las reglas viven en un archivo markdown por repositorio. Cada una tiene un id, una l&iacute;nea <em>Detect</em>
lo bastante precisa para evitar falsos positivos y una <em>Source</em> que apunta a una ruta real o a un art&iacute;culo
de ley. Las reglas <span class="tag b">B-*</span> bloquean el merge; las <span class="tag n">N-*</span> solo comentan.</p>
{_families([
    ("Cumplimiento", "Datos personales y de salud fuera de logs, telemetr&iacute;a y URLs; registros corregidos por revisi&oacute;n, nunca sobrescritos; auditor&iacute;a en cada acceso o exportaci&oacute;n; consentimiento en cada punto nuevo de captura.", "GDPR, salvaguardas t&eacute;cnicas de HIPAA, ley local de protecci&oacute;n de datos y de historia cl&iacute;nica, escritas como chequeos de c&oacute;digo"),
    ("Lenguajes", "Go: propagaci&oacute;n de contexto, goroutines que terminan, nada de <code>any</code>. TypeScript/React: cleanup en effects, el cero como valor v&aacute;lido, sin casts inseguros ni HTML crudo. Zonas horarias y fechas.", "Gu&iacute;a por lenguaje para los investigadores"),
    ("Infraestructura", "Actions fijadas por SHA, sin inyecci&oacute;n de expresiones en pasos de shell, m&iacute;nimo privilegio, recursos privados, secretos solo desde un vault.", "Workflows, IaC, scripts de despliegue"),
    ("Coherencia de negocio", "Cambios que contradicen reglas documentadas: cobros idempotentes, dinero en enteros, l&iacute;mites definidos en un solo lugar, textos de usuario por i18n.", "Los documentos y contratos del propio repo"),
    ("Refactor", "Trinquete de complejidad, anidaci&oacute;n profunda, par&aacute;metros bandera, componentes gigantes, contratos duplicados entre lenguajes.", "Se mide y luego se sugiere"),
    ("Evidencia de UI", "Screenshots de antes/despu&eacute;s cuando cambia el aspecto; sin datos personales visibles; regresiones y tokens de dise&ntilde;o.", "Im&aacute;genes que recibe el modelo"),
], ("Familia", "Ejemplos", "Base"))}
"""),
        ("cifras", "Cifras de una prueba real", """
<pre class="term"><span class="c"># revisi&oacute;n completa sobre un pull request sembrado</span>
mode=full    verdict=<span class="a">fail</span>  findings=8  time=41s  cost=~0.013 USD
<span class="no">B-PHI-01   una l&iacute;nea de log lleva email y tel&eacute;fono de un paciente</span>
<span class="no">B-CPLX-01  funci&oacute;n nueva, complejidad 18 (umbral 15)</span>
<span class="no">B-UI-01    cambio de estilo sin screenshots de antes/despu&eacute;s</span>

<span class="c"># seguimiento despu&eacute;s de publicar los screenshots</span>
mode=followup  images=2  new findings=0  <span class="ok">B-UI-01 resuelto</span></pre>
<p>Una revisi&oacute;n cuesta centavos y termina en menos de un minuto. La parte cara, un modelo leyendo un diff
enorme, se evita con la clasificaci&oacute;n por tama&ntilde;o.</p>
"""),
        ("modelos", "Modelos", f"""
<p>Dos roles, dos modelos. La pareja recomendada es la que corre hoy en producción.</p>
{_cmp([
    ("investigadores + adjudicador", "<strong>Claude Haiku 5.5</strong>, effort <code>medium</code>: USD 0.10 entrada / 0.50 salida por millón de tokens; herramientas, búsqueda web, imágenes para screenshots", "el mismo modelo, con prompt caching en el prefijo estable (entrada en caché a ~0.1x) y effort <code>low</code> para los investigadores"),
    ("modelo de decisión", "<strong>Microsoft Decision-1.1</strong> (Azure AI Foundry): una probabilidad calibrada por sonda de sí/no, independiente de quien la escribe", "Haiku 5.5 respondiendo las sondas con salida estructurada: un solo proveedor, pero probabilidades autodeclaradas"),
], ("recomendado", "más barato para lo mismo"))}
<p>Haiku 5.5 ya es el modelo Claude más barato, así que el ahorro sale de palancas, no de un modelo más pequeño. Evita
modelos pequeños viejos: Haiku 4.5 cuesta diez veces más por token y rinde menos. Detalles en
<a href="{REFS}models.md">models.md</a>.</p>
"""),
        ("skill-es", "Úsalo como skill", f"""
<p>Todo lo de esta página viene empaquetado como un skill que monta la revisión en tu propio repositorio: lee el árbol,
escribe los criterios y la configuración, conecta los workflows y el gate, arma evals con tu código y verifica con una
prueba real antes de mergear nada.</p>
<pre class="term"><span class="c"># instalar</span>
git clone {REPO}
cp -r agent-review/skill/agent-review ~/.claude/skills/

<span class="c"># luego, dentro del repositorio a revisar, pídele a Claude Code:</span>
<span class="a">monta un agent review para este repo, con chequeos de cumplimiento y complejidad</span></pre>
<ul class="dash">
<li><a href="{SKILL}">SKILL.md</a>: el flujo de trabajo, paso a paso.</li>
<li><a href="{REFS}architecture.md">architecture.md</a>: el contrato del pipeline, límites de tamaño, qué puede cerrar un hallazgo.</li>
<li><a href="{REFS}criteria-template.md">criteria-template.md</a>: el formato de cada regla.</li>
<li><a href="{REFS}models.md">models.md</a>: modelos recomendados y palancas más baratas.</li>
<li><a href="{REPO}">Repositorio</a>: el skill y este sitio.</li>
</ul>
"""),
        ("diseno", "C&oacute;mo est&aacute; hecho", """
<ul class="dash">
<li>Una composite action compartida por todos los repositorios, fijada por SHA. Cada repositorio guarda solo sus reglas y su configuraci&oacute;n.</li>
<li>Agentes investigadores peque&ntilde;os y r&aacute;pidos con herramientas de solo lectura, m&aacute;s un modelo de decisi&oacute;n independiente que califica cada sonda.</li>
<li>Un gate determinista en c&oacute;digo convierte las sondas en un veredicto y un status del commit. El job de CI solo lee ese status.</li>
<li>Una suite de evaluaci&oacute;n con casos etiquetados sacados de c&oacute;digo real; cada falso positivo confirmado se vuelve un caso nuevo.</li>
<li>Una traza de cada llamada al modelo y a herramientas, con credenciales ocultas, guardada como artefacto del workflow.</li>
</ul>
"""),
    ]


T["es"] = {
    "path": "/es/",
    "flow_dir": "es/flujos",
    "title": "agent-review: un harness de revisión pre-merge para el trabajo después de abrir un PR",
    "desc": "Un harness de revisión de código con IA que mide primero con código: clasificación por tamaño, trinquete de complejidad, evidencia en screenshots, criterios de cumplimiento y un gate en el CI. Un complemento del proceso post-PR.",
    "eyebrow": "Playbook / Revisión de código",
    "h1": "La revisión que corre antes de que alguien decida",
    "sub": "Un harness de revisión pre-merge que encuentra problemas con evidencia, mide lo que el código puede medir y mantiene el gate del merge en rojo hasta que se aprueba el commit exacto.",
    "meta": [("Autor", AUTHOR), ("Categoría", "Revisión de código"), ("Publicado", "30 nov 2026"),
             ("Complementa", f'<a href="{BLOG}">The work after you open a PR</a>')],
    "nav": [("P", "por-que", "Por qué"), ("F", "filosofia", "Filosofía"), ("D", "decisiones", "Decisiones"), ("L", "flujos", "Flujos"), ("C", "criterios", "Qué revisa"), ("S", "skill-es", "Skill")],
    "nav_label": "Secciones",
    "tree": [("por-que", "Por qué existe"), ("filosofia", "Filosofía"), ("decisiones", "Revisión por decisiones"), ("flujos", "Flujos"),
             ("criterios", "Qué revisa"), ("cifras", "Cifras reales"), ("modelos", "Modelos"), ("skill-es", "Úsalo como skill"), ("diseno", "Cómo está hecho")],
    "tree_label": "En esta página",
    "skip": "Saltar al contenido",
    "flows": [("disparo", "Disparo"), ("tamano", "Tamaño"), ("deterministas", "Chequeos deterministas"),
              ("seguimiento", "Seguimiento y disputas"), ("gate", "Gate del merge")],
    "sections": _sections_es,
    "footer": f'Proyecto personal e independiente de <a href="{AUTHOR_URL}">{AUTHOR}</a>. Sin afiliación con Anthropic. '
              f'Inspirado en <a href="{BLOG}">&ldquo;A practical guide to shipping with Claude Code&rdquo;</a>. '
              f'&middot; <a href="{BASE_URL}/" hreflang="en">English</a> '
              f'&middot; para LLMs: <a href="{BASE_URL}/llms.txt">llms.txt</a> / <a href="{BASE_URL}/es/index.md">markdown</a>',
}


# ---------------------------------------------------------------- flow fragments (htmz)

FLOWS = {
    "en": {
        "trigger": """<h3>Trigger: a label or a comment</h3>
<p class="lead">The review does not run on every push. It runs when someone asks for it.</p>
<pre class="term"><span class="c"># add the label to the pull request</span>
label: agent-review          <span class="c">-> full review, label is consumed</span>
<span class="c"># or comment as a collaborator</span>
@review #2 is a false positive: the PR adds that rule, it does not remove it</pre>
<ul class="dash"><li>The review workflow runs from the default branch, so a pull request cannot change its own reviewer.</li>
<li>The PR head is checked out read-only; none of its code is executed.</li>
<li>The verdict becomes a summary comment, inline comments on diff lines, and an <code>agent-review</code> commit status.</li></ul>""",
        "triage": """<h3>Size triage, before any model</h3>
<p class="lead">The diff is measured first: lines, files, hunks, and the densest chunk a model would read.</p>
<pre class="term">GREEN  all metrics under the green limits       <span class="c">-> review</span>
GRAY   in between                               <span class="c">-> ask the decision model: mechanical? mixed concerns?</span>
RED    any metric over its red limit            <span class="c">-> refuse, post a split proposal</span></pre>
""" + D.triage("en") + _thresh(THRESH_ROWS, ("metric", "green up to", "red above")) + """
<p>The split proposal is built from the real diff: cohesive commits first, then conventional-commit concerns,
then packages in import order for Go and workspaces or features for TypeScript. Tests stay with their code;
generated files and data go apart. An admin can force a large review for one exact commit.</p>""",
        "prechecks": """<h3>Deterministic checks</h3>
<p class="lead">Two rules are decided by code, so the model never has to guess them.</p>
<pre class="term"><span class="c"># complexity ratchet: only functions the diff adds or changes</span>
new function  > threshold                <span class="no">blocking</span>
changed       > threshold and score rose  <span class="no">blocking</span>
changed       > threshold, not worse      advisory: one concrete refactor
score went down                          <span class="ok">thanked in the summary</span>

<span class="c"># UI evidence</span>
look changed, no before/after table      <span class="no">blocking, explains the convention</span>
screenshots found                        images passed to the model</pre>
<p>Go is scored with a cyclomatic counter that matches gocyclo; TypeScript with Biome's cognitive complexity.
Test files can be set to advisory only. The model then checks the screenshots for regressions and for any
personal data visible in them.</p>""",
        "followup": """<h3>Follow-ups and disputes</h3>
<p class="lead">Each review leaves hidden state: the reviewed head, the criteria hash and every finding.</p>
""" + D.followup("en") + """
<ul class="dash"><li>The next review reads only the delta since that head and re-verifies each open finding: <em>resolved</em>, <em>open</em>, <em>superseded</em> or <em>false positive</em>.</li>
<li>Deterministic checks are recomputed on every run, so posting screenshots resolves the missing-screenshot finding.</li>
<li>A dispute written with <code>@review</code> is checked against the code. It is accepted only with code evidence and when the decision model no longer sees the problem.</li>
<li>If the criteria changed or history was rewritten, it starts over with a full review.</li></ul>""",
        "gate": """<h3>The merge gate</h3>
<p class="lead">A CI job runs on every push and reads one thing: the commit status.</p>
<pre class="term">status on head == approved   <span class="ok">gate green</span>
anything else                <span class="no">gate red</span>
new push                     <span class="c">-> needs a new review (add the label again)</span></pre>
<p>When a review approves, it re-runs the failed CI jobs so the gate turns green without a manual retry.
The human who merges still decides; the gate only guarantees that the rules were checked on the exact commit.</p>""",
    },
    "es": {
        "disparo": """<h3>Disparo: un label o un comentario</h3>
<p class="lead">La revisi&oacute;n no corre en cada push. Corre cuando alguien la pide.</p>
<pre class="term"><span class="c"># agrega el label al pull request</span>
label: agent-review          <span class="c">-> revisi&oacute;n completa, el label se consume</span>
<span class="c"># o comenta como colaborador</span>
@review el #2 es un falso positivo: la PR agrega esa regla, no la quita</pre>
<ul class="dash"><li>El workflow de revisi&oacute;n corre desde la rama por defecto, as&iacute; que un pull request no puede cambiar a su propio revisor.</li>
<li>El c&oacute;digo de la PR se baja solo para leerlo; nada de &eacute;l se ejecuta.</li>
<li>El veredicto queda como un comentario resumen, comentarios en las l&iacute;neas del diff y un status <code>agent-review</code> en el commit.</li></ul>""",
        "tamano": """<h3>Clasificaci&oacute;n por tama&ntilde;o, antes de cualquier modelo</h3>
<p class="lead">Primero se mide el diff: l&iacute;neas, archivos, hunks y el bloque m&aacute;s denso que leer&iacute;a un modelo.</p>
<pre class="term">VERDE  todo por debajo de los l&iacute;mites verdes    <span class="c">-> se revisa</span>
GRIS   en medio                                  <span class="c">-> se pregunta al modelo de decisi&oacute;n: &iquest;mec&aacute;nico? &iquest;temas mezclados?</span>
ROJO   alguna m&eacute;trica pasa su l&iacute;mite rojo        <span class="c">-> se rechaza y se propone c&oacute;mo partir</span></pre>
""" + D.triage("es") + _thresh(THRESH_ROWS_ES, ("métrica", "verde hasta", "rojo desde")) + """
<p>La propuesta se arma desde el diff real: primero commits coherentes, luego temas de conventional commits,
luego paquetes en orden de importaci&oacute;n para Go y workspaces o features para TypeScript. Los tests van con
su c&oacute;digo; los archivos generados y los datos van aparte. Un admin puede forzar una revisi&oacute;n grande para
un commit exacto.</p>""",
        "deterministas": """<h3>Chequeos deterministas</h3>
<p class="lead">Dos reglas las decide el c&oacute;digo, para que el modelo nunca tenga que adivinarlas.</p>
<pre class="term"><span class="c"># trinquete de complejidad: solo funciones que el diff agrega o cambia</span>
funci&oacute;n nueva  > umbral                    <span class="no">bloquea</span>
cambiada      > umbral y el puntaje sube    <span class="no">bloquea</span>
cambiada      > umbral, sin empeorar        comenta: un refactor concreto
el puntaje baja                             <span class="ok">se reconoce en el resumen</span>

<span class="c"># evidencia de UI</span>
cambi&oacute; el aspecto, sin tabla antes/despu&eacute;s   <span class="no">bloquea y explica la convenci&oacute;n</span>
hay screenshots                             las im&aacute;genes van al modelo</pre>
<p>Go se mide con un contador ciclom&aacute;tico que coincide con gocyclo; TypeScript con la complejidad cognitiva
de Biome. Los archivos de test pueden quedar solo como comentario. El modelo luego revisa los screenshots
buscando regresiones y cualquier dato personal visible.</p>""",
        "seguimiento": """<h3>Seguimientos y disputas</h3>
<p class="lead">Cada revisi&oacute;n deja un estado oculto: el commit revisado, el hash de los criterios y cada hallazgo.</p>
""" + D.followup("es") + """
<ul class="dash"><li>La siguiente revisi&oacute;n lee solo el delta desde ese commit y vuelve a verificar cada hallazgo abierto: <em>resuelto</em>, <em>abierto</em>, <em>reemplazado</em> o <em>falso positivo</em>.</li>
<li>Los chequeos deterministas se recalculan en cada corrida, as&iacute; que publicar los screenshots resuelve el hallazgo de screenshots faltantes.</li>
<li>Una disputa escrita con <code>@review</code> se verifica contra el c&oacute;digo. Solo se acepta con evidencia en el c&oacute;digo y si el modelo de decisi&oacute;n ya no ve el problema.</li>
<li>Si cambiaron los criterios o se reescribi&oacute; la historia, empieza de nuevo con una revisi&oacute;n completa.</li></ul>""",
        "gate": """<h3>El gate del merge</h3>
<p class="lead">Un job de CI corre en cada push y lee una sola cosa: el status del commit.</p>
<pre class="term">status del commit == aprobado   <span class="ok">gate verde</span>
cualquier otra cosa             <span class="no">gate rojo</span>
push nuevo                      <span class="c">-> necesita otra revisi&oacute;n (vuelve a poner el label)</span></pre>
<p>Cuando una revisi&oacute;n aprueba, vuelve a correr los jobs de CI que fallaron, as&iacute; el gate pasa a verde sin
reintentar a mano. La persona que mergea sigue decidiendo; el gate solo garantiza que las reglas se revisaron
sobre el commit exacto.</p>""",
    },
}

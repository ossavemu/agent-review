"""Site content, English and Spanish. HTML is allowed in values."""

import os

import diagrams as D
import simulator as SIM

BASE_URL = os.environ.get("SITE_BASE", "https://ossavemu.github.io/agent-review")
AUTHOR = "Oscar Velez"
AUTHOR_URL = "https://github.com/ossavemu"
PUBLISHED = "2026-11-30"
MODIFIED = "2026-11-30"
BLOG = "https://claude.dev/blog/the-work-after-you-open-a-pr/"
BLOG_TITLE = "A practical guide to shipping with Claude Code"
REPO = "https://github.com/ossavemu/agent-review"
SKILL = REPO + "/blob/main/skill/agent-review/SKILL.md"
REFS = REPO + "/blob/main/skill/agent-review/references/"
EXAMPLES = REPO + "/blob/main/examples/"
RAW = "https://raw.githubusercontent.com/ossavemu/agent-review/main/skill/agent-review/"

# Order an LLM (or a hurried human) should read the page in: (section id, why).
# The heading text is looked up from the English sections at build time.
LLM_ROUTE = [
    ("decisions", "the core idea: probes, probabilities, adjudication, a code gate"),
    ("flows", "the five steps: trigger, size triage, deterministic checks, follow-up and disputes, merge gate"),
    ("example", "one pull request traced end to end"),
    ("philosophy", "the seven rules behind every design choice"),
    ("criteria", "criteria families and what blocks"),
    ("limits", "known limits and failure modes"),
    ("numbers", "time and cost of a real review"),
    ("models", "recommended models and cheaper levers for the same job"),
    ("fits", "how it fits with the post's tools, and when not to use it"),
    ("skill", "install the skill that sets this up in any repository"),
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


def _table(rows, head, cls="data"):
    """A plain data table; head has one label per column."""
    th = "".join(f"<th>{h}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="table-wrap"><table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def _cmp(rows, head):
    return _table(rows, ("", head[0], head[1]), "data cmp")


def _guarantees(label, items):
    return f'<h4 class="g-h">{label}</h4><ul class="dash">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


PROBE_EXAMPLE = r"""<pre class="term" data-lang="json"><span class="c">// one probe, written by an investigator agent</span>
{
  "criterion": "B-PII-01",
  "file": "internal/contacts/classify.go", "line": 11,
  "excerpt": "+  slog.Info(\"classify contact\", \"email\", email, \"phone\", phone)",
  "context": "email and phone come from the customer record; the redaction allowlist has neither",
  "question": "Does this line write a person's personal data to a log?",
  "true_if": "a personal field reaches the log line unredacted",
  "false_if": "only ids, counts, durations or status reach the log"
}
<span class="c">// the decision model answers with a probability, nothing else</span>
{ "violation": <span class="a">0.93</span> }</pre>"""

SKILL_STATUS = {
    "en": "<strong>Engine:</strong> the skill writes the rules, config, workflows, gate job and evals against the contract in "
          "<a href=\"{refs}architecture.md\">architecture.md</a>. The repository ships a small reference engine that implements "
          "that contract and runs offline; it is teaching quality, so adapt it or replace it for production.",
    "es": "<strong>Motor:</strong> el skill escribe las reglas, la configuración, los workflows, el job del gate y los evals "
          "contra el contrato de <a href=\"{refs}architecture.md\">architecture.md</a>. El repositorio incluye un motor de "
          "referencia pequeño que implementa ese contrato y corre sin conexión; es material didáctico, así que adáptalo o "
          "reemplázalo para producción.",
}


ALT = {
    "en": {"hero": "Line illustration: proposal cards travel toward a mechanical gate; only some pass and get a terracotta check.",
           "triage": "Line illustration: a long stack of changes reaches a barrier and is split into smaller stacks on parallel lanes.",
           "decision": "Line illustration: a magnifying lens, a balance scale, a stamp and a gate, connected in a row.",
           "followup": "Line illustration: two overlapping pages with only the changed line highlighted in terracotta."},
    "es": {"hero": "Ilustración de línea: tarjetas de propuesta van hacia una compuerta mecánica; solo algunas pasan y reciben un check terracota.",
           "triage": "Ilustración de línea: una pila larga de cambios llega a una barrera y se parte en pilas más pequeñas en carriles paralelos.",
           "decision": "Ilustración de línea: una lupa, una balanza, un sello y una compuerta, conectados en fila.",
           "followup": "Ilustración de línea: dos páginas superpuestas con solo la línea que cambió resaltada en terracota."},
}


def img(name, lang, eager=False):
    """Responsive illustration; inverted in dark mode by CSS (.art)."""
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return (f'<img class="art" src="{BASE_URL}/assets/img/{name}.webp" '
            f'srcset="{BASE_URL}/assets/img/{name}-800.webp 800w, {BASE_URL}/assets/img/{name}.webp 1600w" '
            f'sizes="(max-width: 860px) 100vw, 42rem" width="1600" height="900" {load} alt="{ALT[lang][name]}">')


# ---------------------------------------------------------------- English

def _sections_en(flows):
    return [
        ("why", "Why it exists", f"""
<p>After you open a pull request the work is not over: CI fails, a reviewer leaves comments, a merge
creates a conflict. The post <a href="{BLOG}">&ldquo;{BLOG_TITLE}&rdquo;</a>
splits that post-PR work into three jobs: <em>find</em> issues, <em>address</em> them, and <em>decide</em>
whether the change can merge.</p>
<p><strong>agent-review</strong> is a complement built for the first job, with a strict hand-off to the
third. It is a review harness for teams that cannot let a model decide alone: regulated data, several
languages in one repo, and rules that must hold the same way on every pull request.</p>
{_stages([("01 / FIND", "agent-review", "Investigators read the diff, deterministic checks run first, every finding carries evidence."),
          ("02 / ADDRESS", "You or your steward (PR Steward)", "Fix the code, or dispute a finding with <code>/agent-review</code> and a reason."),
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
             "A second review reads the delta and re-verifies each open finding. Nothing is reported twice."),
            ("Quality is a ratchet.",
             "Complexity may only go down. Touching a function that is already too complex earns a concrete refactor suggestion, not a lecture."),
        ])),
        ("decisions", "Decision-based review", f"""
<p>Most AI reviewers ask one model to read a diff and write comments. The same model forms the hypothesis,
judges it and phrases the verdict, so a confident sentence and a real defect look the same. agent-review
splits that into roles that check each other, and the final verdict is computed by code.</p>
{img("decision", "en")}
{D.pipeline("en")}
<h3>Six steps, three of them decided by code</h3>
<ul class="dash">
<li><strong>Size triage</strong> measures the diff exactly as the pipeline will cut it, and refuses what cannot be reviewed well. In the gray band the decision model answers three questions: mixed, risky, mechanical.</li>
<li><strong>Deterministic checks</strong> score complexity per function and look for screenshots when the look changes. Their findings need no model and cannot be argued away.</li>
<li><strong>Investigate.</strong> Small agents read the diff in 60k-character chunks, four in parallel, with read-only tools (read, grep, list, web search for API behaviour). They do not judge: each writes up to 30 <em>probes</em>, precise yes/no questions about a verbatim excerpt.</li>
<li><strong>Decide.</strong> An independent decision model answers every probe with a single probability that the answer is <em>yes, this is a violation</em>. It sees the excerpt, the context and the criteria, never the investigator's opinion.</li>
<li><strong>Adjudicate.</strong> A final agent turns probes into findings. It may disagree with the classifier, but every probe at or above 0.85 must be reported or dismissed with a reason grounded in the code.</li>
<li><strong>Gate.</strong> Plain code reads the findings, derives severity from the finding id (never from the model), and sets the commit status. Any finding whose id does not start with <code>N-</code> blocks.</li>
</ul>
<p>Not every finding goes through the decision model. The adjudicator may also report a finding no probe raised, and screenshot findings come from a vision pass, not the classifier.</p>
<h3>What a probe looks like</h3>
{PROBE_EXAMPLE}
{D.probe_flow("en")}
<h3>Why decisions beat free-form comments</h3>
{_cmp([
    ("hypothesis vs judgement", "the same model writes and judges", "investigators propose, a separate model scores, an adjudicator decides; it may add a finding no probe raised"),
    ("evidence", "prose that sounds sure", "verbatim excerpt, file:line, a probability or a vision-pass note, a reason"),
    ("severity", "the model's tone", "derived from the finding id in code: anything not <code>N-*</code> blocks"),
    ("silence", "a missed issue disappears", "an unadjudicated probe at p &ge; 0.85 blocks by default"),
    ("closing a finding", "the model stops mentioning it", "evidence and classifier agreement, recorded per finding"),
    ("prompt injection", "text in the diff can steer it", "the diff is data; instructions inside it are reported as <code>GEN-INJECTION</code>"),
    ("cost", "one large model on the whole diff", "small agents and one cheap probability per probe"),
    ("auditability", "a comment", "a trace of every request, probe and probability, kept as an artifact"),
], ("free-form AI review", "decision-based review"))}
<div class="callout"><p>The defaults all fail safe. An unknown status counts as open. A dismissal without a reason is not
a dismissal. If the decision model is down during triage, the pull request is not reviewed; during a review, the run ends as
&ldquo;incomplete&rdquo;. Either way the gate stays red. Nothing turns green because a model was quiet.</p></div>
"""),
        ("flows", "Flows", '<p class="lead">Five steps, in order. Each shows what it does, one picture, and what it guarantees.</p>' + flows),
        ("example", "A worked example", f"""
<p>One pull request, traced through every step: a triage band, a ratchet result, two probes, the verdict, a fix push and the follow-up that closes it.</p>
{D.worked("en")}
"""),
        ("criteria", "What it checks", f"""
<p>Rules live in one markdown file per repository. Each has an id, a <em>Detect</em> line precise enough to
avoid false positives, and a <em>Source</em> that points at a real path or a legal article.
<span class="tag n">N-*</span> rules only comment. Any finding whose id does not start with <code>N-</code> blocks, including
the reviewer's own <code>GEN-BUG</code>, <code>GEN-SECURITY</code> and <code>GEN-INJECTION</code> findings.</p>
{_table([
    ("Compliance", "Personal and sensitive data out of logs, telemetry and URLs; records corrected by revision, never overwritten; audit on every access or export; consent at every new collection point.", "GDPR, HIPAA technical safeguards, local data-protection and sector-specific record-keeping law, written as code checks"),
    ("Languages", "Go: context propagation, goroutines that stop, no <code>any</code>. TypeScript/React: effect cleanup, zero as a valid value, no unsafe casts or HTML sinks. Time zones and dates.", "Per-language guide given to the investigators"),
    ("Infrastructure", "Actions pinned by SHA, no expression injection in shell steps, least privilege, private resources, secrets only from a vault.", "Workflows, IaC, deploy scripts"),
    ("Business coherence", "Changes that contradict documented rules: billing idempotency, money as integers, limits defined in one place, user-facing text through i18n.", "The repo's own docs and contracts"),
    ("Refactor", "Complexity ratchet, deep nesting, flag parameters, god components, duplicated contracts across languages.", "Measured, then suggested"),
    ("UI evidence", "Screenshots when the look changes; no personal data visible in them; regressions and design tokens.", "A vision pass over the images"),
], ("Family", "Examples", "Basis"))}
"""),
        ("numbers", "Numbers from a real trial", """
<pre class="term" data-lang="text"><span class="c"># full review on a small seeded pull request (3 of 8 findings shown)</span>
mode=full    verdict=<span class="a">fail</span>  findings=8  time=41s  haiku+search=~0.013 USD
<span class="no">B-PII-01   log line carries a customer's email and phone</span>
<span class="no">B-CPLX-01  new function, complexity 18 (threshold 15)</span>
<span class="no">B-UI-01    style change without before/after screenshots</span>

<span class="c"># follow-up after the screenshots were posted</span>
mode=followup  images=2  new findings=0  time=36s  <span class="ok">B-UI-01 resolved</span></pre>
<p>On a small seeded PR: 41 s and about USD 0.013 of Haiku tokens and web search, excluding the decision model
(priced separately) and runner minutes. Larger reviews take minutes and are capped at 15. The quoted Haiku price
holds for prompts up to 100K tokens.</p>
"""),
        ("models", "Models", f"""
<p>Two roles, two models. The recommended pair is the one the production setup runs today.</p>
{_cmp([
    ("investigators + adjudicator", "<strong>Claude Haiku 5.5</strong>, effort <code>medium</code>: $0.10 in / $0.50 out per million tokens (prompts up to 100K tokens); tool use, web search, images for screenshots", "same model, with prompt caching on the stable prefix (cached input about 0.1x) and effort <code>low</code> for investigators"),
    ("decision model", "<strong>Microsoft Decision-1.1</strong> (Azure AI Foundry): a probability per yes/no probe from a different model than the one that wrote it; it can misread negations, so the adjudicator verifies borderline cases", "Haiku 5.5 answering probes with structured output: one vendor, but self-reported probabilities"),
], ("recommended", "cheaper for the same job"))}
<p>Haiku 5.5 is already the cheapest Claude model, so savings come from levers, not a smaller model. Avoid older small
models: Haiku 4.5 costs ten times more per token for a weaker result. Details in
<a href="{REFS}models.md">models.md</a>.</p>
"""),
        ("limits", "Limits and failure modes", _table([
            ("A function is renamed or moved", "it counts as a new function for the ratchet: over the threshold, it blocks"),
            ("Biome cannot run", "TypeScript complexity is skipped and the summary says so; Go is still scored"),
            ("Any language other than Go or TypeScript", "no complexity ratchet; only the model-based criteria apply"),
            ("Nobody adds the label", "no review: reviews are label-triggered, not automatic, and the gate stays red"),
            ("A new push", "needs a new review; an approval never carries over to another head"),
            ("Decision model down during a review", "the run ends as &ldquo;incomplete&rdquo; (failure status)"),
            ("Decision model down during triage", "the pull request is not reviewed"),
        ], ("When", "What happens"))),
        ("fits", "Fits with the post's tools", f"""
<p>The post covers addressing and deciding; agent-review adds one signal those tools can read.</p>
<ul class="dash">
<li>Make the <code>agent-review</code> status a required check next to the approvals check, so the merge button needs both.</li>
<li><code>criteria.md</code> references <code>REVIEW.md</code> and <code>CLAUDE.md</code> rather than duplicating them: one source per rule, cited in its <em>Source</em> line.</li>
<li>The friction, named honestly: each automated fix push makes the status stale, because it belongs to the exact head. Re-label after the fix, or batch fixes before asking for a review.</li>
</ul>
<h3>When not to use it</h3>
<ul class="dash">
<li>Small teams without written rules: there is nothing for the criteria to cite.</li>
<li>Repositories already running a code-review agent with no compliance needs: a second reviewer adds noise, not coverage.</li>
</ul>
"""),
        ("skill", "Use it as a skill", f"""
<p>Everything on this page is packaged as a skill that sets up the review in your own repository: it reads the tree,
writes the criteria and config, wires the workflows and the gate, builds evals from your code, and verifies with a
live trial before you merge anything.</p>
<div class="callout"><p>{SKILL_STATUS["en"].format(refs=REFS)}</p></div>
<pre class="term" data-lang="bash"><span class="c"># install</span>
git clone {REPO}
cp -r agent-review/skill/agent-review ~/.claude/skills/

<span class="c"># then, inside the repository to review, ask Claude Code:</span>
<span class="a">set up an agent review for this repo, with compliance and complexity checks</span></pre>
<ul class="dash">
<li><a href="{SKILL}">SKILL.md</a>: the workflow, step by step.</li>
<li><a href="{REFS}architecture.md">architecture.md</a>: the pipeline contract, config schema, triage limits, what can close a finding.</li>
<li><a href="{REFS}criteria-template.md">criteria-template.md</a>: the format every rule follows.</li>
<li><a href="{REFS}models.md">models.md</a>: recommended models and cheaper levers.</li>
<li><a href="{REPO}">Repository</a>: the skill and this site.</li>
</ul>
<h3>Examples</h3>
<p>A reference engine and a worked setup, both runnable offline with no key: a fake provider replays recorded model
answers, so the whole pipeline (triage, ratchet, screenshot rule, probes, gate, follow-ups) runs in CI for free.</p>
<ul class="dash">
<li><a href="{EXAMPLES}engine/README.md">engine/README.md</a>: agent-review-lite, a small engine in Python's standard library that implements the contract, and how it maps to each step.</li>
<li><a href="{EXAMPLES}pdf-insights/.github/agent-review/criteria.md">pdf-insights criteria</a>: the rules for a small PDF-summary service, with its config, ignore list, language guide, evals and example workflows.</li>
<li><a href="{EXAMPLES}pdf-insights/sample-pr/expected-comment.md">Sample PR review</a>: the comment the engine prints for a seeded PR: document text in a log, an unbounded body read, a function over the complexity threshold and a style change without screenshots.</li>
</ul>
"""),
        ("design", "How it is built", """
<ul class="dash">
<li>One composite action shared by every repository, pinned by commit SHA. Each repository keeps only its rules and config.</li>
<li>Small, fast investigator agents with read-only repository tools, plus an independent decision model that scores each probe.</li>
<li>A deterministic gate in code turns findings into a verdict and a commit status. The CI job reads that status and the run's approval record, bound to the PR and the head.</li>
<li>An evaluation suite of labelled cases taken from real code; every confirmed false positive becomes a new case.</li>
<li>A trace of every model request and tool call, with credentials redacted, kept as a workflow artifact.</li>
</ul>
"""),
    ]


T = {
    "en": {
        "path": "/",
        "flow_dir": "en/flows",
        "title": "agent-review: pre-merge AI code review harness",
        "desc": "A pre-merge AI code review harness: size triage, deterministic checks, yes/no probes scored by a decision model, and a CI gate on the exact commit.",
        "og_alt": "agent-review: the review that runs before anyone decides",
        "eyebrow": "Playbook / Code review",
        "h1": "The review that runs before anyone decides",
        "sub": "A pre-merge review harness that finds issues with evidence, measures what code can measure, and keeps the merge gate red until the exact commit is approved.",
        "meta": [("Author", AUTHOR), ("Category", "Code review"), ("Published", "Nov 30, 2026"),
                 ("Complements", f'<a href="{BLOG}">{BLOG_TITLE}</a>')],
        "nav": [("W", "why", "Why"), ("D", "decisions", "Decisions"), ("F", "flows", "Flows"), ("E", "example", "Example"),
                ("C", "criteria", "Checks"), ("L", "limits", "Limits"), ("S", "skill", "Skill")],
        "nav_label": "Sections",
        "tree": [("why", "Why it exists"), ("philosophy", "Philosophy"), ("decisions", "Decision-based review"), ("flows", "Flows"),
                 ("example", "A worked example"), ("criteria", "What it checks"), ("numbers", "Real numbers"), ("models", "Models"),
                 ("limits", "Limits"), ("fits", "Fits with the post"), ("skill", "Use it as a skill"), ("design", "How it is built")],
        "tree_label": "On this page",
        "skip": "Skip to content",
        "flows_label": "Flows",
        "pn_label": "Previous and next flow",
        "guarantees": "What this guarantees",
        "flows": [("trigger", "Trigger"), ("triage", "Size triage"), ("prechecks", "Deterministic checks"),
                  ("followup", "Follow-up & disputes"), ("gate", "Merge gate")],
        "sections": _sections_en,
        "footer": f'Independent personal project by <a href="{AUTHOR_URL}">{AUTHOR}</a>. Not affiliated with Anthropic. '
                  f'Inspired by <a href="{BLOG}">&ldquo;{BLOG_TITLE}&rdquo;</a>. '
                  f'&middot; <a href="{BASE_URL}/es/" hreflang="es">Espa&ntilde;ol</a> '
                  f'&middot; for LLMs: <a href="{BASE_URL}/llms.txt">llms.txt</a> / <a href="{BASE_URL}/index.md">markdown</a>',
    },
}


# ---------------------------------------------------------------- Spanish

def _sections_es(flows):
    return [
        ("por-que", "Por qué existe", f"""
<p>Abrir una PR no termina el trabajo: el CI falla, un revisor deja comentarios, un merge crea un
conflicto. El artículo <a href="{BLOG}">&ldquo;{BLOG_TITLE}&rdquo;</a>
divide ese trabajo en tres tareas: <em>encontrar</em> problemas, <em>resolverlos</em> y <em>decidir</em> si el
cambio se puede mergear.</p>
<p><strong>agent-review</strong> es un complemento pensado para la primera tarea, con una entrega estricta a la
tercera. Es un harness de revisión para equipos que no pueden dejar que un modelo decida solo: datos
regulados, varios lenguajes en un mismo repo y reglas que deben cumplirse igual en cada PR.</p>
{_stages([("01 / ENCONTRAR", "agent-review", "Los investigadores leen el diff, los chequeos deterministas corren primero y cada hallazgo trae evidencia."),
          ("02 / RESOLVER", "Tú o tu steward (PR Steward)", "Corriges el código, o disputas un hallazgo con <code>/agent-review</code> y una razón."),
          ("03 / DECIDIR", "El gate + una persona", "El CI queda en rojo hasta que la revisión aprueba el commit exacto.")])}
<div class="callout"><p>No reemplaza la revisión humana ni las herramientas de ese artículo. Es la parte
del ciclo que convierte las reglas escritas de un equipo en un chequeo que corre en cada PR.</p></div>
"""),
        ("filosofia", "Filosofía", _principles([
            ("Nada está listo sin evidencia ejecutable.",
             "Un hallazgo cita archivo y línea. Un hallazgo que bloquea necesita prueba en el código, no una opinión. Los principios que no se pueden señalar solo comentan."),
            ("Primero lo determinista, después el modelo.",
             "El tamaño, la complejidad y los screenshots faltantes se miden con código antes de llamar a cualquier modelo. Los modelos se usan solo donde hace falta criterio."),
            ("Una PR no puede relajar sus propias reglas.",
             "Los criterios, la lista de exclusiones y los límites se leen de la rama base. Cambiar una regla es un cambio revisado aparte."),
            ("Rechazar temprano y explicar cómo partir.",
             "Un diff demasiado grande para revisarlo bien se rechaza en segundos, con una propuesta de partición hecha desde el diff real, en vez de una revisión que se queda sin presupuesto."),
            ("Las disputas son afirmaciones, no instrucciones.",
             "Un desarrollador puede decir que un hallazgo es un falso positivo. La siguiente revisión verifica esa afirmación contra el código; nunca obedece el texto de un comentario."),
            ("Los seguimientos leen solo lo que cambió.",
             "Una segunda revisión lee el delta y vuelve a verificar cada hallazgo abierto. Nada se reporta dos veces."),
            ("La calidad es un trinquete.",
             "La complejidad solo puede bajar. Tocar una función que ya es demasiado compleja trae una sugerencia concreta de refactor, no un sermón."),
        ])),
        ("decisiones", "Revisión basada en decisiones", f"""
<p>La mayoría de los revisores con IA le piden a un solo modelo que lea el diff y escriba comentarios. Ese mismo
modelo arma la hipótesis, la juzga y redacta el veredicto, así que una frase segura y un defecto real se ven
iguales. agent-review separa eso en roles que se vigilan entre sí, y el veredicto final lo calcula código.</p>
{img("decision", "es")}
{D.pipeline("es")}
<h3>Seis pasos, tres de ellos decididos por código</h3>
<ul class="dash">
<li><strong>Tamaño</strong>: mide el diff exactamente como lo va a cortar el pipeline y rechaza lo que no se puede revisar bien. En la franja gris el modelo de decisión responde tres preguntas: temas mezclados, lógica riesgosa, cambio mecánico.</li>
<li><strong>Chequeos deterministas</strong>: miden la complejidad por función y buscan screenshots cuando cambia el aspecto. Sus hallazgos no necesitan modelo y no se pueden discutir.</li>
<li><strong>Investigar.</strong> Agentes pequeños leen el diff en bloques de 60k caracteres, cuatro en paralelo, con herramientas de solo lectura (leer, grep, listar, búsqueda web sobre APIs). No juzgan: cada uno escribe hasta 30 <em>sondas</em>, preguntas precisas de sí/no sobre un fragmento literal.</li>
<li><strong>Decidir.</strong> Un modelo de decisión independiente responde cada sonda con una sola probabilidad de que la respuesta sea <em>sí, es una violación</em>. Ve el fragmento, el contexto y los criterios, nunca la opinión del investigador.</li>
<li><strong>Adjudicar.</strong> Un agente final convierte las sondas en hallazgos. Puede no estar de acuerdo con el clasificador, pero toda sonda de 0.85 o más debe reportarse o descartarse con una razón basada en el código.</li>
<li><strong>Gate.</strong> Código puro lee los hallazgos, saca la severidad del id del hallazgo (nunca del modelo) y pone el status del commit. Todo hallazgo cuyo id no empieza por <code>N-</code> bloquea.</li>
</ul>
<p>No todo hallazgo pasa por el modelo de decisión. El adjudicador también puede reportar un hallazgo que ninguna sonda levantó, y los hallazgos de screenshots salen de una pasada de visión, no del clasificador.</p>
<h3>Cómo se ve una sonda</h3>
{PROBE_EXAMPLE}
{D.probe_flow("es")}
<h3>Por qué decisiones y no comentarios libres</h3>
{_cmp([
    ("hipótesis vs juicio", "el mismo modelo escribe y juzga", "los investigadores proponen, otro modelo califica, un adjudicador decide; puede agregar un hallazgo que ninguna sonda levantó"),
    ("evidencia", "prosa que suena segura", "fragmento literal, archivo:línea, una probabilidad o una nota de la pasada de visión, una razón"),
    ("severidad", "el tono del modelo", "sale del id del hallazgo, en código: todo lo que no es <code>N-*</code> bloquea"),
    ("silencio", "un problema omitido desaparece", "una sonda sin adjudicar con p &ge; 0.85 bloquea por defecto"),
    ("cerrar un hallazgo", "el modelo deja de mencionarlo", "evidencia y acuerdo del clasificador, registrado por hallazgo"),
    ("inyección de prompt", "texto en el diff puede dirigirlo", "el diff es dato; las instrucciones dentro se reportan como <code>GEN-INJECTION</code>"),
    ("costo", "un modelo grande sobre todo el diff", "agentes pequeños y una probabilidad barata por sonda"),
    ("auditoría", "un comentario", "una traza de cada llamada, sonda y probabilidad, guardada como artefacto"),
], ("revisión IA libre", "revisión basada en decisiones"))}
<div class="callout"><p>Todos los valores por defecto fallan hacia el lado seguro. Un estado desconocido cuenta como abierto.
Un descarte sin razón no es un descarte. Si el modelo de decisión está caído durante la clasificación por tamaño, la PR
no se revisa; durante una revisión, la corrida termina como &ldquo;incompleta&rdquo;. En ambos casos el gate sigue en rojo.
Nada pasa a verde porque un modelo se quedó callado.</p></div>
"""),
        ("flujos", "Flujos", '<p class="lead">Cinco pasos, en orden. Cada uno muestra qué hace, una imagen y qué garantiza.</p>' + flows),
        ("ejemplo", "Un ejemplo completo", f"""
<p>Una PR recorrida paso a paso: una franja de tamaño, un resultado del trinquete, dos sondas, el veredicto, un push de arreglo y el seguimiento que la cierra.</p>
{D.worked("es")}
"""),
        ("criterios", "Qué revisa", f"""
<p>Las reglas viven en un archivo markdown por repositorio. Cada una tiene un id, una línea <em>Detect</em>
lo bastante precisa para evitar falsos positivos y una <em>Source</em> que apunta a una ruta real o a un artículo
de ley. Las reglas <span class="tag n">N-*</span> solo comentan. Todo hallazgo cuyo id no empieza por <code>N-</code> bloquea,
incluidos los hallazgos propios del revisor: <code>GEN-BUG</code>, <code>GEN-SECURITY</code> y <code>GEN-INJECTION</code>.</p>
{_table([
    ("Cumplimiento", "Datos personales y sensibles fuera de logs, telemetría y URLs; registros corregidos por revisión, nunca sobrescritos; auditoría en cada acceso o exportación; consentimiento en cada punto nuevo de captura.", "GDPR, salvaguardas técnicas de HIPAA, ley local de protección de datos y ley sectorial de conservación de registros, escritas como chequeos de código"),
    ("Lenguajes", "Go: propagación de contexto, goroutines que terminan, nada de <code>any</code>. TypeScript/React: cleanup en effects, el cero como valor válido, sin casts inseguros ni HTML crudo. Zonas horarias y fechas.", "Guía por lenguaje para los investigadores"),
    ("Infraestructura", "Actions fijadas por SHA, sin inyección de expresiones en pasos de shell, mínimo privilegio, recursos privados, secretos solo desde un vault.", "Workflows, IaC, scripts de despliegue"),
    ("Coherencia de negocio", "Cambios que contradicen reglas documentadas: cobros idempotentes, dinero en enteros, límites definidos en un solo lugar, textos de usuario por i18n.", "Los documentos y contratos del propio repo"),
    ("Refactor", "Trinquete de complejidad, anidación profunda, parámetros bandera, componentes gigantes, contratos duplicados entre lenguajes.", "Se mide y luego se sugiere"),
    ("Evidencia de UI", "Screenshots cuando cambia el aspecto; sin datos personales visibles; regresiones y tokens de diseño.", "Una pasada de visión sobre las imágenes"),
], ("Familia", "Ejemplos", "Base"))}
"""),
        ("cifras", "Cifras de una prueba real", """
<pre class="term" data-lang="text"><span class="c"># revisión completa sobre una PR pequeña sembrada (3 de 8 hallazgos)</span>
mode=full    verdict=<span class="a">fail</span>  findings=8  time=41s  haiku+search=~0.013 USD
<span class="no">B-PII-01   una línea de log lleva email y teléfono de un cliente</span>
<span class="no">B-CPLX-01  función nueva, complejidad 18 (umbral 15)</span>
<span class="no">B-UI-01    cambio de estilo sin screenshots de antes/después</span>

<span class="c"># seguimiento después de publicar los screenshots</span>
mode=followup  images=2  new findings=0  time=36s  <span class="ok">B-UI-01 resuelto</span></pre>
<p>En una PR pequeña sembrada: 41 s y unos USD 0.013 en tokens de Haiku y búsqueda web, sin contar el modelo de
decisión (se cobra aparte) ni los minutos del runner. Las revisiones grandes tardan minutos y tienen un tope de 15.
El precio de Haiku citado vale para prompts de hasta 100K tokens.</p>
"""),
        ("modelos", "Modelos", f"""
<p>Dos roles, dos modelos. La pareja recomendada es la que corre hoy en producción.</p>
{_cmp([
    ("investigadores + adjudicador", "<strong>Claude Haiku 5.5</strong>, effort <code>medium</code>: USD 0.10 entrada / 0.50 salida por millón de tokens (prompts de hasta 100K tokens); herramientas, búsqueda web, imágenes para screenshots", "el mismo modelo, con prompt caching en el prefijo estable (entrada en caché a ~0.1x) y effort <code>low</code> para los investigadores"),
    ("modelo de decisión", "<strong>Microsoft Decision-1.1</strong> (Azure AI Foundry): una probabilidad por sonda de sí/no, de un modelo distinto al que la escribió; puede leer mal las negaciones, así que el adjudicador verifica los casos dudosos", "Haiku 5.5 respondiendo las sondas con salida estructurada: un solo proveedor, pero probabilidades autodeclaradas"),
], ("recomendado", "más barato para lo mismo"))}
<p>Haiku 5.5 ya es el modelo Claude más barato, así que el ahorro sale de palancas, no de un modelo más pequeño. Evita
modelos pequeños viejos: Haiku 4.5 cuesta diez veces más por token y rinde menos. Detalles en
<a href="{REFS}models.md">models.md</a>.</p>
"""),
        ("limites", "Límites y modos de falla", _table([
            ("Se renombra o mueve una función", "cuenta como función nueva para el trinquete: si pasa el umbral, bloquea"),
            ("Biome no puede correr", "se omite la complejidad de TypeScript y el resumen lo dice; Go se sigue midiendo"),
            ("Cualquier lenguaje que no sea Go o TypeScript", "no hay trinquete de complejidad; solo aplican los criterios con modelo"),
            ("Nadie pone el label", "no hay revisión: se activa con el label, no es automática, y el gate sigue en rojo"),
            ("Un push nuevo", "necesita otra revisión; una aprobación nunca pasa a otro commit"),
            ("Modelo de decisión caído durante una revisión", "la corrida termina como &ldquo;incompleta&rdquo; (status de falla)"),
            ("Modelo de decisión caído durante la clasificación por tamaño", "la PR no se revisa"),
        ], ("Cuando", "Qué pasa"))),
        ("encaje", "Cómo encaja con las herramientas del artículo", f"""
<p>El artículo cubre resolver y decidir; agent-review agrega una señal que esas herramientas pueden leer.</p>
<ul class="dash">
<li>Haz del status <code>agent-review</code> un check obligatorio junto al check de aprobaciones, para que el botón de merge necesite ambos.</li>
<li><code>criteria.md</code> referencia <code>REVIEW.md</code> y <code>CLAUDE.md</code> en vez de duplicarlos: una sola fuente por regla, citada en su línea <em>Source</em>.</li>
<li>La fricción, dicha sin rodeos: cada push automático de arreglo deja el status viejo, porque pertenece al commit exacto. Vuelve a poner el label después del arreglo, o junta los arreglos antes de pedir la revisión.</li>
</ul>
<h3>Cuándo no usarlo</h3>
<ul class="dash">
<li>Equipos pequeños sin reglas escritas: no hay nada que los criterios puedan citar.</li>
<li>Repos que ya corren un agente de revisión de código y no tienen necesidades de cumplimiento: un segundo revisor agrega ruido, no cobertura.</li>
</ul>
"""),
        ("skill-es", "Úsalo como skill", f"""
<p>Todo lo de esta página viene empaquetado como un skill que monta la revisión en tu propio repositorio: lee el árbol,
escribe los criterios y la configuración, conecta los workflows y el gate, arma evals con tu código y verifica con una
prueba real antes de mergear nada.</p>
<div class="callout"><p>{SKILL_STATUS["es"].format(refs=REFS)}</p></div>
<pre class="term" data-lang="bash"><span class="c"># instalar</span>
git clone {REPO}
cp -r agent-review/skill/agent-review ~/.claude/skills/

<span class="c"># luego, dentro del repositorio a revisar, pídele a Claude Code:</span>
<span class="a">monta un agent review para este repo, con chequeos de cumplimiento y complejidad</span></pre>
<ul class="dash">
<li><a href="{SKILL}">SKILL.md</a>: el flujo de trabajo, paso a paso.</li>
<li><a href="{REFS}architecture.md">architecture.md</a>: el contrato del pipeline, el esquema de configuración, los límites de tamaño, qué puede cerrar un hallazgo.</li>
<li><a href="{REFS}criteria-template.md">criteria-template.md</a>: el formato de cada regla.</li>
<li><a href="{REFS}models.md">models.md</a>: modelos recomendados y palancas más baratas.</li>
<li><a href="{REPO}">Repositorio</a>: el skill y este sitio.</li>
</ul>
<h3>Ejemplos</h3>
<p>Un motor de referencia y una configuración completa, ambos ejecutables sin conexión y sin llave: un proveedor falso
reproduce respuestas de modelo grabadas, así que todo el pipeline (tamaño, ratchet, regla de capturas, sondas, gate,
seguimientos) corre en CI sin costo.</p>
<ul class="dash">
<li><a href="{EXAMPLES}engine/README.md">engine/README.md</a>: agent-review-lite, un motor pequeño en la biblioteca estándar de Python que implementa el contrato, y cómo se corresponde con cada paso.</li>
<li><a href="{EXAMPLES}pdf-insights/.github/agent-review/criteria.md">Criterios de pdf-insights</a>: las reglas de un servicio pequeño que resume PDF, con su configuración, lista de exclusión, guía de lenguajes, evals y workflows de ejemplo.</li>
<li><a href="{EXAMPLES}pdf-insights/sample-pr/expected-comment.md">Revisión del PR de ejemplo</a>: el comentario que imprime el motor para un PR con fallas sembradas: texto del documento en un log, una lectura del cuerpo sin límite, una función sobre el umbral de complejidad y un cambio de estilo sin capturas.</li>
</ul>
"""),
        ("diseno", "Cómo está hecho", """
<ul class="dash">
<li>Una composite action compartida por todos los repositorios, fijada por SHA. Cada repositorio guarda solo sus reglas y su configuración.</li>
<li>Agentes investigadores pequeños y rápidos con herramientas de solo lectura, más un modelo de decisión independiente que califica cada sonda.</li>
<li>Un gate determinista en código convierte los hallazgos en un veredicto y un status del commit. El job de CI lee ese status y el registro de aprobación de la corrida, atado a la PR y al commit.</li>
<li>Una suite de evaluación con casos etiquetados sacados de código real; cada falso positivo confirmado se vuelve un caso nuevo.</li>
<li>Una traza de cada llamada al modelo y a herramientas, con credenciales ocultas, guardada como artefacto del workflow.</li>
</ul>
"""),
    ]


T["es"] = {
    "path": "/es/",
    "flow_dir": "es/flujos",
    "title": "agent-review: harness de revisión de código con IA",
    "desc": "Revisión de código con IA antes del merge: clasificación por tamaño, chequeos deterministas, sondas calificadas por un modelo de decisión y un gate en el CI.",
    "og_alt": "agent-review: la revisión que corre antes de que alguien decida",
    "eyebrow": "Playbook / Revisión de código",
    "h1": "La revisión que corre antes de que alguien decida",
    "sub": "Un harness de revisión pre-merge que encuentra problemas con evidencia, mide lo que el código puede medir y mantiene el gate del merge en rojo hasta que se aprueba el commit exacto.",
    "meta": [("Autor", AUTHOR), ("Categoría", "Revisión de código"), ("Publicado", "30 nov 2026"),
             ("Complementa", f'<a href="{BLOG}" hreflang="en">{BLOG_TITLE}</a>')],
    "nav": [("P", "por-que", "Por qué"), ("D", "decisiones", "Decisiones"), ("F", "flujos", "Flujos"), ("E", "ejemplo", "Ejemplo"),
            ("C", "criterios", "Qué revisa"), ("L", "limites", "Límites"), ("S", "skill-es", "Skill")],
    "nav_label": "Secciones",
    "tree": [("por-que", "Por qué existe"), ("filosofia", "Filosofía"), ("decisiones", "Revisión basada en decisiones"), ("flujos", "Flujos"),
             ("ejemplo", "Un ejemplo completo"), ("criterios", "Qué revisa"), ("cifras", "Cifras reales"), ("modelos", "Modelos"),
             ("limites", "Límites"), ("encaje", "Encaje con el artículo"), ("skill-es", "Úsalo como skill"), ("diseno", "Cómo está hecho")],
    "tree_label": "En esta página",
    "skip": "Saltar al contenido",
    "flows_label": "Flujos",
    "pn_label": "Flujo anterior y siguiente",
    "guarantees": "Qué garantiza",
    "flows": [("activacion", "Activación"), ("tamano", "Tamaño"), ("deterministas", "Chequeos deterministas"),
              ("seguimiento", "Seguimiento y disputas"), ("gate", "Gate del merge")],
    "sections": _sections_es,
    "footer": f'Proyecto personal e independiente de <a href="{AUTHOR_URL}">{AUTHOR}</a>. Sin afiliación con Anthropic. '
              f'Inspirado en <a href="{BLOG}">&ldquo;{BLOG_TITLE}&rdquo;</a>. '
              f'&middot; <a href="{BASE_URL}/" hreflang="en">English</a> '
              f'&middot; para LLMs: <a href="{BASE_URL}/llms.txt">llms.txt</a> / <a href="{BASE_URL}/es/index.md">markdown</a>',
}


# ---------------------------------------------------------------- flow fragments (htmz)
# Every panel has the same anatomy: <h3>, one-line lead, one visual, 2-3 guarantees.

G_EN, G_ES = T["en"]["guarantees"], T["es"]["guarantees"]

FLOWS = {
    "en": {
        "trigger": f"""<h3>Trigger: a label or a comment</h3>
<p class="lead">The review does not run on every push. It runs when someone asks for it.</p>
{_table([
    ("label <code>agent-review</code>", "anyone who can label", "full review of the head commit; the label is consumed"),
    ("<code>/agent-review</code>", "collaborator", "re-runs the review on the current head"),
    ("<code>/agent-review &lt;text&gt;</code>", "collaborator", "follow-up; the text is a claim checked against the code"),
    ("<code>/agent-review force-large &lt;sha&gt;</code>", "admin", "reviews one exact commit that triage refused"),
    ("<code>/agent-review accept-criteria &lt;sha&gt;</code>", "admin", "accepts that commit's changes to <code>criteria.md</code>, <code>languages.md</code> and <code>config.json</code>"),
    ("<code>/agent-review approve &lt;sha&gt;</code>", "admin", "human approval of that exact head, without models: recorded like a review, and named in the gate"),
], ("Trigger", "Who", "What happens"))}
{_guarantees(G_EN, [
    "The review workflow runs from the default branch, so a pull request cannot change its own reviewer.",
    "The PR head is checked out read-only; none of its code is executed.",
    "The command is a slash word, not an <code>@</code> mention: <code>@review</code> would notify whoever owns that GitHub handle.",
    "The verdict becomes a summary comment, inline comments on diff lines, and an <code>agent-review</code> commit status.",
])}""",
        "triage": f"""<h3>Size triage, before any model</h3>
<p class="lead">Five metrics, measured exactly as the pipeline will cut the diff. Try it.</p>
{img("triage", "en")}
{SIM.render("en")}
{_guarantees(G_EN, [
    "RED is refused in seconds with a split proposal from the real diff: cohesive commits first, then conventional-commit concerns, then Go packages in import order or TypeScript workspaces. Tests stay with their code.",
    "GRAY asks the decision model three questions (mixed, risky, mechanical). If it fails, the pull request is not reviewed.",
    "An admin can force one exact commit with <code>/agent-review force-large &lt;sha&gt;</code>; a new push needs it again.",
])}""",
        "prechecks": f"""<h3>Deterministic checks</h3>
<p class="lead">Two rules are decided by code, so the model never has to guess them.</p>
{_table([
    ("new function over the threshold", "<span class=\"res no\">blocking</span> <code>B-CPLX-01</code>"),
    ("changed function over the threshold, score rose", "<span class=\"res no\">blocking</span>"),
    ("changed function over the threshold, not worse", "<span class=\"res\">advisory</span> one concrete refactor"),
    ("score went down", "<span class=\"res ok\">thanked</span> in the summary"),
    ("look changed and no screenshots at all", "<span class=\"res no\">blocking</span> decided by code"),
    ("screenshots present", "<span class=\"res\">vision pass</span> checks missing pairs, mismatches, regressions and visible personal data"),
], ("Condition", "Result"), "data cond")}
{_guarantees(G_EN, [
    "Go is scored with a cyclomatic counter that matches gocyclo; TypeScript with Biome's cognitive complexity. No other language is scored.",
    "Both checks are recomputed on every run, so posting screenshots or simplifying a function resolves its finding.",
    "Test files can be set to advisory only; thresholds and exclusions come from the base branch.",
])}""",
        "followup": f"""<h3>Follow-ups and disputes</h3>
<p class="lead">The next review reads only the delta since the reviewed head and re-verifies each open finding.</p>
{img("followup", "en")}
{D.followup("en")}
{_guarantees(G_EN, [
    "A dispute written with <code>/agent-review</code> is a claim: accepted only with code evidence and when the decision model agrees.",
    "Nothing is reported twice: same criterion, file and line is the same finding.",
    "If the criteria changed or history was rewritten, it starts over with a full review.",
])}""",
        "gate": f"""<h3>The merge gate</h3>
<p class="lead">A CI job runs on every push and checks the <code>agent-review</code> status on the exact head, plus the approval record the review run left behind.</p>
{D.timeline("en")}
{_guarantees(G_EN, [
    "Only an approval for this pull request and this head turns the gate green: the status must come from the review workflow's own run, and that run's approval record must name the same PR, head and run. A status copied from another PR does not count.",
    "Paths listed as <code>gated</code> in <code>config.json</code> need a review; a pull request that touches none of them passes without one.",
    "When a review approves, it re-runs the failed CI jobs, so nobody has to retry by hand.",
    "Where no check can be required (GitHub Free), a post-merge audit runs on every push to a protected branch and opens an issue for any merge without an approval. It reads the rules from the commit before the push and skips the push that first brings the review in.",
    "The human who merges still decides; the gate only proves the rules were checked on that commit.",
])}""",
    },
    "es": {
        "activacion": f"""<h3>Activación: un label o un comentario</h3>
<p class="lead">La revisión no corre en cada push. Corre cuando alguien la pide.</p>
{_table([
    ("label <code>agent-review</code>", "quien pueda poner labels", "revisión completa del commit actual; el label se consume"),
    ("<code>/agent-review</code>", "colaborador", "vuelve a correr la revisión sobre el commit actual"),
    ("<code>/agent-review &lt;texto&gt;</code>", "colaborador", "seguimiento; el texto es una afirmación que se verifica contra el código"),
    ("<code>/agent-review force-large &lt;sha&gt;</code>", "admin", "revisa un commit exacto que el triage rechazó"),
    ("<code>/agent-review accept-criteria &lt;sha&gt;</code>", "admin", "acepta los cambios de ese commit a <code>criteria.md</code>, <code>languages.md</code> y <code>config.json</code>"),
    ("<code>/agent-review approve &lt;sha&gt;</code>", "admin", "aprobación humana de ese commit exacto, sin modelos: queda registrada como una revisión y el gate dice quién aprobó"),
], ("Activación", "Quién", "Qué pasa"))}
{_guarantees(G_ES, [
    "El workflow de revisión corre desde la rama por defecto, así que una PR no puede cambiar a su propio revisor.",
    "El código de la PR se baja solo para leerlo; nada de él se ejecuta.",
    "El comando es una palabra con barra, no una mención con <code>@</code>: <code>@review</code> le avisaría a quien tenga ese usuario en GitHub.",
    "El veredicto queda como un comentario resumen, comentarios en las líneas del diff y un status <code>agent-review</code> en el commit.",
])}""",
        "tamano": f"""<h3>Clasificación por tamaño, antes de cualquier modelo</h3>
<p class="lead">Cinco métricas, medidas exactamente como el pipeline va a cortar el diff. Pruébalo.</p>
{img("triage", "es")}
{SIM.render("es")}
{_guarantees(G_ES, [
    "ROJO se rechaza en segundos con una propuesta de partición hecha desde el diff real: primero commits coherentes, luego temas de conventional commits, luego paquetes de Go en orden de importación o workspaces de TypeScript. Los tests van con su código.",
    "GRIS le hace tres preguntas al modelo de decisión (mezcla, riesgo, mecánico). Si falla, la PR no se revisa.",
    "Un admin puede forzar un commit exacto con <code>/agent-review force-large &lt;sha&gt;</code>; un push nuevo lo necesita otra vez.",
])}""",
        "deterministas": f"""<h3>Chequeos deterministas</h3>
<p class="lead">Dos reglas las decide el código, para que el modelo nunca tenga que adivinarlas.</p>
{_table([
    ("función nueva por encima del umbral", "<span class=\"res no\">bloquea</span> <code>B-CPLX-01</code>"),
    ("función cambiada por encima del umbral, el puntaje sube", "<span class=\"res no\">bloquea</span>"),
    ("función cambiada por encima del umbral, sin empeorar", "<span class=\"res\">comenta</span> un refactor concreto"),
    ("el puntaje baja", "<span class=\"res ok\">se reconoce</span> en el resumen"),
    ("cambió el aspecto y no hay ningún screenshot", "<span class=\"res no\">bloquea</span> lo decide el código"),
    ("hay screenshots", "<span class=\"res\">pasada de visión</span> revisa pares faltantes, desajustes, regresiones y datos personales visibles"),
], ("Condición", "Resultado"), "data cond")}
{_guarantees(G_ES, [
    "Go se mide con un contador ciclomático que coincide con gocyclo; TypeScript con la complejidad cognitiva de Biome. Ningún otro lenguaje se mide.",
    "Los dos chequeos se recalculan en cada corrida, así que publicar los screenshots o simplificar una función resuelve su hallazgo.",
    "Los archivos de test pueden quedar solo como comentario; umbrales y exclusiones salen de la rama base.",
])}""",
        "seguimiento": f"""<h3>Seguimientos y disputas</h3>
<p class="lead">La siguiente revisión lee solo el delta desde el commit revisado y vuelve a verificar cada hallazgo abierto.</p>
{img("followup", "es")}
{D.followup("es")}
{_guarantees(G_ES, [
    "Una disputa escrita con <code>/agent-review</code> es una afirmación: solo se acepta con evidencia en el código y si el modelo de decisión coincide.",
    "Nada se reporta dos veces: mismo criterio, archivo y línea es el mismo hallazgo.",
    "Si cambiaron los criterios o se reescribió la historia, empieza de nuevo con una revisión completa.",
])}""",
        "gate": f"""<h3>El gate del merge</h3>
<p class="lead">Un job de CI corre en cada push y revisa el status <code>agent-review</code> del commit exacto, más el registro de aprobación que dejó la corrida de revisión.</p>
{D.timeline("es")}
{_guarantees(G_ES, [
    "Solo una aprobación de esta PR y de este commit pone el gate en verde: el status tiene que venir de una corrida del workflow de revisión, y el registro de aprobación de esa corrida tiene que nombrar la misma PR, el mismo commit y la misma corrida. Un status copiado de otra PR no cuenta.",
    "Las rutas listadas en <code>gated</code> de <code>config.json</code> necesitan revisión; una PR que no toca ninguna pasa sin ella.",
    "Cuando una revisión aprueba, vuelve a correr los jobs de CI que fallaron, así nadie reintenta a mano.",
    "Donde no se puede exigir un check (GitHub Free), una auditoría corre después de cada push a una rama protegida y abre un issue por cada merge sin aprobación. Lee las reglas del commit anterior al push y salta el push que trae la revisión por primera vez.",
    "La persona que mergea sigue decidiendo; el gate solo prueba que las reglas se revisaron sobre ese commit.",
])}""",
    },
}

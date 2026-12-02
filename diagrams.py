"""Visual components in plain HTML and CSS, one function per component.

They replace the old inline SVG diagrams: the markup reflows (a row on wide
screens, a stack on phones), the text stays real text, and every component
has a visible <figcaption>. Styles live in assets/site.css (.viz, .rail,
.hands, .outcomes, .timeline). md.py turns each <figure class="viz"> into its
caption plus a list.
"""
import html


def _e(s):
    return html.escape(s, quote=False)


def _fig(kind, caption, body):
    return f'<figure class="viz {kind}">{body}<figcaption>{caption}</figcaption></figure>'


# ---------------------------------------------------------------- pipeline rail

PIPELINE = {
    "en": dict(
        caption="Review pipeline: six steps in order. Code runs first and last; models only propose in between.",
        kinds={"code": "code", "model": "model"},
        steps=[
            ("code", "Size triage", "measure the diff; refuse or split what is too big"),
            ("code", "Deterministic checks", "complexity ratchet, screenshot evidence"),
            ("model", "Investigate", "small agents write yes/no probes"),
            ("model", "Decide", "an independent model scores each probe"),
            ("model", "Adjudicate", "probes become findings with evidence"),
            ("code", "Gate", "severity from the id; sets the commit status"),
        ]),
    "es": dict(
        caption="Pipeline de revisión: seis pasos en orden. El código corre primero y al final; en medio los modelos solo proponen.",
        kinds={"code": "código", "model": "modelo"},
        steps=[
            ("code", "Tamaño", "mide el diff; rechaza o parte lo que es muy grande"),
            ("code", "Chequeos deterministas", "trinquete de complejidad, evidencia en screenshots"),
            ("model", "Investigar", "agentes pequeños escriben sondas de sí/no"),
            ("model", "Decidir", "un modelo independiente califica cada sonda"),
            ("model", "Adjudicar", "las sondas se vuelven hallazgos con evidencia"),
            ("code", "Gate", "severidad desde el id; pone el status del commit"),
        ]),
}


def pipeline(lang):
    L = PIPELINE[lang]
    items = "".join(
        f'<li class="step is-{k}"><span class="step-n">{i:02d}</span>'
        f'<span class="chip k-{k}">{_e(L["kinds"][k])}</span>'
        f'<strong>{_e(t)}</strong><span class="step-d">{_e(d)}</span></li>'
        for i, (k, t, d) in enumerate(L["steps"], 1))
    return _fig("rail-fig", _e(L["caption"]), f'<ol class="rail">{items}</ol>')


# ---------------------------------------------------------------- probe hands

PROBE = {
    "en": dict(
        caption="Four hands touch every probe, and none of them can both propose and decide.",
        hands=[
            ("Probe", "investigator agent", "writes a verbatim excerpt, the context and one yes/no question", "excerpt + question"),
            ("Decision model", "independent", "answers with one probability that the answer is yes", "p = 0.93"),
            ("Adjudicator", "final agent", "every probe at p &ge; 0.85 is reported or dismissed with a code-grounded reason; 0.5&ndash;0.85 only with proof", "finding or reason"),
            ("Gate", "code", "severity from the finding id: any id not starting with <code>N-</code> blocks", "commit status"),
        ]),
    "es": dict(
        caption="Cuatro manos tocan cada sonda, y ninguna puede proponer y decidir a la vez.",
        hands=[
            ("Sonda", "agente investigador", "escribe un fragmento literal, el contexto y una pregunta de sí/no", "fragmento + pregunta"),
            ("Modelo de decisión", "independiente", "responde con una probabilidad de que la respuesta sea sí", "p = 0.93"),
            ("Adjudicador", "agente final", "toda sonda con p &ge; 0.85 se reporta o se descarta con una razón basada en el código; 0.5&ndash;0.85 solo con prueba", "hallazgo o razón"),
            ("Gate", "código", "severidad desde el id del hallazgo: todo id que no empieza por <code>N-</code> bloquea", "status del commit"),
        ]),
}


def probe_flow(lang):
    L = PROBE[lang]
    items = "".join(
        f'<li class="hand"><span class="hand-who">{who}</span><strong>{name}</strong>'
        f'<span class="hand-d">{d}</span><span class="hand-out">{out}</span></li>'
        for name, who, d, out in L["hands"])
    return _fig("hands-fig", L["caption"], f'<ol class="hands">{items}</ol>')


# ---------------------------------------------------------------- follow-up outcomes

FOLLOW = {
    "en": dict(
        caption="What can close a finding on a follow-up. Every chip in a row is required; anything short of that stays open.",
        open="open finding",
        rows=[
            ("ok", "resolved", ["adjudicator evidence", "classifier p &lt; 0.85"]),
            ("ok", "false positive", ["collaborator <code>/agent-review</code> dispute", "evidence", "classifier agrees"]),
            ("ok", "superseded by a criteria change", ["the PR edits the rule", "admin <code>/agent-review accept-criteria &lt;sha&gt;</code>"]),
            ("no", "still open", ["anything else: unknown status, missing reason, no evidence"]),
        ]),
    "es": dict(
        caption="Qué puede cerrar un hallazgo en un seguimiento. Cada chip de una fila es obligatorio; si falta algo, sigue abierto.",
        open="hallazgo abierto",
        rows=[
            ("ok", "resuelto", ["evidencia del adjudicador", "clasificador p &lt; 0.85"]),
            ("ok", "falso positivo", ["disputa <code>/agent-review</code> de un colaborador", "evidencia", "el clasificador coincide"]),
            ("ok", "sustituido por cambio de criterio", ["la PR edita la regla", "admin <code>/agent-review accept-criteria &lt;sha&gt;</code>"]),
            ("no", "sigue abierto", ["cualquier otra cosa: estado desconocido, sin razón, sin evidencia"]),
        ]),
}


def followup(lang):
    L = FOLLOW[lang]
    rows = "".join(
        f'<li class="outcome is-{cls}"><span class="reqs">'
        + "".join(f'<span class="req">{r}</span>' for r in reqs)
        + f'</span><span class="to" aria-hidden="true">&rarr;</span><strong class="name">{name}</strong></li>'
        for cls, name, reqs in L["rows"])
    body = f'<div class="pill">{_e(L["open"])}</div><ul class="outcomes">{rows}</ul>'
    return _fig("follow-fig", L["caption"], body)


# ---------------------------------------------------------------- merge-gate timeline

TIMELINE = {
    "en": dict(
        caption="Commit-status timeline for one pull request. The gate reads the status on the current head, and the approval record of the run that set it.",
        events=[
            ("muted", "push", "<code>a1b2c3</code>", "no review yet", "red"),
            ("muted", "label", "<code>agent-review</code>", "review running on a1b2c3", "red"),
            ("ok", "approved", "status success", "on a1b2c3, failed jobs re-run", "green"),
            ("no", "new push", "<code>d4e5f6</code>", "no status on the new head", "red"),
        ],
        gate={"red": "gate red", "green": "gate green"}),
    "es": dict(
        caption="Línea de tiempo del status de una PR. El gate lee el status del commit actual y el registro de aprobación de la corrida que lo puso.",
        events=[
            ("muted", "push", "<code>a1b2c3</code>", "todavía sin revisión", "red"),
            ("muted", "label", "<code>agent-review</code>", "revisión corriendo sobre a1b2c3", "red"),
            ("ok", "aprobado", "status success", "sobre a1b2c3, se re-corren los jobs fallidos", "green"),
            ("no", "push nuevo", "<code>d4e5f6</code>", "el commit nuevo no tiene status", "red"),
        ],
        gate={"red": "gate rojo", "green": "gate verde"}),
}


def timeline(lang):
    L = TIMELINE[lang]
    items = "".join(
        f'<li class="tl is-{cls}"><span class="tl-what">{what}</span><strong>{obj}</strong>'
        f'<span class="tl-d">{_e(d)}</span><span class="gate g-{g}">{_e(L["gate"][g])}</span></li>'
        for cls, what, obj, d, g in L["events"])
    return _fig("tl-fig", _e(L["caption"]), f'<ol class="timeline">{items}</ol>')


def triage(lang):
    """Kept for compatibility: the interactive simulator replaced this diagram."""
    return ""


# ---------------------------------------------------------------- worked example trace

WORKED = {
    "en": dict(
        caption="One pull request, end to end: #418 adds a CSV export to invoices (Go service, TypeScript UI).",
        steps=[
            ("Triage", "muted", "GREEN", "612 lines, 14 files, 38 hunks, 1 chunk. Every metric is under green, so the review runs."),
            ("Ratchet", "no", "blocking", "<code>ExportInvoices</code> is new, complexity 17 over a threshold of 15: <code>B-CPLX-01</code>, decided by code."),
            ("Probe 1", "no", "p = 0.91 &middot; reported", "<code>B-PII-01</code> at <code>export.go:58</code>, <code>log.Info(\"export\", \"email\", c.Email)</code>: does this line write a person's personal data to a log? The adjudicator reports it."),
            ("Probe 2", "muted", "p = 0.64 &middot; dismissed", "<code>B-BIZ-02</code> at <code>csv.go:21</code>, <code>float64(cents) / 100</code>: is money handled as a float? Dismissed with a reason: it only formats a display column; storage stays in integer cents (<code>invoice.go:42</code>)."),
            ("Verdict", "no", "fail", "Two blocking findings. Status <code>agent-review: failure</code> on <code>9f3e1a0</code>; the gate is red."),
            ("Fix push", "muted", "no status", "The email leaves the log line and <code>ExportInvoices</code> is split (highest complexity now 9). The new head <code>c71d2b4</code> has no status: red until the label is added again."),
            ("Follow-up", "ok", "pass", "Reads only the delta. <code>B-PII-01</code> resolved: evidence (line removed) and resolution probe p = 0.04. <code>B-CPLX-01</code> resolved: recomputed at 9. Status <code>success</code> on <code>c71d2b4</code>; the gate turns green."),
        ]),
    "es": dict(
        caption="Una PR de punta a punta: la #418 agrega una exportación CSV de facturas (servicio en Go, interfaz en TypeScript).",
        steps=[
            ("Tamaño", "muted", "VERDE", "612 líneas, 14 archivos, 38 hunks, 1 bloque. Todas las métricas están bajo el verde, así que se revisa."),
            ("Trinquete", "no", "bloquea", "<code>ExportInvoices</code> es nueva, complejidad 17 con umbral 15: <code>B-CPLX-01</code>, lo decide el código."),
            ("Sonda 1", "no", "p = 0.91 &middot; reportada", "<code>B-PII-01</code> en <code>export.go:58</code>, <code>log.Info(\"export\", \"email\", c.Email)</code>: ¿esta línea escribe datos personales de una persona en un log? El adjudicador la reporta."),
            ("Sonda 2", "muted", "p = 0.64 &middot; descartada", "<code>B-BIZ-02</code> en <code>csv.go:21</code>, <code>float64(cents) / 100</code>: ¿se maneja dinero como float? Descartada con razón: solo formatea una columna para mostrar; lo guardado sigue en centavos enteros (<code>invoice.go:42</code>)."),
            ("Veredicto", "no", "falla", "Dos hallazgos que bloquean. Status <code>agent-review: failure</code> en <code>9f3e1a0</code>; el gate queda en rojo."),
            ("Push de arreglo", "muted", "sin status", "El email sale de la línea de log y <code>ExportInvoices</code> se parte (complejidad máxima ahora 9). El commit nuevo <code>c71d2b4</code> no tiene status: rojo hasta volver a poner el label."),
            ("Seguimiento", "ok", "pasa", "Lee solo el delta. <code>B-PII-01</code> resuelto: evidencia (línea eliminada) y sonda de resolución con p = 0.04. <code>B-CPLX-01</code> resuelto: recalculado en 9. Status <code>success</code> en <code>c71d2b4</code>; el gate pasa a verde."),
        ]),
}


def worked(lang):
    L = WORKED[lang]
    items = "".join(
        f'<li class="tr is-{cls}"><span class="tr-step">{_e(step)}</span>'
        f'<span class="badge b-{cls}">{badge}</span><span class="tr-d">{d}</span></li>'
        for step, cls, badge, d in L["steps"])
    return _fig("trace-fig", _e(L["caption"]), f'<ol class="trace">{items}</ol>')

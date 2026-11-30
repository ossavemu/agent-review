"""Inline SVG diagrams, one function per diagram, labels per language.

Colours come from CSS classes in assets/site.css (.dg-*), so the diagrams
follow light and dark mode. Every diagram has a <title> and a <desc> for
screen readers, and sits in a horizontally scrollable figure on phones.
"""
import html


def _t(s):
    return html.escape(s, quote=False)


def _box(x, y, w, h, title, sub="", cls="dg-box", tcls="dg-t"):
    out = [f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="4"/>']
    ty = y + (h / 2 if not sub else h / 2 - 7)
    out.append(f'<text class="{tcls}" x="{x + w / 2}" y="{ty}" text-anchor="middle" dominant-baseline="middle">{_t(title)}</text>')
    if sub:
        out.append(f'<text class="dg-s" x="{x + w / 2}" y="{y + h / 2 + 11}" text-anchor="middle" dominant-baseline="middle">{_t(sub)}</text>')
    return "".join(out)


def _arrow(x1, y1, x2, y2, label="", cls="dg-a", lx=None, ly=None, anchor="middle"):
    out = f'<path class="{cls}" d="M{x1},{y1} L{x2},{y2}" marker-end="url(#ah)"/>'
    if label:
        lx = (x1 + x2) / 2 if lx is None else lx
        ly = (y1 + y2) / 2 - 6 if ly is None else ly
        out += f'<text class="dg-l" x="{lx}" y="{ly}" text-anchor="{anchor}">{_t(label)}</text>'
    return out


def _path(d, label="", lx=0, ly=0, cls="dg-a", anchor="middle"):
    out = f'<path class="{cls}" d="{d}" marker-end="url(#ah)" fill="none"/>'
    if label:
        out += f'<text class="dg-l" x="{lx}" y="{ly}" text-anchor="{anchor}">{_t(label)}</text>'
    return out


DEFS = ('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto-start-reverse"><path class="dg-ah" d="M0,0 L10,5 L0,10 z"/></marker></defs>')


def _svg(w, h, title, desc, body, minw):
    return (f'<figure class="dg" style="--minw:{minw}px"><svg viewBox="0 0 {w} {h}" role="img" '
            f'aria-labelledby="t-{abs(hash(title))} d-{abs(hash(title))}">'
            f'<title id="t-{abs(hash(title))}">{_t(title)}</title><desc id="d-{abs(hash(title))}">{_t(desc)}</desc>'
            f'{DEFS}{body}</svg></figure>')


# ---------------------------------------------------------------- 1. pipeline

PIPE = {
    "en": dict(title="Review pipeline", desc="A pull request goes through size triage and deterministic checks, then investigator agents write yes/no probes, a decision model scores each probe, an adjudicator turns probes into findings, and a code gate sets the commit status.",
               pr="pull request", pr_s="diff + PR body", tri="1  size triage", tri_s="code + decision", pre="2  deterministic", pre_s="complexity, screenshots",
               inv="3  investigate", inv_s="agents write probes", dec="4  decide", dec_s="p(violation)", adj="5  adjudicate", adj_s="probes -> findings",
               gate="6  gate", gate_s="plain code", st="commit status", st_s="approved / rejected",
               red="RED: refuse + split proposal", no_model="no model involved", model="models", cap="Only steps 3-5 call language models; 1, 2 and 6 are code."),
    "es": dict(title="Pipeline de revision", desc="Un pull request pasa por la clasificacion por tamano y los chequeos deterministas; luego agentes investigadores escriben sondas de si/no, un modelo de decision califica cada sonda, un adjudicador convierte sondas en hallazgos y un gate en codigo pone el status del commit.",
               pr="pull request", pr_s="diff + descripcion", tri="1  tamano", tri_s="codigo + decision", pre="2  deterministas", pre_s="complejidad, screenshots",
               inv="3  investigar", inv_s="agentes escriben sondas", dec="4  decidir", dec_s="p(violacion)", adj="5  adjudicar", adj_s="sondas -> hallazgos",
               gate="6  gate", gate_s="codigo puro", st="status del commit", st_s="aprobado / rechazado",
               red="ROJO: rechazo + propuesta de particion", no_model="sin modelos", model="modelos", cap="Solo los pasos 3-5 llaman a modelos de lenguaje; 1, 2 y 6 son codigo."),
}


def pipeline(lang):
    L = PIPE[lang]
    W, H = 820, 330
    b = []
    b.append('<rect class="dg-zone" x="186" y="128" width="478" height="96" rx="6"/>')
    b.append(f'<text class="dg-z" x="194" y="144">{_t(L["model"])}</text>')
    b.append(_box(20, 34, 160, 52, L["pr"], L["pr_s"], "dg-box dg-ink"))
    b.append(_box(220, 34, 170, 52, L["tri"], L["tri_s"]))
    b.append(_box(430, 34, 190, 52, L["pre"], L["pre_s"]))
    b.append(_arrow(180, 60, 218, 60))
    b.append(_arrow(390, 60, 428, 60))
    b.append(_path("M305,86 L305,106 L120,106 L120,250", "", cls="dg-a dg-red"))
    b.append(_box(20, 252, 270, 40, L["red"], "", "dg-box dg-redbox", "dg-s"))
    b.append(_path("M525,86 L525,112 L270,112 L270,150", ""))
    b.append(_box(200, 152, 140, 56, L["inv"], L["inv_s"], "dg-box dg-hl"))
    b.append(_box(355, 152, 140, 56, L["dec"], L["dec_s"], "dg-box dg-hl"))
    b.append(_box(510, 152, 140, 56, L["adj"], L["adj_s"], "dg-box dg-hl"))
    b.append(_arrow(340, 180, 353, 180))
    b.append(_arrow(495, 180, 508, 180))
    b.append(_box(680, 152, 125, 56, L["gate"], L["gate_s"], "dg-box dg-ink"))
    b.append(_arrow(650, 180, 678, 180))
    b.append(_box(660, 252, 145, 40, L["st"], L["st_s"], "dg-box"))
    b.append(_arrow(742, 208, 742, 250))
    b.append(f'<text class="dg-cap" x="410" y="318" text-anchor="middle">{_t(L["cap"])}</text>')
    return _svg(W, H, L["title"], L["desc"], "".join(b), 660)


# ---------------------------------------------------------------- 2. triage

TRI = {
    "en": dict(title="Size triage", desc="Five metrics are measured. All under green: review. Any over red: refuse with a split proposal. Otherwise the decision model answers three questions and simple rules decide.",
               m="measure the diff", m_s="lines, files, hunks, chunks, densest chunk",
               g="GREEN", g_s="review", y="GRAY", y_s="ask the decision model", r="RED", r_s="refuse + split",
               all_g="all <= green", any_r="any > red", between="otherwise",
               q="p(mixed), p(risky), p(mechanical)",
               rule1="mixed, risky < 0.50", rule2="mechanical >= 0.75 and risky < 0.50", rule3="else, or model fails",
               rev="review", spl="split", force="admin: /agent-review force-large <sha>"),
    "es": dict(title="Clasificacion por tamano", desc="Se miden cinco metricas. Todas bajo el verde: se revisa. Alguna sobre el rojo: se rechaza con propuesta de particion. Si no, el modelo de decision responde tres preguntas y reglas simples deciden.",
               m="medir el diff", m_s="lineas, archivos, hunks, bloques, bloque mas denso",
               g="VERDE", g_s="se revisa", y="GRIS", y_s="preguntar al modelo", r="ROJO", r_s="rechazo + particion",
               all_g="todo <= verde", any_r="alguna > rojo", between="si no",
               q="p(mezcla), p(riesgo), p(mecanico)",
               rule1="mezcla, riesgo < 0.50", rule2="mecanico >= 0.75 y riesgo < 0.50", rule3="si no, o el modelo falla",
               rev="revisar", spl="partir", force="admin: /agent-review force-large <sha>"),
}


def triage(lang):
    L = TRI[lang]
    W, H = 760, 360
    b = [_box(210, 14, 340, 52, L["m"], L["m_s"], "dg-box dg-ink")]
    b.append(_box(30, 120, 170, 52, L["g"], L["g_s"], "dg-box dg-green"))
    b.append(_box(295, 120, 170, 52, L["y"], L["y_s"], "dg-box dg-hl"))
    b.append(_box(560, 120, 170, 52, L["r"], L["r_s"], "dg-box dg-redbox"))
    b.append(_path("M330,66 L330,90 L115,90 L115,118", L["all_g"], 200, 84))
    b.append(_arrow(380, 66, 380, 118, L["between"], lx=388, ly=98, anchor="start"))
    b.append(_path("M430,66 L430,90 L645,90 L645,118", L["any_r"], 560, 84))
    b.append(_box(220, 206, 320, 40, L["q"], "", "dg-box", "dg-s"))
    b.append(_arrow(380, 172, 380, 204))
    b.append(_box(10, 290, 210, 44, L["rev"], L["rule1"], "dg-box dg-green", "dg-t"))
    b.append(_box(250, 290, 260, 44, L["rev"], L["rule2"], "dg-box dg-green", "dg-t"))
    b.append(_box(540, 290, 210, 44, L["spl"], L["rule3"], "dg-box dg-redbox", "dg-t"))
    b.append(_path("M260,246 L115,288"))
    b.append(_arrow(380, 246, 380, 288))
    b.append(_path("M500,246 L645,288"))
    b.append(f'<text class="dg-l" x="740" y="196" text-anchor="end">{_t(L["force"])}</text>')
    return _svg(W, H, L["title"], L["desc"], "".join(b), 620)


# ---------------------------------------------------------------- 3. probe -> decision -> gate

PRB = {
    "en": dict(title="From hypothesis to verdict", desc="An investigator writes a probe with an excerpt and a yes/no question. The decision model returns a probability. Probes at or above 0.85 must be adjudicated explicitly; anything left unadjudicated blocks.",
               p="probe", d="decision model", a="adjudicator", g="gate",
               p1="criterion + excerpt", p2="yes/no question", p3="true_if / false_if",
               d1="p(violation) = 0.93",
               a1=">= 0.85: finding or", a2="dismissal with reason", a3="0.5-0.85: only with code proof",
               g1="open blocking -> fail", g2="unadjudicated >= 0.85", g3="-> blocks by default"),
    "es": dict(title="De hipotesis a veredicto", desc="Un investigador escribe una sonda con un fragmento y una pregunta de si/no. El modelo de decision devuelve una probabilidad. Las sondas de 0.85 o mas deben adjudicarse explicitamente; lo que quede sin adjudicar bloquea.",
               p="sonda", d="modelo de decision", a="adjudicador", g="gate",
               p1="criterio + fragmento", p2="pregunta si/no", p3="true_if / false_if",
               d1="p(violacion) = 0.93",
               a1=">= 0.85: hallazgo o", a2="descarte con razon", a3="0.5-0.85: solo con prueba",
               g1="bloqueante abierto -> falla", g2="sin adjudicar >= 0.85", g3="-> bloquea por defecto"),
}


def probe_flow(lang):
    L = PRB[lang]
    W, H = 760, 170
    b = []
    xs = [10, 200, 390, 580]
    heads = [L["p"], L["d"], L["a"], L["g"]]
    lines = [[L["p1"], L["p2"], L["p3"]], [L["d1"]], [L["a1"], L["a2"], L["a3"]], [L["g1"], L["g2"], L["g3"]]]
    for i, x in enumerate(xs):
        cls = "dg-box dg-ink" if i == 3 else ("dg-box dg-hl" if i in (1, 2) else "dg-box")
        b.append(f'<rect class="{cls}" x="{x}" y="20" width="170" height="130" rx="4"/>')
        b.append(f'<text class="dg-t" x="{x + 85}" y="44" text-anchor="middle">{_t(heads[i])}</text>')
        b.append(f'<path class="dg-rule" d="M{x + 12},58 L{x + 158},58"/>')
        for j, ln in enumerate(lines[i]):
            b.append(f'<text class="dg-s" x="{x + 85}" y="{82 + j * 20}" text-anchor="middle">{_t(ln)}</text>')
        if i < 3:
            b.append(_arrow(x + 170, 85, xs[i + 1] - 2, 85))
    return _svg(W, H, L["title"], L["desc"], "".join(b), 620)


# ---------------------------------------------------------------- 4. follow-up state machine

FUP = {
    "en": dict(title="What can close a finding", desc="A prior finding stays open unless the adjudicator gives evidence and the decision model agrees. A false positive also needs a collaborator's dispute; superseded needs an admin to accept the criteria change for that exact commit.",
               o="open", r="resolved", fp="false positive", s="superseded",
               r1="evidence + classifier p < 0.85", fp1="@review dispute + evidence", fp2="+ classifier agrees",
               s1="PR edits the criterion", s2="+ admin accepts for this sha",
               k="anything else: stays open"),
    "es": dict(title="Que puede cerrar un hallazgo", desc="Un hallazgo previo sigue abierto salvo que el adjudicador de evidencia y el modelo de decision coincida. Un falso positivo ademas necesita la disputa de un colaborador; reemplazado necesita que un admin acepte el cambio de criterios para ese commit exacto.",
               o="abierto", r="resuelto", fp="falso positivo", s="reemplazado",
               r1="evidencia + clasificador p < 0.85", fp1="disputa @review + evidencia", fp2="+ el clasificador coincide",
               s1="la PR edita el criterio", s2="+ un admin acepta para este sha",
               k="cualquier otra cosa: sigue abierto"),
}


def followup(lang):
    L = FUP[lang]
    W, H = 760, 232
    b = [_box(40, 85, 140, 56, L["o"], "", "dg-box dg-redbox")]
    b.append(_box(560, 14, 170, 48, L["r"], "", "dg-box dg-green"))
    b.append(_box(560, 89, 170, 48, L["fp"], "", "dg-box dg-green"))
    b.append(_box(560, 164, 170, 48, L["s"], "", "dg-box"))
    b.append(_path("M180,100 C330,40 420,38 558,38", L["r1"], 360, 28))
    b.append(_arrow(180, 113, 558, 113, L["fp1"], lx=370, ly=106))
    b.append(f'<text class="dg-l" x="370" y="128" text-anchor="middle">{_t(L["fp2"])}</text>')
    b.append(_path("M180,126 C330,186 420,188 558,188", L["s1"], 360, 204))
    b.append(f'<text class="dg-l" x="360" y="219" text-anchor="middle">{_t(L["s2"])}</text>')
    b.append(_path("M70,141 C60,200 150,200 140,143", "", cls="dg-a dg-red"))
    b.append(f'<text class="dg-l" x="20" y="222" text-anchor="start">{_t(L["k"])}</text>')
    return _svg(W, H, L["title"], L["desc"], "".join(b), 620)


# Spanish labels are typed without accents above; restore them here.
_ES_FIX = [("Pipeline de revision", "Pipeline de revisión"), ("tamano", "tamaño"), ("Clasificacion", "Clasificación"),
           ("clasificacion", "clasificación"), ("codigo", "código"), ("decision", "decisión"), ("particion", "partición"),
           ("descripcion", "descripción"), ("violacion", "violación"), ("si/no", "sí/no"), ("metricas", "métricas"),
           ("mecanico", "mecánico"), ("hipotesis", "hipótesis"), ("razon", "razón"), ("Que puede", "Qué puede"),
           ("mas denso", "más denso"), ("lineas", "líneas"), ("0.85 o mas", "0.85 o más"), ("ademas", "además"),
           ("de 0.85 o mas", "de 0.85 o más"), ("de evidencia", "dé evidencia")]
for _d in (PIPE, TRI, PRB, FUP):
    _fixed = {}
    for _k, _v in _d["es"].items():
        for _a, _b in _ES_FIX:
            _v = _v.replace(_a, _b)
        _fixed[_k] = _v
    _d["es"] = _fixed

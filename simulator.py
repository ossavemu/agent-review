"""Interactive size-triage simulator, rendered server-side.

The markup carries its own initial state, computed here with the same rules
as assets/site.js, so it reads correctly without JavaScript. site.js only
recomputes on input (event delegation on document, because htmz inserts the
fragment after page load and scripts inside a fragment never run).
"""
import html
import json

# (key, green limit, red limit, slider max)
METRICS = [
    ("lines", 3000, 6000, 12000),
    ("files", 120, 200, 400),
    ("hunks", 80, 300, 600),
    ("dense", 40, 80, 160),
    ("chunks", 16, 24, 48),
]
JEV_SPLIT, JEV_MECH = 0.50, 0.75

PRESETS = {
    "small": {"lines": 34, "files": 3, "hunks": 5, "dense": 5, "chunks": 1},
    "feature": {"lines": 2177, "files": 48, "hunks": 96, "dense": 41, "chunks": 3},
    "mega": {"lines": 11358, "files": 83, "hunks": 420, "dense": 95, "chunks": 9},
}
DEFAULT = "feature"
PROBS = {"mixed": 0.30, "risky": 0.62, "mech": 0.20}

TXT = {
    "en": {
        "intro": "Move the sliders or pick a preset; the verdict uses the same limits and rules as the harness.",
        "presets": [("small", "Small fix"), ("feature", "Mid-size feature"), ("mega", "Mega PR")],
        "labels": {"lines": "Changed lines", "files": "Files", "hunks": "Hunks",
                   "dense": "Hunks in densest chunk", "chunks": "60k-char chunks"},
        "green": "green up to", "red": "red above",
        "band": {"green": "GREEN", "gray": "GRAY", "red": "RED"},
        "why": {"green": "Every metric is within its green limit. The review runs.",
                "gray": "Above green on {over}, under red everywhere. The decision model is asked three questions.",
                "red": "Over the red limit on {over}. Refused in seconds with a split proposal; no model runs."},
        "probs": {"mixed": "p(mixed concerns)", "risky": "p(risky logic)", "mech": "p(mechanical)"},
        "verdict": {"review": "review", "split": "split"},
        "rule": {"none": "mixed and risky both under 0.50",
                 "mech": "mechanical at least 0.75 and risky under 0.50",
                 "split": "mixed or risky at least 0.50"},
        "jev": "Decision model",
        "presets_label": "Presets",
        "out": "Outcome",
        "join": " and ",
    },
    "es": {
        "intro": "Mueve los controles o elige un ejemplo; el veredicto usa los mismos límites y reglas que el harness.",
        "presets": [("small", "Fix pequeño"), ("feature", "Feature mediana"), ("mega", "PR gigante")],
        "labels": {"lines": "Líneas cambiadas", "files": "Archivos", "hunks": "Hunks",
                   "dense": "Hunks en el bloque más denso", "chunks": "Bloques de 60k caracteres"},
        "green": "verde hasta", "red": "rojo por encima de",
        "band": {"green": "VERDE", "gray": "GRIS", "red": "ROJO"},
        "why": {"green": "Todas las métricas están dentro del límite verde. Se revisa.",
                "gray": "Pasa el verde en {over} y no llega al rojo. Se le hacen tres preguntas al modelo de decisión.",
                "red": "Pasa el límite rojo en {over}. Se rechaza en segundos con una propuesta de partición; no corre ningún modelo."},
        "probs": {"mixed": "p(temas mezclados)", "risky": "p(lógica riesgosa)", "mech": "p(mecánico)"},
        "verdict": {"review": "revisar", "split": "partir"},
        "rule": {"none": "mezcla y riesgo por debajo de 0.50",
                 "mech": "mecánico de 0.75 o más y riesgo por debajo de 0.50",
                 "split": "mezcla o riesgo de 0.50 o más"},
        "jev": "Modelo de decisión",
        "presets_label": "Ejemplos",
        "out": "Resultado",
        "join": " y ",
    },
}


def band(values):
    reds = [k for k, g, r, _ in METRICS if values[k] > r]
    if reds:
        return "red", reds
    grays = [k for k, g, r, _ in METRICS if values[k] > g]
    return ("gray", grays) if grays else ("green", [])


def jev(p):
    if max(p["mixed"], p["risky"]) < JEV_SPLIT:
        return "review", "none"
    if p["mech"] >= JEV_MECH and p["risky"] < JEV_SPLIT:
        return "review", "mech"
    return "split", "split"


def e(s):
    return html.escape(str(s), quote=True)


def render(lang):
    t = TXT[lang]
    v = PRESETS[DEFAULT]
    b, over = band(v)
    verdict, rule = jev(PROBS)
    over_txt = t["join"].join(t["labels"][k].lower() for k in over)
    data = {"metrics": METRICS, "presets": PRESETS, "split": JEV_SPLIT, "mech": JEV_MECH,
            "labels": t["labels"], "band": t["band"], "why": t["why"], "verdict": t["verdict"],
            "rule": t["rule"], "join": t["join"]}
    rows = []
    for k, g, r, mx in METRICS:
        val = v[k]
        zone = "red" if val > r else "gray" if val > g else "green"
        rows.append(f"""<div class="sim-row" data-zone="{zone}">
<label for="sim-{lang}-{k}">{e(t['labels'][k])}</label>
<output for="sim-{lang}-{k}" class="sim-val">{val:,}</output>
<input class="zone" type="range" id="sim-{lang}-{k}" name="{k}" min="0" max="{mx}" step="1" value="{val}" style="--g:{g / mx * 100:.1f}%;--r:{r / mx * 100:.1f}%">
<div class="sim-lim">{e(t['green'])} {g:,} &middot; {e(t['red'])} {r:,}</div>
</div>""")
    presets = "".join(f'<button type="button" data-preset="{k}"{" aria-pressed=\"true\"" if k == DEFAULT else " aria-pressed=\"false\""}>{e(lbl)}</button>'
                      for k, lbl in t["presets"])
    probs = []
    for k in ("mixed", "risky", "mech"):
        probs.append(f"""<div class="sim-prob"><label for="simp-{lang}-{k}">{e(t['probs'][k])}</label>
<input type="range" id="simp-{lang}-{k}" name="p-{k}" min="0" max="1" step="0.01" value="{PROBS[k]}">
<output for="simp-{lang}-{k}" class="sim-val">{PROBS[k]:.2f}</output></div>""")
    return f"""<!--sim:{lang}--><div class="sim" data-sim='{e(json.dumps(data, ensure_ascii=False))}'>
<p class="sim-hint">{e(t['intro'])}</p>
<div class="sim-presets" role="group" aria-label="{e(t['presets_label'])}">{presets}</div>
<div class="sim-grid">
<div class="sim-metrics">{''.join(rows)}</div>
<div class="sim-result" aria-live="polite">
<div class="sim-band" data-band="{b}">{e(t['band'][b])}</div>
<p class="sim-why">{e(t['why'][b].format(over=over_txt))}</p>
<div class="sim-jev"{'' if b == 'gray' else ' hidden'}>
<div class="sim-sub">{e(t['jev'])}</div>
{''.join(probs)}
<div class="sim-out"><span class="sim-sub">{e(t['out'])}</span>
<strong class="sim-verdict" data-v="{verdict}">{e(t['verdict'][verdict])}</strong>
<span class="sim-rule">{e(t['rule'][rule])}</span></div>
</div>
</div>
</div>
</div><!--/sim-->"""


MD = {
    "en": dict(head=("Metric", "Green up to", "Red above"),
               intro="Interactive simulator on the HTML page. Limits per metric:",
               rules="All metrics under green: review. Any over red: refuse with a split proposal; no model runs. "
                     "Otherwise GRAY: the decision model gives p(mixed), p(risky) and p(mechanical). Review when mixed and "
                     "risky are both under 0.50, or mechanical is at least 0.75 and risky under 0.50; otherwise split."),
    "es": dict(head=("Métrica", "Verde hasta", "Rojo por encima de"),
               intro="Simulador interactivo en la página HTML. Límites por métrica:",
               rules="Todas las métricas bajo el verde: se revisa. Alguna sobre el rojo: se rechaza con propuesta de partición; "
                     "no corre ningún modelo. Si no, GRIS: el modelo de decisión da p(mezcla), p(riesgo) y p(mecánico). Se revisa "
                     "si mezcla y riesgo están bajo 0.50, o mecánico es al menos 0.75 y riesgo bajo 0.50; si no, se parte."),
}


def markdown(lang):
    """Plain-text stand-in for the simulator in the markdown versions."""
    m, labels = MD[lang], TXT[lang]["labels"]
    rows = "\n".join(f"| {labels[k]} | {g:,} | {r:,} |" for k, g, r, _ in METRICS)
    h = m["head"]
    return f"{m['intro']}\n\n| {h[0]} | {h[1]} | {h[2]} |\n|---|---|---|\n{rows}\n\n{m['rules']}\n"

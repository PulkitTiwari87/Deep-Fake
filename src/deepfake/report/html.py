"""Plain, dependency-free HTML view of a ForensicReport (test page; the real UI will read report.json).
Every dynamic value is escaped."""
from __future__ import annotations

import html
import json

from ..schemas import Modality
from .types import ForensicReport

E = html.escape
CSS = """body{font:15px/1.6 "Segoe UI",system-ui,sans-serif;max-width:900px;margin:3rem auto;padding:0 1rem;color:#e2e8f0;background:#020617}
h1,h2,h3,.label{font-weight:600;letter-spacing:-.02em;color:#f8fafc}a{color:#a5f3fc;overflow-wrap:anywhere}
h1{font-size:2.2rem;border-top:2px solid #22d3ee;padding-top:1rem}h2{font-size:1.3rem;margin-top:2.4rem;border-bottom:1px solid #22d3ee40}
table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #94a3b829;padding:6px 10px;text-align:left;vertical-align:top}
th{color:#a5f3fc}pre{overflow-x:auto;background:#070d20;padding:1rem;border-radius:10px}
.label{font-size:2rem;padding:.2rem 1.2rem;border-radius:3rem;display:inline-block;border:1px solid}
.LIKELY_FAKE{color:#fb7185}.LIKELY_REAL{color:#4ade80}.UNCERTAIN{color:#fbbf24}
.muted{color:#94a3b8}.err{color:#fb7185}
@media print{body{color:#1b1b1b;background:#fff}h1,h2,h3{color:#1b1b1b}th,a{color:#155e75}pre{background:#f1f5f9}.muted{color:#555}.LIKELY_FAKE,.err{color:#9f1239}.LIKELY_REAL{color:#166534}.UNCERTAIN{color:#854d0e}}"""


def _t(s: float) -> str:
    return f"{int(s // 60):02d}:{s % 60:06.3f}"


STRENGTH_LABEL = {"measured": "measured result", "stated": "authors' statement",
                  "weak": "premise, future work or second-hand"}


def _research(r: ForensicReport) -> str:
    """Research context and references. Statements are grouped by the evidence they apply to and cite [n]."""
    ex, num = r.explanation, {x.claim_id: c.number for c in r.research_citations for x in c.claims}
    claims = {c.id: c for c in ex.research_references}

    def basis(rid: str) -> str:
        """The research behind an interpretation: the claim, its source strength, conditions and datasets."""
        c = claims.get(rid)
        if c is None:
            return ""
        bits = [f"Research basis [{num.get(rid, '?')}]"
                + (f" ({STRENGTH_LABEL[ex.research_strength[rid]]})" if rid in ex.research_strength else "")
                + f": {c.claim}"]
        if c.conditions:
            bits.append(f"Conditions: {c.conditions}")
        if c.datasets:
            bits.append(f"Datasets: {', '.join(c.datasets)}")
        return "<br><span class=muted>" + E(" ".join(b if b.endswith(".") else b + "." for b in bits)) + "</span>"

    p = []
    if ex.research_support or ex.research_limitations:
        p.append("<h2>Research context</h2><p class=muted>Published findings about these kinds of measurements. "
                 "This is context, not evidence about this video, and it does not change the assessment or scores. "
                 "Benchmark results describe the cited studies, not the performance of this tool's models.</p>")
        for title, items in (("Research support", ex.research_support), ("Research limitations", ex.research_limitations)):
            if not items:
                continue
            groups: dict[tuple, list] = {}
            for s in items:
                groups.setdefault(tuple(s.evidence_ids), []).append(s)
            p.append(f"<h3>{title}</h3>")
            for eids, stmts in groups.items():
                p.append(f"<p class=muted>Applies to: {E(', '.join(eids))}</p><ul>" + "".join(
                    f"<li>{E(s.text)} <span class=muted>[{', '.join(str(num[x]) for x in s.research_ids if x in num)}]</span>"
                    + "".join(basis(x) for x in s.research_ids) for s in stmts) + "</ul>")
    for n in ex.research_notes:
        p.append(f"<p class=muted>Research note: {E(n)}</p>")
    if r.research_citations:
        p.append("<h2>References</h2><ol>")
        for c in r.research_citations:
            link = (f" <a href='{E(c.url)}' rel=noopener>{E(c.url)}</a>"
                    if c.url and c.url.startswith(("https://", "http://")) else "")
            p.append(f"<li>{E(c.citation)}{link}" + "".join(
                f"<details><summary class=muted>{E(x.claim_type)}; claim {E(x.claim_id)}: quoted passage</summary>"
                f"<blockquote>{E(x.source_text)}</blockquote></details>" for x in c.claims))
        p.append("</ol>")
    return "".join(p)


def render_html(r: ForensicReport) -> str:
    p = [f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
         f"<title>DeepFake report</title><style>{CSS}</style><h1>DeepFake forensic report</h1>"]
    if r.media_info:
        m = r.media_info
        p.append(f"<h2>Video</h2><p>{E(m.path.replace(chr(92), '/').split('/')[-1])} &middot; {m.duration_s:.1f} s &middot; "
                 f"{m.width}x{m.height} &middot; {m.fps and round(m.fps, 2)} fps &middot; audio: {'yes' if m.has_audio else 'no'} "
                 f"&middot; sha256 {E(m.sha256[:12])}</p>")
    for w in r.warnings:
        p.append(f"<p class=muted>&#9888; {E(w)}</p>")
    if r.status == "error":
        p.append(f"<h2>Could not analyze</h2><p class=err>{E(r.error_code or '')}: {E(r.error_message or '')}</p>"
                 "<p class=muted>This is a failure to analyze, not a verdict about the video.</p>")
        return "".join(p)
    d = r.decision
    p.append(f"<h2>Overall assessment</h2><p><span class='label {E(d.label.value)}'>{E(d.label.value)}</span></p>")
    if d.uncertainty_reasons:
        p.append("<p>Why uncertain:</p><ul>" + "".join(f"<li>{E(x)}</li>" for x in d.uncertainty_reasons) + "</ul>")
    p.append(f"<p class=muted>{E(d.confidence_note)}</p>")
    p.append("<h2>Modality results</h2><table><tr><th>Modality<th>Status<th>Reliability<th>Raw score<th>Notes")
    for x in r.modality_results:
        p.append(f"<tr><td>{E(x.modality.value)}<td>{E(x.status.value)}<td>{x.reliability:.2f}"
                 f"<td>{'' if x.raw_score is None else f'{x.raw_score:.3f}'}"
                 f"<td>{E(x.status_reason or '')}<br><span class=muted>{E(x.score_semantics or '')}</span>")
    for m in r.modalities_not_run:
        combined = (m in (Modality.VISUAL, Modality.TEMPORAL)
                    and any(x.modality is Modality.VISUAL_TEMPORAL for x in r.modality_results))
        note = ("not reported separately: covered only by the combined visual_temporal result" if combined
                else "not implemented or not requested")
        p.append(f"<tr><td>{E(m.value)}<td>NOT RUN<td><td><td class=muted>{note}")
    p.append("</table><h2>Evidence timeline</h2>")
    if r.timeline:
        p.append("<table><tr><th>Time<th>Modality<th>Finding<th>Values<th>Evidence")
        for t in r.timeline:
            p.append(f"<tr><td>{_t(t.t_start)} &ndash; {_t(t.t_end)}<td>{E(t.modality.value)}<td>{E(t.description_key)}"
                     f"<td>{t.min_value:.3f}&ndash;{t.max_value:.3f}<td>{E(', '.join(t.evidence_ids))}")
        p.append("</table>")
    else:
        p.append("<p class=muted>No evidence events were recorded.</p>")
    for c in r.co_occurrences:
        p.append(f"<p class=muted>Co-occurring: {E(' + '.join(m.value for m in c.modalities))}, {_t(c.t_start)} &ndash; {_t(c.t_end)}</p>")
    ex = r.explanation
    if ex:
        p.append("<h2>Explanation</h2>")
        for title, items in (("Model findings", ex.findings), ("Background", ex.background), ("Limitations", ex.limitations)):
            if items:
                p.append(f"<h3>{title}</h3><ul>" + "".join(
                    f"<li>{E(s.text)} <span class=muted>[{E(', '.join(s.evidence_ids + s.kb_ids))}]</span>" for s in items) + "</ul>")
        if ex.verification_issues:
            p.append("<p class=muted>Generation notes: " + E("; ".join(ex.verification_issues)) + "</p>")
        p.append(_research(r))
    p.append("<h2>Technical details</h2><details><summary>Full report.json</summary><pre>"
             + E(json.dumps(json.loads(r.model_dump_json()), indent=2)) + "</pre></details>"
             f"<p class=muted>pipeline {E(r.pipeline_version)} &middot; config {E(r.config_hash)}</p>")
    return "".join(p)

from html import escape
from string import Template

from .config import TEMPLATES
from .docket import SAMPLE


def page(content):
    return (TEMPLATES / "base.html").read_text().replace("<!--CONTENT-->", content).encode()


def intake(cases):
    entries = []
    for case in cases:
        label = "SAMPLE" if case["id"] == SAMPLE["id"] else "FILED"
        entries.append(f'<article><small>{escape(case["id"])} · {label}</small>'
                       f'<p>{escape(case["excuse"])}</p></article>')
    return page(Template((TEMPLATES / "intake.html").read_text()).substitute(entries="".join(entries)))


def findings(case):
    ref = case.get("reference")
    if ref:
        source = "Sample archive" if ref["id"] == SAMPLE["id"] else "Your earlier filing"
        evidence = (f'<blockquote>{escape(ref["excuse"])}</blockquote>'
                    f'<small>{escape(ref["id"])} · {source}</small>')
    else:
        evidence = "<p>No matching file identified among the records reviewed.</p>"
    return page(Template((TEMPLATES / "case.html").read_text()).substitute(
        case_id=escape(case["id"]), heading="A familiar story." if ref else "A new entry.",
        stamp="PRIOR MATCH" if ref else "FIRST ON FILE", excuse=escape(case["excuse"]),
        evidence=evidence, observation=escape(case["report"]["observation"]),
        verdict=escape(case["report"]["verdict"]), receipt=escape(case["receipt"]),
    ))

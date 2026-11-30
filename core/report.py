"""Builds PDF and text reports. Reports never contain the password."""
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

TITLE = "Password Security Analysis Report"
NOTE = ("For privacy, this report does not contain the analysed password. Strength and "
        "crack-time figures are estimates, not a guarantee of security.")


def _sections(r):
    c = r["characters"]
    yield "Summary", [["Rating", r["rating"]], ["Score", f"{r['score']} / 100"],
                      ["Length", str(r["length"])],
                      ["Estimated entropy", f"{r['entropy_bits']} bits"],
                      ["Common password", "Yes" if r["is_common"] else "No match in local list"]]
    yield "Character mix", [[k.capitalize(), str(v)] for k, v in c.items()]
    for title, key in [("Complexity validation", "complexity"), ("NIST SP 800-63B-4 checks", "nist")]:
        yield title, [[x["rule"], "PASS" if x["passed"] else "FAIL"] for x in r[key]]
    yield "Estimated time to crack", [[x["scenario"], x["time"]] for x in r["crack_times"]]


def build_text(r):
    out = [TITLE, "=" * len(TITLE), f"Generated: {datetime.now():%d %b %Y, %H:%M}"]
    for title, rows in _sections(r):
        out += ["", title, "-" * len(title)] + [f"{a}: {b}" for a, b in rows]
    out += ["", "Warnings", "--------"] + [f"* {w}" for w in r["warnings"] or ["None detected"]]
    out += ["", "Recommendations", "---------------"] + [f"* {t}" for t in r["recommendations"]]
    return "\n".join(out + ["", NOTE, ""])


def build_pdf(r):
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=TITLE, leftMargin=45,
                            rightMargin=45, topMargin=36, bottomMargin=36)
    st = getSampleStyleSheet()
    story = [Paragraph(TITLE, st["Title"]),
             Paragraph(f"Generated: {datetime.now():%d %b %Y, %H:%M}", st["Normal"])]
    for title, rows in _sections(r):
        data = [[Paragraph(escape(a), st["Normal"]), Paragraph(escape(b), st["Normal"])]
                for a, b in rows]
        table = Table(data, colWidths=[300, 205])
        table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                                   ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
                                   ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story += [Paragraph(title, st["Heading2"]), table]
    for title, items in [("Warnings", r["warnings"] or ["None detected"]),
                         ("Recommendations", r["recommendations"])]:
        story.append(Paragraph(title, st["Heading2"]))
        story += [Paragraph(escape(i), st["Bullet"], bulletText="•") for i in items]
    story += [Spacer(1, 12), Paragraph(NOTE, st["Italic"])]
    doc.build(story)
    return buf.getvalue()

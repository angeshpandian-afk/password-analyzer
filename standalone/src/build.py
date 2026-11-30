"""Builds standalone/PassGuard.html from the Flask app's pages, styles and data.

Run from the project folder:  python standalone/src/build.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from app import create_app  # noqa: E402


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def swap(text, old, new):
    assert old in text, f"build step out of date, missing: {old[:60]}"
    return text.replace(old, new)


client = create_app().test_client()
pages = {"analyzer": "/", "generator": "/generator", "awareness": "/awareness", "workflow": "/workflow"}
html = {k: client.get(u).get_data(as_text=True) for k, u in pages.items()}
main = {k: re.search(r"<main[^>]*>(.*)</main>", v, re.S).group(1) for k, v in html.items()}
main["generator"] = swap(main["generator"], "Python's <code>secrets</code> module", "the browser's <code>crypto.getRandomValues</code>")
main["workflow"] = swap(main["workflow"], "Secure request", "Stays in your browser")
main["workflow"] = swap(main["workflow"], "They are sent to the Flask server on your own computer as JSON in a POST request, never in the web address.",
                        "The input is processed by JavaScript inside this page and is not sent anywhere.")
main["workflow"] = swap(main["workflow"], "A PDF or TXT report is built in memory, without the password.",
                        "Download a TXT report, or use Print and choose Save as PDF. Neither includes the password.")
main["analyzer"] = swap(main["analyzer"], ">Download PDF</button>", ">Print / Save as PDF</button>")

shell = html["analyzer"]
nav = re.search(r"<nav.*?</nav>", shell, re.S).group(0)
for key, url in pages.items():
    nav = re.sub(rf'(<a class="nav-link)[^"]*" href="{url}">', rf'\1" data-page="{key}" href="#{key}">', nav)
nav = swap(nav, 'class="navbar-brand fw-bold" href="/"', 'class="navbar-brand fw-bold" href="#analyzer"')
sections = "".join(f'<section id="page-{k}" class="page d-none">{v}</section>' for k, v in main.items())

common = read("static/js/common.js")
common = common[:common.index("async function api")] + common[common.index("function toast"):]


def scoped(code):
    return "(() => {\n" + code + "\n})();"


data = {"words": read("data/wordlist.txt").split(),
        "common": [x.strip().lower() for x in read("data/common_passwords.txt").splitlines() if x.strip() and not x.startswith("#")],
        "quiz": None}
data.pop("quiz")
scripts = [
    "const DATA = " + json.dumps(data) + ";",
    read("standalone/src/engine.js"),
    common,
    scoped(read("standalone/src/ui.js")),
    scoped(read("static/js/awareness.js")),
]
css = read("static/vendor/bootstrap/bootstrap.min.css")
css = re.sub(r"@import[^;]*fonts\.googleapis[^;]*;(?:[^;'\"]*['\"]\);)?", "", css)
css += read("static/css/style.css") + """
#printReport { display: none; }
@media print {
  body > :not(#printReport) { display: none !important; }
  #printReport { display: block; white-space: pre-wrap; color: #000; background: #fff; font: 11px/1.35 monospace; }
  body { background: #fff !important; }
}"""
notices = read("THIRD_PARTY_NOTICES.md")
assert "--" + ">" not in notices

out = f"""<!doctype html>
<html lang="en" data-bs-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<title>PassGuard: Password Strength Analyzer</title>
<!--
{notices}
-->
<style>
{css}
</style>
<script>
{read("static/js/theme.js")}
</script>
</head>
<body>
{nav}
<main class="container py-4">{sections}</main>
<footer class="text-center text-muted small pb-4">Cyber Security Internship Project · Works offline · Passwords are not saved or sent</footer>
<div class="toast-container position-fixed bottom-0 end-0 p-3"><div id="toast" class="toast text-bg-dark" role="status"><div class="toast-body" id="toastText"></div></div></div>
<pre id="printReport"></pre>
"""
for code in [read("static/vendor/bootstrap/bootstrap.bundle.min.js"), "\n".join(scripts)]:
    assert "</script" not in code.lower()
    out += f"<script>\n{code}\n</script>\n"
out += "</body>\n</html>\n"
(ROOT / "standalone" / "PassGuard.html").write_text(out, encoding="utf-8")
print("built", len(out) // 1024, "KB")

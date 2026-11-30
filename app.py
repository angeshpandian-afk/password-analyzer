"""Password Strength Analyzer & Security Awareness Tool.

Run:  python app.py     then open  http://127.0.0.1:5000
"""
import json
import os
from io import BytesIO
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file
from werkzeug.exceptions import HTTPException

from core.analyzer import analyze
from core.generator import passphrase, random_password, suggestions
from core.report import build_pdf, build_text

AWARENESS = json.loads((Path(__file__).parent / "data" / "awareness.json").read_text(encoding="utf-8"))


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 8 * 1024

    def body():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValueError("Send a JSON object.")
        return data

    def analysis_from(data):
        personal = data.get("personal", [])
        if not isinstance(personal, list):
            personal = []
        return analyze(data.get("password"), [str(x)[:100] for x in personal[:5]])

    @app.get("/")
    def index():
        return render_template("index.html", page="analyzer")

    @app.get("/generator")
    def generator_page():
        return render_template("generator.html", page="generator")

    @app.get("/awareness")
    def awareness_page():
        return render_template("awareness.html", page="awareness", content=AWARENESS)

    @app.get("/workflow")
    def workflow_page():
        return render_template("workflow.html", page="workflow")

    @app.post("/api/analyze")
    def api_analyze():
        return jsonify(analysis_from(body()))

    @app.get("/api/suggest")
    def api_suggest():
        return jsonify(suggestions())

    @app.post("/api/generate")
    def api_generate():
        d = body()

        def flag(key):
            return d.get(key, True) is True

        try:
            if d.get("mode") == "passphrase":
                items = [passphrase(int(d.get("words", 6)), d.get("separator", "-"),
                                    flag("capitalize"), flag("number")) for _ in range(5)]
            else:
                items = [random_password(int(d.get("length", 18)), flag("lower"), flag("upper"),
                                         flag("digits"), flag("symbols"), flag("avoid_ambiguous"))
                         for _ in range(5)]
        except TypeError:
            raise ValueError("Invalid generator settings.")
        return jsonify(items)

    @app.post("/api/report/<fmt>")
    def api_report(fmt):
        if fmt not in ("pdf", "txt"):
            return jsonify(error="Unknown report format."), 404
        result = analysis_from(body())
        content = build_pdf(result) if fmt == "pdf" else build_text(result).encode()
        mime = "application/pdf" if fmt == "pdf" else "text/plain"
        return send_file(BytesIO(content), mimetype=mime, as_attachment=True,
                         download_name=f"password_report.{fmt}")

    @app.errorhandler(ValueError)
    def bad_value(err):
        return jsonify(error=str(err)), 400

    @app.errorhandler(HTTPException)
    def http_error(err):
        if request.path.startswith("/api/"):
            return jsonify(error=err.description), err.code
        return err

    @app.after_request
    def security_headers(resp):
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; "
            "base-uri 'none'; form-action 'self'")
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Cache-Control"] = "no-store"
        return resp

    return app


app = create_app()

if __name__ == "__main__":
    # Local machine only, debug off
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)

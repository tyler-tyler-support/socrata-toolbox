"""Local-only Flask portal for the Socrata scripts. Binds to 127.0.0.1."""
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory

from .browser_auth import BROWSERS, BrowserAuthError, extract_auth, parse_cookie_header, read_browser_cookies, valid_domain
from .catalog import RUNNER_REL, build_catalog, build_workflows, endpoint_by_id, script_detail
from .runner import run_script

ROOT = Path(__file__).resolve().parent.parent
SESSION_KEYS = ("SOCRATA_COOKIE", "SOCRATA_CSRF", "API_KEY", "API_SECRET")
DOC_EXTS = {".md", ".html"}


def create_app(scripts_dir=None, docs_dir=None, run_timeout=300, dist_dir=None):
    dist_dir = Path(dist_dir or ROOT / "dist")  # webpack output (npm run build)
    app = Flask(__name__, static_folder=None)
    scripts_dir = Path(scripts_dir or ROOT / "scripts")
    docs_dir = Path(docs_dir or ROOT / "docs" / "reference")
    creds: dict[str, str] = {}  # in memory only; never written to disk or returned

    @app.get("/")
    def index():
        if not (dist_dir / "index.html").exists():
            return "UI not built. Run `npm run build`.", 503
        return send_from_directory(dist_dir, "index.html")

    @app.get("/<path:name>")
    def assets(name):
        if name.startswith(("api/", "docs/")) or not (dist_dir / name).is_file():
            abort(404)
        return send_from_directory(dist_dir, name)

    @app.get("/api/scripts")
    def scripts():
        return jsonify(build_catalog(scripts_dir))

    @app.get("/api/workflows")
    def workflows():
        return jsonify(build_workflows(scripts_dir))

    @app.get("/api/scripts/<path:script_id>")
    def script(script_id):
        detail = script_detail(scripts_dir, script_id)
        if detail is None:
            abort(404)
        return jsonify(detail)

    @app.post("/api/run")
    def run():
        body = request.get_json(silent=True) or {}
        detail = script_detail(scripts_dir, str(body.get("id", "")))
        if detail is None:
            abort(404)
        args = body.get("args", [])
        if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
            return jsonify(error="args must be a list of strings"), 400
        dry = "--dry-run" in args
        confirmed = body.get("confirm") is True
        if detail["risk"] != "read" and not dry and not confirmed:
            return jsonify(error=f"{detail['risk']} script: pass --dry-run or confirm=true"), 400
        if detail["interactive"] and not dry:
            return jsonify(error="script prompts on stdin and needs a terminal; run it manually or use --dry-run"), 400
        if confirmed and detail["no_confirm_flag"] and not dry and "--no-confirm" not in args:
            args = [*args, "--no-confirm"]
        script_path = scripts_dir / detail["id"]
        endpoint = endpoint_by_id(scripts_dir, detail["id"])
        if endpoint:
            script_path = scripts_dir / RUNNER_REL
            args = ["--endpoint", endpoint["name"], *args]
            if detail["risk"] != "read" and not dry:
                args.append("--execute")
        result = run_script(script_path, args, dict(creds), run_timeout)
        return jsonify(result)

    @app.get("/api/session")
    def session_state():
        return jsonify({k: k in creds for k in SESSION_KEYS})

    @app.post("/api/session")
    def session_set():
        body = request.get_json(silent=True) or {}
        if not body or any(k not in SESSION_KEYS for k in body):
            return jsonify(error=f"allowed keys: {', '.join(SESSION_KEYS)}"), 400
        for k, v in body.items():
            if v:
                creds[k] = str(v)
            else:
                creds.pop(k, None)
        return jsonify({k: k in creds for k in SESSION_KEYS})

    @app.post("/api/session/browser")
    def session_from_browser():
        body = request.get_json(silent=True) or {}
        domain, browser = body.get("domain"), body.get("browser", "chrome")
        if not valid_domain(domain):
            return jsonify(error="domain must be a bare hostname, e.g. data.example.gov"), 400
        if browser not in BROWSERS:
            return jsonify(error=f"browser must be one of: {', '.join(BROWSERS)}"), 400
        try:
            auth = extract_auth(read_browser_cookies(domain, browser))
            creds.pop("SOCRATA_CSRF", None)
            creds.update(auth)
        except BrowserAuthError as e:
            return jsonify(error=str(e)), 422
        return jsonify({k: k in creds for k in SESSION_KEYS})

    @app.post("/api/session/extension")
    def session_from_extension():
        """Promptless path: the companion extension pushes the Cookie header it sees on Socrata requests.

        Browsers attach Origin on this POST, and web pages cannot add the custom header without a
        CORS preflight (which this server never approves), so only the extension can call it.
        """
        if not request.headers.get("Origin", "").startswith("chrome-extension://") or request.headers.get("X-Toolbox-Extension") != "1":
            abort(403)
        body = request.get_json(silent=True) or {}
        domain, cookie = body.get("domain"), body.get("cookie")
        if not valid_domain(domain) or not isinstance(cookie, str) or len(cookie) > 16_000:
            return jsonify(error="invalid domain or cookie"), 400
        try:
            auth = extract_auth(parse_cookie_header(cookie))
            creds.pop("SOCRATA_CSRF", None)  # never mix a CSRF token from another login
            creds.update(auth)
        except BrowserAuthError as e:
            return jsonify(error=str(e)), 422
        return jsonify({k: k in creds for k in SESSION_KEYS})

    @app.delete("/api/session")
    def session_clear():
        creds.clear()
        return jsonify({k: False for k in SESSION_KEYS})

    @app.get("/api/docs")
    def docs():
        return jsonify(
            [{"name": p.name} for p in sorted(docs_dir.iterdir()) if p.suffix in DOC_EXTS]
        )

    @app.get("/docs/<path:name>")
    def doc(name):
        if Path(name).suffix not in DOC_EXTS:
            abort(404)
        return send_from_directory(docs_dir, name)

    return app

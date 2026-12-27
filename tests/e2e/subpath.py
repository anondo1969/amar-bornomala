#!/usr/bin/env python3
"""The app published in a sub-folder of another site, served the way Cloudflare does.

Exports the web files into <tmp>/site/primer (scripts/export_web.py), next to a stand-in
main site, and serves them like Cloudflare Workers static assets: /primer → 307 /primer/,
x.html → 307 x, x/index.html → 307 x/, pretty URLs, and the site's 404 page for anything
missing. Then checks, in Chromium:
  - the main site at / is untouched and the app runs at /primer/
  - the offline cache is registered for /primer/ only, with no redirected responses
  - the list pages and sitemap.xml are published, and their pictures and links work from /primer/
  - offline, the app and its settings still open

    python3 tests/e2e/subpath.py
"""
import http.server
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]


class CloudflareLike(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "public, max-age=0, must-revalidate")
        super().end_headers()

    def redirect(self, to):
        self.send_response(307)
        self.send_header("Location", to)
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?")[0]
        base = Path(self.directory)
        if path.endswith("/index.html"):
            return self.redirect(path[: -len("index.html")])
        if path.endswith(".html"):
            return self.redirect(path[:-5])
        target = base / path.lstrip("/")
        if target.is_dir() and not path.endswith("/"):
            return self.redirect(path + "/")
        if not target.exists() and (base / (path.lstrip("/") + ".html")).is_file():
            self.path = path + ".html"
            return super().do_GET()
        if path.endswith("/") and not (target / "index.html").exists() or not target.exists() and not path.endswith("/"):
            body = (base / "404.html").read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        return super().do_GET()


def main():
    tmp = Path(tempfile.mkdtemp())
    site = tmp / "site"
    (site).mkdir()
    (site / "index.html").write_text("<!doctype html><title>mahbub.se</title><h1 id=main-site>The main site</h1>", encoding="utf-8")
    (site / "404.html").write_text("<!doctype html><title>not found</title><p>Not found", encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "scripts/export_web.py"), str(site / "primer")], check=True)
    handler = lambda *a, **k: CloudflareLike(*a, directory=str(site), **k)  # noqa: E731
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    problems = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 860})
        page = ctx.new_page()
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "404" not in m.text and "Failed to load resource" not in m.text else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/")
        expect(page.locator("#main-site")).to_have_text("The main site")
        page.goto(base + "/primer")                                  # → 307 /primer/: a new device sees the welcome page right there
        page.wait_for_selector("html[data-ready='true']", timeout=20000)
        assert page.url.endswith("/primer/") and page.locator('[data-action="start"]').count(), f"a new visitor starts on the welcome page at /primer/, got {page.url}"
        page.locator('[data-action="start"]').first.click()
        page.wait_for_url(lambda u: u.endswith("/primer/app"), timeout=20000)
        page.wait_for_selector("html[data-ready='true']", timeout=20000)
        assert page.url.endswith("/primer/app"), page.url
        scope = page.evaluate("navigator.serviceWorker.ready.then((r) => r.scope)")
        assert scope.endswith("/primer/"), f"service worker scope {scope}"
        page.wait_for_timeout(1500)                                   # let the install finish
        redirected = page.evaluate("""async () => { const out = []; for (const k of await caches.keys()) { const c = await caches.open(k);
            for (const r of await c.keys()) { const res = await c.match(r); if (res.redirected) out.push(r.url); } } return out; }""")
        if redirected:
            problems.append(f"redirected responses in the offline cache: {redirected}")
        page.goto(base + "/primer/settings.html")                    # → 307 /primer/settings
        page.wait_for_selector("html[data-ready='true']", timeout=20000)
        assert page.url.endswith("/primer/settings"), page.url
        # the list pages and sitemap.xml (scripts/catalogue.py): published, with pictures and links that work from /primer/
        lists = [f"{base}/primer/{slug}/" for slug in ("bangla-alphabet-list", "bangla-number-list", "bangla-rhyme-list")]
        if not page.request.get(base + "/primer/sitemap.xml").ok:
            problems.append("sitemap.xml is not published at /primer/sitemap.xml")
        page.goto(base + "/primer/bangla-alphabet-list")                  # → 307 /primer/bangla-alphabet-list/
        if page.url != lists[0]:
            problems.append(f"the alphabet list opened at {page.url}")
        loaded = page.evaluate("""() => new Promise((done) => { const i = document.querySelector('main img'); i.loading = 'eager';
            if (i.complete) done(i.naturalWidth > 0); else { i.addEventListener('load', () => done(true)); i.addEventListener('error', () => done(false)); } })""")
        if not loaded:
            problems.append("the alphabet list: its pictures do not load from /primer/")
        links = page.evaluate("[...document.querySelectorAll('.cat-top .welcome-end a, .cat-top .cat-nav a')].map((a) => a.href)")
        if links != [base + "/primer/app.html", base + "/primer/settings.html", base + "/primer/about.html"] + lists:   # (Cloudflare then drops the .html)
            problems.append(f"the alphabet list's links lead to {links}")
        page.goto(base + "/primer/about")
        page.wait_for_selector("main nav.catalogue-links")
        links = page.evaluate("[...document.querySelectorAll('main nav.catalogue-links a')].map((a) => a.href)")
        if links != lists:
            problems.append(f"the about page's list links lead to {links}")
        ctx.set_offline(True)
        for url, what in ((base + "/primer/", "the app"), (base + "/primer/settings", "settings"), (base + "/primer/about", "about")):
            try:
                page.goto(url)
                if what == "the app":                                         # a returning visitor is sent on from the welcome page:
                    # to app.html, which offline comes straight from the cache (online, Cloudflare makes it /primer/app)
                    page.wait_for_url(lambda u: u.split("?")[0].rstrip("/").endswith(("/primer/app", "/primer/app.html")), timeout=15000)
                page.wait_for_selector("main" if what == "about" else "html[data-ready='true']", timeout=15000)
                if "Not found" in page.content() or page.title() == "":
                    problems.append(f"offline: {what} did not open")
            except Exception as err:                                  # noqa: BLE001
                problems.append(f"offline: {what}: {err}")
        ctx.set_offline(False)
        browser.close()
    httpd.shutdown()
    problems += [f"page error: {e}" for e in errors]
    print("main site at / untouched; app at /primer/ (online and offline); offline cache scoped to /primer/; list pages and sitemap.xml published")
    if problems:
        print("PROBLEMS:", *problems, sep="\n  ")
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()

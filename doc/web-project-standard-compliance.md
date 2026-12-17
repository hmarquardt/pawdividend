# Elastic Banana web project standard — PawDividend compliance matrix (WPS-01…WPS-28)

**Standard:** `hmarquardt/elasticbanana` `skills/web-project-standard/SKILL.md` + `release-checklist.json` (`schema_version: 1`), retrieved locally from the canonical checkout on `main` (commit 8d267df). **Profile:** `public_web` + `authenticated_app` + `interactive_ui` + `async_or_dynamic_app`; server-hosted (not a Worker, not GitHub Pages). **Phase 2C state:** implemented locally; not deployed. Machine evidence: `artifacts/public/phase2c_web_standard_check_build.json`.

Validator run (from the canonical Elastic Banana checkout, against the built `dist/` artifact):

```
python tools/web_standard_check.py check-build \
  --dist ~/aifurgood/dist --origin https://pawdividend.elasticbanana.com \
  --no-require-analytics --browser
[PASS] web_standard_check (check-build): 0 error(s), 0 warning(s)
```

`--no-require-analytics` is used deliberately: the CFLab Site is **not registered** and WPS-23 forbids touching shared infrastructure, so analytics ships inert until the owner registers a Site and sets `PAWDIVIDEND_ANALYTICS_SITE_ID` (see WPS-03).

| ID | Requirement | Status | Evidence / notes |
|---|---|---|---|
| WPS-01 | Inline SVG favicon | **Met** | Percent-encoded `data:image/svg+xml,` (314 decoded bytes, `viewBox`, no script/raster) on `/` and the branded 404; CSP `img-src 'self' data:` |
| WPS-02 | Application-specific branding | **Met** | PawDividend palette, inline paw mark, header/footer Elastic Banana identity, `theme-color`, `color-scheme`, no template placeholders |
| WPS-03 | CFLab Analytics | **Prepared, inert** | First-party `/static/analytics.js` posts to `https://analytics.aismallbizguru.com/collect`; cookieless, sessionStorage 30-min session, honours DNT/GPC, inert on localhost/127.0.0.1/preview/404/unknown hosts, validates `as_…` id; **no Site registered** (owner action, WPS-23) |
| WPS-04 | UTM attribution | **Met** | Client reads all five UTM keys, sends only those plus pathname; canonical/og:url carry no query; browser run with UTM parameters passed |
| WPS-05 | Real 1200×630 social image | **Met** | `scripts/29_generate_brand_assets.py` deterministically renders `static/social-card.png` (52 KB, 1200×630, Pillow-verified) |
| WPS-06 | Absolute social image URLs | **Met (static)** | `og:image`/`twitter:image` = `https://pawdividend.elasticbanana.com/static/social-card.png`; live HTTP 200 check is a deployment gate (G7) |
| WPS-07 | Open Graph completeness | **Met** | type, site_name, title, description, url, image, width 1200, height 630, image:alt |
| WPS-08 | X Card completeness | **Met** | `summary_large_image`, title, description, image, image:alt |
| WPS-09 | Canonical URLs | **Met (static)** | Canonical absolute, no query; 404 omits canonical; `www`→apex and `http`→`https` redirects are a hosting gate (G5) |
| WPS-10 | Titles/descriptions/head | **Met** | `lang`, charset, viewport, unique title, 195-char description, single `<h1>` |
| WPS-11 | Robots and sitemap | **Met** | `/robots.txt` (Sitemap directive, `Disallow: /api/`), `/sitemap.xml` (public root only), 404 `noindex, nofollow`, `X-Robots-Tag` on `/api/*` |
| WPS-12 | Responsive, zero overflow | **Met** | Playwright viewport matrix 320/390/768/1024/1440 in `--browser` run: 0 overflow, 0 console errors |
| WPS-13 | Typography hierarchy | **Met** | Single `h1`, no skipped levels, `clamp()` scale, body ≥ 16 px with 1.55 line-height |
| WPS-14 | WCAG AA accessibility | **Met (automated)** | Landmarks, skip link to `#main`, labelled controls, ARIA tablist/live regions, computed contrast checked by the validator; real screen-reader acceptance is a listed owner check |
| WPS-15 | Visible keyboard focus | **Met** | `:focus-visible` ring (`#0b6efd`, 3 px) forced-state probed by the validator |
| WPS-16 | 44 px primary targets | **Met** | ≥ 44 px measured at 320/390 px by the validator and the Phase 2B-R browser run |
| WPS-17 | Hover/active/disabled states | **Met** | Explicit states with AA contrast; disabled controls muted, `cursor: not-allowed`; probed via CDP force-pseudo-state |
| WPS-18 | Loading/empty/error/404 | **Met** | Branded 404 (`noindex`, inline favicon, no analytics, recovery link) and JSON 404 for `/api/*`; empty states honest; errors generic |
| WPS-19 | Asset optimisation & build hygiene | **Met** | `dist/` has no Markdown, reports, notebooks, data, databases or env files; scripts deferred; `no-store` on API/version, bounded static caching |
| WPS-20 | Security headers | **Met (local)** | CSP (no `unsafe-eval`, no wildcards, no `http://`), `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, COOP/CORP, HSTS when HTTPS; now also on `/api/*` workspace responses (NEW-01 fixed by middleware ordering) |
| WPS-21 | Secret hygiene | **Met** | Pattern scan of repo/dist found only the live-key guard and a test string; `.env` git-ignored; `.env.example` committed |
| WPS-22 | Administrative access controls | **Met** | Capability cookie (`HttpOnly`, `SameSite=Strict`, `Path=/api`, `Secure` when configured), same-origin/demo-intent CSRF, rate limits, `no-store`, `X-Robots-Tag: noindex, nofollow`; unauthenticated admin probes return 401/403 |
| WPS-23 | Shared infrastructure authorization | **Met (read-only)** | Canonical registry and CFLab Sites were only read; nothing registered or modified. Proposed registry entry: `research/publishing-registry-entry.proposed.json` |
| WPS-24 | Independent application resources | **Met (planned)** | Dedicated repo `hmarquardt/pawdividend`, dedicated hostname, own process and workspace databases; no shared bindings. No cloud resource provisioned |
| WPS-25 | Gated deployment workflow | **Prepared** | `.github/workflows/ci.yml`: `validate` on every push/PR; disabled `deploy` job requires `workflow_dispatch` + `deploy_production=true` on `main` + `PAWDIVIDEND_DEPLOY_ENABLED=true`; no deploy target configured |
| WPS-26 | Production smoke tests | **Prepared, not run** | `scripts/31_verify_release_candidate.py` for the artifact; `tools/web_standard_check.py check-live --url https://pawdividend.elasticbanana.com --expected-commit <sha>` is the post-deploy gate; `/version.json` and `/api/health` exist |
| WPS-27 | Rollback procedures | **Met (documented)** | `doc/deployment.md` rollback section: redeploy prior validated commit through the same gate, no DNS changes, disposable workspaces, `/version.json` commit check |
| WPS-28 | Operational documentation | **Met** | `README.md`, `AGENTS.md` (references the skill), `doc/deployment.md`, `.env.example`, honest current-state notes |

## Post-deployment-only checks (owner gate)

Live social-image HTTP 200, `www`/`http` redirects, `check-live` exact-commit verification, CFLab Site registration and real-device/screen-reader acceptance cannot be completed locally and are recorded as gates in `doc/deployment.md`.

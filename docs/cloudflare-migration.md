# Deploying greenmatepencil.in on Cloudflare

The site stays a static site in the same GitHub repository. GitHub Pages still
serves it today, and the same repo is now also deployed as a Cloudflare Worker
with static assets.

## Current setup

- Cloudflare zone `greenmatepencil.in` (nameservers `brian.ns.cloudflare.com`,
  `irma.ns.cloudflare.com`). The domain is still registered at GoDaddy, and
  email still runs on `secureserver.net`.
- Worker project `mywebsite`, deployed from the GitHub repo by
  `npx wrangler deploy`. URL: `https://mywebsite.greenmatepencil.workers.dev`.
- `wrangler.jsonc` - assets directory `.`, `html_handling: none` (so
  `/products.html` is served as-is, matching canonicals and the sitemap),
  `not_found_handling: 404-page`.
- `.assetsignore` - keeps sources (`src/`, `scripts/`, `docs/`, README) and
  config files out of the served site.
- `_headers` - security and cache headers (CSP, X-Frame-Options, nosniff,
  Referrer-Policy, Permissions-Policy, HSTS, Cache-Control).
- `_redirects` - `product.html` 301, and `/` rewritten to `index.html`.
- GitHub Pages ignores all of these files, so the old deployment is unaffected.

## Remaining: attach the domain

1. Worker `mywebsite` → Settings → Domains & Routes → Add → Custom domain →
   `www.greenmatepencil.in`. This replaces the GitHub Pages CNAME record.
2. Rules → Redirect Rules: when hostname equals `greenmatepencil.in`, redirect
   301 to `https://www.greenmatepencil.in` preserving the path.
3. SSL/TLS: Full (strict); Always Use HTTPS on.
4. Optional: set `"workers_dev": false` in `wrangler.jsonc` once the custom
   domain works, to stop serving the workers.dev URL.

## Verify

- `curl -I https://www.greenmatepencil.in/` shows `content-security-policy`,
  `x-frame-options`, `x-content-type-options`, `referrer-policy`,
  `permissions-policy` and `cache-control`.
- `.html` URLs return 200 directly (no 307 to extensionless URLs).
- `/product.html` returns 301 to `/products.html`.
- A missing page returns the custom 404 page with status 404.
- `/src/config/products.json` returns 404 (sources are not served).
- The apex redirects 301 to www.
- Send a test enquiry, click a YouTube embed, and send/receive a test email.

## Rollback

GitHub Pages is untouched. Point `www` back to `greenmatepencil-dotcom.github.io`
(or restore the old A/CNAME records) and the old site serves again.

## Notes

- The enquiry form posts to `docs.google.com`, the site loads GA4, Google Fonts
  and YouTube embeds. If a page starts loading something new, add its origin to
  the right CSP directive in `_headers` or it will be blocked.
- `_headers` and `_redirects` cannot be served as files, they are configuration.

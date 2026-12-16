# Moving greenmatepencil.in to Cloudflare Pages

The site stays a static site in the same GitHub repository. Only the serving
layer changes: GitHub Pages (no custom headers, 600 s cache) becomes Cloudflare
Pages (custom headers from `_headers`, longer cache, free plan).

Everything below is a one-time cutover. Do it when you can watch it for an hour.

## What you need

- A free Cloudflare account.
- GoDaddy login for the domain (it stays the registrar; email stays on
  `secureserver.net`).
- The GitHub repository and access to deploy it.

## 1. Before touching DNS

1. In GoDaddy, open the DNS records for `greenmatepencil.in` and save a copy.
   At minimum these must survive:
   - `MX` records for email (currently `secureserver.net`).
   - The SPF `TXT`: `v=spf1 include:secureserver.net -all`.
   - The Google Search Console `TXT` (`google-site-verification=...`).
   - Any DKIM/DMARC `TXT` records.
   - The `www` record for the site and the apex record.
2. Deploy the site to a Cloudflare Pages project first and test it on the
   `*.pages.dev` URL. Nothing is live yet at this point.

## 2. Create the Pages project

1. Cloudflare dashboard → Workers & Pages → Create → Pages → connect the
   GitHub repository.
2. Framework preset: none. Build command: empty. Build output directory: the
   folder that contains `index.html` (the site root of this repository).
3. Test `https://<project>.pages.dev/`, `/products.html`, one product page and
   the contact form.

## 3. Move DNS to Cloudflare

1. Add the site in Cloudflare, choose the Free plan.
2. Let Cloudflare import the records and compare them with your saved list.
   Re-add anything missing, especially `MX`, SPF, DKIM and the verification TXT.
3. Change the nameservers at GoDaddy to the two Cloudflare ones it shows.
4. Wait for the zone to become active (usually minutes, up to 24 hours).

## 4. Attach the domain

1. In the Pages project, add custom domains `www.greenmatepencil.in` and
   `greenmatepencil.in`.
2. Add a zone-level Redirect Rule (Rules → Redirect Rules):
   - when hostname equals `greenmatepencil.in`
   - redirect to `https://www.greenmatepencil.in` with a 301, keeping the path.
3. Keep SSL/TLS on Full (strict), and leave Always Use HTTPS on.

## 5. Verify

- `curl -I https://www.greenmatepencil.in/` shows the headers from `_headers`
  (`content-security-policy`, `x-frame-options`, `x-content-type-options`,
  `referrer-policy`, `permissions-policy`) and `cache-control`.
- `https://greenmatepencil.in/` redirects 301 to the `www` URL.
- Open a few pages, one product page, the machinery video (YouTube embed), the
  contact form (send a test enquiry), and a WhatsApp link.
- Send and receive a test email.
- Search Console still shows the property verified.

## Rollback

The GitHub Pages deployment stays untouched. If anything is wrong, point the
``www`` record back to GitHub Pages (or move the nameservers back at GoDaddy)
and the old site serves again.

## Notes

- `_headers` and `_redirects` are ignored by GitHub Pages. They only take effect
  on Cloudflare Pages.
- If a page starts loading something new (a new analytics script, an embedded
  map, a payment button), add its origin to the right CSP directive in
  `_headers` or it will be blocked.

# Save website enquiries in Google Sheets

The website is static (GitHub Pages), so it cannot keep data by itself. A Google
Form receives each enquiry and writes it to the form's linked Google Sheet. The
site posts the answers directly to the form's `formResponse` endpoint, so the
visitor never sees the Google Form. The Sheet stays private.

## What gets saved

The form has seven questions; the site fills all of them.

| Form question | Source |
| --- | --- |
| Name | Required |
| Whatsapp | Required |
| Email | Required |
| Country | Form |
| Product | Form (pre-filled from the product page) |
| Quantity | Form |
| Details | Form, plus sample flag, source page, send method, reference ID and referrer |

Google Forms adds the `Timestamp` column automatically.

The contact form also has a hidden spam trap. If it is filled, the browser skips
the post.

## One-time setup (about 5 minutes)

1. Create the form at <https://forms.new>.
2. Add seven questions, in this order and with these exact labels:
   **Name**, **Whatsapp**, **Email**, **Country**, **Product**, **Quantity**
   (Short answer) and **Details** (Paragraph).
   Make Name, Whatsapp and Email required.
3. Open **Settings → Responses** and check:
   - **Collect email addresses**: *Do not collect*
   - **Limit to 1 response**: **off** (this option forces Google sign-in)
   - **Get email notifications for new responses**: **on**
4. Open the **Responses** tab → **Link to Sheets** → link the form to the Sheet
   that should hold the leads.
5. Deploy nothing. Instead, open the form's public link and copy the `entry.*`
   IDs into `src/config/integrations.json`:

   ```json
   {
     "enquiry_form_action": "https://docs.google.com/forms/d/e/<FORM_ID>/formResponse",
     "enquiry_form_fields": {
       "name": "entry.1043874286",
       "phone": "entry.1727503984",
       "email": "entry.338673741",
       "country": "entry.1000961373",
       "product": "entry.1395406097",
       "quantity": "entry.1102724185",
       "details": "entry.302295379"
     },
     "enquiry_notify_email": "hi@greenmatepencil.in"
   }
   ```

   The IDs are visible in the form's page source in `FB_PUBLIC_LOAD_DATA_`, or in
   the URL produced by **⋮ → Get pre-filled link**.

6. Rebuild and push the site.

## How the post works

```js
fetch(FORM_ACTION, {
  method: "POST",
  mode: "no-cors",
  cache: "no-store",
  keepalive: true,
  headers: { "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8" },
  body: body.toString()
});
```

`no-cors` avoids the CORS check on Google's redirect, and `keepalive` lets the
request finish while WhatsApp or the mail app opens. The response is opaque, so
the page cannot read it; that is expected.

## Test

1. Open the live contact page and submit a real enquiry.
2. Check the form's **Responses** tab (or the linked Sheet) for the row.
3. Check the alert email.

A test POST from a terminal is also possible:

```bash
curl -s -o /dev/null -w "%{http_code}\n" -X POST \
  "https://docs.google.com/forms/d/e/<FORM_ID>/formResponse" \
  --data-urlencode "entry.1043874286=Test" \
  --data-urlencode "entry.1727503984=+910000000000"
```

## Notes

- The form link must be public. If opening it redirects to
  `accounts.google.com`, check **Settings → Responses**: `Limit to 1 response`
  and `Collect email addresses: Verified` both force sign-in.
- Keep the Sheet private (**Share → General access → Restricted**). The website
  does not need access to the Sheet, only to the form endpoint.
- The endpoint is public and can be called by anyone. The spam trap and Sheet
  review are the protection. Change the form (and the field IDs) if it is abused.
- No Google password or API key is stored in the website.
- `docs/google-apps-script.gs` is the older Apps Script version. The live site no
  longer uses it; it is kept for reference.

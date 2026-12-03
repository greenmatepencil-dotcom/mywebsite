# Save website enquiries in Google Sheets

The website is static (GitHub Pages), so it cannot keep data by itself. A small
Google Apps Script Web App receives the enquiry and appends it to a Google Sheet.
The Sheet stays private; the website only gets the Web App URL.

## What gets saved

| Column | Source |
| --- | --- |
| Received (IST) | Server time |
| Name | Required |
| Phone / WhatsApp | Required |
| Email | Required |
| Country | Form |
| Product | Form (pre-filled from the product page) |
| Quantity | Form |
| Details | Form |
| Sample | `yes` when the visitor came from "Ask about a sample" |
| Page | Page and query string that sent the enquiry |
| Method | `whatsapp` or `email` button |
| Reference ID | Unique ID generated in the browser |

The form also has a hidden spam trap. If it is filled, the row is skipped.

## One-time setup (about 5 minutes)

1. Go to <https://sheets.new> and name the Sheet **GreenMate Website Enquiries**.
2. In the Sheet, open **Extensions → Apps Script**.
3. Delete the sample code, paste everything from
   [`google-apps-script.gs`](google-apps-script.gs), and save.
4. Click **Deploy → New deployment → Web app**.
   - Description: `Website enquiries`
   - Execute as: **Me**
   - Who has access: **Anyone**
5. Click **Deploy**, approve the permissions Google asks for.
6. Copy the **Web app URL**. It ends with `/exec`.
7. Send that URL to the site maintainer. It is a public endpoint, not a password.

The maintainer puts the URL in `src/config/integrations.json`:

```json
{
  "enquiry_endpoint": "https://script.google.com/macros/s/AKfy.../exec",
  "enquiry_notify_email": "hi@greenmatepencil.in"
}
```

Then rebuild and push the site. Until the URL is set, the form still opens
WhatsApp or email; it simply does not save a row.

## Test

1. Submit a test enquiry on the live contact page.
2. Check the **Enquiries** tab in the Sheet; a new row should appear within a
   few seconds.
3. Check `hi@greenmatepencil.in` for the alert email.

If no row appears, open the Web App URL in a browser. A `{"ok":true}`-style
response means the deployment is live; a Google sign-in page means the access
setting is not **Anyone**.

## Notes

- Re-deploying: after editing the script use **Deploy → Manage deployments →
  Edit → New version**, otherwise the old code keeps running.
- The endpoint is public and can be called by anyone. The spam trap and sheet
  review are the protection. Rotate the deployment URL if it is abused.
- No Google password or API key is stored in the website.

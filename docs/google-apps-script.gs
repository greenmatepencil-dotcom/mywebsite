/**
 * GreenMate Pencils - website enquiry -> Google Sheet
 *
 * NOT USED BY THE LIVE SITE. The site now posts to a Google Form (see
 * docs/google-sheet-setup.md). This Apps Script version is kept for reference.
 *
 * One-time setup:
 *   1. Create a Google Sheet named "GreenMate Website Enquiries".
 *   2. In that Sheet open Extensions > Apps Script and paste this file.
 *   3. Deploy > New deployment > Web app.
 *        Execute as: Me
 *        Who has access: Anyone
 *   4. Copy the Web app URL (it ends with /exec).
 *   5. Put that URL in src/config/integrations.json as "enquiry_endpoint".
 *
 * The website sends the enquiry as a GET query string, so it works from a
 * static page without CORS problems. No Google password or API key is used.
 */

var SHEET_NAME = 'Enquiries';
var NOTIFY_EMAIL = 'hi@greenmatepencil.in'; // set '' to stop email alerts
var HEADERS = [
  'Received (IST)',
  'Name',
  'Phone / WhatsApp',
  'Email',
  'Country',
  'Product',
  'Quantity',
  'Details',
  'Sample',
  'Page',
  'Method',
  'Reference ID'
];

function doGet(e) {
  return handle((e && e.parameter) || {});
}

function doPost(e) {
  var data = {};
  try {
    data = JSON.parse((e.postData && e.postData.contents) || '{}');
  } catch (err) {
    data = (e && e.parameter) || {};
  }
  return handle(data);
}

function handle(data) {
  // Hidden spam trap: real visitors leave this empty.
  if (String(data.company || '').trim()) {
    return json({ ok: true, skipped: true });
  }

  var name = clean(data.name, 120);
  var phone = clean(data.phone, 40);
  var email = clean(data.email, 160);
  if (!name || !phone) {
    return json({ ok: false, error: 'name and phone are required' });
  }

  var lock = LockService.getScriptLock();
  try {
    lock.waitLock(20000);
    var sheet = getSheet();
    sheet.appendRow([
      Utilities.formatDate(new Date(), 'Asia/Kolkata', 'yyyy-MM-dd HH:mm:ss'),
      name,
      phone,
      email,
      clean(data.country, 80),
      clean(data.product, 120),
      clean(data.quantity, 80),
      clean(data.details, 4000),
      clean(data.sample, 10),
      clean(data.page, 300),
      clean(data.method, 20),
      clean(data.id, 60)
    ]);
  } catch (err) {
    return json({ ok: false, error: String(err) });
  } finally {
    try {
      lock.releaseLock();
    } catch (ignore) {}
  }

  if (NOTIFY_EMAIL) {
    try {
      MailApp.sendEmail({
        to: NOTIFY_EMAIL,
        subject: 'New website enquiry: ' + name + ' - ' + clean(data.product, 80),
        body: [
          'A new enquiry was saved in the GreenMate Website Enquiries sheet.',
          '',
          'Name: ' + name,
          'Phone / WhatsApp: ' + phone,
          'Email: ' + email,
          'Country: ' + clean(data.country, 80),
          'Product: ' + clean(data.product, 120),
          'Quantity: ' + clean(data.quantity, 80),
          'Sample: ' + clean(data.sample, 10),
          'Method: ' + clean(data.method, 20),
          'Page: ' + clean(data.page, 300),
          'Reference: ' + clean(data.id, 60),
          '',
          'Details:',
          clean(data.details, 4000)
        ].join('\n')
      });
    } catch (err) {
      // The row is already saved; a mail failure must not fail the enquiry.
    }
  }

  return json({ ok: true });
}

function getSheet() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sheet = ss.getSheetByName(SHEET_NAME);
  if (!sheet) {
    sheet = ss.insertSheet(SHEET_NAME);
  }
  if (sheet.getLastRow() === 0) {
    sheet.appendRow(HEADERS);
    sheet.getRange(1, 1, 1, HEADERS.length).setFontWeight('bold');
    sheet.setFrozenRows(1);
  }
  return sheet;
}

function clean(value, max) {
  return String(value == null ? '' : value)
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, ' ')
    .trim()
    .slice(0, max);
}

function json(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

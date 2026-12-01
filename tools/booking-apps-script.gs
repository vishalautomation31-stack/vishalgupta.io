/**
 * vishalgupta.io bookings: the free-call requests from the site's booking screen land in this Google Sheet.
 *
 * Set-up (once, about five minutes, in your own Google account; nothing here is shared with anyone):
 *   1. Make a new Google Sheet called "Website bookings".
 *   2. In it: Extensions > Apps Script. Delete what is there and paste this whole file. Save.
 *   3. Deploy > New deployment > type "Web app". Execute as: Me. Who has access: Anyone. Deploy.
 *   4. Google asks you to authorise it (it only writes to this sheet, and can email you if you turn that on).
 *   5. Copy the Web app URL (it ends in /exec) and send it to Claude. It goes into content/site.yaml as booking_endpoint.
 *
 * Each booking becomes one row: when it came in, the day and time asked for (India time), name, business,
 * WhatsApp or email, what they want to talk about, and the page it came from. Check the sheet daily.
 * Later, to get an email for every booking, set NOTIFY_BY_EMAIL to true and deploy again (Deploy > Manage
 * deployments > edit > New version). The email goes to the Google account that owns this script, so the
 * address never appears on the website.
 */
const SHEET = 'Bookings';
const NOTIFY_BY_EMAIL = false;
const HEADERS = ['Received (India time)', 'Day asked for', 'Time asked for (India)', 'Name', 'Business', 'WhatsApp or email', 'Wants to talk about', 'From page', 'Status'];

function sheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(SHEET);
  if (!sh) {
    sh = ss.insertSheet(SHEET);
    sh.appendRow(HEADERS);
    sh.setFrozenRows(1);
    sh.getRange(1, 1, 1, HEADERS.length).setFontWeight('bold');
  }
  return sh;
}

function clean_(v, max) {
  return String(v == null ? '' : v).replace(/[\u0000-\u001f]/g, ' ').trim().slice(0, max);
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function doPost(e) {
  let data;
  try { data = JSON.parse(e.postData.contents); } catch (err) { return json_({ ok: false, error: 'bad request' }); }
  if (data.website) return json_({ ok: true });                       // the hidden field: only bots fill it in
  const name = clean_(data.name, 80), contact = clean_(data.contact, 120);
  const day = clean_(data.day, 20), time = clean_(data.time, 10);
  if (!name || !contact || !/^\d{4}-\d{2}-\d{2}$/.test(day) || !/^\d{2}:\d{2}$/.test(time)) {
    return json_({ ok: false, error: 'missing details' });
  }
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    const row = [Utilities.formatDate(new Date(), 'Asia/Kolkata', 'yyyy-MM-dd HH:mm'), day, time, name,
                 clean_(data.business, 120), contact, clean_(data.topic, 1000), clean_(data.page, 120), 'new'];
    sheet_().appendRow(row);
  } finally {
    lock.releaseLock();
  }
  if (NOTIFY_BY_EMAIL) {
    MailApp.sendEmail(Session.getEffectiveUser().getEmail(), 'New free call: ' + name + ', ' + day + ' ' + time,
      'Name: ' + name + '\nBusiness: ' + clean_(data.business, 120) + '\nContact: ' + contact +
      '\nWhen (India time): ' + day + ' ' + time + '\nTopic: ' + clean_(data.topic, 1000));
  }
  return json_({ ok: true });
}

function doGet() {
  return json_({ ok: true, service: 'vishalgupta.io bookings' });   // lets the site check the link works
}

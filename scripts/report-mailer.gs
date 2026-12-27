/**
 * Truck Atlas reports: runs in the owner's own Google account (script.google.com) and emails each report
 * from the map's Report button to that same account, starred, marked important and labeled.
 *
 * Setup, one time:
 *   1. script.google.com > New project. Replace everything in the editor with this file. Save.
 *   2. Pick "setup" next to the Run button and press Run. Allow the permissions. A test email arrives.
 *   3. Deploy > New deployment > gear > Web app. Execute as: Me. Who has access: Anyone. Deploy.
 *   4. The Web app URL (ends in /exec) goes in REPORT_URL in report.js.
 * It never reads mail and has no address in it: reports only ever go to the account that runs it.
 */
var LABEL = 'Atlas reports';
var MAX_A_DAY = 60;                       // Gmail allows 100 emails a day from scripts; the rest stays free for you
var MAX_PICTURES = 5;
var MAX_POST = 14 * 1024 * 1024;          // characters: about 10 MB of pictures

function setup() {
  mail_({ id: 'test', kind: 'app', about: 'Test', place: '', fields: [['Description', 'Your Truck Atlas report mailer works.']], pictures: [] });
}

function doGet() {
  return ContentService.createTextOutput('Truck Atlas reports: running.');
}

function doPost(e) {
  var lock = LockService.getScriptLock();
  try {
    var text = e && e.postData && e.postData.contents || '';
    if (!text || text.length > MAX_POST) return answer_({ ok: false, drop: true, message: 'empty or too big' });
    var report = check_(text);
    if (!report) return answer_({ ok: false, drop: true, message: 'not a report' });

    lock.waitLock(30000);
    // A phone with a weak signal can send the same report twice: only the first one is mailed
    var cache = CacheService.getScriptCache();
    if (cache.get(report.id)) return answer_({ ok: true, message: 'already have it' });
    var props = PropertiesService.getScriptProperties();
    var day = Utilities.formatDate(new Date(), 'America/New_York', 'yyyy-MM-dd');
    var count = props.getProperty('day') === day ? Number(props.getProperty('count')) || 0 : 0;
    if (count >= MAX_A_DAY) return answer_({ ok: false, message: 'full for today' });

    mail_(report);
    cache.put(report.id, '1', 21600);
    props.setProperties({ day: day, count: String(count + 1) });
    return answer_({ ok: true });
  } catch (err) {
    console.error(err);
    return answer_({ ok: false, message: 'try again later' });
  } finally {
    lock.releaseLock();
  }
}

/** Anyone can post to a public address, so take only what looks like one of our reports. */
function check_(text) {
  var r;
  try { r = JSON.parse(text); } catch (err) { return null; }
  if (!r || (r.kind !== 'road' && r.kind !== 'app') || !/^[\w-]{8,40}$/.test(r.id) || !Array.isArray(r.fields) || !r.fields.length) return null;
  var fields = r.fields.slice(0, 20).filter(Array.isArray).map(function (f) { return [line_(f[0], 40), String(f[1] == null ? '' : f[1]).slice(0, 4000)]; });
  var pictures = (Array.isArray(r.pictures) ? r.pictures : []).slice(0, MAX_PICTURES).filter(function (p) {
    return typeof p === 'string' && p.slice(0, 4) === '/9j/';   // JPEG only
  });
  return { id: r.id, kind: r.kind, about: line_(r.about, 60), place: line_(r.place, 100), fields: fields, pictures: pictures };
}

function line_(v, max) { return String(v == null ? '' : v).replace(/[\r\n\t]+/g, ' ').slice(0, max); }

function html_(v) {
  return String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/\r?\n/g, '<br>');
}

function mail_(r) {
  var subject = '[Atlas ' + r.kind + ' report] ' + r.about + (r.place ? ' - ' + r.place : '') + ' (' + r.id + ')';
  var rows = r.fields.slice();
  var spot = rows.filter(function (f) { return f[0] === 'Coordinates'; }).map(function (f) { return /^(-?\d{1,2}\.\d+), (-?\d{1,3}\.\d+)$/.exec(f[1]); })[0];
  if (spot) rows.push(['Google Maps', 'https://www.google.com/maps/search/?api=1&query=' + spot[1] + '%2C' + spot[2]]);
  var plain = rows.map(function (f) { return f[0] + ': ' + f[1]; }).join('\n');
  var table = '<table cellpadding="8" style="border-collapse:collapse;font:15px sans-serif">' + rows.map(function (f) {
    return '<tr><th align="left" valign="top" style="border-bottom:1px solid #ddd">' + html_(f[0]) + '</th><td style="border-bottom:1px solid #ddd">' + html_(f[1]) + '</td></tr>';
  }).join('') + '</table>';
  var files = r.pictures.map(function (p, i) {
    return Utilities.newBlob(Utilities.base64Decode(p), 'image/jpeg', 'picture' + (i + 1) + '.jpg');
  });
  var me = Session.getEffectiveUser().getEmail();
  var message = GmailApp.createDraft(me, subject, plain, { htmlBody: table, attachments: files, name: 'Truck Atlas reports' }).send();
  // The report is on its way: a hiccup in the extras below must not make the phone send it again
  try {
    var thread = message.getThread();
    thread.addLabel(GmailApp.getUserLabelByName(LABEL) || GmailApp.createLabel(LABEL));
    thread.moveToInbox();
    thread.markImportant();
    message.star();
    message.markUnread();
  } catch (err) { console.error(err); }
}

function answer_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

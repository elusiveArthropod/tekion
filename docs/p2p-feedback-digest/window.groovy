import java.time.*
import java.time.format.DateTimeFormatter

// Report window = the <hours> before this run (set by the "Report period" branch).
// hours = 0 means lifetime (everything since go-live).
// Records are fetched from 7 days before the window, so feedback clicked inside the
// window on an older question is still counted.
def zone = ZoneId.of('Asia/Kolkata')
long h = 24
try { h = (hours ?: 24).toString().toBigDecimal().longValue() } catch (Exception e) { h = 24 }
if (h < 0) h = 24
def lbl = (binding.hasVariable('label') && label) ? label.toString() : (h == 0 ? 'since go-live' : 'last ' + h + ' hours')

long endMs = System.currentTimeMillis()
long startMs = h == 0 ? 0L : endMs - h * 60 * 60 * 1000
long fetchFromMs = h == 0 ? 0L : startMs - 7L * 24 * 60 * 60 * 1000
def fmt = DateTimeFormatter.ofPattern('dd MMM yyyy, HH:mm')
def e = Instant.ofEpochMilli(endMs).atZone(zone)
def windowDisplay = h == 0 ? ('All records to ' + e.format(fmt) + ' IST') :
  (Instant.ofEpochMilli(startMs).atZone(zone).format(fmt) + ' to ' + e.format(fmt) + ' IST')
result = [start: startMs, end: endMs, fetchFrom: fetchFromMs, hours: h, label: lbl,
          windowDisplay: windowDisplay,
          dateDisplay: e.format(DateTimeFormatter.ofPattern('EEE, dd MMM yyyy'))]

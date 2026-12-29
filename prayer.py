# Today's prayer times for Dhaka, worked out from the position of the sun, so it needs no internet.
# Fajr and Isha: 18 degrees (Karachi), Asr: Hanafi. A mosque may be some minutes off: the page says so.
import datetime
import math
import time

LATITUDE, LONGITUDE, ZONE = 23.8103, 90.4125, 6.0    # Dhaka


def sun(day):
    # (declination, equation of time in hours) at noon of that day
    d = day.toordinal() - datetime.date(2000, 1, 1).toordinal() + 0.5 - ZONE / 24
    g = math.radians(357.529 + 0.98560028 * d)
    q = 280.459 + 0.98564736 * d
    along = math.radians(q + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g))
    tilt = math.radians(23.439 - 0.00000036 * d)
    right = math.degrees(math.atan2(math.cos(tilt) * math.sin(along), math.cos(along))) / 15
    return math.asin(math.sin(tilt) * math.sin(along)), (q / 15 - right + 12) % 24 - 12


def times(day):
    # name -> hours after midnight
    low, equation = sun(day)
    noon = 12 + ZONE - LONGITUDE / 15 - equation
    here = math.radians(LATITUDE)

    def away(height):
        # Hours between noon and the moment the sun stands at this height (in degrees)
        up = math.sin(math.radians(height))
        return math.degrees(math.acos((up - math.sin(here) * math.sin(low)) / (math.cos(here) * math.cos(low)))) / 15
    asr = math.degrees(math.atan(1 / (2 + math.tan(abs(here - low)))))
    return {"ফজর": noon - away(-18), "সূর্যোদয়": noon - away(-0.833), "যোহর": noon + 1 / 60, "আসর": noon + away(asr),
            "মাগরিব": noon + away(-0.833), "এশা": noon + away(-18)}


def clock(hours):
    minutes = round(hours * 60)
    return f"{(minutes // 60 - 1) % 12 + 1}:{minutes % 60:02d} {'AM' if minutes // 60 % 24 < 12 else 'PM'}"


PAGE = """<!doctype html><html lang="bn"><meta charset="utf-8"><title>Bob: time and prayer times</title><style>
body{margin:0;min-height:100vh;display:grid;place-items:center;background:linear-gradient(160deg,#081226,#12305f 70%%,#1e6ee6);color:#eaf2ff;font-family:"Segoe UI","Nirmala UI",sans-serif}
main{width:min(92vw,560px);text-align:center}h1{font-size:84px;font-weight:600;margin:0}p{color:#9db4dd;margin:4px 0 28px}
div{display:flex;justify-content:space-between;padding:16px 26px;margin:8px 0;border-radius:18px;background:#ffffff14;font-size:23px}
div.next{background:#ffffff;color:#0b2a66;font-weight:600}small{color:#9db4dd}</style>
<main><h1 id="now"></h1><p>%s, Dhaka</p>%s<br><small>Worked out from the sun (18&deg;, Hanafi Asr). Your mosque may differ by some minutes.</small></main>
<script>const t=()=>document.getElementById("now").textContent=new Date().toLocaleTimeString("en-US",{timeZone:"Asia/Dhaka",hour:"numeric",minute:"2-digit"});t();setInterval(t,1000)</script></html>"""


def page(now=None):
    here = datetime.datetime.fromtimestamp(now or time.time(), datetime.timezone(datetime.timedelta(hours=ZONE)))
    at = here.hour + here.minute / 60
    today = times(here.date())
    coming = next((name for name, hours in today.items() if hours > at and name != "সূর্যোদয়"), "ফজর")
    rows = "".join(f'<div{" class=next" if name == coming else ""}><span>{name}</span><span>{clock(hours)}</span></div>'
                   for name, hours in today.items())
    return PAGE % (here.strftime("%A, %d %B %Y"), rows)

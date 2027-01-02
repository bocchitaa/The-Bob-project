# Today's prayer times for your city, worked out from the position of the sun, so it needs no internet.
# Fajr and Isha: 18 degrees. Asr: Hanafi where most people follow that, else the earlier one. A mosque may differ: the page says so.
import datetime
import math
import time

# (latitude, longitude, how many shadows long Asr waits: 2 is Hanafi)
CITIES = {
    "Abu Dhabi": (24.45, 54.38, 1), "Accra": (5.56, -0.2, 1), "Algiers": (36.75, 3.06, 1), "Amman": (31.95, 35.93, 1),
    "Amsterdam": (52.37, 4.9, 1), "Ankara": (39.93, 32.86, 1), "Athens": (37.98, 23.73, 1), "Baghdad": (33.31, 44.37, 1),
    "Bahawalpur": (29.4, 71.68, 2), "Barishal": (22.7, 90.37, 2), "Beirut": (33.89, 35.5, 1), "Bengaluru": (12.97, 77.59, 2),
    "Berlin": (52.52, 13.4, 1), "Birmingham": (52.48, -1.9, 1), "Brussels": (50.85, 4.35, 1), "Cairo": (30.04, 31.24, 1),
    "Cape Town": (-33.92, 18.42, 1), "Casablanca": (33.57, -7.59, 1), "Chattogram": (22.36, 91.78, 2),
    "Chicago": (41.88, -87.63, 1), "Colombo": (6.93, 79.86, 1), "Cumilla": (23.46, 91.18, 2), "Dakar": (14.72, -17.47, 1),
    "Dallas": (32.78, -96.8, 1), "Damascus": (33.51, 36.28, 1), "Delhi": (28.61, 77.21, 2), "Dhaka": (23.8103, 90.4125, 2),
    "Doha": (25.29, 51.53, 1), "Dubai": (25.2, 55.27, 1), "Faisalabad": (31.42, 73.08, 2), "Hamburg": (53.55, 9.99, 1),
    "Houston": (29.76, -95.37, 1), "Hyderabad": (17.39, 78.49, 2), "Islamabad": (33.68, 73.05, 2), "Istanbul": (41.01, 28.98, 1),
    "Jakarta": (-6.21, 106.85, 1), "Jeddah": (21.49, 39.19, 1), "Johannesburg": (-26.2, 28.05, 1), "Kabul": (34.53, 69.17, 2),
    "Karachi": (24.86, 67.01, 2), "Khartoum": (15.5, 32.56, 1), "Khulna": (22.81, 89.56, 2), "Kolkata": (22.57, 88.36, 2),
    "Kuala Lumpur": (3.14, 101.69, 1), "Kuwait City": (29.38, 47.99, 1), "Lagos": (6.52, 3.38, 1), "Lahore": (31.55, 74.34, 2),
    "London": (51.51, -0.13, 1), "Los Angeles": (34.05, -118.24, 1), "Madrid": (40.42, -3.7, 1), "Male": (4.18, 73.51, 1),
    "Manchester": (53.48, -2.24, 1), "Mecca": (21.42, 39.83, 1), "Medina": (24.47, 39.61, 1), "Melbourne": (-37.81, 144.96, 1),
    "Montreal": (45.5, -73.57, 1), "Mumbai": (19.08, 72.88, 2), "Muscat": (23.59, 58.41, 1), "Mymensingh": (24.75, 90.41, 2),
    "Nairobi": (-1.29, 36.82, 1), "New York": (40.71, -74.01, 1), "Oslo": (59.91, 10.75, 1), "Paris": (48.86, 2.35, 1),
    "Rajshahi": (24.37, 88.6, 2), "Rangpur": (25.75, 89.25, 2), "Riyadh": (24.71, 46.68, 1), "Rome": (41.9, 12.5, 1),
    "Sarajevo": (43.86, 18.41, 1), "Singapore": (1.35, 103.82, 1), "Stockholm": (59.33, 18.07, 1), "Sydney": (-33.87, 151.21, 1),
    "Sylhet": (24.9, 91.87, 2), "Tashkent": (41.3, 69.24, 2), "Tehran": (35.69, 51.39, 1), "Tokyo": (35.68, 139.69, 1),
    "Toronto": (43.65, -79.38, 1), "Tripoli": (32.89, 13.19, 1), "Tunis": (36.81, 10.18, 1), "Vienna": (48.21, 16.37, 1),
    "Washington": (38.91, -77.04, 1),
}
BANGLA = ("Dhaka", "Chattogram", "Khulna", "Rajshahi", "Sylhet", "Barishal", "Rangpur", "Mymensingh", "Cumilla")
NAMES = {"Fajr": "ফজর", "Sunrise": "সূর্যোদয়", "Dhuhr": "যোহর", "Asr": "আসর", "Maghrib": "মাগরিব", "Isha": "এশা"}


def zone(now=None):
    # Hours ahead of London's winter time, as this PC has it on that day
    return datetime.datetime.fromtimestamp(now or time.time()).astimezone().utcoffset().total_seconds() / 3600


def city(chosen):
    # The one you chose. In the time of Bangladesh it is Dhaka until you choose another one. Else ""
    return chosen if chosen in CITIES else "Dhaka" if zone() == 6 else ""


def sun(day, ahead):
    # (declination, equation of time in hours) at noon of that day
    d = day.toordinal() - datetime.date(2000, 1, 1).toordinal() + 0.5 - ahead / 24
    g = math.radians(357.529 + 0.98560028 * d)
    q = 280.459 + 0.98564736 * d
    along = math.radians(q + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g))
    tilt = math.radians(23.439 - 0.00000036 * d)
    right = math.degrees(math.atan2(math.cos(tilt) * math.sin(along), math.cos(along))) / 15
    return math.asin(math.sin(tilt) * math.sin(along)), (q / 15 - right + 12) % 24 - 12


def times(day, where, ahead):
    # name -> hours after midnight
    latitude, longitude, shadows = CITIES[where]
    low, equation = sun(day, ahead)
    noon = 12 + ahead - longitude / 15 - equation
    here = math.radians(latitude)

    def away(height):
        # Hours between noon and the moment the sun stands at this height (in degrees), or None if it never does
        up = (math.sin(math.radians(height)) - math.sin(here) * math.sin(low)) / (math.cos(here) * math.cos(low))
        return math.degrees(math.acos(up)) / 15 if -1 <= up <= 1 else None
    day_half = away(-0.833)
    dark = away(-18)
    # Far north the summer night never gets dark enough: then a part of the night is taken, as many mosques do
    part = (24 - 2 * day_half) * 18 / 60
    dark = day_half + part if dark is None else min(dark, day_half + part) if abs(latitude) > 48 else dark
    asr = math.degrees(math.atan(1 / (shadows + math.tan(abs(here - low)))))
    return {"Fajr": noon - dark, "Sunrise": noon - day_half, "Dhuhr": noon + 1 / 60, "Asr": noon + away(asr),
            "Maghrib": noon + day_half, "Isha": noon + dark}


def clock(hours):
    minutes = round(hours * 60)
    return f"{(minutes // 60 - 1) % 12 + 1}:{minutes % 60:02d} {'AM' if minutes // 60 % 24 < 12 else 'PM'}"


PAGE = """<!doctype html><html><meta charset="utf-8"><title>Bob: time and prayer times</title><style>
body{margin:0;min-height:100vh;display:grid;place-items:center;background:linear-gradient(160deg,#081226,#12305f 70%%,#1e6ee6);color:#eaf2ff;font-family:"Segoe UI","Nirmala UI",sans-serif}
main{width:min(92vw,560px);text-align:center}h1{font-size:84px;font-weight:600;margin:0}p{color:#9db4dd;margin:4px 0 28px}
div{display:flex;justify-content:space-between;padding:16px 26px;margin:8px 0;border-radius:18px;background:#ffffff14;font-size:23px}
div.next{background:#ffffff;color:#0b2a66;font-weight:600}small{color:#9db4dd}</style>
<main><h1 id="now"></h1><p>%s, %s</p>%s<br><small>Worked out from the sun (18&deg;, %s Asr), in the time of this PC. Your mosque may differ.</small></main>
<script>const t=()=>document.getElementById("now").textContent=new Date().toLocaleTimeString("en-US",{hour:"numeric",minute:"2-digit"});t();setInterval(t,1000)</script></html>"""


def page(where, now=None):
    here = datetime.datetime.fromtimestamp(now or time.time())
    at = here.hour + here.minute / 60
    today = times(here.date(), where, zone(now))
    coming = next((name for name, hours in today.items() if hours > at and name != "Sunrise"), "Fajr")
    rows = "".join(f'<div{" class=next" if name == coming else ""}><span>{NAMES[name] if where in BANGLA else name}</span><span>{clock(hours)}</span></div>'
                   for name, hours in today.items())
    return PAGE % (here.strftime("%A, %d %B %Y"), where, rows, "Hanafi" if CITIES[where][2] == 2 else "standard")

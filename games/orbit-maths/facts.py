"""Orbit Maths -- the real figures, each with where and when it was read. They are stored (the sheets must always work and stay exact), and each is shown with
the day it was read. The About panel also reads Wikipedia summaries live (app-4-kit.js) and names the day; the operator and agency pages do not allow a web
page to read them, so the stored figures are what the sheets use."""

DATE_READ = "2026-12-24"

SOURCES = {
    "earth": {"title": "Earth Fact Sheet", "publisher": "NASA (NSSDC)", "url": "https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html"},
    "moon": {"title": "Moon Fact Sheet", "publisher": "NASA (NSSDC)", "url": "https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html"},
    "iss": {"title": "Space Station Facts and Figures", "publisher": "NASA",
            "url": "https://www.nasa.gov/international-space-station/space-station-facts-and-figures/"},
    "falcon": {"title": "Falcon 9 Full Thrust", "publisher": "Wikipedia", "url": "https://en.wikipedia.org/wiki/Falcon_9_Full_Thrust"},
    "light": {"title": "Speed of light in vacuum", "publisher": "NIST", "url": "https://physics.nist.gov/cgi-bin/cuu/Value?c"},
}

# key: (value as text, unit code, what it is, source id)
FIGURES = {
    "earth_radius": ("6378.137", "km", "Earth's radius at the equator", "earth"),
    "earth_escape": ("11.186", "km/s", "Speed needed to leave the Earth (escape velocity)", "earth"),
    "earth_gravity": ("9.82", "m/s2", "Gravity at the Earth's surface", "earth"),
    "earth_orbit_speed": ("29.78", "km/s", "Earth's average speed around the Sun", "earth"),
    "moon_distance": ("384400", "km", "Average distance from the Earth to the Moon", "moon"),
    "moon_gravity": ("1.62", "m/s2", "Gravity at the Moon's surface", "moon"),
    "iss_period": ("90", "min", "Time the Space Station takes for one orbit (about)", "iss"),
    "iss_mass": ("419725", "kg", "Mass of the Space Station", "iss"),
    "iss_length": ("109", "m", "Length of the Space Station, end to end", "iss"),
    "f9_mass": ("549000", "kg", "Falcon 9 mass at liftoff", "falcon"),
    "f9_payload": ("22800", "kg", "Falcon 9 most cargo to low orbit (not reused)", "falcon"),
    "f9_thrust": ("7607", "kN", "Falcon 9 first stage thrust at sea level", "falcon"),
    "f9_engines": ("9", "engines", "Falcon 9 first stage engines", "falcon"),
    "light_speed": ("299792.458", "km/s", "Speed of light in a vacuum", "light"),
}


def value(key):
    return FIGURES[key][0]


def source(sid):
    return dict(SOURCES[sid], date_read=DATE_READ)

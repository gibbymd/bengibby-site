"""Towns covered by the town pages and the Hill AFB hub.

lat/lon are town centers, used only for drive-time estimates.
zips are the ZIP codes Realtor.com reports listing data for; several towns
share a ZIP, and the pages say so.
"""

TOWNS = [
    dict(slug="layton", name="Layton", county="Davis County", census="Layton city, Utah",
         zillow="Layton", zips=["84040", "84041"], district="Davis School District",
         lat=41.0602, lon=-111.9711),
    dict(slug="kaysville", name="Kaysville", county="Davis County", census="Kaysville city, Utah",
         zillow="Kaysville", zips=["84037"], district="Davis School District",
         lat=41.0352, lon=-111.9386),
    dict(slug="farmington", name="Farmington", county="Davis County", census="Farmington city, Utah",
         zillow="Farmington", zips=["84025"], district="Davis School District",
         lat=40.9805, lon=-111.8874),
    dict(slug="syracuse", name="Syracuse", county="Davis County", census="Syracuse city, Utah",
         zillow="Syracuse", zips=["84075"], district="Davis School District",
         lat=41.0894, lon=-112.0647),
    dict(slug="clearfield", name="Clearfield", county="Davis County", census="Clearfield city, Utah",
         zillow="Clearfield", zips=["84015"], district="Davis School District",
         lat=41.1108, lon=-112.0261),
    dict(slug="clinton", name="Clinton", county="Davis County", census="Clinton city, Utah",
         zillow="Clinton", zips=["84015"], district="Davis School District",
         lat=41.1397, lon=-112.0505),
    dict(slug="west-point", name="West Point", county="Davis County", census="West Point city, Utah",
         zillow="West Point", zips=["84015"], district="Davis School District",
         lat=41.1183, lon=-112.0841),
    dict(slug="south-weber", name="South Weber", county="Davis County", census="South Weber city, Utah",
         zillow="South Weber", zips=["84405"], district="Davis School District",
         lat=41.1324, lon=-111.9302),
    dict(slug="roy", name="Roy", county="Weber County", census="Roy city, Utah",
         zillow="Roy", zips=["84067"], district="Weber School District",
         lat=41.1616, lon=-112.0263),
    dict(slug="riverdale", name="Riverdale", county="Weber County", census="Riverdale city, Utah",
         zillow="Riverdale", zips=["84405"], district="Weber School District",
         lat=41.1769, lon=-112.0039),
    dict(slug="ogden", name="Ogden", county="Weber County", census="Ogden city, Utah",
         zillow="Ogden", zips=["84401", "84403", "84404"], district="Ogden School District",
         lat=41.2230, lon=-111.9738),
    dict(slug="mountain-green", name="Mountain Green", county="Morgan County",
         census="Mountain Green CDP, Utah", zillow="Mountain Green", zips=["84050"],
         district="Morgan School District", lat=41.1430, lon=-111.7916),
]

# Which towns share each ZIP, so pages can say so plainly.
ZIP_NOTES = {
    "84015": "shared by Clearfield, Clinton, West Point and Sunset",
    "84405": "shared by Riverdale, South Weber, South Ogden, Washington Terrace and Uintah",
    "84050": "shared by Mountain Green and Morgan",
    "84040": "east Layton",
    "84041": "west Layton",
    "84401": "central and west Ogden",
    "84403": "east bench and south Ogden",
    "84404": "north and west Ogden, Farr West and Marriott-Slaterville",
}

# Destinations for drive times. Gate points are set from OpenStreetMap; see README.
PLACES = {
    "south_gate": dict(name="Hill AFB South Gate", lat=None, lon=None),
    "west_gate": dict(name="Hill AFB West Gate", lat=None, lon=None),
    "north_gate": dict(name="Hill AFB North Gate", lat=None, lon=None),
    "slc": dict(name="downtown Salt Lake City", lat=40.7608, lon=-111.8910),
    "ogden": dict(name="downtown Ogden", lat=41.2230, lon=-111.9738),
}

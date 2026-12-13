"""
Configuration for the Spittal-Peterhead cable-lay weather-window model.

Every number here is either SOURCED (reference in the comment) or an
ASSUMPTION. The sensitivity runs in analysis.py vary the assumptions, so
change values here rather than in the analysis code.
"""

# --------------------------------------------------------------------------
# Route
# --------------------------------------------------------------------------
# SOURCED: SSEN Transmission project page - 166 km, 2 GW HVDC link between
# Sinclair's Bay (Caithness) and Rattray Head (Aberdeenshire).
# Consultation booklet (Sept 2024): marine cable installation planned 2027-2028;
# water depths ~1-106 m below LAT; landfall HDD exits at ~10 m water depth.
ROUTE_KM = 166.0

# ERA5 sample points along the route (decimal degrees, west negative).
# ASSUMPTION: the exact route is not public at this resolution. ERA5 waves are
# on a 0.5 deg grid (~50 km), so these are grid nodes a little offshore of each
# landfall plus one mid-route node. Nearshore waves at the landfalls themselves
# will be smaller than ERA5 shows here (see README, limitations).
SITES = {
    "north": {"lat": 58.5, "lon": -2.5, "label": "Off Sinclair's Bay"},
    "mid":   {"lat": 58.0, "lon": -2.5, "label": "Outer Moray Firth"},
    "south": {"lat": 57.5, "lon": -1.5, "label": "Off Rattray Head"},
}

# Which data site represents each stretch of route (km from Sinclair's Bay).
SITE_BY_KM = [(0.0, 55.0, "north"), (55.0, 110.0, "mid"), (110.0, ROUTE_KM, "south")]

# Hindcast period. ASSUMPTION: a standard 30-year climatology. Earlier ERA5
# years exist but are less reliable before satellite altimetry.
START_YEAR = 1995
END_YEAR = 2024

# --------------------------------------------------------------------------
# Operations
# --------------------------------------------------------------------------
# duration_h    : time the operation takes once started
# contingency_h : DNV "estimated unforeseen time"; reference period
#                 TR = duration + contingency. DNV default when unforeseen time
#                 is not identified: TR = 2 x duration.
# hs_design_m   : design limit on significant wave height (Hs)
# wind_max_ms   : limit on 10 m mean wind speed
#
# Limits - SOURCED ranges, chosen values are ASSUMPTIONS:
#  - Lay: Springer handbook chapter on HVDC cables - max waves for laying are
#    "around 2-2.5 m Hs", governed by allowable cable tension.
#  - Jointing: Design and Installation of High Voltage Cables at Sea (WIT
#    Press) - jointing is more restricted than laying; Hs 2.5 m for the
#    default OrcaFlex vessel, Hs <= 2 m with their conservative approach.
#  - Wind: NorNed RAM study - jointing possible up to 15 m/s wind.
#  - Pull-in: no public source found for this route; ASSUMPTION based on
#    pull-in being more motion-sensitive than lay (floating cable bight).
OPERATIONS = {
    "pull_in": {"duration_h": 24, "contingency_h": 24, "hs_design_m": 2.0, "wind_max_ms": 15.0},
    "lay_leg": {"duration_h": 12, "contingency_h": 12, "hs_design_m": 2.5, "wind_max_ms": 15.0},
    "joint":   {"duration_h": 48, "contingency_h": 24, "hs_design_m": 2.5, "wind_max_ms": 15.0},
}

# ASSUMPTION: average surface-lay progress including slowdowns at crossings
# and nearshore. Modern cable-lay vessels can lay at 1-2 km/h at best
# (Thunder Said Energy vessel database), so 0.5 km/h is deliberately lower.
LAY_RATE_KM_PER_H = 0.5

# ASSUMPTION: one offshore joint mid-route (the full cable length may exceed
# one vessel load). Set to None to model one continuous lay.
JOINT_AT_KM = 83.0

# Campaign start dates tested: the 1st of each month.
START_MONTHS = list(range(1, 13))

# --------------------------------------------------------------------------
# DNV alpha factors (forecast uncertainty)
# --------------------------------------------------------------------------
# SOURCED: DNV (2011) Rules for Planning and Execution of Marine Operations,
# Pt 1 Ch 2, as reproduced in the Wikipedia "Weather window" article.
# ASSUMPTION / TO CHECK: the current standard, DNV-ST-N001, has more detailed
# tables (forecast levels, monitoring). Check the current table before quoting.
# Rows: TR upper bound (h). Columns: design Hs bands 1-2 m, 2-4 m, >4 m.
ALPHA_TABLE = {
    12: (0.68, 0.76, 0.80),
    24: (0.63, 0.71, 0.75),
    48: (0.56, 0.64, 0.67),
    72: (0.51, 0.59, 0.63),
}

# Set False to treat the hindcast as a perfect forecast (sensitivity only).
APPLY_ALPHA = True

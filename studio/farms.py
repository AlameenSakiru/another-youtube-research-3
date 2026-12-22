"""What was in the country's grain bins and pastures at the start of January 2026, state by state, in days of food for one person.

Source: US Department of Agriculture (NASS), read on 22 December 2026.
  Grain Stocks, 12 January and 31 March 2026: corn and wheat by state on 1 December 2025; US totals for soybeans and rice.
  Crop Production 2025 and Small Grains 2026: harvests by state, used to share out what USDA does not print by state.
  Cattle, 30 January 2026: cattle and calves by state on 1 January 2026.
  Potato Stocks, 17 December 2025: potatoes in storage by state on 1 December 2025.
Not counted: sorghum, sugar, hogs, chickens, fish, and food in factories and warehouses. So the real total is a little higher.
"""
KCAL = 2000.0                                                # what one person eats in a day
KG = dict(corn=25.40, wheat=27.22, soy=27.22)                # kilograms in a bushel (56, 60 and 60 pounds)
PER_KG = dict(corn=3650, wheat=3270, soy=4460, rice=3650, potato=770)      # kilocalories per kilogram, USDA food tables (yellow corn grain, hard red winter wheat, raw soybeans, white rice, raw potato)
COW = 430_000                                                # kilocalories of meat on an average animal, calves included: about 180 kg of boneless meat

# corn, 1,000 bushels, 1 December 2025, farms and elevators together
CORN = dict(IA=2277129, IL=2043732, MN=1540636, NE=1549533, SD=919505, IN=903497, KS=581145, WI=527550, ND=526666, OH=489400, MO=464200, MI=316532, KY=160973, CO=115732, NC=90417, PA=82840)
# corn off the farm where USDA hides the farm part; 400,000 thousand bushels on farms are shared out by harvest below
CORN_OFF = dict(TX=72559, LA=36599, TN=34940, MS=22058, MD=20504, GA=18036, AR=17643, WA=13866, OK=13360, VA=12494, DE=10022, AL=9679, ID=8870, CA=7550, SC=6530, AZ=3528, NY=2027, OR=1521, FL=883, WV=599, UT=390)
CORN_HIDDEN_FARMS = 400000
CORN_CROP = dict(TX=288900, MS=155700, LA=152470, AR=143780, TN=140130, GA=94435, MD=70110, NY=60900, OK=59170, VA=59640, AL=50160, SC=51060, DE=32852, ID=30305, WA=31375, NJ=10787, FL=8835, CA=12975, AZ=2574, OR=17700, MT=10164, WY=7830, NM=7612, UT=5676, WV=4743)
# wheat, 1,000 bushels, 1 December 2025; the withheld states' 103,382 are left out
WHEAT = dict(KS=351269, ND=256106, WA=142320, OK=130536, MT=128177, ID=77198, MN=63278, OH=61493, TX=61399, SD=48464, IL=42382, NE=39820, MI=39508, CO=34403, IN=27505, OR=26399, MO=21904, CA=6970, NC=6138, LA=3253, IA=3159, AR=2040)
# soybeans: US stock on 1 December 2025, shared out by the 2025 harvest (12 states that print it; the rest left out)
SOY_US, SOY_CROP_US = 3287070, 4261038
SOY_CROP = dict(IL=639375, IA=595630, MN=371175, IN=323085, NE=313745, MO=276500, OH=258640, SD=237820, ND=223905, KS=196425, AR=141350, WI=113120)
# rice: million hundredweight of rough rice on 1 December 2025, shared out by the 2025 harvest; about 70% is left after milling
RICE_CWT, RICE_CROP = 137e6, dict(AR=93449, CA=44024, LA=30963, MO=15867, MS=11665, TX=10739)
# cattle and calves, 1,000 head, 1 January 2026
CATTLE = dict(TX=12100, NE=6150, KS=5850, CA=5050, OK=4650, MO=3850, SD=3550, IA=3450, WI=3250, CO=2550, ID=2500, MT=2140, MN=2100, KY=1820, ND=1730, FL=1580, TN=1560, AR=1560, PA=1400, NY=1390, VA=1320, OH=1230, OR=1210, AL=1200, NM=1190, WY=1160, MI=1120, WA=1120, IL=980, GA=970, AZ=870, IN=820,
              MS=800, UT=760, NC=690, LA=680, NV=420, WV=365, SC=280, VT=220, MD=155, HI=135, ME=71, CT=44, MA=30, NH=28, NJ=24, AK=19, DE=10.5, RI=3.8)
# potatoes in storage, 1,000 hundredweight, 1 December 2025
POTATO = dict(ID=95000, WA=52000, OR=20500, WI=19300, ND=17900, CO=17500, MI=12800, ME=12700, MN=11000, NE=6600)
_HID = sum(CORN_CROP.values())

# Water that needs no pump. Treated: comes out of the tap. Raw: you have to fetch it and boil it. (name, longitude, latitude, radius in km)
TAPS = [("New York", -73.95, 40.73, 24), ("Boston", -71.08, 42.36, 22), ("San Francisco", -122.44, 37.76, 12), ("Portland", -122.66, 45.52, 16), ("Seattle", -122.33, 47.61, 18), ("Salt Lake City", -111.89, 40.73, 18)]
RAW = [("Phoenix canals", -112.0, 33.45, 42), ("Los Angeles Aqueduct", -118.40, 34.12, 32),
       ("pools Las Vegas", -115.14, 36.15, 30), ("pools Los Angeles", -117.95, 33.95, 75), ("pools San Diego", -117.08, 32.88, 40), ("pools Riverside", -117.30, 33.95, 45), ("pools Phoenix", -111.95, 33.50, 60), ("pools Tucson", -110.93, 32.25, 28)]


def grain(code):
    """Stored grain, soybeans, rice and potatoes in million person-days."""
    corn = CORN.get(code, 0) + CORN_OFF.get(code, 0) + CORN_HIDDEN_FARMS * CORN_CROP.get(code, 0) / _HID; soy = SOY_US * SOY_CROP.get(code, 0) / SOY_CROP_US; rice = RICE_CWT * 45.36 * .70 * RICE_CROP.get(code, 0) / sum(RICE_CROP.values())
    return (corn * 1e3 * KG["corn"] * PER_KG["corn"] + WHEAT.get(code, 0) * 1e3 * KG["wheat"] * PER_KG["wheat"] + soy * 1e3 * KG["soy"] * PER_KG["soy"] + rice * PER_KG["rice"] + POTATO.get(code, 0) * 1e3 * 45.36 * PER_KG["potato"]) / KCAL / 1e6


def cattle(code): return CATTLE.get(code, 0) * 1e3 * COW / KCAL / 1e6


def stock(code): return grain(code), cattle(code)


if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import census
    P = {k: v for k, v in census.POP.items() if k != "DC"}; tot = sum(P.values()); G = {c: grain(c) for c in P}; C = {c: cattle(c) for c in P}
    print("cattle head", sum(CATTLE.values()) * 1e3, "| days of food for everyone: grain", round(sum(G.values()) * 1e6 / tot), "cattle", round(sum(C.values()) * 1e6 / tot)); print("Iowa alone feeds the country for", round((G["IA"] + C["IA"]) * 1e6 / tot), "days")
    o = sorted(P, key=lambda c: -(G[c] + C[c])); s = 0
    for k, c in enumerate(o): s += G[c] + C[c]; print(f"{c} {(G[c] + C[c]) * 1e6 / P[c]:.0f}d ({s / (sum(G.values()) + sum(C.values())):.0%})", end="  ")
    print()

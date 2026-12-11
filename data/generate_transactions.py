"""Generate a SYNTHETIC dataset of Indian bank-statement transactions for BudgetWise.

Every row is made up. Descriptions mimic real narration formats (UPI, POS, ACH,
IMPS/NEFT, BBPS bill pay, ATM) with noise: reference numbers, legal company names
(e.g. Swiggy appears as BUNDL TECHNOLOGIES), truncation, mixed case and typos.

Use it to build and debug the training pipeline. Accuracy measured on it is NOT a
real-world result; replace or extend it with real, anonymised transactions.

Run:  python data/generate_transactions.py   -> writes data/synthetic_transactions.csv
"""

import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

random.seed(42)

# Write next to this script, wherever it is run from
OUTPUT = Path(__file__).parent / "synthetic_transactions.csv"

# ---------------------------------------------------------------------------
# Merchants per category: (merchant id, [how it can appear on a statement], (min, max) amount)
# ---------------------------------------------------------------------------
MERCHANTS = {
    "Food": [
        ("swiggy",      ["SWIGGY", "Swiggy Limited", "BUNDL TECHNOLOGIES", "SWIGGY INSTAMART", "SWGY"], (89, 900)),
        ("zomato",      ["ZOMATO", "Zomato Ltd", "ZOMATO MEDIA PVT LTD", "ZOMATOONLINE"], (99, 950)),
        ("blinkit",     ["BLINKIT", "GROFERS INDIA", "BLINK COMMERCE PVT"], (60, 700)),
        ("zepto",       ["ZEPTO", "KIRANAKART TECHNOLOGIES", "ZEPTO MARKETPLACE"], (50, 650)),
        ("dominos",     ["DOMINOS PIZZA", "JUBILANT FOODWORKS", "DOMINO S PIZZA"], (199, 900)),
        ("mcdonalds",   ["MCDONALDS", "HARDCASTLE RESTAURANTS", "MC DONALDS"], (120, 600)),
        ("kfc",         ["KFC", "DEVYANI INTERNATIONAL", "KFC SANGAREDDY"], (150, 700)),
        ("starbucks",   ["STARBUCKS", "TATA STARBUCKS PVT LTD"], (250, 800)),
        ("chaipoint",   ["CHAI POINT", "MOUNTAIN TRAIL FOODS"], (40, 250)),
        ("canteen",     ["IITH CANTEEN", "HOSTEL MESS", "CAMPUS CAFE", "NIGHT CANTEEN"], (20, 250)),
        ("paradise",    ["PARADISE BIRYANI", "PARADISE FOOD COURT"], (250, 1200)),
        ("ccd",         ["CAFE COFFEE DAY", "COFFEE DAY GLOBAL"], (120, 500)),
        ("tiffins",     ["SRI SAI TIFFINS", "RAMU TIFFIN CENTRE", "UDUPI UPAHAR"], (30, 200)),
        ("bakery",      ["KAREEMS BAKERY", "SUBHAN BAKERY", "CAKE WALK"], (50, 600)),
    ],
    "Transport": [
        ("uber",        ["UBER INDIA", "UBER INDIA SYSTEMS", "UBERRIDES", "UBER TRIP"], (60, 900)),
        ("ola",         ["OLA", "ANI TECHNOLOGIES", "OLACABS"], (60, 850)),
        ("rapido",      ["RAPIDO", "ROPPEN TRANSPORTATION", "RAPIDO BIKE TAXI"], (25, 300)),
        ("irctc",       ["IRCTC", "IRCTC E TICKETING", "INDIAN RAILWAY CATERING"], (150, 2500)),
        ("metro",       ["HYDERABAD METRO RAIL", "L AND T METRO RAIL", "HMRL"], (20, 200)),
        ("ioc",         ["INDIAN OIL", "IOCL FUEL STATION", "INDIANOIL COCO"], (200, 2000)),
        ("hpcl",        ["HP PETROL PUMP", "HPCL", "HINDUSTAN PETROLEUM"], (200, 2000)),
        ("bpcl",        ["BHARAT PETROLEUM", "BPCL FUEL"], (200, 2000)),
        ("redbus",      ["REDBUS", "IBIBO GROUP REDBUS"], (400, 1800)),
        ("abhibus",     ["ABHIBUS", "ABHIBUS SERVICES"], (350, 1500)),
        ("fastag",      ["FASTAG RECHARGE", "NETC FASTAG", "PAYTM FASTAG"], (100, 1000)),
        ("indigo",      ["INDIGO", "INTERGLOBE AVIATION"], (2500, 9000)),
    ],
    "Entertainment": [
        ("netflix",     ["NETFLIX", "NETFLIX COM", "NETFLIX ENTERTAINMENT"], (149, 649)),
        ("spotify",     ["SPOTIFY", "SPOTIFY INDIA", "SPOTIFY AB"], (59, 179)),
        ("bookmyshow",  ["BOOKMYSHOW", "BIGTREE ENTERTAINMENT", "BMS"], (150, 1200)),
        ("pvr",         ["PVR", "PVR INOX LTD", "PVR CINEMAS"], (150, 900)),
        ("hotstar",     ["DISNEY HOTSTAR", "NOVI DIGITAL ENTERTAINMENT", "HOTSTAR"], (149, 899)),
        ("primevideo",  ["AMAZON PRIME", "PRIME VIDEO", "AMAZON PRIME MEMBERSHIP"], (179, 1499)),
        ("steam",       ["STEAM GAMES", "VALVE STEAMPOWERED", "STEAMPURCHASE"], (100, 2500)),
        ("youtube",     ["YOUTUBE PREMIUM", "GOOGLE YOUTUBE"], (129, 199)),
        ("jiocinema",   ["JIOCINEMA", "VIACOM18 MEDIA"], (29, 299)),
        ("gaming",      ["SMAAASH GAMING", "TIMEZONE ARCADE", "BOWLING ALLEY"], (200, 1200)),
    ],
    "Healthcare": [
        ("apollo",      ["APOLLO PHARMACY", "APOLLO PHARMACIES LTD", "APOLLO HOSPITALS"], (50, 2500)),
        ("medplus",     ["MEDPLUS", "OPTIVAL HEALTH SOLUTIONS", "MEDPLUS MART"], (40, 1500)),
        ("netmeds",     ["NETMEDS", "NETMEDS MARKETPLACE"], (150, 2000)),
        ("pharmeasy",   ["PHARMEASY", "API HOLDINGS PHARMEASY"], (150, 2000)),
        ("tata1mg",     ["TATA 1MG", "1MG TECHNOLOGIES", "TATA1MG HEALTHCARE"], (150, 2200)),
        ("yashoda",     ["YASHODA HOSPITALS", "YASHODA HOSPITAL SEC BAD"], (500, 6000)),
        ("practo",      ["PRACTO", "PRACTO TECHNOLOGIES"], (300, 1000)),
        ("medicals",    ["SRI VENKATESWARA MEDICALS", "SAI BALAJI MEDICAL HALL", "LAXMI MEDICALS"], (30, 800)),
        ("lalpath",     ["DR LAL PATHLABS", "LAL PATH LABS", "VIJAYA DIAGNOSTIC"], (300, 2500)),
    ],
    "Utilities": [
        ("airtel",      ["AIRTEL", "BHARTI AIRTEL", "AIRTEL PREPAID", "AIRTEL XSTREAM FIBER"], (199, 1200)),
        ("jio",         ["JIO", "RELIANCE JIO INFOCOMM", "JIO PREPAID RECHARGE"], (155, 999)),
        ("vi",          ["VODAFONE IDEA", "VI PREPAID", "VODAIDEA"], (179, 799)),
        ("tsspdcl",     ["TSSPDCL", "TS SOUTHERN POWER", "TGSPDCL ELECTRICITY"], (300, 3000)),
        ("bescom",      ["BESCOM", "BANGALORE ELECTRICITY"], (300, 2500)),
        ("actfiber",    ["ACT FIBERNET", "ATRIA CONVERGENCE", "ACT BROADBAND"], (599, 1499)),
        ("gas",         ["BHARATGAS", "INDANE GAS", "HP GAS LPG"], (800, 1100)),
        ("water",       ["HMWSSB", "HYD METRO WATER SUPPLY"], (150, 900)),
    ],
    "Rent": [
        ("nobroker",    ["NOBROKER", "NOBROKER TECHNOLOGIES", "NOBROKERHOOD"], (6000, 18000)),
        ("pg",          ["SUNRISE PG", "STAYZA PG", "SRI LAKSHMI PG FOR MEN", "COLIVE"], (5000, 12000)),
        ("landlord",    ["HOUSE RENT", "RENT", "FLAT RENT", "ROOM RENT"], (6000, 20000)),
    ],
    "Shopping": [
        ("amazon",      ["AMAZON PAY", "AMAZON SELLER SERVICES", "AMAZON IN", "AMZN MKTP"], (99, 6000)),
        ("flipkart",    ["FLIPKART", "FLIPKART INTERNET PVT", "FKRT"], (99, 8000)),
        ("myntra",      ["MYNTRA", "MYNTRA DESIGNS", "MYNTRA JABONG"], (299, 3500)),
        ("ajio",        ["AJIO", "RELIANCE RETAIL AJIO"], (299, 3000)),
        ("meesho",      ["MEESHO", "FASHNEAR TECHNOLOGIES"], (150, 1200)),
        ("dmart",       ["DMART", "AVENUE SUPERMARTS", "D MART HYDERABAD"], (150, 3500)),
        ("trends",      ["RELIANCE TRENDS", "TRENDS FOOTWEAR"], (400, 3000)),
        ("decathlon",   ["DECATHLON", "DECATHLON SPORTS INDIA"], (300, 5000)),
        ("croma",       ["CROMA", "INFINITI RETAIL"], (500, 25000)),
        ("nykaa",       ["NYKAA", "FSN E COMMERCE", "NYKAA FASHION"], (200, 2500)),
        ("ikea",        ["IKEA", "IKEA INDIA PVT LTD"], (300, 6000)),
        ("stationery",  ["SRI RAMA STATIONERY", "CAMPUS BOOK STORE", "XEROX AND STATIONERY"], (20, 600)),
    ],
    "Miscellaneous": [
        ("atm",         ["ATM CASH", "CASH WDL"], (500, 10000)),
        ("paytmwallet", ["PAYTM WALLET", "ONE97 COMMUNICATIONS", "ADD MONEY TO WALLET"], (100, 2000)),
        ("salon",       ["NATURALS SALON", "GREEN TRENDS", "JAWED HABIB"], (100, 900)),
        ("laundry",     ["UCLEAN LAUNDRY", "WASH AND FOLD", "DHOBI SERVICES"], (80, 600)),
        ("fees",        ["IITH FEE PAYMENT", "SBI COLLECT", "EXAM FEE"], (500, 25000)),
        ("donation",    ["TEMPLE DONATION", "GIVEINDIA", "MILAAP"], (100, 2000)),
        ("courier",     ["DTDC COURIER", "INDIA POST", "BLUEDART"], (50, 600)),
        ("insurance",   ["LIC PREMIUM", "ACKO GENERAL INSURANCE", "POLICYBAZAAR"], (500, 8000)),
    ],
}

# Fictional people for person-to-person transfers (labelled "Transfers")
FIRST = ["RAHUL", "PRIYA", "ARJUN", "SNEHA", "KIRAN", "ANUSHA", "VIKRAM", "DIVYA", "SAI", "MEGHANA",
         "ROHIT", "KAVYA", "ADITYA", "NIKHIL", "POOJA", "HARSHA", "TEJA", "LAVANYA", "VAMSI", "SRAVANI"]
LAST = ["KUMAR", "REDDY", "SHARMA", "RAO", "VERMA", "NAIDU", "GUPTA", "PATEL", "IYER", "SINGH", "K", "B", "M"]

BANKS = ["YESB", "ICIC", "HDFC", "SBIN", "AXIS", "UTIB", "KKBK", "PYTM", "IDFB"]
HANDLES = ["ybl", "okaxis", "okhdfcbank", "oksbi", "paytm", "ibl", "axl", "upi", "apl"]
CITIES = ["HYDERABAD", "SANGAREDDY", "SECUNDERABAD", "BANGALORE", "KANDI", "MUMBAI", "HYD"]
NOTES = ["Payment from Phone", "UPI", "Pay to Merchant", "NA", "", "Paid via app", "order", "payment"]
CATEGORY_NOTES = {
    "Food": ["food", "lunch", "dinner", "snacks"], "Transport": ["ride", "trip", "ticket"],
    "Rent": ["rent", "rent dec", "monthly rent", "pg rent"], "Transfers": ["", "split", "returning", "thanks", "trip share"],
    "Utilities": ["recharge", "bill"], "Shopping": ["order"], "Healthcare": ["medicines"],
    "Entertainment": ["subscription", "movie"], "Miscellaneous": [""],
}

CATEGORY_WEIGHTS = {
    "Food": 28, "Transport": 14, "Shopping": 15, "Transfers": 10, "Utilities": 8,
    "Miscellaneous": 8, "Entertainment": 7, "Healthcare": 6, "Rent": 4,
}


def ref(n=12):
    return "".join(random.choices("0123456789", k=n))


def vpa_for(name):
    handle = "".join(c for c in name.lower() if c.isalnum())[:12] or "merchant"
    return f"{handle}{random.choice(['', '.payu', 'online', ref(3)])}@{random.choice(HANDLES)}"


def note_for(category):
    return random.choice(NOTES + CATEGORY_NOTES.get(category, []))


def upi(name, category):
    """Several real-world UPI narration styles used by different banks."""
    bank, vpa, note = random.choice(BANKS), vpa_for(name), note_for(category)
    style = random.randint(1, 4)
    if style == 1:   # SBI-like
        return f"UPI/DR/{ref()}/{name}/{bank}/{vpa}/{note}"
    if style == 2:   # HDFC-like
        return f"UPI-{name}-{vpa}-{bank}0{ref(6)}-{ref()}-{note.upper()}"
    if style == 3:   # ICICI-like
        return f"UPI/{ref()}/{note or 'NA'}/{vpa}/{bank} Bank"
    return f"UPI {name} {ref(10)}"


def pos(name):
    style = random.randint(1, 2)
    if style == 1:
        return f"POS {ref(4)}XXXXXX{ref(4)} {name} {random.choice(CITIES)}"
    return f"POS/{name}/{random.choice(CITIES)}/{ref(6)}"


def ach(name):
    return random.choice([f"ACH D- {name}-{ref(8)}", f"NACH DR {name} {ref(10)}", f"SI {name} AUTOPAY {ref(6)}"])


def bill(name):
    return random.choice([f"BIL/BPAY/{ref(9)}/{name}", f"BBPS/{name}/{ref(10)}", f"BIL/ONL/{ref(9)}/{name}/{ref(6)}"])


def neft_imps(name, category):
    note = note_for(category)
    return random.choice([
        f"IMPS/P2A/{ref()}/{name}/{random.choice(BANKS)}/{note}",
        f"NEFT-{random.choice(BANKS)}0{ref(6)}-{name}-{note.upper()}",
        f"IMPS-{ref()}-{name}-{random.choice(BANKS)}-XXXX{ref(4)}",
    ])


def atm():
    return random.choice([
        f"ATM WDL/{ref(6)}/{random.choice(CITIES)}",
        f"ATW-{ref(4)}XXXXXX{ref(4)}-S1AW{ref(4)}-{random.choice(CITIES)}",
        f"NFS/CASH WDL/{ref(10)}/{random.choice(CITIES)}",
    ])


def describe(category, merchant_id, name):
    if merchant_id == "atm":
        return atm()
    if category == "Transfers":
        return random.choice([upi, upi, lambda n, c: neft_imps(n, c)])(name, category)
    if category == "Rent":
        return random.choice([upi, neft_imps])(name, category)
    if category == "Utilities":
        return random.choice([bill, bill, lambda n: upi(n, category)])(name)
    if category == "Entertainment" and random.random() < 0.4:
        return ach(name)
    if category in ("Shopping", "Food", "Healthcare") and random.random() < 0.25:
        return pos(name)
    return upi(name, category)


def add_noise(text):
    """Real statements are messy: truncated, oddly cased, occasional typo."""
    if random.random() < 0.25:                      # banks often cut narrations short
        text = text[: random.randint(30, 50)]
    if random.random() < 0.15:
        text = text.lower()
    if random.random() < 0.05 and len(text) > 10:    # drop one character (typo)
        i = random.randint(5, len(text) - 2)
        text = text[:i] + text[i + 1:]
    return text


def make_row(day):
    category = random.choices(list(CATEGORY_WEIGHTS), weights=CATEGORY_WEIGHTS.values())[0]
    if category == "Transfers":
        merchant_id = "p2p"
        name = f"{random.choice(FIRST)} {random.choice(LAST)}"
        amount = random.choice([random.randint(50, 2000), random.choice([100, 200, 500, 1000, 2000, 5000])])
    else:
        merchant_id, names, (lo, hi) = random.choice(MERCHANTS[category])
        name = random.choice(names)
        amount = round(random.uniform(lo, hi), random.choice([0, 0, 2]))
    return {
        "date": day.isoformat(),
        "description": add_noise(describe(category, merchant_id, name)),
        "amount": amount,
        "category": category,
        "merchant": merchant_id,   # for evaluation only (group split); real statements don't have this
    }


def main(n_rows=800, label_noise=0.02):
    start = date(2026, 6, 1)
    rows = [make_row(start + timedelta(days=random.randint(0, 182))) for _ in range(n_rows)]

    # A few labelling mistakes, like a real hand-labelled dataset
    for row in random.sample(rows, int(label_noise * n_rows)):
        row["category"] = random.choice([c for c in CATEGORY_WEIGHTS if c != row["category"]])

    df = pd.DataFrame(rows).sort_values("date", kind="stable").reset_index(drop=True)  # stable: same file every run
    df.to_csv(OUTPUT, index=False)
    print(f"Wrote {len(df)} rows\n{df.category.value_counts()}")


if __name__ == "__main__":
    main()

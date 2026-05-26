# -*- coding: utf-8 -*-
"""
generate_datasets.py
---------------------
Generates the six synthetic PCI hackathon datasets (DS1-DS6) described in
analysis.txt. Card numbers, app names and IDs are obfuscated/synthetic; the
schemas, row counts, value distributions and cross-dataset relationship
constraints follow the specification.

Run:  python generate_datasets.py
Output: ./data/*.csv  (UTF-8, comma-delimited, quoted where needed)
"""
import csv, os, re, random, datetime

RNG = random.Random(20260522)          # fixed seed -> reproducible
HERE = os.path.dirname(os.path.abspath(__file__))
ANALYSIS = os.path.join(HERE, "analysis.txt")
OUTDIR = os.path.join(HERE, "data")
os.makedirs(OUTDIR, exist_ok=True)

APP_CLASS = "Application Service"
DEPENDS = "Depends on::Used by"
MANAGES = "Manages::Managed by"

# Environment name -> obfuscated suffix embedded in From/To Application field
ENV_SUFFIX = {
    "Production": "Wrqnuvawbu",
    "DISASTER RECOVERY/BCP": "KIUKSMLF YEEYVXYM/ICR",
    "PRODUCTION": "WRQNUVWUBU",
    "Development": "Eskszwuobik",
    "PRODFIX": "QEKMVIX",
}

# ---------------------------------------------------------------------------
# 1. Parse the value pools out of analysis.txt
# ---------------------------------------------------------------------------
LINES = open(ANALYSIS, encoding="utf-8").read().splitlines()


def pool_after(substr, occurrence=1):
    """Comma-separated IDs in indented lines after the Nth header with substr."""
    seen = 0
    for i, ln in enumerate(LINES):
        if substr in ln:
            seen += 1
            if seen == occurrence:
                ids, j = [], i + 1
                while j < len(LINES):
                    s = LINES[j]
                    if s.strip() == "" or not s.startswith(" "):
                        break
                    ids += [p.strip() for p in s.split(",") if p.strip()]
                    j += 1
                return ids
    return []


def valcount_after(substr):
    """(value, count) pairs from 'value: N' lines after a header with substr."""
    for i, ln in enumerate(LINES):
        if substr in ln:
            out, j = [], i + 1
            while j < len(LINES):
                s = LINES[j]
                if s.strip() == "" or not s.startswith(" "):
                    break
                m = re.match(r"\s*(.+?):\s*(\d+)\s*$", s)
                if m:
                    v = m.group(1)
                    out.append(("" if v == "<BLANK>" else v, int(m.group(2))))
                j += 1
            return out
    return []


def dedup(seq):
    seen, out = set(), []
    for x in seq:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


DS1_POOL = dedup(pool_after("APP ID POOL", 1))
DS2_POOL = dedup(pool_after("APP ID POOL", 2))
DS3_POOL = dedup(pool_after("APP ID POOL", 3))
DS5_RESP = dedup(pool_after("RESPONDENT APP IDS", 1))
DS6_POOL = dedup(pool_after("APP IDS IN THIS DATASET", 1))
DS5_UP = valcount_after("UPSTREAM DEPENDENCY VALUES")
DS5_DOWN = valcount_after("DOWNSTREAM DEPENDENCY VALUES")

# ---------------------------------------------------------------------------
# 2. Synthetic ID generator (styled like the real obfuscated app IDs)
# ---------------------------------------------------------------------------
USED_IDS = set()
_ALNUM = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def new_id():
    while True:
        n = RNG.choices([2, 3, 4, 5, 6], weights=[6, 22, 34, 26, 12])[0]
        first = RNG.choice(_LETTERS if RNG.random() < 0.7 else "0123456789")
        cid = first + "".join(RNG.choice(_ALNUM) for _ in range(n - 1))
        if cid not in USED_IDS:
            USED_IDS.add(cid)
            return cid


def take_ids(n, *seed_pools):
    """Return n distinct, unused IDs, drawing from seed pools then synthesizing."""
    out = []
    for pool in seed_pools:
        for x in pool:
            if len(out) >= n:
                break
            if x not in USED_IDS:
                USED_IDS.add(x)
                out.append(x)
    while len(out) < n:
        out.append(new_id())
    return out

# ---------------------------------------------------------------------------
# 3. Obfuscated application-name generator
# ---------------------------------------------------------------------------
NAME_TOKENS = [
    "KAVK", "ZETFIVLG", "IRQUEKHUR", "HCEYUGA", "DATOHHBGR", "PNVOGKHHVVN",
    "TAPKGXTSAA", "VDU", "JIU", "DOIKN", "ZYU", "HUVY", "MIPKNVL", "VRCHLX",
    "AHQMSHU", "ARCSTJHVVN", "IAEU", "VFHSCK", "VNG", "HDXSSHY", "NAVOMTF",
    "MATQO", "DENVS", "HCCDS", "IMCZ", "ZEEERBAM", "KAVKBTZS", "NEPOSRZ",
    "JTK", "HPK", "LMRVORLS", "TAPKGXY", "JOPDRHSZRYS", "KAVKMTYH", "HEGBIVHB",
    "PNHYSHBFP", "LCEYS", "LBTYKKYDTL", "ARWCT", "YENKTBVBFOIR", "IAPUIGN",
    "ZTTKTXNM", "KEUUTHM", "NAVOMTF", "ETL", "HUB", "OUD", "JATN", "ZEVDLX",
    "KEDST", "WLCCTBJ", "PSUEAGJS", "HNF", "WCF", "ZYUDEF", "WRQMELZWAN",
    "JRGNIM", "HPRVIHHVVN", "OOZLHBBP", "PNHYRFHHVVN", "LNVORIYWFL",
]


def make_name():
    if RNG.random() < 0.08:                       # 'PREFIX - words' form
        head = RNG.choice(NAME_TOKENS)
        body = make_name()
        nm = f"{head} - {body}"
    else:
        nwords = RNG.choices([1, 2, 3, 4, 5], weights=[14, 33, 30, 15, 8])[0]
        words = []
        for _ in range(nwords):
            if RNG.random() < 0.55:
                w = RNG.choice(NAME_TOKENS)
            else:
                w = "".join(RNG.choice(_LETTERS)
                            for _ in range(RNG.randint(3, 13)))
            if RNG.random() < 0.12:               # trailing digit
                w += str(RNG.randint(1, 9))
            words.append(w)
        nm = " ".join(words)
    if RNG.random() < 0.18:                       # titlecase variant
        nm = nm.title()
    return nm


KNOWN_NAMES = {                                   # consistent with analysis samples
    "8AFN": "IRQUEKHUR KAVK HDOSNBZHEHTKYN KAVK KIUDRBIIGPOP",
    "8AQB": "VRCHLX VDU",
    "8BCKS": "DENVS MATQO NAVOMTF",
    "8BCC": "IRQUEKHUR HCEYUGA ZETFIVLG",
    "8BFL": "LCEYS",
    "88Y": "LBTYKKYDTL",
    "OK": "DOIKN JIU",
    "8T3K": "AHQMSHU VNG HDXSSHY",
    "MYF": "JOPDRHSZRYS KAVKMTYH",
    "IEVK": "AHQMSHU ARCSTJHVVN ZETFIVLG IAEU VFHSCK",
}
NAME_MAP = {}


def build_names(all_ids):
    for cid in sorted(all_ids):
        NAME_MAP[cid] = KNOWN_NAMES.get(cid, make_name())

# ---------------------------------------------------------------------------
# 4. Helpers: degree-based slot builder, exact-count lists, timestamps
# ---------------------------------------------------------------------------
def build_slots(ids, total, must=None, cap=10 ** 9, alpha=1.3):
    """List of length `total` of IDs; every `must` ID appears >=1, <=cap each,
    heavy-tailed frequency."""
    ids = list(ids)
    n = len(ids)
    must = set(must or [])
    assert must <= set(ids)
    assert len(must) <= total <= cap * n, f"infeasible: {len(must)}/{total}/{cap*n}"
    cnt = {i: 0 for i in ids}
    for i in must:
        cnt[i] = 1
    rem = total - len(must)
    w = {i: RNG.paretovariate(alpha) for i in ids}
    while rem > 0:
        avail = [i for i in ids if cnt[i] < cap]
        picks = RNG.choices(avail, weights=[w[i] for i in avail], k=rem)
        rem = 0
        for i in picks:
            if cnt[i] < cap:
                cnt[i] += 1
            else:
                rem += 1
    slots = []
    for i in ids:
        slots += [i] * cnt[i]
    RNG.shuffle(slots)
    return slots


def exact_list(spec):
    """Flatten {value: count} into a shuffled list."""
    out = []
    for v, c in spec.items():
        out += [v] * c
    RNG.shuffle(out)
    return out


def split_count(n_items, total, lo=1):
    c = [lo] * n_items
    for _ in range(total - lo * n_items):
        c[RNG.randrange(n_items)] += 1
    return c


COMMON_TS = [
    datetime.datetime(2024, 6, 6, 18, 40, 18),
    datetime.datetime(2021, 11, 14, 12, 24, 19),
    datetime.datetime(2021, 11, 14, 12, 23, 58),
    datetime.datetime(2026, 1, 22, 23, 17, 45),
    datetime.datetime(2026, 1, 22, 23, 16, 49),
    datetime.datetime(2026, 1, 22, 23, 18, 5),
    datetime.datetime(2024, 12, 17, 16, 46, 53),
    datetime.datetime(2024, 12, 17, 18, 23, 36),
    datetime.datetime(2025, 8, 14, 17, 35, 52),
    datetime.datetime(2025, 8, 20, 14, 46, 0),
    datetime.datetime(2024, 7, 3, 15, 25, 56),
    datetime.datetime(2021, 11, 14, 12, 20, 0),
]
_TS_START = datetime.datetime(2021, 1, 1)
_TS_SPAN = int((datetime.datetime(2026, 5, 15) - _TS_START).total_seconds())


def rand_ts():
    if RNG.random() < 0.6:
        return RNG.choice(COMMON_TS)
    return _TS_START + datetime.timedelta(seconds=RNG.randint(0, _TS_SPAN))


def ts_iso(ts):                       # DS1 / DS2
    return ts.strftime("%Y-%m-%d %H:%M:%S")


def ts_us(ts):                        # DS3
    return f"{ts.month}/{ts.day}/{ts.year} {ts.hour}:{ts.minute:02d}"


def render_app(appid, env):
    base = f"{appid}-{NAME_MAP.get(appid, appid)}"
    suf = ENV_SUFFIX.get(env)
    if suf and RNG.random() < 0.97:               # 'or <AppID>-<AppName>' variant
        return f"{base}-{suf}"
    return base

# ===========================================================================
# 5. Build edge structures for DS1, DS2, DS3
# ===========================================================================
print("Building dependency graph (DS1/DS2/DS3) ...")

# ---- DS1: 4385 PCI<->PCI edges, 447 parents, 406 children -----------------
ds1_universe = take_ids(max(459, 447), DS1_POOL)          # >= union of P & C
ds1_parents = ds1_universe[:447]
ds1_children = ds1_universe[-406:]                        # overlaps parents

ds1_p_slots = build_slots(ds1_parents, 4385, must=ds1_parents, cap=63, alpha=1.22)
ds1_c_slots = build_slots(ds1_children, 4385, must=ds1_children, cap=149, alpha=1.15)

d1_cons = exact_list({"Production": 3524, "DISASTER RECOVERY/BCP": 861})
d1_prov = exact_list({"Production": 3554, "DISASTER RECOVERY/BCP": 831})
d1_str = exact_list({"Always": 3081, "Infrequent": 712, "Cluster": 321,
                     "Occasional": 271})

ds1_edges = []
for k in range(4385):
    ds1_edges.append({
        "parent": ds1_p_slots[k], "child": ds1_c_slots[k],
        "cons_env": d1_cons[k], "prov_env": d1_prov[k],
        "reltype": DEPENDS, "strength": d1_str[k], "ts": rand_ts(),
    })

# ---- DS2: superset of DS1 -> 8270 rows, 469 parents, 1344 children --------
ds2_new_parents = take_ids(469 - 447, DS2_POOL)           # 22 new
ds2_new_children = take_ids(1344 - 406, DS2_POOL)         # 938 new
ds2_parents = ds1_parents + ds2_new_parents
ds2_children = ds1_children + ds2_new_children

ds2_p_slots = build_slots(ds2_parents, 3885, must=ds2_new_parents, cap=115, alpha=1.32)
ds2_c_slots = build_slots(ds2_children, 3885, must=ds2_new_children, cap=120, alpha=1.30)

d2_cons = exact_list({"Production": 3150, "DISASTER RECOVERY/BCP": 735})
d2_prov = exact_list({"Production": 3176, "DISASTER RECOVERY/BCP": 701,
                      "Development": 8})
d2_str = exact_list({"Always": 2892, "Infrequent": 643, "Cluster": 160,
                     "Occasional": 190})

ds2_extra = []
for k in range(3885):
    ds2_extra.append({
        "parent": ds2_p_slots[k], "child": ds2_c_slots[k],
        "cons_env": d2_cons[k], "prov_env": d2_prov[k],
        "reltype": DEPENDS, "strength": d2_str[k], "ts": rand_ts(),
    })
ds2_edges = ds1_edges + ds2_extra                          # DS1 strictly inside DS2

# ---- DS3: 9163 rows, 1765 parents, 441 children, shares ~3462 with DS2 ----
ds3_shared = RNG.sample(ds1_edges, 3462)                    # also in DS2 (DS1 subset)
SP = dedup(e["parent"] for e in ds3_shared)
SC = dedup(e["child"] for e in ds3_shared)
ds3_new_parents = take_ids(1765 - len(SP), DS3_POOL)
ds3_new_children = take_ids(441 - len(SC), DS3_POOL)
ds3_parents = SP + ds3_new_parents
ds3_children = SC + ds3_new_children

ds3_p_slots = build_slots(ds3_parents, 5701, must=ds3_new_parents, cap=63, alpha=1.55)
ds3_c_slots = build_slots(ds3_children, 5701, must=ds3_new_children, cap=300, alpha=1.02)

# fresh-row distributions = DS3 target minus what the shared rows already carry
def remainder(target, shared_vals):
    rem = dict(target)
    for v in shared_vals:
        rem[v] = rem.get(v, 0) - 1
    for v, c in rem.items():
        assert c >= 0, f"negative remainder for {v}: {c}"
    return {v: c for v, c in rem.items() if c > 0}

d3_cons = exact_list(remainder(
    {"Production": 7159, "DISASTER RECOVERY/BCP": 2004},
    [e["cons_env"] for e in ds3_shared]))
d3_prov = exact_list(remainder(
    {"Production": 5223, "PRODUCTION": 2061, "DISASTER RECOVERY/BCP": 1870,
     "Development": 8, "PRODFIX": 1},
    [e["prov_env"] for e in ds3_shared]))
d3_str = exact_list(remainder(
    {"Always": 6521, "Infrequent": 1415, "Cluster": 662, "Occasional": 565},
    [e["strength"] for e in ds3_shared]))
d3_type = exact_list(remainder(
    {DEPENDS: 9162, MANAGES: 1}, [DEPENDS] * 3462))

ds3_fresh = []
for k in range(5701):
    ds3_fresh.append({
        "parent": ds3_p_slots[k], "child": ds3_c_slots[k],
        "cons_env": d3_cons[k], "prov_env": d3_prov[k],
        "reltype": d3_type[k], "strength": d3_str[k], "ts": rand_ts(),
    })
ds3_edges = ds3_shared + ds3_fresh

# ---------------------------------------------------------------------------
# 6. Names + rendered From/To Application strings
# ---------------------------------------------------------------------------
graph_ids = set()
for e in ds1_edges + ds2_extra + ds3_fresh:
    graph_ids.add(e["parent"])
    graph_ids.add(e["child"])

# DS4 inventory IDs: real PCI app IDs that appear in the graph (priority order)
ds4_seed = dedup(ds1_parents + ds1_children + ds2_parents +
                 ds3_children + ds2_children + ds3_parents)
ds4_must = ["PCOZ", "LCRB", "JEQZT", "JDH", "HPU", "LNEDI", "GOQD", "EC",
            "KTCZP", "8BRC", "UA", "NNVC"]
ds4_ids = dedup([x for x in ds4_must if x in graph_ids] + ds4_seed)[:529]
while len(ds4_ids) < 529:                                  # safety
    ds4_ids.append(new_id())

build_names(graph_ids | set(ds4_ids))

for e in ds1_edges + ds2_extra + ds3_fresh:                # render each edge once
    e["from_app"] = render_app(e["parent"], e["cons_env"])
    e["to_app"] = render_app(e["child"], e["prov_env"])

# ---------------------------------------------------------------------------
# 7. Writers for the dependency datasets
# ---------------------------------------------------------------------------
def write_edges(path, edges, headers, type_field, strength_field, ts_fmt):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(headers)
        for e in edges:
            w.writerow([
                e["parent"], e["from_app"], e["cons_env"], APP_CLASS,
                e["reltype"], e["child"], e["to_app"], e["prov_env"],
                APP_CLASS, e["strength"], ts_fmt(e["ts"]),
            ])


DS1_HEADERS = ["Parent App ID", "From Application (Consumes)",
               "Consuming App Environment", "parent.sys_class_name", "Type",
               "Child App ID", "To Application (Provides)",
               "Providing App Environment", "child.sys_class_name",
               "Connection strength", "sys_updated_on"]
DS23_HEADERS = ["Parent App ID", "From Application (Consumes)",
                "Consuming App Environment", "parent.sys_class_name", "type",
                "Child App ID", "To Application (Provides)",
                "Providing App Environment", "child.sys_class_name",
                "connection_strength", "sys_updated_on"]

write_edges(os.path.join(OUTDIR, "DS1 - PCI Apps_PCI to PCI Dependencies_Final.csv"),
            ds1_edges, DS1_HEADERS, "Type", "Connection strength", ts_iso)
write_edges(os.path.join(OUTDIR, "DS2 - PCI Apps_All Downstream Dependencies_Final.csv"),
            ds2_edges, DS23_HEADERS, "type", "connection_strength", ts_iso)
write_edges(os.path.join(OUTDIR, "DS3 - PCI_Upstream_Dependencies_Final.csv"),
            ds3_edges, DS23_HEADERS, "type", "connection_strength", ts_us)
print("  DS1/DS2/DS3 written.")

# ===========================================================================
# 8. DS4 - BAM Report: All Apps with Cardholder Data (529 rows, 38 columns)
# ===========================================================================
print("Building DS4 inventory ...")

DS4_HEADERS = ["APPLICATION_ID", "WF_GUID", "MAINFRAME_ID", "CORRELATION_ID",
    "APPLICATION_NAME", "COMBO_DISTR_MAIN_ID", "LIFE_CYCLE_STATUS",
    "BUSINESS_GROUP", "LINE_OF_BUSINESS", "TECH_AREA", "TECH_GROUP",
    "APPLICATION_MNEMONIC_DISTRIBUTED_ID", "TECHNICAL_DESCRIPTION",
    "TECHNOLOGY_PORTFOLIO", "DATA_CLASSIFICATION", "DYNAMIC_WEB_SERVICE",
    "INSTALL_TYPE", "DEPLOYMENT_TYPE", "PCI",
    "PCI_NONEAPPLICABLE_PROCESSTRANSMIT", "PCI_NONEAPPLICABLE_STORE",
    "PCI_PRIMARYACCOUNTNUMBER_PROCESSTRANSMIT", "PCI_PRIMARYACCOUNTNUMBER_STORE",
    "PCI_TOKENIZEDPRIMARYACCOUNTNUMBER_PROCESSTRANSMIT",
    "PCI_TOKENIZEDPRIMARYACCOUNTNUMBER_STORE", "PCI_DOESASSETDETOKENIZEPAN",
    "PCI_FULLTRACKDATA_PROCESSTRANSMIT", "PCI_FULLTRACKDATA_STORE",
    "PCI_PERSONALIDENTIFICATIONNUMBER_PROCESSTRANSMIT",
    "PCI_PERSONALIDENTIFICATIONNUMBER_STORE", "PCI_DOESPANINCLEARTEXTLOGFILES",
    "FEEDS_SPLUNK", "PAA", "PAA_HOSTING_TYPE", "CLOUD_HOSTED_FLAG",
    "CLOUD_SERVICE_TYPE", "ENCRYPTS_DATA_AT_REST", "SENDS_DATA_EXTERNALLY"]
N4 = 529

BUSINESS_GROUP = {
    "CHIEF OPERATING OFFICE": 150, "CBL - PRODUCTS & CUSTOMER SEGMEN": 146,
    "CBL - CHANNELS": 72, "TECHNOLOGY": 59, "GPL AND WHOLESALE DIGITAL": 40,
    "WEALTH & INVESTMENT MANAGEMENT": 19, "CORPORATE RISK": 12, "FINANCE": 11,
    "MERCHANT SERVICES": 11, "COMMERCIAL BANKING": 4, "PUBLIC AFFAIRS": 2,
    "HUMAN RESOURCES": 2, "CORPORATE & INVESTMENT BANKING": 1}
TECH_AREA = {
    "TECHCT - CONSUMER TECHNOLOGY": 212,
    "TECHCOO - TECHNOLOGY CHIEF OPERATING OFFICE": 142,
    "TECHDTI - DIGITAL TECHNOLOGY AND INNOVATION": 52,
    "TECHCCIBT - COMMERCIAL, CORPORATE AND INVESTMENT BANKING TECHNOLOGY": 40,
    "TECHWIMT - WEALTH AND INVESTMENT MANAGEMENT TECHNOLOGY": 30,
    "TECHEFT - ENTERPRISE FUNCTIONS TECHNOLOGY": 26,
    "TECHCDO - TECHNOLOGY CHIEF DATA OFFICE": 16,
    "TECHCDE - TECHNOLOGY CYBER AND DEVELOPER EXPERIENCE": 7,
    "TECHCTO - CHIEF TECHNOLOGY OFFICE": 4}
DEPLOYMENT_TYPE = {
    "ON PREMISE (WELLS FARGO)": 253,
    "ON PREMISE (WELLS FARGO);PRIVATE CLOUD": 91, "PRIVATE CLOUD": 75,
    "ON PREMISE (THIRD PARTY)": 58, "PUBLIC CLOUD": 24,
    "ON PREMISE (WELLS FARGO);PUBLIC CLOUD": 9,
    "PRIVATE CLOUD;ON PREMISE (WELLS FARGO)": 8,
    "ON PREMISE (WELLS FARGO);PRIVATE CLOUD;PUBLIC CLOUD": 4,
    "PRIVATE CLOUD;PUBLIC CLOUD": 2,
    "PUBLIC CLOUD;ON PREMISE (WELLS FARGO);PRIVATE CLOUD": 2,
    "PUBLIC CLOUD;ON PREMISE (WELLS FARGO)": 1,
    "ON PREMISE (WELLS FARGO);PUBLIC CLOUD;PRIVATE CLOUD": 1,
    "ON PREMISE (THIRD PARTY);PUBLIC CLOUD": 1}
LOB_TOP = {
    "GLOBAL OPERATIONS": 127, "CONSUMER PAYMENTS AND DEPOSITS": 64,
    "CARDS AND PERSONAL LOANS": 60, "DIGITAL DATA AND AI": 50,
    "GPL AND WHOLESALE DIGITAL": 40, "BRANCH SYSTEMS AND TRANSFORMATION": 20,
    "CHIEF DATA OFFICE": 17, "CIO CONSUMER TECH": 14,
    "CHIEF ADMINISTRATIVE OFFICE": 13, "TRADITIONAL PRODUCT MANAGEMENT": 11,
    "MERCHANT SVCS": 11, "DATA ANALYTICS AND REPORTING": 10,
    "ENT COMP AND REM": 10, "FCRM": 8, "GENERAL MANAGEMENT": 7}
LOB_MINOR = ["PAYMENTS TECHNOLOGY", "CONSUMER LENDING", "DEPOSITS PRODUCTS",
    "ENTERPRISE RISK", "CUSTOMER REMEDIATION", "TREASURY MANAGEMENT",
    "FRAUD AND CLAIMS", "DIGITAL CHANNELS", "WHOLESALE LENDING",
    "INVESTMENT PLATFORMS", "CORE BANKING", "CARD SERVICING",
    "MERCHANT ACQUIRING", "REGULATORY REPORTING", "ENTERPRISE DATA",
    "CONTACT CENTER TECH", "MARKETING TECHNOLOGY", "FINANCIAL CRIMES",
    "OPERATIONS SUPPORT", "IDENTITY AND ACCESS", "PAYMENTS OPERATIONS",
    "COMMERCIAL CARDS", "ENTERPRISE PLATFORMS"]
TECH_GROUP_TOP = {
    "CTEDP - ENTERPRISE AND DATA PLATFORMS": 86,
    "TCOOONSOPS - TECH COO CONSUMER OPERATIONS": 77,
    "CTULNS - CONSUMER TECH UNSECURED LENDING AND MERCHANT SERVICES": 55,
    "CTCCPT - CONSUMER CRV AND PAYMENT TECHNOLOGY": 32,
    "CCIBTGPLT - GLOBAL PAYMENTS AND LIQUIDITY TECHNOLOGY": 30,
    "CTBSTT - BRANCH SYSTEM AND TRANSFORMATION TECHNOLOGY": 30,
    "TCOODFRAUD - TECH CHIEF OP OFFICE FRAUD AND CLAIMS TECH": 28,
    "EFTRFT - ENTERPRISE FUNCTIONS TECH RISK AND FINANCE TECHNOLOGY": 22,
    "TCOOSSO - TCOO SHARED SERVICES OPERATION": 18,
    "DTISSAT - STRATEGIC SERVICES AND ADVANCED TECHNOLOGY": 16,
    "DTIEDE - ENTERPRISE DIGITAL EXPERIENCE": 15,
    "DTIDCT - DIGITAL CAPABILITIES AND AI-ML": 13,
    "WIMTDTP - DIGITAL, TRADING, PERFORMANCE AND PLANNING TECH": 11,
    "CDOEDA - ENTERPRISE DATA ASSETS": 11,
    "TCOOCINT - TECH CHIEF OP OFFICE CUSTOMER IMPACT MANAGEMENT TECHNOLOGY": 10}
TECH_GROUP_MINOR = ["WIMTDSDC - DOMAIN SOLUTIONS AND DOMAIN CAPABILITIES",
    "DTICBD - COMMERCIAL BANKING DIGITAL", "CTPAYT - PAYMENTS TECHNOLOGY",
    "EFTEDT - ENTERPRISE DATA TECHNOLOGY", "CTOINFT - INFRASTRUCTURE TECH",
    "TCOOCLM - CLAIMS AND DISPUTES TECH", "CCIBTCBT - COMMERCIAL BANKING TECH",
    "CTDEPT - DEPOSITS TECHNOLOGY", "DTIAIML - AI AND ML PLATFORMS",
    "EFTRGT - REGULATORY TECHNOLOGY", "CTCARDT - CARD TECHNOLOGY",
    "TCOOIDM - IDENTITY MANAGEMENT TECH", "WIMTCORE - WIM CORE TECHNOLOGY",
    "CDOADV - ADVANCED ANALYTICS", "CTFRDT - FRAUD TECHNOLOGY",
    "CCIBTTMT - TREASURY MANAGEMENT TECH", "CTSERVT - SERVICING TECHNOLOGY",
    "DTICEX - CUSTOMER EXPERIENCE TECH", "EFTFINT - FINANCE TECHNOLOGY",
    "TCOOCONT - CONTACT CENTER TECHNOLOGY", "CTLNDT - LENDING TECHNOLOGY",
    "CCIBTMSV - MERCHANT SERVICES TECH", "CTORCH - ORCHESTRATION PLATFORMS"]

lob_spec = dict(LOB_TOP)
for nm, c in zip(LOB_MINOR, split_count(len(LOB_MINOR), N4 - sum(LOB_TOP.values()))):
    lob_spec[nm] = c
tg_spec = dict(TECH_GROUP_TOP)
for nm, c in zip(TECH_GROUP_MINOR,
                 split_count(len(TECH_GROUP_MINOR), N4 - sum(TECH_GROUP_TOP.values()))):
    tg_spec[nm] = c

col4 = {
    "LIFE_CYCLE_STATUS": {"DEPLOYED": 504, "BEING ASSEMBLED": 25},
    "BUSINESS_GROUP": BUSINESS_GROUP,
    "LINE_OF_BUSINESS": lob_spec,
    "TECH_AREA": TECH_AREA,
    "TECH_GROUP": tg_spec,
    "DATA_CLASSIFICATION": {"CONFIDENTIAL": 421, "RESTRICTED": 71,
        "INTERNAL USE": 30, "PROPRIETARY EXTERNAL": 6, "PUBLIC": 1},
    "DYNAMIC_WEB_SERVICE": {"NO": 492, "YES": 37},
    "INSTALL_TYPE": {"INTERNAL": 427, "EXTERNAL": 83, "MIXED": 19},
    "DEPLOYMENT_TYPE": DEPLOYMENT_TYPE,
    "PCI": {"YES": 507, "NO": 22},
    "PCI_NONEAPPLICABLE_PROCESSTRANSMIT": {"NO": 499, "YES": 28, "": 2},
    "PCI_NONEAPPLICABLE_STORE": {"NO": 371, "YES": 156, "": 2},
    "PCI_PRIMARYACCOUNTNUMBER_PROCESSTRANSMIT": {"YES": 465, "NO": 62, "": 2},
    "PCI_PRIMARYACCOUNTNUMBER_STORE": {"YES": 323, "NO": 204, "": 2},
    "PCI_TOKENIZEDPRIMARYACCOUNTNUMBER_PROCESSTRANSMIT": {"NO": 368, "YES": 159, "": 2},
    "PCI_TOKENIZEDPRIMARYACCOUNTNUMBER_STORE": {"NO": 415, "YES": 112, "": 2},
    "PCI_DOESASSETDETOKENIZEPAN": {"": 370, "NO": 115, "YES": 44},
    "PCI_FULLTRACKDATA_PROCESSTRANSMIT": {"NO": 502, "YES": 25, "": 2},
    "PCI_FULLTRACKDATA_STORE": {"NO": 520, "YES": 7, "": 2},
    "PCI_PERSONALIDENTIFICATIONNUMBER_PROCESSTRANSMIT": {"NO": 478, "YES": 49, "": 2},
    "PCI_PERSONALIDENTIFICATIONNUMBER_STORE": {"NO": 516, "YES": 11, "": 2},
    "PCI_DOESPANINCLEARTEXTLOGFILES": {"NO": 458, "": 48, "YES": 23},
    "FEEDS_SPLUNK": {"TRUE": 350, "FALSE": 176, "": 3},
    "PAA": {"NO": 426, "YES": 103},
    "CLOUD_HOSTED_FLAG": {"NO": 400, "YES": 129},
    "CLOUD_SERVICE_TYPE": {"NO SERVICE": 476, "PAAS": 28, "SAAS": 24, "IAAS": 1},
    "ENCRYPTS_DATA_AT_REST": {"Yes": 366, "No": 107, "": 56},
    "SENDS_DATA_EXTERNALLY": {
        "N/A - No data transmitted in/out of Wells Fargo": 345,
        "Both - Send/Receive": 125, "Data received from a Third Party": 30,
        "Data sent to a Third Party": 27, "": 2},
}
for cname, spec in col4.items():
    assert sum(spec.values()) == N4, (cname, sum(spec.values()))
col4_lists = {c: exact_list(s) for c, s in col4.items()}

# generated free-text / identifier columns
portfolios = dedup(["%s - %s" % (a, b)
    for a in ["WIMT", "CCIB", "CONSUMER", "INDIA", "ENTERPRISE", "DIGITAL",
              "PAYMENTS", "GPL", "MERCHANT", "RISK", "DATA", "CORE"]
    for b in ["ARCHITECTURE", "CORE TECHNOLOGY", "MVE", "PLATFORM SERVICES",
              "DIGITAL BANKING GATEWAY", "DATA SERVICES", "INTEGRATION",
              "CLOUD MIGRATION", "MODERNIZATION", "ANALYTICS", "SECURITY",
              "OPERATIONS", "CUSTOMER PORTALS"]])[:155]
desc_templates = [
    "THIS APPLICATION RUNS ON THE {x} ETL HUB SERVERS AND USES SHELL SCRIPTS "
    "AND CONFIGURATION FILES TO MANAGE SCHEDULED DATA DISTRIBUTION. IT "
    "TRANSFERS DATA THROUGH AUTOMATED JOB SCHEDULING AND SECURE FILE MOVEMENT "
    "PROCESSES TO DELIVER FILES TO INTERNAL SYSTEMS.",
    "{nm} IS AN EXTRACT, TRANSFORM, AND LOAD APPLICATION THAT COLLECTS, "
    "VALIDATES, TRANSFORMS, AND LOADS DATA INTO THE OPERATIONAL DATA STORE "
    "USING SCHEDULED WORKFLOWS, SCRIPTING, DATABASE PROCESSING, AND MESSAGING.",
    "SERVICE ORIENTED ARCHITECTURE (SOA) SERVICES APPLICATION SUPPORTING "
    "ACCOUNT OPENING AND MAINTENANCE PROCESSES FOR {nm}.",
    "THIS APPLICATION IS AN EXTERNAL APPLICATION PROGRAMMING INTERFACE (API) "
    "CHANNEL THAT EXPOSES SERVICES TO PARTNER AND DOWNSTREAM CONSUMERS.",
    "THIS APPLICATION IS THE END POINT FOR DATA ACROSS THE PAYMENTS SPACE AND "
    "PROCESSES CARDHOLDER RELATED TRANSACTIONS FROM MULTIPLE UPSTREAM FEEDS.",
]

# APPLICATION_ID: ~493 distinct numeric IDs across 529 rows
uniq_appids = []
seen_n = set()
while len(uniq_appids) < 493:
    v = str(RNG.randint(80000, 99999))
    if v not in seen_n:
        seen_n.add(v)
        uniq_appids.append(v)
app_id_col = uniq_appids + [RNG.choice(uniq_appids) for _ in range(N4 - 493)]
RNG.shuffle(app_id_col)

mainframe_codes = dedup("".join(RNG.choice(_ALNUM) for _ in range(2))
                        for _ in range(400))[:131]
mf_flags = [True] * 150 + [False] * (N4 - 150)
RNG.shuffle(mf_flags)

print("Building DS4 rows ...")
ds4_rows = []
for idx, cid in enumerate(ds4_ids):
    mf = RNG.choice(mainframe_codes) if mf_flags[idx] else ""
    combo = cid + (";" + mf if mf else "")
    guid = ("".join(RNG.choice(_ALNUM) for _ in range(8)) +
            "41597447PPL46335LQ7ICD" + "".join(RNG.choice(_ALNUM) for _ in range(2)))
    if RNG.random() < 0.80:
        corr = "VI-" + "".join(RNG.choice(_ALNUM) for _ in range(32))
    elif RNG.random() < 0.85:
        corr = ""
    else:
        corr = "".join(RNG.choice(_ALNUM) for _ in range(30))
    desc = RNG.choice(desc_templates).format(x=new_id(), nm=NAME_MAP[cid])
    install = col4_lists["INSTALL_TYPE"][idx]
    row = {
        "APPLICATION_ID": app_id_col[idx], "WF_GUID": guid, "MAINFRAME_ID": mf,
        "CORRELATION_ID": corr, "APPLICATION_NAME": NAME_MAP[cid],
        "COMBO_DISTR_MAIN_ID": combo,
        "APPLICATION_MNEMONIC_DISTRIBUTED_ID": cid,
        "TECHNICAL_DESCRIPTION": desc,
        "TECHNOLOGY_PORTFOLIO": RNG.choice(portfolios),
        "INSTALL_TYPE": install, "PAA_HOSTING_TYPE": install,
    }
    for c in col4_lists:
        row[c] = col4_lists[c][idx]
    ds4_rows.append(row)

with open(os.path.join(OUTDIR, "DS4 - BAM Report_All Apps with Cardholder Data.csv"),
          "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(DS4_HEADERS)
    for r in ds4_rows:
        w.writerow([r[h] for h in DS4_HEADERS])
print("  DS4 written.")

# ===========================================================================
# 9. DS5 - CDE End State Survey Responses (1718 rows, 3 columns)
# ===========================================================================
print("Building DS5 survey ...")
DS5_HEADERS = ["COMBO_DISTR_MAIN_ID",
    "Upstream - dependency (Where your App is receiving PAN From)",
    "Downstream - dependency (optional)"]

resp_universe = dedup(DS5_RESP + ds4_ids + ds1_parents)[:505]
while len(resp_universe) < 505:
    resp_universe.append(new_id())

HEAVY = [131, 61, 33, 27, 24, 19, 19, 18, 17, 16, 15, 15, 14, 13, 13, 13,
         12, 12, 12, 11, 11, 10, 10, 10, 10]                     # 25 -> 546
resp_counts = {}
for cid, c in zip(resp_universe[:25], HEAVY):
    resp_counts[cid] = c
rest = resp_universe[25:]
rest_slots = build_slots(rest, 1718 - sum(HEAVY), must=rest, cap=9, alpha=1.9)
for cid in rest:
    resp_counts[cid] = 0
for cid in rest_slots:
    resp_counts[cid] += 1

resp_col = []
for cid, c in resp_counts.items():
    resp_col += [cid] * c
RNG.shuffle(resp_col)
assert len(resp_col) == 1718

tail_ids = dedup(ds2_children + ds3_parents)


def value_column(pairs, total):
    col = []
    for v, c in pairs:
        col += [v] * c
    col = col[:total]
    while len(col) < total:
        col.append(RNG.choice(tail_ids))
    RNG.shuffle(col)
    return col


up_col = value_column(DS5_UP, 1718)
down_col = value_column(DS5_DOWN, 1718)

with open(os.path.join(OUTDIR, "DS5 - CDE End State Survey Responses.csv"),
          "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(DS5_HEADERS)
    for i in range(1718):
        w.writerow([resp_col[i], up_col[i], down_col[i]])
print("  DS5 written.")

# ===========================================================================
# 10. DS6 - PCI NO Apps with PAN in Splunk Logs (115 rows, 8 columns)
# ===========================================================================
print("Building DS6 splunk findings ...")
DS6_HEADERS = ["AppID", "PCI Flag", "Findings in Sept - December Logs",
    "Data Classification", "NGDC Neighborhood", "LOB", "PAN Example - For Email",
    "Stated Upstream Source"]
N6 = 115

DS6_DIST_IDS = ["8AKP", "8BCC", "8DEKT", "8EIV", "8NC1", "8NYD", "8TCLL",
    "8TCU", "8XE3", "9CPC", "6CNC", "6IVC", "6PNXRD", "6PNXUI", "HCV369",
    "HNULL", "HOGCN", "HTDKM", "IODMM", "JAED"]
ds6_ids = dedup(DS6_POOL + DS6_DIST_IDS)
if len(ds6_ids) >= N6:
    appid_col = RNG.sample(ds6_ids, N6)
else:
    appid_col = ds6_ids + [RNG.choice(ds6_ids) for _ in range(N6 - len(ds6_ids))]
RNG.shuffle(appid_col)

col6 = {
    "PCI Flag": {"NO": 111, "YES": 3, "": 1},
    "Findings in Sept - December Logs": {"True PAN": 111, "Updated BAM": 3,
                                         "1008966417": 1},
    "Data Classification": {"CONFIDENTIAL": 70, "INTERNAL USE": 33,
        "PROPRIETARY EXTERNAL": 8, "RESTRICTED": 2, "PUBLIC": 1,
        "WELLS FARGO CARD SER": 1},
    "NGDC Neighborhood": {"NH10 - Consumer Lending CDE": 22, "#N/A": 19,
        "NH04 - Wealth MGT CDE": 10, "NH06 - Wholesale Banking CDE": 10,
        "NH07 - Global Pay and Liquidity CDE": 10,
        "NH09 - Assisted Channels CDE": 9, "NH01 - Tech Enablement CDE": 7,
        "NH05 - Enterprise Services CDE": 6, "NH03 - Digital Channels CDE": 6,
        "NH14 - PAA (DMZ) CDE": 6, "NH02 - Core Banking CDE": 5,
        "NH08 - Data and Analytics Neighborhood": 4, "Revolving": 1},
    "LOB": {"CT": 36, "CCIBT": 24, "DTI": 15, "TCOO": 14, "WIMT": 10,
            "CTO": 5, "EFT": 4, "CDO": 3, "CS": 3, "": 1},
}
for cname, spec in col6.items():
    assert sum(spec.values()) == N6, (cname, sum(spec.values()))
col6_lists = {c: exact_list(s) for c, s in col6.items()}

up_src_spec = {"": 40, "PCOZ": 14, "User Entry": 14, "Written in documents": 5,
    "LCRB": 3, "JEQZT": 3, "JDH": 2, "Credit Bureaus": 2, "HPU": 2, "NNVC": 2,
    "LNEDI": 2, "GOQD": 2, "3RGN5": 2, "6CWC": 1, "Users writing in emails": 1,
    "EC": 1, "KTCZP": 1, "8BRC": 1, "UA": 1, "emails": 1}
up_src = []
for v, c in up_src_spec.items():
    up_src += [v] * c
up_src += [RNG.choice(tail_ids) for _ in range(N6 - len(up_src))]
RNG.shuffle(up_src)


def masked_pan():
    return f"{RNG.randint(100000, 999999)}xxxxxx{RNG.randint(0, 9999):04d}"


def pan_snippet():
    p1, p2, p3 = masked_pan(), masked_pan(), masked_pan()
    t = RNG.choice([
        '"DOC_FILE_NM", "oldValue": null, "value": "%s ecar.pdf"}, '
        '{"name": "CE_OBJ_STOR_ID", "oldValue": null, "value": "%s_FDR_RTLR"}' % (p1, p2),
        '{"id":"153025321933","attributes":{"accountnumber":"%s",'
        '"accountType":"BANK","preferences":[{"type":"PAPERLESS"}]}}' % p1,
        "and mm_chd_full_acct_no_chd_account_number in ('%s', '%s')\r\n"
        "order by mm_chd_full_acct_no" % (p1, p2),
        "SELECT * FROM rds_Customer_Exit_Reason WHERE ACCOUNT_NUMBER "
        "in ('%s', '%s', '%s')" % (p1, p2, p3),
        "/data/inbound/FDR_RTLR/%s_FDR_RTLR___20_2024.txt processed at "
        "runtime; record contained cardholder PAN in clear text" % p1,
    ])
    return t


with open(os.path.join(OUTDIR, "DS6 - PCI NO Apps with PAN in Splunk Logs.csv"),
          "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(DS6_HEADERS)
    for i in range(N6):
        w.writerow([
            appid_col[i], col6_lists["PCI Flag"][i],
            col6_lists["Findings in Sept - December Logs"][i],
            col6_lists["Data Classification"][i],
            col6_lists["NGDC Neighborhood"][i], col6_lists["LOB"][i],
            pan_snippet(), up_src[i],
        ])
print("  DS6 written.")

# ===========================================================================
# 11. Verification summary
# ===========================================================================
print("\n" + "=" * 70)
print("VERIFICATION")
print("=" * 70)


def stats(edges):
    from collections import Counter
    pc = Counter(e["parent"] for e in edges)
    cc = Counter(e["child"] for e in edges)
    return len(pc), len(cc), pc, cc


for nm, edges, tgt in [("DS1", ds1_edges, (4385, 447, 406)),
                       ("DS2", ds2_edges, (8270, 469, 1344)),
                       ("DS3", ds3_edges, (9163, 1765, 441))]:
    up, uc, pc, cc = stats(edges)
    od = [v for v in pc.values()]
    idg = [v for v in cc.values()]
    print(f"{nm}: rows={len(edges)} (target {tgt[0]})  "
          f"parents={up} (target {tgt[1]})  children={uc} (target {tgt[2]})")
    print(f"     out-degree min/mean/max={min(od)}/{sum(od)/len(od):.1f}/{max(od)}"
          f"   in-degree min/mean/max={min(idg)}/{sum(idg)/len(idg):.1f}/{max(idg)}")

ds1_set = set(id(e) for e in ds1_edges)
print(f"DS1 subset of DS2 : {all(id(e) in ds1_set for e in ds2_edges[:4385])}")
shared = set(id(e) for e in ds3_shared) & set(id(e) for e in ds2_edges)
print(f"DS2 / DS3 shared rows : {len(shared)} (target ~3462)")
selfloops = sum(1 for e in ds1_edges if e["parent"] == e["child"])
print(f"DS1 self-loops : {selfloops} (rare, expected)")
print(f"DS4 rows={len(ds4_rows)} (target 529)  distinct IDs={len(set(ds4_ids))}")
ds4set = set(ds4_ids)
cov = len(graph_ids & ds4set)
print(f"DS5 rows=1718  respondents={len(resp_universe)}  "
      f"overlap with DS4={len(set(resp_universe) & ds4set)*100//len(resp_universe)}%")
print(f"DS6 rows={N6}  distinct AppIDs={len(set(appid_col))}  "
      f"overlap with DS4={len(set(appid_col) & ds4set)*100//len(set(appid_col))}%")
print("\nAll six CSVs written to:", OUTDIR)

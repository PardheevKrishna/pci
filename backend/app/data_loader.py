"""Loads and normalizes the six PCI CSV datasets into one in-memory model.

Edge direction convention (from the BAM data dictionary):
    "From Application -> To Application means 'consumes from / depends on'".
    Parent = consumer, Child = provider.  PCI data therefore flows
    provider -> consumer.  Every Edge below stores (provider, consumer) so the
    graph can be read as a data-flow graph.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import pandas as pd

from .config import DATA_DIR, DS_FILES, ENV_SUFFIXES

# DS1/DS2/DS3 share an identical 11-column positional layout.
_EDGE_COLS = ["parent_id", "from_app", "cons_env", "parent_class", "reltype",
              "child_id", "to_app", "prov_env", "child_class", "strength",
              "updated"]


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------
def _truthy(value) -> Optional[bool]:
    """Normalize the mixed YES/NO/Yes/No/TRUE/FALSE/blank booleans in BAM."""
    s = str(value).strip().upper()
    if s in ("YES", "TRUE", "Y"):
        return True
    if s in ("NO", "FALSE", "N"):
        return False
    return None


def _base_id(value) -> str:
    """Strip the ';<mainframe-id>' suffix from a COMBO_DISTR_MAIN_ID."""
    return str(value).split(";")[0].strip()


def _clean_name(field_value: str, app_id: str) -> str:
    """Pull the application name out of a '<id>-<name>-<envsuffix>' string."""
    s = str(field_value).strip()
    if s.startswith(app_id + "-"):
        s = s[len(app_id) + 1:]
    for suffix in ENV_SUFFIXES:
        if s.endswith("-" + suffix):
            s = s[: -(len(suffix) + 1)]
            break
    return s.strip()


# --------------------------------------------------------------------------
# records
# --------------------------------------------------------------------------
@dataclass
class AppRecord:
    """One application as attested in the BAM inventory (DS4)."""
    app_id: str
    name: str
    in_bam: bool = True
    pci_flag: Optional[bool] = None
    lifecycle: str = ""
    business_group: str = ""
    line_of_business: str = ""
    tech_area: str = ""
    tech_group: str = ""
    data_classification: str = ""
    deployment_type: str = ""
    pan_process: Optional[bool] = None       # processes/transmits clear PAN
    pan_store: Optional[bool] = None         # stores clear PAN
    crn_process: Optional[bool] = None       # processes tokenized PAN (CRN)
    crn_store: Optional[bool] = None
    detokenizes: Optional[bool] = None       # can detokenize CRN -> PAN
    fulltrack_process: Optional[bool] = None
    fulltrack_store: Optional[bool] = None
    pin_process: Optional[bool] = None
    pin_store: Optional[bool] = None
    pan_in_logs: Optional[bool] = None       # writes PAN to clear-text logs
    feeds_splunk: Optional[bool] = None
    cloud_hosted: Optional[bool] = None
    sends_external: str = ""

    @property
    def handles_clear_pan(self) -> bool:
        """True if BAM attests the app processes/transmits or stores clear PAN."""
        return bool(self.pan_process) or bool(self.pan_store)


@dataclass
class Edge:
    """An aggregated provider -> consumer dependency (data flows this way)."""
    provider: str
    consumer: str
    datasets: set = field(default_factory=set)
    strengths: dict = field(default_factory=dict)   # strength -> instance count
    environments: set = field(default_factory=set)
    instances: int = 0
    last_updated: Optional[pd.Timestamp] = None

    @property
    def confidence(self) -> str:
        """metadata = authoritative BAM edge; inferred = survey/Splunk only."""
        return "metadata" if self.datasets & {"DS1", "DS2", "DS3"} else "inferred"

    @property
    def dominant_strength(self) -> str:
        if not self.strengths:
            return "Unknown"
        return max(self.strengths, key=self.strengths.get)


@dataclass
class Dataset:
    apps: dict                    # app_id -> AppRecord (BAM inventory, DS4)
    edges: list                   # list[Edge]
    nodes: dict                   # app_id -> {"name", "in_bam"}
    survey: list                  # DS5 normalized records
    splunk: list                  # DS6 normalized records
    row_counts: dict              # raw CSV row counts per dataset

    @property
    def app_ids(self) -> set:
        return set(self.nodes.keys())


# --------------------------------------------------------------------------
# loader
# --------------------------------------------------------------------------
def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / DS_FILES[name], dtype=str, keep_default_na=False)


def _resolve(value: str, universe: set) -> Optional[str]:
    """Best-effort resolution of a free-text dependency value to an app id."""
    s = str(value).strip()
    if not s or s in universe:
        return s if s in universe else None
    for sep in (" - ", " -", "- ", "-", " ", "/"):
        head = s.split(sep)[0].strip()
        if head and head in universe:
            return head
    return None


def load_dataset() -> Dataset:
    edges_idx: dict[tuple, Edge] = {}
    name_hint: dict[str, str] = {}
    row_counts: dict[str, int] = {}

    def _add_edge(provider, consumer, ds, strength=None, env=None, updated=None):
        if not provider or not consumer:
            return
        key = (provider, consumer)
        edge = edges_idx.get(key)
        if edge is None:
            edge = Edge(provider=provider, consumer=consumer)
            edges_idx[key] = edge
        edge.datasets.add(ds)
        edge.instances += 1
        if strength:
            edge.strengths[strength] = edge.strengths.get(strength, 0) + 1
        if env:
            edge.environments.add(env)
        if updated is not None and not pd.isna(updated):
            if edge.last_updated is None or updated > edge.last_updated:
                edge.last_updated = updated

    # ---- DS1 / DS2 / DS3 : authoritative BAM dependency edges -------------
    for ds_key, ds_tag in (("ds1", "DS1"), ("ds2", "DS2"), ("ds3", "DS3")):
        df = _read(ds_key)
        row_counts[ds_tag] = len(df)
        df = df.copy()
        df.columns = _EDGE_COLS
        ts = pd.to_datetime(df["updated"], errors="coerce", format="mixed")
        for i, r in df.iterrows():
            parent, child = r["parent_id"].strip(), r["child_id"].strip()
            name_hint.setdefault(parent, _clean_name(r["from_app"], parent))
            name_hint.setdefault(child, _clean_name(r["to_app"], child))
            # provider = child, consumer = parent
            _add_edge(child, parent, ds_tag,
                      strength=r["strength"].strip() or None,
                      env=r["prov_env"].strip() or None,
                      updated=ts.iloc[i])

    # ---- DS4 : BAM application inventory ----------------------------------
    apps: dict[str, AppRecord] = {}
    df4 = _read("ds4")
    row_counts["DS4"] = len(df4)
    for _, r in df4.iterrows():
        app_id = r["APPLICATION_MNEMONIC_DISTRIBUTED_ID"].strip() or \
            _base_id(r["COMBO_DISTR_MAIN_ID"])
        if not app_id:
            continue
        apps[app_id] = AppRecord(
            app_id=app_id,
            name=r["APPLICATION_NAME"].strip() or app_id,
            pci_flag=_truthy(r["PCI"]),
            lifecycle=r["LIFE_CYCLE_STATUS"].strip(),
            business_group=r["BUSINESS_GROUP"].strip(),
            line_of_business=r["LINE_OF_BUSINESS"].strip(),
            tech_area=r["TECH_AREA"].strip(),
            tech_group=r["TECH_GROUP"].strip(),
            data_classification=r["DATA_CLASSIFICATION"].strip(),
            deployment_type=r["DEPLOYMENT_TYPE"].strip(),
            pan_process=_truthy(r["PCI_PRIMARYACCOUNTNUMBER_PROCESSTRANSMIT"]),
            pan_store=_truthy(r["PCI_PRIMARYACCOUNTNUMBER_STORE"]),
            crn_process=_truthy(r["PCI_TOKENIZEDPRIMARYACCOUNTNUMBER_PROCESSTRANSMIT"]),
            crn_store=_truthy(r["PCI_TOKENIZEDPRIMARYACCOUNTNUMBER_STORE"]),
            detokenizes=_truthy(r["PCI_DOESASSETDETOKENIZEPAN"]),
            fulltrack_process=_truthy(r["PCI_FULLTRACKDATA_PROCESSTRANSMIT"]),
            fulltrack_store=_truthy(r["PCI_FULLTRACKDATA_STORE"]),
            pin_process=_truthy(r["PCI_PERSONALIDENTIFICATIONNUMBER_PROCESSTRANSMIT"]),
            pin_store=_truthy(r["PCI_PERSONALIDENTIFICATIONNUMBER_STORE"]),
            pan_in_logs=_truthy(r["PCI_DOESPANINCLEARTEXTLOGFILES"]),
            feeds_splunk=_truthy(r["FEEDS_SPLUNK"]),
            cloud_hosted=_truthy(r["CLOUD_HOSTED_FLAG"]),
            sends_external=r["SENDS_DATA_EXTERNALLY"].strip(),
        )

    # universe of known ids (for resolving free-text survey/Splunk values)
    universe = set(apps.keys())
    for p, c in edges_idx:
        universe.add(p)
        universe.add(c)

    # ---- DS5 : CDE end-state survey (self-reported -> inferred edges) -----
    survey = []
    df5 = _read("ds5")
    row_counts["DS5"] = len(df5)
    for _, r in df5.iterrows():
        respondent = _base_id(r.iloc[0])
        up_raw, down_raw = r.iloc[1].strip(), r.iloc[2].strip()
        up_res = _resolve(up_raw, universe)
        down_res = _resolve(down_raw, universe)
        survey.append({
            "respondent": respondent, "upstream_raw": up_raw,
            "upstream_resolved": up_res, "downstream_raw": down_raw,
            "downstream_resolved": down_res,
        })
        if up_res:                       # respondent receives PAN from up_res
            _add_edge(up_res, respondent, "DS5")
        if down_res:                     # respondent sends PAN to down_res
            _add_edge(respondent, down_res, "DS5")

    # ---- DS6 : non-PCI apps with PAN found in Splunk (leakage signal) -----
    splunk = []
    df6 = _read("ds6")
    row_counts["DS6"] = len(df6)
    for _, r in df6.iterrows():
        app_id = str(r["AppID"]).strip()
        src_raw = str(r["Stated Upstream Source"]).strip()
        src_res = _resolve(src_raw, universe)
        splunk.append({
            "app_id": app_id,
            "pci_flag": _truthy(r["PCI Flag"]),
            "finding": str(r["Findings in Sept - December Logs"]).strip(),
            "data_classification": str(r["Data Classification"]).strip(),
            "ngdc_neighborhood": str(r["NGDC Neighborhood"]).strip(),
            "lob": str(r["LOB"]).strip(),
            "pan_example": str(r["PAN Example - For Email"]).strip()[:200],
            "stated_source_raw": src_raw,
            "stated_source_resolved": src_res,
        })
        if src_res and app_id:
            _add_edge(src_res, app_id, "DS6")

    # ---- assemble node table ---------------------------------------------
    nodes: dict[str, dict] = {}
    for app_id, rec in apps.items():
        nodes[app_id] = {"name": rec.name, "in_bam": True}
    for edge in edges_idx.values():
        for nid in (edge.provider, edge.consumer):
            if nid not in nodes:
                nodes[nid] = {"name": name_hint.get(nid, nid), "in_bam": False}
    for rec in splunk:
        nodes.setdefault(rec["app_id"], {"name": rec["app_id"], "in_bam": False})
    for rec in survey:
        nodes.setdefault(rec["respondent"],
                         {"name": rec["respondent"], "in_bam": False})

    return Dataset(
        apps=apps,
        edges=list(edges_idx.values()),
        nodes=nodes,
        survey=survey,
        splunk=splunk,
        row_counts=row_counts,
    )

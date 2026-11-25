"""Data loader for the LIFELINE master dataset (master_release_v1).

The master dataset is one CSV per table. Every table is sorted so that the rows
of one case are contiguous, so the loader builds a small index once
(table -> case_id -> byte range) and afterwards reads only the rows of the
cases it needs. The index is cached next to the CSVs in `.lifeline_index.json`
and rebuilt automatically if a CSV changes size.

Where the data is: `--data DIR` on the command line, else the environment
variable LIFELINE_DATA, else `data/master` in the repository.
"""
import json
import os
from dataclasses import dataclass, field

from . import GROUP_SEED

TABLES = ["cases", "crates", "locations", "roads", "waves", "radio_log", "radio_patterns",
          "radio_reports", "windows", "incidents", "sites", "tour", "pipeline_dims",
          "drum_prices", "sensor_edges", "sensor_cover", "safety_rules", "safety_planted",
          "rations", "claims"]
TEXT_COLUMNS = {"case_id", "tier", "type", "text", "pattern", "report_a", "report_b",
                "orig_case_id", "group_no"}
INDEX_NAME = ".lifeline_index.json"
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def default_data_dir():
    return os.environ.get("LIFELINE_DATA") or os.path.join(REPO_ROOT, "data", "master")


# ----------------------------------------------------------------------------- records
@dataclass
class Case:
    """Everything the decision modules A-F need for one case."""
    case_id: str
    tier: str
    scenario: int
    capacity: int
    targets: tuple
    crates: list = field(default_factory=list)       # (crate_id, cat, weight, value, expiry, serial)
    types: list = field(default_factory=list)        # location type by loc_id
    penalties: list = field(default_factory=list)    # location penalty by loc_id
    roads: list = field(default_factory=list)        # (road_no, u, v, minutes, cable)
    waves: list = field(default_factory=list)        # list of lists of road_no, in wave_no order
    log: str = ""
    patterns: list = field(default_factory=list)     # (pattern_no, pattern, count)
    reports: tuple = ("", "")
    edit_bound: int = 0
    windows: list = field(default_factory=list)      # (window_id, start, finish, value)
    incidents: list = field(default_factory=list)    # (alarm_id, tick, priority)
    claims: dict = None                              # tier S only

    @property
    def V(self):
        return len(self.types)

    @property
    def E(self):
        return len(self.roads)


# ----------------------------------------------------------------------------- loader
class MasterData:
    def __init__(self, data_dir=None):
        self.dir = data_dir or default_data_dir()
        if not os.path.exists(os.path.join(self.dir, "cases.csv")):
            raise FileNotFoundError(
                f"master dataset not found in {self.dir!r}: unzip master_release_v1 there, "
                f"or pass --data DIR, or set LIFELINE_DATA")
        self.index = self._load_index()
        self.headers = {t: self.index[t]["header"] for t in TABLES}
        self._case_rows = None

    # ---- index
    def _path(self, table):
        return os.path.join(self.dir, table + ".csv")

    def _load_index(self):
        cache = os.path.join(self.dir, INDEX_NAME)
        sizes = {t: os.path.getsize(self._path(t)) for t in TABLES}
        if os.path.exists(cache):
            try:
                with open(cache, encoding="utf-8") as fh:
                    idx = json.load(fh)
                if all(idx.get(t, {}).get("size") == sizes[t] for t in TABLES):
                    return idx
            except (OSError, ValueError):
                pass
        idx = {t: self._scan(t, sizes[t]) for t in TABLES}
        try:
            with open(cache, "w", encoding="utf-8") as fh:
                json.dump(idx, fh)
        except OSError:
            pass                                   # read-only data folder: keep it in memory
        return idx

    def _scan(self, table, size):
        ranges = {}
        with open(self._path(table), "rb") as fh:
            header = fh.readline().decode("utf-8").strip().split(",")
            pos = fh.tell()
            prev, start = None, pos
            for line in fh:
                cid = line[:line.index(b",")]
                if cid != prev:
                    if prev is not None:
                        ranges[prev.decode()] = [start, pos]
                    if cid.decode() in ranges:
                        raise ValueError(f"{table}.csv: rows of case {cid.decode()} are not contiguous")
                    prev, start = cid, pos
                pos += len(line)
            if prev is not None:
                ranges[prev.decode()] = [start, pos]
        return {"size": size, "header": header, "ranges": ranges}

    # ---- raw access
    def rows(self, table, case_id):
        """Rows of one case as tuples (ints, text where the column is text)."""
        rng = self.index[table]["ranges"].get(case_id)
        if rng is None:
            return []
        header = self.headers[table]
        text = [h in TEXT_COLUMNS for h in header]
        with open(self._path(table), "rb") as fh:
            fh.seek(rng[0])
            chunk = fh.read(rng[1] - rng[0]).decode("utf-8")
        out = []
        for line in chunk.splitlines():
            parts = line.split(",")
            out.append(tuple(p if t else int(p) for p, t in zip(parts, text)))
        return out

    def case_rows(self):
        """All rows of cases.csv in master order (as dicts)."""
        if self._case_rows is None:
            header = self.headers["cases"]
            with open(self._path("cases"), encoding="utf-8") as fh:
                fh.readline()
                self._case_rows = []
                for line in fh:
                    parts = line.rstrip("\n").split(",")
                    self._case_rows.append({h: (p if h in TEXT_COLUMNS else int(p))
                                            for h, p in zip(header, parts)})
        return self._case_rows

    def case_ids(self, tier=None):
        return [r["case_id"] for r in self.case_rows() if tier is None or r["tier"] == tier]

    def sample(self, tier, n, seed=GROUP_SEED):
        """Section 4.3: the cases of `tier` at positions s mod 7, s mod 7 + 7, ...
        (0-based, in master order), the first n of them."""
        ids = self.case_ids(tier)
        return ids[seed % 7::7][:n]

    # ---- one case
    def load_case(self, case_id):
        meta = next((r for r in self.case_rows() if r["case_id"] == case_id), None)
        if meta is None:
            raise KeyError(f"case {case_id} is not in the master dataset")
        locs = self.rows("locations", case_id)
        wave_rows = self.rows("waves", case_id)
        wave_nos = sorted({w[1] for w in wave_rows})
        waves = [[w[2] for w in wave_rows if w[1] == no] for no in wave_nos]
        reports = self.rows("radio_reports", case_id)
        claim_rows = self.rows("claims", case_id)
        claims = None
        if claim_rows:
            h = self.headers["claims"]
            claims = dict(zip(h[1:7], claim_rows[0][1:7]))
        return Case(
            case_id=case_id, tier=meta["tier"], scenario=meta["scenario"],
            capacity=meta["capacity"],
            targets=(meta["target_0"], meta["target_1"], meta["target_2"]),
            crates=[r[1:7] for r in self.rows("crates", case_id)],
            types=[r[2] for r in locs], penalties=[r[3] for r in locs],
            roads=[r[1:6] for r in self.rows("roads", case_id)],
            waves=waves,
            log="".join(r[2] for r in sorted(self.rows("radio_log", case_id), key=lambda r: r[1])),
            patterns=[r[1:4] for r in self.rows("radio_patterns", case_id)],
            reports=(reports[0][1], reports[0][2]) if reports else ("", ""),
            edit_bound=meta["edit_bound"],
            windows=[r[1:5] for r in self.rows("windows", case_id)],
            incidents=[r[1:4] for r in self.rows("incidents", case_id)],
            claims=claims,
        )


def file_sha256(path, chunk=1 << 20):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            b = fh.read(chunk)
            if not b:
                return h.hexdigest()
            h.update(b)

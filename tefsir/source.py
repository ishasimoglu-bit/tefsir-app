"""Bir tefsir kaynağını (klasör) okur.

Beklenen yapı:
  <kaynak>/manifest.json      kaynak bilgisi (id, ad, yazar, çevirmen ...)
  <kaynak>/index.json         "sure:ayet" -> [{"cilt": n, "file": "sure-002/ayet-255.md"}]
  <kaynak>/sure-NNN/ayet-NNN.md   bölüm metinleri
"""
import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from .surah import NAME, COUNT

BLOCK_RE = re.compile(r"<!-- cilt (\d+) -->")


def fold(text: str) -> str:
    """Arama için normalize: küçük harf, Türkçe ı/i ve aksan farklarını yok sayar."""
    t = text.replace("İ", "i").replace("I", "ı").lower()
    t = t.replace("ı", "i")
    t = unicodedata.normalize("NFKD", t)
    return "".join(c for c in t if not unicodedata.combining(c))


@dataclass
class Passage:
    sure: int
    ayet: int          # istenen ayet
    start: int         # bölümün başladığı ayet (sayfa başlığına göre)
    cilt: int | None
    text: str
    exact: bool        # istenen ayet bölümün başlangıcı mı

    @property
    def sure_name(self) -> str:
        return NAME.get(self.sure, str(self.sure))


@dataclass
class Source:
    path: Path
    manifest: dict
    index: dict = field(default_factory=dict)
    _starts: dict = field(default_factory=dict)
    _search_cache: list | None = None

    @classmethod
    def load(cls, path: Path) -> "Source":
        path = Path(path)
        manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        index = json.loads((path / "index.json").read_text(encoding="utf-8"))
        src = cls(path=path, manifest=manifest, index=index)
        for key in index:
            s, a = map(int, key.split(":"))
            src._starts.setdefault(s, []).append(a)
        for s in src._starts:
            src._starts[s].sort()
        return src

    @property
    def id(self) -> str:
        return self.manifest["id"]

    @property
    def name(self) -> str:
        return self.manifest["name"]

    def surah_starts(self, sure: int) -> list[int]:
        return self._starts.get(sure, [])

    def get(self, sure: int, ayet: int) -> Passage | None:
        """İstenen ayetin bölümünü getirir. Bölüm, ayetin içinde bulunduğu en yakın önceki başlıktır."""
        if sure not in COUNT or not 1 <= ayet <= COUNT[sure]:
            return None
        starts = [a for a in self.surah_starts(sure) if a <= ayet]
        if not starts:
            return None
        start = starts[-1]
        entry = self.index[f"{sure}:{start}"][0]
        raw = (self.path / entry["file"]).read_text(encoding="utf-8")
        text, cilt = _strip_blocks(raw)
        return Passage(sure, ayet, start, cilt or entry.get("cilt"), text, exact=(start == ayet))

    def search(self, query: str, limit: int = 50) -> list[dict]:
        """Tüm bölümlerde kelime arar. Sonuç: sure, ayet başlangıcı, cilt, parça."""
        q = fold(query.strip())
        if not q:
            return []
        if self._search_cache is None:
            self._search_cache = []
            for key, entries in self.index.items():
                s, a = map(int, key.split(":"))
                for e in entries:
                    raw = (self.path / e["file"]).read_text(encoding="utf-8")
                    text, cilt = _strip_blocks(raw)
                    self._search_cache.append((s, a, cilt or e.get("cilt"), text, fold(text)))
        results = []
        for s, a, cilt, text, folded in self._search_cache:
            pos = folded.find(q)
            while pos != -1 and len(results) < limit:
                lo, hi = max(0, pos - 120), min(len(text), pos + len(q) + 120)
                results.append({"sure": s, "start": a, "cilt": cilt,
                                "snippet": text[lo:hi].replace("\n", " ")})
                pos = folded.find(q, pos + len(q))
            if len(results) >= limit:
                break
        return results


def _strip_blocks(raw: str):
    """Dosyadaki '<!-- cilt N -->' bloklarını birleştirir, ilk cilt numarasını döndürür."""
    parts = BLOCK_RE.split(raw)
    cilt = None
    chunks = []
    if len(parts) == 1:
        return raw.strip(), None
    # parts: [önce, cilt, metin, cilt, metin, ...]
    for i in range(1, len(parts), 2):
        if cilt is None:
            cilt = int(parts[i])
        chunks.append(parts[i + 1].strip())
    return "\n\n---\n\n".join(c for c in chunks if c), cilt


def discover(data_dir: Path) -> list[Source]:
    """data_dir altında manifest.json bulunan tüm tefsir kaynaklarını yükler."""
    sources = []
    for d in sorted(Path(data_dir).iterdir()):
        if (d / "manifest.json").exists() and (d / "index.json").exists():
            sources.append(Source.load(d))
    return sources

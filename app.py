import hashlib
import os
import tempfile
import zipfile
from pathlib import Path

import streamlit as st

from tefsir.ai import ask
from tefsir.source import discover
from tefsir.surah import NAME, COUNT, find_surah

DATA_DIR = Path(os.environ.get("TEFSIR_DATA", Path(__file__).parent / "data"))

st.set_page_config(page_title="Tefsir", page_icon="📖", layout="wide")

st.markdown("""
<style>
  .block-container {max-width: 1000px; padding-top: 2rem;}
  h1, h2, h3 {font-family: Georgia, 'Times New Roman', serif; letter-spacing: .2px;}
  .passage {background: #fbfaf6; border-left: 4px solid #8a6d3b; padding: 1.2rem 1.4rem;
            border-radius: 6px; line-height: 1.85; font-family: Georgia, 'Times New Roman', serif;
            font-size: 1.04rem; white-space: pre-wrap; color: #222;}
  .meta {color: #6b6b6b; font-size: .9rem; margin-bottom: .6rem;}
  .snippet {background: #f6f4ee; border-radius: 6px; padding: .7rem 1rem; margin-bottom: .6rem;}
  mark {background: #f0deb0; padding: 0 2px;}
</style>
""", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Tefsir kaynakları yükleniyor…")
def load_sources(folder: str):
    return {s.id: s for s in discover(Path(folder))}


@st.cache_resource(show_spinner="Veri açılıyor…")
def extract_zip(data: bytes) -> str:
    """Yüklenen zip'i geçici bir klasöre açar. Aynı dosya tekrar yüklenirse yeniden açmaz."""
    target = Path(tempfile.gettempdir()) / ("tefsir_" + hashlib.sha1(data).hexdigest()[:12])
    if not target.exists():
        target.mkdir(parents=True)
        with zipfile.ZipFile(__import__("io").BytesIO(data)) as z:
            for member in z.infolist():
                name = Path(member.filename)
                if name.is_absolute() or ".." in name.parts:
                    continue
                z.extract(member, target)
    return str(target)


sources = load_sources(str(DATA_DIR)) if DATA_DIR.exists() else {}
if not sources:
    st.title("Tefsir")
    st.info("Tefsir verisi bulunamadı. Verinin olduğu zip dosyasını (razi klasörü içeren) aşağıya yükleyin. "
            "Veri yalnızca bu oturumda kullanılır, sunucuda saklanmaz.")
    up = st.file_uploader("Tefsir verisi (.zip)", type=["zip"])
    if up is None:
        st.stop()
    folder = extract_zip(up.getvalue())
    sources = load_sources(folder)
    if not sources:
        st.error("Zip içinde tefsir kaynağı bulunamadı. İçinde manifest.json bulunan bir klasör olmalı.")
        st.stop()

with st.sidebar:
    st.header("📖 Tefsir")
    choice = st.selectbox("Kaynak", list(sources), format_func=lambda k: sources[k].name)
    src = sources[choice]
    st.caption(src.manifest.get("translation", ""))
    st.caption(src.manifest.get("note", ""))

st.title(src.name)

missing = [n for n in range(1, 115) if not src.surah_starts(n)]
with st.sidebar:
    with st.expander("Kapsam"):
        st.caption(f"{114 - len(missing)} / 114 sure için bölüm başlangıcı var.")
        if missing:
            st.caption("Başlangıcı olmayan sureler: " + ", ".join(map(str, missing)))
        st.caption("Bölüm başlangıçları kitabın sayfa başlıklarından alınmıştır. Bir ayet, "
                   "bölümün başladığı ayetten sonra gelen ilk başlığa kadar olan metinde yer alır.")

tab_ayet, tab_sure, tab_ara, tab_ai = st.tabs(["Ayet", "Sure", "Kelime ara", "Yorum (AI)"])
if "last" not in st.session_state:
    st.session_state.last = None


def show_passage(p):
    if p is None:
        st.warning("Bu sure ve ayet için bölüm bulunamadı. Kelime aramasını deneyebilirsiniz.")
        return
    st.session_state.last = p
    head = f"{p.sure}. {p.sure_name} Suresi · {p.ayet}. ayet"
    cilt = f"{p.cilt}. cilt" if p.cilt else ""
    note = "" if p.exact else f"Bu metin {p.sure}:{p.start} ayetinden başlar; {p.ayet}. ayet bu bölümün içindedir."
    st.markdown(f"<div class='meta'>{head} · {cilt}</div>", unsafe_allow_html=True)
    if note:
        st.info(note)
    st.markdown(f"<div class='passage'>{p.text}</div>", unsafe_allow_html=True)


with tab_ayet:
    c1, c2 = st.columns([3, 1])
    sure_in = c1.text_input("Sure (numara veya ad)", value="2", placeholder="örn. 2 veya Bakara")
    ayet_in = c2.number_input("Ayet", min_value=1, value=255, step=1)
    sure_no = find_surah(sure_in) if sure_in else None
    if sure_in and sure_no is None:
        st.error("Sure bulunamadı. Numara (1–114) ya da tam adını yazın.")
    elif sure_no:
        if ayet_in > COUNT[sure_no]:
            st.error(f"{NAME[sure_no]} suresinde {COUNT[sure_no]} ayet var.")
        else:
            show_passage(src.get(sure_no, int(ayet_in)))

with tab_sure:
    s_in = st.text_input("Sure (numara veya ad)", value="Yasin", key="sure_tab")
    s_no = find_surah(s_in) if s_in else None
    if s_in and s_no is None:
        st.error("Sure bulunamadı.")
    elif s_no:
        starts = src.surah_starts(s_no)
        st.caption(f"{NAME[s_no]} · {COUNT[s_no]} ayet · bölüm başlangıçları: {', '.join(map(str, starts)) or 'yok'}")
        if starts:
            pick = st.select_slider("Bölüm", options=starts, value=starts[0])
            show_passage(src.get(s_no, pick))
        else:
            st.info("Bu sure için kaynakta bölüm başlangıcı bulunamadı. Kelime aramasıyla ilgili yeri bulabilirsiniz.")

with tab_ara:
    q = st.text_input("Kelime veya ifade", placeholder="örn. rahmet, nübüvvet, ilim")
    if q:
        hits = src.search(q, limit=100)
        st.caption(f"{len(hits)} sonuç (en fazla 100 gösterilir)")
        for h in hits:
            snip = h["snippet"]
            i = snip.lower().find(q.lower())
            if i != -1:
                snip = snip[:i] + "<mark>" + snip[i:i + len(q)] + "</mark>" + snip[i + len(q):]
            st.markdown(
                f"<div class='snippet'><b>{h['sure']}. {NAME[h['sure']]} · {h['start']}. ayet"
                f"{' · ' + str(h['cilt']) + '. cilt' if h['cilt'] else ''}</b><br>{snip}</div>",
                unsafe_allow_html=True)

with tab_ai:
    last = st.session_state.last
    if last is None:
        st.info("Önce Ayet ya da Sure sekmesinden bir bölüm seçin.")
    else:
        st.caption(f"Bağlam: {last.sure}. {last.sure_name} · {last.ayet}. ayet")
    soru = st.text_area("Sorunuz", placeholder="Bu ayetin tefsirinde ne anlatılıyor?")
    if st.button("Yorumla", disabled=not soru or last is None):
        with st.spinner("Yanıt hazırlanıyor…"):
            st.markdown(ask(soru, last.text))

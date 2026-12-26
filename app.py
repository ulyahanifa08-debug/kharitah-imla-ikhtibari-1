from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
import difflib
import html
import hmac
import json
import re
import time

import pandas as pd
import requests
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(
    page_title="خَرِيطَةُ الْإِمْلَاءِ — الإملاء الاختباري",
    page_icon="✍️",
    layout="centered",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Cairo:wght@400;600;700&display=swap');

    .main {
        background-color: #ffffff;
    }
    .header-ribbon {
        background: linear-gradient(135deg, #2bb5a0, #48c9b0);
        color: white;
        padding: 16px 24px;
        border-radius: 12px;
        text-align: center;
        font-family: 'Cairo', sans-serif;
        box-shadow: 0 4px 10px rgba(43, 181, 160, 0.25);
        margin-bottom: 18px;
    }
    .instruction-card {
        background-color: #f0faf8;
        border-right: 5px solid #2bb5a0;
        padding: 14px 18px;
        border-radius: 8px;
        margin-bottom: 16px;
        direction: rtl;
        text-align: right;
        font-family: 'Cairo', sans-serif;
        color: #1f3b37;
        line-height: 1.8;
    }
    .soal-box {
        background-color: #fafcfb;
        border: 1px solid #cce7e2;
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 16px;
        direction: rtl;
        text-align: right;
        font-family: 'Amiri', 'Cairo', serif;
    }
    .soal-title {
        font-family: 'Cairo', sans-serif;
        font-size: 16px;
        font-weight: 700;
        color: #1e8f7d;
        margin-bottom: 10px;
    }
    .kata-grid {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        justify-content: flex-start;
    }
    .kata-chip {
        background-color: #ffffff;
        border: 1px solid #b8ddd6;
        border-radius: 8px;
        padding: 6px 12px;
        font-size: 20px;
        color: #1f2d2a;
    }
    .soal-item {
        font-size: 21px;
        line-height: 1.9;
        color: #1f2d2a;
        margin-bottom: 8px;
        padding-bottom: 6px;
        border-bottom: 1px dashed #e2eeec;
    }
    .soal-item:last-child {
        border-bottom: none;
        margin-bottom: 0;
        padding-bottom: 0;
    }
    .stat-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
        gap: 10px;
        margin: 14px 0;
    }
    .stat-card {
        background-color: #f7faf9;
        border: 1px solid #d7ece8;
        border-radius: 10px;
        padding: 12px 10px;
        text-align: center;
        font-family: 'Cairo', sans-serif;
    }
    .stat-card.ok {
        background-color: #edf9f5;
        border-color: #2bb5a0;
    }
    .stat-card.err {
        background-color: #fff2f0;
        border-color: #e06c65;
    }
    .stat-label {
        font-size: 12px;
        color: #556663;
        margin-bottom: 4px;
    }
    .stat-value {
        font-size: 22px;
        font-weight: 700;
        color: #1f3b37;
    }
    .stat-card.ok .stat-value {
        color: #1e8f7d;
    }
    .stat-card.err .stat-value {
        color: #c94a43;
    }
    .progress-wrap {
        width: 100%;
        height: 22px;
        border-radius: 999px;
        overflow: hidden;
        display: flex;
        background-color: #ececec;
        margin: 10px 0 18px 0;
        box-shadow: inset 0 1px 3px rgba(0,0,0,0.08);
    }
    .progress-ok {
        background: linear-gradient(90deg, #2bb5a0, #48c9b0);
        height: 100%;
        display: flex;
        align-items: center;
        justify-content: center;
        color: white;
        font-size: 11px;
        font-weight: 700;
    }
    .progress-err {
        background: linear-gradient(90deg, #e5736c, #ef8b84);
        height: 100%;
        display: flex;
        align-items: center;
        justify-content: center;
        color: white;
        font-size: 11px;
        font-weight: 700;
    }
    .item-card {
        border-radius: 10px;
        padding: 12px 15px;
        margin-bottom: 10px;
        border: 1px solid #e0e0e0;
        font-family: 'Cairo', sans-serif;
    }
    .item-card.ok {
        background-color: #f2fbf8;
        border-left: 5px solid #2bb5a0;
    }
    .item-card.err {
        background-color: #fff5f4;
        border-left: 5px solid #e06c65;
    }
    .arabic-line {
        direction: rtl;
        text-align: right;
        font-family: 'Amiri', 'Cairo', serif;
        font-size: 21px;
        line-height: 1.8;
        color: #1f2d2a;
        margin: 4px 0;
    }
    .note-line {
        direction: ltr;
        text-align: left;
        font-size: 13.5px;
        color: #3a4a47;
        margin-top: 6px;
    }
    textarea {
        direction: rtl !important;
        text-align: right !important;
        font-family: 'Amiri', 'Cairo', serif !important;
        font-size: 20px !important;
        line-height: 1.8 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

DATA_IKHTIBARI = {
    "judul": "الإملاء الاختباري — الباب الأول (الهمزة)",
    "instruksi": (
        "اختر المستوى، واستعد للاختبار دون مراجعة القواعد أو الكتاب، "
        "اكتب ما يمليه المعلم أو ما تسمعه بدقة، أوقف التصحيح التلقائي في الهاتف، "
        "ثم اضغط على زر التصحيح."
    ),
    "level": {
        "المستوى الأول: كلمات مفردة": {
            "tipe": "kata",
            "mode_penilaian": "per kata (15 kata)",
            "perintah_id": "Tulis 15 kata yang didengar, pisahkan dengan spasi, koma, atau baris baru.",
            "items": [
                "اِقْتِصَادٌ",
                "اِسْتِقْلَالٌ",
                "اِبْنٌ",
                "إِنْجَازٌ",
                "أَخْلَاقٌ",
                "أُمَّةٌ",
                "مَسْأَلَةٌ",
                "تَفَاؤُلٌ",
                "سُئِلَ",
                "مُرُوءَةٌ",
                "خَطَأٌ",
                "تَبَاطُؤٌ",
                "شَاطِئٌ",
                "شَيْءٌ",
                "بِنَاءٌ",
            ],
        },
        "المستوى الثاني: جمل قصيرة": {
            "tipe": "kalimat",
            "mode_penilaian": "per nomor kalimat (7 kalimat)",
            "perintah_id": "Tulis 7 kalimat di baris terpisah (boleh memakai nomor 1.–7. atau langsung per baris).",
            "items": [
                "اِقْتَرَبَ اِبْنُ الْمُعَلِّمِ مِنْ شَاطِئِ الْبَحْرِ بِهُدُوءٍ.",
                "تَسْعَى الْأُمَّةُ إِلَى تَحْقِيقِ الِاسْتِقْلَالِ وَالنُّهُوضِ بِالِاقْتِصَادِ.",
                "سُئِلَ الطَّالِبُ عَنْ مَسْأَلَةٍ صَعْبَةٍ فَأَجَابَ بِثِقَةٍ وَتَفَاؤُلٍ.",
                "إِنَّ بِنَاءَ الْأَخْلَاقِ الْكَرِيمَةِ لَا يَقْبَلُ أَيَّ تَبَاطُؤٍ أَوْ إِهْمَالٍ.",
                "لَا يُعَدُّ الْخَطَأُ عَيْبًا إِذَا صَحَّحَ الْإِنْسَانُ أَعْمَالَهُ بِمُرُوءَةٍ.",
                "حَقَّقَ الْفَرِيقُ إِنْجَازًا كَبِيرًا رَغْمَ كُلِّ شَيْءٍ وَاجَهَهُ.",
                "أَثْبَتَ الْبَاحِثُ أَنَّ اِحْتِرَامَ الرَّأْيِ الْآخَرِ مِفْتَاحُ النَّجَاحِ.",
            ],
        },
        "المستوى الثالث: نصوص أكاديمية": {
            "tipe": "teks",
            "mode_penilaian": "per nomor teks/paragraf (3 teks)",
            "perintah_id": "Tulis 3 paragraf di blok terpisah (pisahkan tiap paragraf dengan satu baris kosong / enter ganda).",
            "items": [
                "يُمَثِّلُ اِسْتِقْلَالُ الْفِكْرِ وَالنُّهُوضُ بِالِاقْتِصَادِ رَكِيزَةً أَسَاسِيَّةً لِتَقَدُّمِ أَيِّ أُمَّةٍ. فَإِذَا اِعْتَمَدَ الْجِيلُ عَلَى الْإِخْلَاصِ وَإِنْجَازِ الْعَمَلِ بِإِتْقَانٍ، اِنْتَشَرَتِ الْأَخْلَاقُ الْكَرِيمَةُ بَيْنَ النَّاسِ. وَلِذَلِكَ يَجِبُ عَلَى كُلِّ اِبْنٍ مِنْ أَبْنَاءِ الْوَطَنِ أَنْ يَحْفَظَ لِسَانَهُ وَيُطَوِّرَ عِلْمَهُ.",
                "عِنْدَمَا سُئِلَ الْأُسْتَاذُ عَنْ مَسْأَلَةِ تَنْظِيمِ الْوَقْتِ، أَجَابَ بِابْتِسَامَةٍ مَلِيئَةٍ بِالتَّفَاؤُلِ. وَأَوْضَحَ أَنَّ الطَّالِبَ الَّذِي يَسْعَى إِلَى الْفَائِدَةِ الْحَقِيقِيَّةِ لَا يَتْرُكُ الْأَعْمَالَ لِلْغَدِ، بَلْ يُوَازِنُ بَيْنَ الدِّرَاسَةِ وَالْحَيَاةِ الْيَوْمِيَّةِ بِمُرُوءَةٍ وَتَأَمُّلٍ.",
                "إِنَّ الْكَاتِبَ الْمُتْقِنَ لَا يَخَافُ مِنَ الْخَطَأِ، بَلْ يَجْعَلُهُ دَرْسًا لِتَجَنُّبِ التَّبَاطُؤِ فِي التَّعَلُّمِ. فَكَمَا يَحْتَاجُ بِنَاءُ الْقَصْرِ الْقَرِيبِ مِنْ شَاطِئِ الْبَحْرِ إِلَى أَسَاسٍ مَتِينٍ، كَذَلِكَ لَا يَسْتَقِيمُ أَيُّ شَيْءٍ فِي الْبَحْثِ الْعِلْمِيِّ إِلَّا بِمُرَاجَعَةٍ هَادِئَةٍ وَاسْتِمْرَارٍ دَائِمٍ.",
            ],
        },
    },
}

KAIDAH_KATA = {
    "اِقْتِصَادٌ": "Hamzah Washal (tanpa kepala hamzah) karena masdar fi'il khumasi (اِقْتَصَدَ).",
    "اِسْتِقْلَالٌ": "Hamzah Washal (tanpa kepala hamzah) karena masdar fi'il sudasi (اِسْتَقَلَّ).",
    "اِبْنٌ": "Hamzah Washal (tanpa kepala hamzah) karena termasuk 10 isim khusus (الأسماء العشرة).",
    "إِنْجَازٌ": "Hamzah Qatha' di bawah alif (إ) karena masdar fi'il ruba'i (أَنْجَزَ) berharakat kasrah.",
    "أَخْلَاقٌ": "Hamzah Qatha' di atas alif (أ) karena jamak taksir berharakat fathah.",
    "أُمَّةٌ": "Hamzah Qatha' di atas alif (أ) karena isim biasa berharakat dhammah.",
    "مَسْأَلَةٌ": "Hamzah Mutawassithah di atas alif (أ) karena fathah setelah sukun (fathah lebih kuat).",
    "تَفَاؤُلٌ": "Hamzah Mutawassithah di atas waw (ؤ) karena dhammah setelah alif mad (dhammah lebih kuat).",
    "سُئِلَ": "Hamzah Mutawassithah di atas ya/nabirah (ئ) karena kasrah setelah dhammah (kasrah lebih kuat).",
    "مُرُوءَةٌ": "Hamzah Mutawassithah terpisah di atas garis (ء) karena fathah setelah waw mad (kaidah khusus).",
    "خَطَأٌ": "Hamzah Mutariffah di atas alif (أ) karena huruf sebelumnya berharakat fathah.",
    "تَبَاطُؤٌ": "Hamzah Mutariffah di atas waw (ؤ) karena huruf sebelumnya berharakat dhammah.",
    "شَاطِئٌ": "Hamzah Mutariffah di atas ya tanpa titik (ئ) karena huruf sebelumnya berharakat kasrah.",
    "شَيْءٌ": "Hamzah Mutariffah terpisah di atas garis (ء) karena huruf sebelumnya ya sukun.",
    "بِنَاءٌ": "Hamzah Mutariffah terpisah di atas garis (ء) karena huruf sebelumnya alif mad sukun.",
}

TASHKEEL_RE = re.compile(
    r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06DC\u06DF-\u06E4\u06E7-\u06E8\u06EA-\u06ED\u0640]"
)
PUNCT_RE = re.compile(r"[\.,،;؛!؟\?\"'«»\(\)\[\]\{\}:：—–\-]+")
SPLIT_KATA_RE = re.compile(r"[\s،,;؛—–\-_/•·\.\(\)（）]+")
PREFIX_NOMOR_RE = re.compile(r"^\s*(?:النص\s*)?([0-9٠-٩]+)\s*[\.\-\):：]\s*(.*)$")
ORDINAL_MAP = {"الأول": 1, "الاول": 1, "الثاني": 2, "الثالث": 3}
PREFIX_ORDINAL_RE = re.compile(
    r"^\s*النص\s+(الأول|الاول|الثاني|الثالث)\s*[:：\-]?\s*(.*)$"
)
ANGKA_ARAB = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
HAMZAH_SEARCH_MAP = str.maketrans(
    {"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ؤ": "ء", "ئ": "ء", "ة": "ه", "ى": "ي"}
)


def get_secret(key: str) -> str:
    try:
        return str(st.secrets.get(key, "")).strip()
    except Exception:
        return ""


def is_placeholder(value: str) -> bool:
    if not value:
        return True
    upper = value.upper()
    return "GANTI" in upper or "YOUR_" in upper or "CONTOH" in upper


def fmt_pct(val: float) -> str:
    return f"{int(val)}%" if float(val).is_integer() else f"{val:.1f}%"


def hapus_harakat(teks: str) -> str:
    return TASHKEEL_RE.sub("", (teks or "")).strip()


def bentuk_pencarian(teks: str) -> str:
    return hapus_harakat(teks).translate(HAMZAH_SEARCH_MAP)


def normalisasi_kalimat(teks: str) -> str:
    s = hapus_harakat(teks)
    s = PUNCT_RE.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()


def bersihkan_json(teks: str) -> str:
    cleaned = (teks or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def bandingkan_kata_kalimat(kunci: str, jawaban: str) -> str:
    k_words = normalisasi_kalimat(kunci).split()
    j_words = normalisasi_kalimat(jawaban).split()
    sm = difflib.SequenceMatcher(None, k_words, j_words)
    diff_list = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "replace":
            salah = " ".join(j_words[j1:j2])
            benar = " ".join(k_words[i1:i2])
            diff_list.append(f"{salah} → {benar}")
        elif tag == "delete":
            kurang = " ".join(k_words[i1:i2])
            diff_list.append(f"(kurang: {kurang})")
        elif tag == "insert":
            lebih = " ".join(j_words[j1:j2])
            diff_list.append(f"(kelebihan: {lebih})")
    if not diff_list:
        return "Periksa kembali penulisan huruf dan kaidah hamzah pada item ini."
    ringkas = "; ".join(diff_list[:6])
    if len(diff_list) > 6:
        ringkas += f"; dan {len(diff_list) - 6} bagian lainnya"
    return f"Perbedaan terdeteksi: {ringkas}."


def evaluasi_kata_lokal(items: list, jawaban_siswa: str):
    tokens = [
        t.strip()
        for t in SPLIT_KATA_RE.split(jawaban_siswa)
        if t.strip() and not re.fullmatch(r"[\d٠-٩]+", t.strip())
    ]

    key_exact = [hapus_harakat(k) for k in items]
    key_search = [bentuk_pencarian(k) for k in items]
    tok_exact = [hapus_harakat(t) for t in tokens]
    tok_search = [bentuk_pencarian(t) for t in tokens]

    hasil_peta = {}
    used_tokens = set()

    for k_idx in range(len(items)):
        for t_idx, te in enumerate(tok_exact):
            if t_idx in used_tokens:
                continue
            if te == key_exact[k_idx]:
                used_tokens.add(t_idx)
                hasil_peta[k_idx] = {
                    "no": k_idx + 1,
                    "kunci": items[k_idx],
                    "jawaban": tokens[t_idx],
                    "status": "benar",
                    "catatan": "",
                }
                break

    unmatched_keys = [i for i in range(len(items)) if i not in hasil_peta]
    for k_idx in list(unmatched_keys):
        for t_idx, ts in enumerate(tok_search):
            if t_idx in used_tokens:
                continue
            if ts == key_search[k_idx]:
                used_tokens.add(t_idx)
                unmatched_keys.remove(k_idx)
                kaidah = KAIDAH_KATA.get(items[k_idx], "")
                catatan = f"Seharusnya: {items[k_idx]}."
                if kaidah:
                    catatan += f" {kaidah}"
                hasil_peta[k_idx] = {
                    "no": k_idx + 1,
                    "kunci": items[k_idx],
                    "jawaban": tokens[t_idx],
                    "status": "salah",
                    "catatan": catatan,
                }
                break

    kandidat = []
    for k_idx in unmatched_keys:
        for t_idx, ts in enumerate(tok_search):
            if t_idx in used_tokens:
                continue
            rasio = difflib.SequenceMatcher(None, key_search[k_idx], ts).ratio()
            if rasio >= 0.60:
                kandidat.append((rasio, k_idx, t_idx))
    kandidat.sort(reverse=True)
    for _, k_idx, t_idx in kandidat:
        if k_idx in hasil_peta or t_idx in used_tokens:
            continue
        used_tokens.add(t_idx)
        kaidah = KAIDAH_KATA.get(items[k_idx], "")
        catatan = f"Seharusnya: {items[k_idx]}."
        if kaidah:
            catatan += f" {kaidah}"
        hasil_peta[k_idx] = {
            "no": k_idx + 1,
            "kunci": items[k_idx],
            "jawaban": tokens[t_idx],
            "status": "salah",
            "catatan": catatan,
        }

    rincian = []
    for k_idx, kunci in enumerate(items):
        if k_idx in hasil_peta:
            rincian.append(hasil_peta[k_idx])
        else:
            rincian.append(
                {
                    "no": k_idx + 1,
                    "kunci": kunci,
                    "jawaban": "(Tidak dijawab)",
                    "status": "salah",
                    "catatan": "Item tidak dijawab oleh mahasiswa.",
                }
            )
    return rincian


def parse_input_bernomor(jawaban_siswa: str, tipe: str, total_item: int):
    baris_list = jawaban_siswa.splitlines()
    peta_bernomor = {}
    nomor_aktif = None
    ada_nomor = False

    for baris in baris_list:
        m_ord = PREFIX_ORDINAL_RE.match(baris)
        if m_ord:
            nomor = ORDINAL_MAP.get(m_ord.group(1))
            if nomor and 1 <= nomor <= total_item:
                ada_nomor = True
                nomor_aktif = nomor
                isi = m_ord.group(2).strip()
                if nomor in peta_bernomor and isi:
                    peta_bernomor[nomor] = (peta_bernomor[nomor] + " " + isi).strip()
                elif isi:
                    peta_bernomor[nomor] = isi
                else:
                    peta_bernomor.setdefault(nomor, "")
                continue

        m = PREFIX_NOMOR_RE.match(baris)
        if m:
            nomor = int(m.group(1).translate(ANGKA_ARAB))
            if 1 <= nomor <= total_item:
                ada_nomor = True
                nomor_aktif = nomor
                isi = m.group(2).strip()
                if nomor in peta_bernomor and isi:
                    peta_bernomor[nomor] = (peta_bernomor[nomor] + " " + isi).strip()
                elif isi:
                    peta_bernomor[nomor] = isi
                else:
                    peta_bernomor.setdefault(nomor, "")
                continue

        if nomor_aktif is not None and baris.strip():
            peta_bernomor[nomor_aktif] = (peta_bernomor[nomor_aktif] + " " + baris.strip()).strip()

    if ada_nomor:
        return True, {k: v for k, v in peta_bernomor.items() if v.strip()}

    if tipe == "teks":
        blok = [b.strip() for b in re.split(r"\n\s*\n", jawaban_siswa.strip()) if b.strip()]
        if len(blok) == 1 and "\n" in blok[0]:
            blok_baris = [b.strip() for b in blok[0].splitlines() if b.strip()]
            if len(blok_baris) > 1:
                blok = blok_baris
    else:
        blok = [b.strip() for b in baris_list if b.strip()]

    return False, blok


def evaluasi_kalimat_atau_teks_lokal(items: list, jawaban_siswa: str, tipe: str):
    total_item = len(items)
    ada_nomor, parsed = parse_input_bernomor(jawaban_siswa, tipe, total_item)
    peta_jawaban = {}

    if ada_nomor:
        peta_jawaban = parsed
    else:
        blok = parsed
        key_search = [bentuk_pencarian(normalisasi_kalimat(k)) for k in items]
        used_keys = set()
        used_blok = set()

        kandidat = []
        for b_idx, teks in enumerate(blok):
            ts = bentuk_pencarian(normalisasi_kalimat(teks))
            for k_idx, ks in enumerate(key_search):
                rasio = difflib.SequenceMatcher(None, ks, ts).ratio()
                if rasio >= 0.50:
                    kandidat.append((rasio, k_idx, b_idx))
        kandidat.sort(reverse=True)
        for _, k_idx, b_idx in kandidat:
            if k_idx in used_keys or b_idx in used_blok:
                continue
            used_keys.add(k_idx)
            used_blok.add(b_idx)
            peta_jawaban[k_idx + 1] = blok[b_idx]

        sisa_keys = [i + 1 for i in range(total_item) if i not in used_keys]
        sisa_blok = [blok[i] for i in range(len(blok)) if i not in used_blok]
        for nomor, teks in zip(sisa_keys, sisa_blok):
            peta_jawaban[nomor] = teks

    rincian = []
    for idx, kunci in enumerate(items, start=1):
        jawab = peta_jawaban.get(idx, "").strip()
        if not jawab:
            rincian.append(
                {
                    "no": idx,
                    "kunci": kunci,
                    "jawaban": "(Tidak dijawab)",
                    "status": "salah",
                    "catatan": "Item tidak dijawab oleh mahasiswa.",
                }
            )
        elif normalisasi_kalimat(jawab) == normalisasi_kalimat(kunci):
            rincian.append(
                {
                    "no": idx,
                    "kunci": kunci,
                    "jawaban": jawab,
                    "status": "benar",
                    "catatan": "",
                }
            )
        else:
            rincian.append(
                {
                    "no": idx,
                    "kunci": kunci,
                    "jawaban": jawab,
                    "status": "salah",
                    "catatan": bandingkan_kata_kalimat(kunci, jawab),
                }
            )
    return rincian


def panggil_gemini_dengan_timeout(client, prompt: str, timeout_detik: int = 20):
    def _call():
        return client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            ),
        )

    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(_call)
    try:
        return future.result(timeout=timeout_detik)
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


def perkaya_penjelasan_dengan_ai(api_key: str, item_salah: list):
    if not item_salah:
        return {}, None
    if is_placeholder(api_key):
        return {}, "Penjelasan AI dilewati karena `GEMINI_API_KEY` belum diisi; skor dihitung otomatis."

    daftar_prompt = "\n".join(
        [
            f"- No {it['no']}: Kunci=\"{it['kunci']}\" | Jawaban=\"{it['jawaban']}\""
            for it in item_salah
        ]
    )
    prompt = f"""
Kamu adalah dosen Imla' bahasa Arab yang ramah dan ringkas.
Berikut daftar jawaban mahasiswa yang dinilai SALAH (perbandingan tanpa harakat):
{daftar_prompt}

Untuk setiap nomor, jelaskan singkat (1-2 kalimat bahasa Indonesia) letak kesalahan penulisan kata/hamzahnya (Washal, Qatha', Mutawassithah, atau Mutariffah) beserta bentuk yang benar.
Kembalikan HANYA JSON valid:
{{
  "penjelasan": [
    {{"no": 1, "catatan": "penjelasan singkat"}}
  ]
}}
"""
    client = genai.Client(api_key=api_key)
    err_terakhir = None

    for attempt in range(2):
        try:
            response = panggil_gemini_dengan_timeout(client, prompt, timeout_detik=20)
            data = json.loads(bersihkan_json(response.text))
            hasil = {}
            for ent in data.get("penjelasan", []):
                try:
                    no = int(ent.get("no"))
                    cat = str(ent.get("catatan", "")).strip()
                    if cat:
                        hasil[no] = cat
                except (TypeError, ValueError):
                    continue
            return hasil, None
        except FutureTimeoutError:
            err_terakhir = "Server AI merespons terlalu lama (timeout)."
            if attempt == 0:
                time.sleep(1.5)
                continue
        except Exception as e:
            err_str = str(e)
            if "API_KEY_INVALID" in err_str or "API key not valid" in err_str:
                return {}, "API Key Gemini tidak valid; skor dan koreksi tetap dihitung otomatis tanpa catatan AI."
            if "503" in err_str or "UNAVAILABLE" in err_str or "high demand" in err_str.lower():
                err_terakhir = "Server AI sedang padat (503)."
                if attempt == 0:
                    time.sleep(1.5)
                    continue
            elif "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                return {}, "Kuota AI sedang penuh sesaat; skor dan koreksi tetap dihitung otomatis tanpa catatan AI."
            else:
                return {}, "Catatan AI tidak tersedia sementara; skor dan koreksi tetap dihitung otomatis."

    return {}, f"{err_terakhir} Skor dan koreksi tetap ditampilkan otomatis tanpa catatan AI."


def buat_motivasi(persen_benar: float) -> str:
    if persen_benar >= 100:
        return "ممتاز! Semua jawaban benar. Pertahankan ketelitianmu dalam menulis hamzah!"
    if persen_benar >= 70:
        return "Bagus sekali! Sedikit lagi sempurna — fokus perhatikan nomor yang masih salah dan ulangi kembali."
    if persen_benar >= 40:
        return "Usaha yang bagus! Pelajari kembali kaidah hamzah pada nomor yang salah, lalu coba lagi."
    return "Semangat! Perhatikan kunci jawaban dan kaidah hamzah di atas, lalu coba latihan sekali lagi."


def hitung_ringkasan(rincian: list):
    total = len(rincian)
    benar = sum(1 for r in rincian if r["status"] == "benar")
    salah = total - benar
    persen_benar = round((benar / total) * 100, 1) if total else 0.0
    persen_salah = round(100.0 - persen_benar, 1) if total else 0.0
    return {
        "rincian": rincian,
        "total": total,
        "benar": benar,
        "salah": salah,
        "persen_benar": persen_benar,
        "persen_salah": persen_salah,
        "motivasi": buat_motivasi(persen_benar),
    }


def simpan_ke_gsheet(url: str, token: str, payload: dict):
    if is_placeholder(url):
        return False, "GSHEET_WEBAPP_URL belum diatur di Streamlit Secrets."
    if is_placeholder(token):
        return False, "ADMIN_PASSWORD belum diatur di Streamlit Secrets."
    body = dict(payload)
    body["token"] = token
    try:
        resp = requests.post(url, json=body, timeout=20, allow_redirects=True)
        if resp.status_code != 200:
            return False, f"Google Sheets mengembalikan status HTTP {resp.status_code}."
        hasil = resp.json()
        if hasil.get("status") == "ok":
            return True, None
        return False, hasil.get("message", "Gagal menyimpan ke Google Sheets.")
    except ValueError:
        return False, "Respons Apps Script bukan JSON. Pastikan akses Web App disetel ke 'Anyone'."
    except Exception as e:
        return False, f"Gagal menghubungi Google Sheets: {e}"


def ambil_dari_gsheet(url: str, token: str):
    if is_placeholder(url):
        return None, "GSHEET_WEBAPP_URL belum diatur di Streamlit Secrets."
    try:
        resp = requests.get(url, params={"token": token}, timeout=20, allow_redirects=True)
        if resp.status_code != 200:
            return None, f"Google Sheets mengembalikan status HTTP {resp.status_code}."
        hasil = resp.json()
        if hasil.get("status") == "ok":
            return hasil.get("data", []), None
        return None, hasil.get("message", "Gagal membaca data dari Google Sheets.")
    except ValueError:
        return None, "Respons Apps Script bukan JSON. Pastikan akses Web App disetel ke 'Anyone'."
    except Exception as e:
        return None, f"Gagal menghubungi Google Sheets: {e}"


def tampilkan_footer():
    st.markdown("---")
    st.markdown(
        "<div style='text-align:center; color:#888; font-size:13px;'>"
        "خَرِيطَةُ الْإِمْلَاءِ • تعليم اللغة العربية • جامعة سونان كاليجاكا الإسلامية الحكومية يوكياكرتا ٢٠٢٦"
        "</div>",
        unsafe_allow_html=True,
    )


def tampilkan_daftar_soal(pilihan_level: str, info_level: dict):
    tipe = info_level["tipe"]
    items = info_level["items"]

    tampilkan_kunci = st.toggle(
        "👁️ Tampilkan Soal / Kunci Dikte (untuk dosen atau ujian mandiri)",
        value=True,
        help="Matikan saat ujian tertutup jika ingin menguji dikte lisan langsung.",
    )
    if not tampilkan_kunci:
        st.caption("Soal disembunyikan. Dengarkan dikte dosen/audio lalu tulis jawabanmu di kotak di bawah.")
        return

    if tipe == "kata":
        chips = "".join(
            f"<span class='kata-chip'>{html.escape(k)}</span>" for k in items
        )
        st.markdown(
            f"""
            <div class="soal-box">
                <div class="soal-title">{html.escape(pilihan_level)}</div>
                <div class="kata-grid">{chips}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    elif tipe == "kalimat":
        baris_html = "".join(
            f"<div class='soal-item'>{i}. {html.escape(k)}</div>"
            for i, k in enumerate(items, start=1)
        )
        st.markdown(
            f"""
            <div class="soal-box">
                <div class="soal-title">{html.escape(pilihan_level)}</div>
                {baris_html}
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        label_teks = ["النص الأول", "النص الثاني", "النص الثالث"]
        blok_html = "".join(
            f"<div class='soal-item'><strong>{label_teks[i-1]}:</strong><br>{html.escape(k)}</div>"
            for i, k in enumerate(items, start=1)
        )
        st.markdown(
            f"""
            <div class="soal-box">
                <div class="soal-title">{html.escape(pilihan_level)}</div>
                {blok_html}
            </div>
            """,
            unsafe_allow_html=True,
        )


def halaman_admin():
    st.markdown(
        """
        <div class="header-ribbon">
            <h2 style="margin:0; font-size:24px;">لوحة المتابعة — Dashboard Admin</h2>
            <p style="margin:4px 0 0 0; font-size:14px;">الإملاء الاختباري • Rekap Jawaban &amp; Statistik Mahasiswa</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    admin_password = get_secret("ADMIN_PASSWORD")
    gsheet_url = get_secret("GSHEET_WEBAPP_URL")

    if is_placeholder(admin_password):
        st.error("⚠️ `ADMIN_PASSWORD` belum diatur di Streamlit Secrets (Settings → Secrets).")
        tampilkan_footer()
        return

    if not st.session_state.get("admin_logged_in", False):
        pw_input = st.text_input("Masukkan Password Admin:", type="password")
        if st.button("Masuk", type="primary"):
            if hmac.compare_digest(pw_input.strip(), admin_password):
                st.session_state["admin_logged_in"] = True
                st.rerun()
            else:
                st.error("Password salah. Silakan coba lagi.")
        tampilkan_footer()
        return

    col_a, col_b = st.columns([1, 1])
    with col_a:
        if st.button("🔄 Muat Ulang Data", use_container_width=True):
            st.session_state.pop("admin_rows", None)
    with col_b:
        if st.button("🚪 Keluar", use_container_width=True):
            st.session_state["admin_logged_in"] = False
            st.session_state.pop("admin_rows", None)
            st.rerun()

    if "admin_rows" not in st.session_state:
        with st.spinner("Mengambil data dari Google Sheets..."):
            rows, err = ambil_dari_gsheet(gsheet_url, admin_password)
        if err:
            st.error(f"⚠️ {err}")
            tampilkan_footer()
            return
        st.session_state["admin_rows"] = rows

    rows = st.session_state.get("admin_rows", [])
    if not rows:
        st.info("Belum ada jawaban mahasiswa yang masuk ke Google Sheets.")
        tampilkan_footer()
        return

    df = pd.DataFrame(rows)
    if "Latihan" in df.columns:
        df = df[df["Latihan"].astype(str).str.lower() == "ikhtibari"]

    if df.empty:
        st.info("Belum ada jawaban untuk الإملاء الاختباري yang masuk.")
        tampilkan_footer()
        return

    opsi_level = ["Semua Level"] + sorted(
        [x for x in df["Level"].dropna().astype(str).unique().tolist() if x.strip()]
    )
    filter_level = st.selectbox("Filter berdasarkan Level:", opsi_level)

    df_view = df.copy()
    if filter_level != "Semua Level":
        df_view = df_view[df_view["Level"].astype(str) == filter_level]

    total_sub = len(df_view)
    rata_benar = round(df_view["Persen Benar"].mean(), 1) if total_sub else 0.0
    rata_salah = round(df_view["Persen Salah"].mean(), 1) if total_sub else 0.0

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Jawaban Masuk", f"{total_sub}")
    m2.metric("Rata-rata % Benar", fmt_pct(rata_benar))
    m3.metric("Rata-rata % Salah", fmt_pct(rata_salah))

    st.markdown("### Tabel Rekap Jawaban")
    kolom_tampil = [
        k
        for k in [
            "Waktu",
            "Level",
            "Benar",
            "Salah",
            "Total",
            "Persen Benar",
            "Persen Salah",
            "Jawaban Mahasiswa",
        ]
        if k in df_view.columns
    ]
    st.dataframe(
        df_view[kolom_tampil].iloc[::-1].reset_index(drop=True),
        use_container_width=True,
    )

    csv_bytes = df_view.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="📥 Unduh Rekap (CSV untuk Excel)",
        data=csv_bytes,
        file_name="rekap_ikhtibari_kharitah_imla.csv",
        mime="text/csv",
        use_container_width=True,
    )

    st.markdown("### Detail Jawaban Terbaru (Maks. 30 Data Terakhir)")
    df_recent = df_view.iloc[::-1].head(30)
    for _, row in df_recent.iterrows():
        judul_exp = (
            f"{row['Waktu']} | {row['Level']} — "
            f"Benar: {int(row['Benar'])}/{int(row['Total'])} ({fmt_pct(row['Persen Benar'])}) | "
            f"Salah: {int(row['Salah'])} ({fmt_pct(row['Persen Salah'])})"
        )
        with st.expander(judul_exp):
            jawaban_aman = html.escape(str(row["Jawaban Mahasiswa"])).replace("\n", "<br>")
            st.markdown(f"<div class='arabic-line'>{jawaban_aman}</div>", unsafe_allow_html=True)
            if str(row.get("Ringkasan Evaluasi", "")).strip():
                st.caption(f"Ringkasan: {row['Ringkasan Evaluasi']}")

    tampilkan_footer()


def halaman_latihan():
    st.markdown(
        f"""
        <div class="header-ribbon">
            <h2 style="margin:0; font-size:26px;">خَرِيطَةُ الْإِمْلَاءِ</h2>
            <p style="margin:4px 0 0 0; font-size:16px;">{DATA_IKHTIBARI['judul']}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="instruction-card">
            <strong>التعليمات:</strong> {DATA_IKHTIBARI['instruksi']}
        </div>
        """,
        unsafe_allow_html=True,
    )

    pilihan_level = st.selectbox(
        "اختر المستوى (Pilih Level):",
        list(DATA_IKHTIBARI["level"].keys()),
    )

    info_level = DATA_IKHTIBARI["level"][pilihan_level]
    items = info_level["items"]
    tipe = info_level["tipe"]
    mode_penilaian = info_level["mode_penilaian"]

    st.info(f"📌 **Perintah pengerjaan:** {info_level['perintah_id']}")
    tampilkan_daftar_soal(pilihan_level, info_level)

    st.caption(
        f"Penilaian: **{mode_penilaian}**. Harakat diabaikan, bentuk hamzah wajib tepat. "
        "Item yang tidak ditulis dihitung **salah**."
    )

    if tipe == "kata":
        placeholder_teks = "اكتب الكلمات هنا (مفصولة بمسافة أو فاصلة أو سطر جديد)..."
    elif tipe == "kalimat":
        placeholder_teks = "اكتب كل جملة في سطر جديد هنا..."
    else:
        placeholder_teks = "اكتب كل نص في فقرة منفصلة هنا..."

    jawaban_siswa = st.text_area(
        "اكتب إجابتك هنا (Tulis jawabanmu di sini):",
        height=210,
        placeholder=placeholder_teks,
    )

    if st.button(
        "✨ تصحيح الإجابة (Koreksi Sekarang)",
        use_container_width=True,
        type="primary",
    ):
        if not jawaban_siswa.strip():
            st.warning(
                "الرجاء كتابة الإجابة أولاً قبل الضغط على زر التصحيح. "
                "(Silakan tulis jawaban terlebih dahulu.)"
            )
            tampilkan_footer()
            return

        if tipe == "kata":
            rincian = evaluasi_kata_lokal(items, jawaban_siswa)
        else:
            rincian = evaluasi_kalimat_atau_teks_lokal(items, jawaban_siswa, tipe)

        item_salah_dijawab = [
            it for it in rincian if it["status"] == "salah" and it["jawaban"] != "(Tidak dijawab)"
        ]
        info_ai_fallback = None
        if item_salah_dijawab:
            api_key = get_secret("GEMINI_API_KEY")
            with st.spinner("Menyiapkan penjelasan kaidah hamzah dengan AI..."):
                catatan_ai, info_ai_fallback = perkaya_penjelasan_dengan_ai(api_key, item_salah_dijawab)
            for it in rincian:
                if it["no"] in catatan_ai:
                    it["catatan"] = catatan_ai[it["no"]]

        hasil = hitung_ringkasan(rincian)

        st.success("✅ تم التصحيح! (Selesai dikoreksi!)")
        if info_ai_fallback:
            st.caption(f"ℹ️ {info_ai_fallback}")

        pb = hasil["persen_benar"]
        ps = hasil["persen_salah"]
        label_pb = fmt_pct(pb) if pb >= 14 else ""
        label_ps = fmt_pct(ps) if ps >= 14 else ""

        st.markdown(
            f"""
            <div class="stat-grid">
                <div class="stat-card">
                    <div class="stat-label">Total Dinilai</div>
                    <div class="stat-value">{hasil['total']}</div>
                </div>
                <div class="stat-card ok">
                    <div class="stat-label">Benar</div>
                    <div class="stat-value">{hasil['benar']}</div>
                </div>
                <div class="stat-card err">
                    <div class="stat-label">Salah</div>
                    <div class="stat-value">{hasil['salah']}</div>
                </div>
                <div class="stat-card ok">
                    <div class="stat-label">% Kebenaran</div>
                    <div class="stat-value">{fmt_pct(pb)}</div>
                </div>
                <div class="stat-card err">
                    <div class="stat-label">% Kesalahan</div>
                    <div class="stat-value">{fmt_pct(ps)}</div>
                </div>
            </div>
            <div class="progress-wrap">
                <div class="progress-ok" style="width:{pb}%;">{label_pb}</div>
                <div class="progress-err" style="width:{ps}%;">{label_ps}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("### Rincian Koreksi")
        daftar_nomor_salah = []
        for item in hasil["rincian"]:
            cls = "ok" if item["status"] == "benar" else "err"
            ikon = "✅ Benar" if item["status"] == "benar" else "❌ Salah"
            if item["status"] == "salah":
                daftar_nomor_salah.append(str(item["no"]))

            kunci_aman = html.escape(item["kunci"])
            jawab_aman = html.escape(item["jawaban"])
            catatan_aman = html.escape(item["catatan"])
            blok_catatan = (
                f"<div class='note-line'><strong>Catatan:</strong> {catatan_aman}</div>"
                if catatan_aman
                else ""
            )

            st.markdown(
                f"""
                <div class="item-card {cls}">
                    <div class="note-line" style="margin-top:0; font-weight:700;">
                        Nomor {item['no']} — {ikon}
                    </div>
                    <div class="note-line" style="margin-bottom:0; color:#667;">Kunci jawaban:</div>
                    <div class="arabic-line">{kunci_aman}</div>
                    <div class="note-line" style="margin-bottom:0; color:#667;">Jawabanmu:</div>
                    <div class="arabic-line">{jawab_aman}</div>
                    {blok_catatan}
                </div>
                """,
                unsafe_allow_html=True,
            )

        if hasil["motivasi"]:
            st.info(f"💬 {hasil['motivasi']}")

        ringkasan = (
            "Benar semua."
            if not daftar_nomor_salah
            else f"Nomor salah: {', '.join(daftar_nomor_salah)}"
        )
        gsheet_url = get_secret("GSHEET_WEBAPP_URL")
        admin_password = get_secret("ADMIN_PASSWORD")
        if gsheet_url and not is_placeholder(gsheet_url):
            tersimpan, err_save = simpan_ke_gsheet(
                gsheet_url,
                admin_password,
                {
                    "bab": "1",
                    "latihan": "ikhtibari",
                    "level": pilihan_level,
                    "jawaban": jawaban_siswa.strip(),
                    "benar": hasil["benar"],
                    "salah": hasil["salah"],
                    "total": hasil["total"],
                    "persen_benar": hasil["persen_benar"],
                    "persen_salah": hasil["persen_salah"],
                    "ringkasan": ringkasan,
                },
            )
            if tersimpan:
                st.caption("🗂️ Hasil pengerjaanmu sudah tercatat.")
            else:
                st.caption(f"⚠️ Hasil belum tersimpan ke rekap admin: {err_save}")

    tampilkan_footer()


if str(st.query_params.get("mode", "")).strip().lower() == "admin":
    halaman_admin()
else:
    halaman_latihan()

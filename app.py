import streamlit as st
from google import genai
from google.genai import types

MODEL_ID = "gemini-3.5-flash-lite"

GOAL_OPTIONS = [
    "Memahami kandungan nutrisi",
    "Menjaga berat badan",
    "Menambah massa otot / berat badan",
    "Mengatur pola makan seimbang",
]

PORTION_OPTIONS = [
    "0.5 porsi",
    "1 porsi",
    "1.5 porsi",
    "2 porsi",
]

st.set_page_config(
    page_title="NutriTrack — Studio",
    page_icon="🥑",
    layout="wide",
    initial_sidebar_state="expanded",
)


def apply_custom_theme() -> None:
    st.markdown(
        """
        <style>
            .stApp {
                background: linear-gradient(180deg, #f4f9f4 0%, #ffffff 45%);
            }
            section[data-testid="stSidebar"] {
                background-color: #16302b;
            }
            section[data-testid="stSidebar"] * {
                color: #ecfdf5 !important;
            }
            section[data-testid="stSidebar"] input,
            section[data-testid="stSidebar"] select {
                color: #0f172a !important;
            }
            .hero-banner {
                background: linear-gradient(120deg, #065f46 0%, #0d9488 100%);
                color: #ffffff;
                padding: 1.4rem 1.6rem;
                border-radius: 16px;
                margin-bottom: 1rem;
            }
            .hero-banner p {
                margin: 0.35rem 0 0 0;
                color: #d1fae5;
            }
            .metric-card {
                background-color: #ffffff;
                border: 1px solid #d1fae5;
                border-left: 5px solid #059669;
                border-radius: 12px;
                padding: 0.9rem 1rem;
            }
            .metric-label {
                font-size: 0.8rem;
                color: #4b5563;
                margin-bottom: 0.2rem;
            }
            .metric-value {
                font-size: 1.15rem;
                font-weight: 700;
                color: #064e3b;
            }
            div.stButton > button[kind="primary"] {
                background-color: #059669;
                border: none;
                border-radius: 10px;
                font-weight: 600;
            }
            div.stButton > button[kind="primary"]:hover {
                background-color: #047857;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_session_state() -> None:
    if "profile_saved" not in st.session_state:
        st.session_state.profile_saved = False
    if "profile" not in st.session_state:
        st.session_state.profile = {
            "nama": "",
            "umur": None,
            "tinggi_cm": None,
            "berat_kg": None,
            "tujuan": GOAL_OPTIONS[0],
        }
    if "scan_result" not in st.session_state:
        st.session_state.scan_result = None


def get_gemini_client() -> genai.Client | None:
    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if not api_key or api_key == "MASUKKAN_GEMINI_API_KEY_ANDA_DI_SINI":
        st.error(
            "`GEMINI_API_KEY` belum ditemukan di `st.secrets`. "
            "Isi di `.streamlit/secrets.toml` (lokal) atau App Secrets (Streamlit Community Cloud)."
        )
        return None
    return genai.Client(api_key=api_key)


def format_profile_context(profile: dict) -> str:
    nama = profile.get("nama") or "Pengguna"
    umur = f"{profile['umur']} tahun" if profile.get("umur") else "Belum diisi"
    tinggi = f"{profile['tinggi_cm']} cm" if profile.get("tinggi_cm") else "Belum diisi"
    berat = f"{profile['berat_kg']} kg" if profile.get("berat_kg") else "Belum diisi"
    tujuan = profile.get("tujuan") or GOAL_OPTIONS[0]
    return (
        f"- Nama: {nama}\n"
        f"- Umur: {umur}\n"
        f"- Tinggi Badan: {tinggi}\n"
        f"- Berat Badan: {berat}\n"
        f"- Tujuan Penggunaan: {tujuan}"
    )


def analyze_food_with_gemini(
    client: genai.Client,
    image_bytes: bytes,
    mime_type: str,
    food_name: str,
    portion: str,
    profile: dict,
) -> str:
    food_label = food_name.strip() if food_name and food_name.strip() else "Tidak disebutkan (identifikasi dari foto)"
    profile_text = format_profile_context(profile)

    prompt = f"""Kamu adalah asisten informasi nutrisi umum untuk aplikasi NutriTrack.
Analisis foto makanan berikut secara objektif, jelas, dan ringkas dalam bahasa Indonesia.

Konteks Profil Pengguna:
{profile_text}

Detail Makanan:
- Nama Makanan (Opsional): {food_label}
- Jumlah Porsi: {portion}

Sajikan hasil analisis dengan struktur berikut:
1. **Estimasi Kalori Total**: sebutkan perkiraan kalori (kkal) untuk {portion} beserta rentang estimasi singkat.
2. **Tabel Makronutrien**: buat tabel Markdown dengan kolom `Makronutrien`, `Estimasi Jumlah`, dan `Keterangan Singkat` (Karbohidrat, Protein, Lemak Total, dan Serat jika relevan).
3. **Catatan Gizi Singkat**: berikan 2-3 poin singkat yang relevan dengan makanan dan tujuan pengguna (tanpa klaim medis atau diagnosis).
"""

    response = client.models.generate_content(
        model=MODEL_ID,
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            prompt,
        ],
    )
    return response.text or "Tidak ada respons teks yang dihasilkan."


def render_sidebar_profile() -> None:
    profile = st.session_state.profile
    with st.sidebar:
        st.markdown("## 🌿 Profil Pengguna")
        st.caption("Atur data tubuh & tujuan lalu klik Simpan Profil.")

        with st.form("sidebar_profile_form"):
            nama_val = st.text_input("Nama", value=profile["nama"], placeholder="Nama Anda")
            umur_val = st.number_input(
                "Umur (tahun)",
                min_value=1,
                max_value=120,
                value=profile["umur"] if profile["umur"] is not None else 20,
                step=1,
            )
            tinggi_val = st.number_input(
                "Tinggi Badan (cm)",
                min_value=50,
                max_value=250,
                value=profile["tinggi_cm"] if profile["tinggi_cm"] is not None else 165,
                step=1,
            )
            berat_val = st.number_input(
                "Berat Badan (kg)",
                min_value=10.0,
                max_value=300.0,
                value=float(profile["berat_kg"]) if profile["berat_kg"] is not None else 60.0,
                step=0.5,
            )
            goal_idx = GOAL_OPTIONS.index(profile["tujuan"]) if profile["tujuan"] in GOAL_OPTIONS else 0
            tujuan_val = st.selectbox("Tujuan Penggunaan", options=GOAL_OPTIONS, index=goal_idx)

            if st.form_submit_button("Simpan Profil", type="primary", use_container_width=True):
                st.session_state.profile = {
                    "nama": nama_val.strip(),
                    "umur": int(umur_val),
                    "tinggi_cm": int(tinggi_val),
                    "berat_kg": float(berat_val),
                    "tujuan": tujuan_val,
                }
                st.session_state.profile_saved = True
                st.rerun()


def render_hero_and_summary() -> None:
    profile = st.session_state.profile
    saved = st.session_state.profile_saved

    if not saved:
        st.markdown(
            """
            <div class="hero-banner">
                <h2>🥑 NutriTrack</h2>
                <p>Profil belum diatur — nilai bawaan kosong/default aktif. Buka panel kiri untuk menyimpan profil Anda.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        nama_tampil = profile["nama"].strip() if profile["nama"].strip() else "Pengguna"
        st.markdown(
            f"""
            <div class="hero-banner">
                <h2>🥑 Selamat datang kembali, {nama_tampil}!</h2>
                <p>Profil aktif digunakan sebagai konteks estimasi nutrisi harian Anda.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        c1, c2, c3, c4 = st.columns(4)
        cards = [
            ("Nama", nama_tampil),
            ("Umur", f"{profile['umur']} tahun" if profile["umur"] else "-"),
            ("Tinggi / Berat", f"{profile['tinggi_cm'] or '-'} cm / {profile['berat_kg'] or '-'} kg"),
            ("Tujuan", profile["tujuan"]),
        ]
        for col, (label, val) in zip([c1, c2, c3, c4], cards):
            with col:
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-label">{label}</div>
                        <div class="metric-value">{val}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        st.write("")


def render_scan_tab() -> None:
    left, right = st.columns([1.05, 1.15], gap="large")

    with left:
        st.markdown("### Input Foto Makanan")
        source_mode = st.radio(
            "Sumber Gambar",
            ["Unggah File (JPG, PNG, WEBP)", "Kamera Perangkat"],
            horizontal=True,
        )

        image_input = None
        if source_mode.startswith("Unggah"):
            image_input = st.file_uploader(
                "Pilih foto makanan",
                type=["jpg", "jpeg", "png", "webp"],
            )
        else:
            image_input = st.camera_input("Ambil foto makanan")

        food_name = st.text_input(
            "Nama Makanan (Opsional)",
            placeholder="Contoh: Ayam bakar madu, pecel sayur",
        )
        portion = st.selectbox("Jumlah Porsi", options=PORTION_OPTIONS, index=1)

        if st.button("Analisis Makanan", type="primary", use_container_width=True):
            if image_input is None:
                st.warning("Unggah atau ambil foto makanan terlebih dahulu.")
            else:
                client = get_gemini_client()
                if client is not None:
                    with st.spinner("Menghitung estimasi kalori & makronutrien..."):
                        try:
                            st.session_state.scan_result = analyze_food_with_gemini(
                                client=client,
                                image_bytes=image_input.getvalue(),
                                mime_type=getattr(image_input, "type", None) or "image/jpeg",
                                food_name=food_name,
                                portion=portion,
                                profile=st.session_state.profile,
                            )
                        except Exception as exc:
                            st.error(f"Gagal menganalisis makanan: {exc}")

    with right:
        st.markdown("### Pratinjau & Hasil Analisis")
        if image_input is not None:
            st.image(image_input, caption="Foto Makanan", use_container_width=True)

        if st.session_state.scan_result:
            st.markdown(st.session_state.scan_result)
        elif image_input is None:
            st.info("Hasil estimasi kalori, tabel makronutrien, dan catatan gizi akan tampil di sini.")


def render_profile_detail_tab() -> None:
    profile = st.session_state.profile
    st.markdown("### Detail Profil Saat Ini")
    if not st.session_state.profile_saved:
        st.warning("Profil belum disimpan. Isi form di sidebar sebelah kiri lalu klik **Simpan Profil**.")
    st.json(
        {
            "nama": profile["nama"] or None,
            "umur_tahun": profile["umur"],
            "tinggi_badan_cm": profile["tinggi_cm"],
            "berat_badan_kg": profile["berat_kg"],
            "tujuan_penggunaan": profile["tujuan"],
        }
    )


def main() -> None:
    apply_custom_theme()
    init_session_state()
    render_sidebar_profile()
    render_hero_and_summary()

    tab_scan, tab_detail = st.tabs(["🍽️ Scan Makanan", "📋 Data Profil JSON"])
    with tab_scan:
        render_scan_tab()
    with tab_detail:
        render_profile_detail_tab()


if __name__ == "__main__":
    main()

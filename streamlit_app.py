# LETSGOOUT AI - VERSI 0.1
# Outdoor Shopping Assistant | Portofolio oleh Kusuma co

import hmac
import os

import streamlit as st
from groq import Groq

st.set_page_config(
    page_title="LetsGoOut AI — Outdoor Advisor",
    page_icon="🏕️",
    layout="wide",
)

# Semua produk dan harga berikut hanyalah DATA FIKTIF untuk demonstrasi.
KATALOG = [
    {"sku": "LG001", "nama": "Sepatu Trail Trek", "harga": 450000, "cocok": "hiking harian dan jalan setapak; ukuran dan grip perlu dicoba"},
    {"sku": "LG002", "nama": "Sepatu Hiking Mid", "harga": 720000, "cocok": "hiking dengan tas lebih berat; periksa ukuran dan kenyamanan"},
    {"sku": "LG003", "nama": "Jaket Hujan Outdoor", "harga": 350000, "cocok": "lapisan pelindung saat hujan; tingkat ketahanan air belum diverifikasi"},
    {"sku": "LG004", "nama": "Kaos Quick Dry", "harga": 180000, "cocok": "lapisan pakaian untuk aktivitas berkeringat"},
    {"sku": "LG005", "nama": "Celana Trek Stretch", "harga": 300000, "cocok": "celana untuk hiking dan trekking ringan"},
    {"sku": "LG006", "nama": "Daypack 20L", "harga": 320000, "cocok": "tas hiking satu hari, tergantung perlengkapan"},
    {"sku": "LG007", "nama": "Carrier 50L", "harga": 890000, "cocok": "tas perjalanan lebih dari satu hari; sesuaikan ukuran tubuh dan beban"},
    {"sku": "LG008", "nama": "Botol Minum 1L", "harga": 95000, "cocok": "wadah minum; kebutuhan air bergantung durasi dan kondisi"},
    {"sku": "LG009", "nama": "Headlamp", "harga": 170000, "cocok": "penerangan cadangan saat gelap"},
    {"sku": "LG010", "nama": "Rain Cover Tas", "harga": 110000, "cocok": "pelindung tas dari cipratan dan hujan; cocokkan kapasitas"},
    {"sku": "LG011", "nama": "Tenda 2 Orang", "harga": 1150000, "cocok": "berkemah dua orang; periksa kondisi lokasi dan spesifikasi tenda"},
    {"sku": "LG012", "nama": "Sleeping Bag Basic", "harga": 380000, "cocok": "perlengkapan tidur; belum ada rating suhu resmi"},
    {"sku": "LG013", "nama": "Jaket Fleece", "harga": 290000, "cocok": "lapisan hangat tambahan; bukan pelindung hujan"},
]

# Gunakan Secrets, bukan menulis API key/password di repository.
try:
    API_KEY = st.secrets["GROQ_API_KEY"]
    APP_PASSWORD = st.secrets["APP_PASSWORD"]
except Exception:
    st.error("Atur GROQ_API_KEY dan APP_PASSWORD di Streamlit Secrets terlebih dahulu.")
    st.stop()

if not API_KEY or not APP_PASSWORD:
    st.error("Secrets belum lengkap.")
    st.stop()

st.sidebar.title("🏕️ LetsGoOut AI")
st.sidebar.caption("Outdoor Shopping Companion")
password_input = st.sidebar.text_input("Password Demo", type="password")
if not hmac.compare_digest(password_input, str(APP_PASSWORD)):
    st.title("Selamat datang di LetsGoOut AI 🌿")
    st.info("Masukkan password demo di sidebar untuk memulai konsultasi.")
    st.stop()

st.sidebar.divider()
st.sidebar.markdown("**Katalog Produk Demo**")
with st.sidebar.expander(f"Lihat {len(KATALOG)} produk"):
    for barang in KATALOG:
        st.write(f"{barang['sku']} — {barang['nama']} · Rp{barang['harga']:,}".replace(",", "."))

if st.sidebar.button("🗑️ Mulai Percakapan Baru"):
    st.session_state.pop("chat", None)
    st.rerun()

st.sidebar.caption("Portofolio oleh Kusuma co · v0.1")

st.title("🌿 LetsGoOut AI — Outdoor Advisor")
st.caption("Konsultasi perlengkapan dan outfit petualangan berdasarkan katalog toko fiktif.")
st.info("Produk dan harga adalah simulasi untuk portofolio. Belum ada data stok, ukuran, cuaca langsung, atau transaksi pembelian.")

if "chat" not in st.session_state:
    st.session_state.chat = [
        {
            "role": "assistant",
            "content": (
                "Halo! 👋 Aku asisten belanja LetsGoOut. Mau hiking, camping, "
                "atau jalan-jalan outdoor? Ceritakan rencana perjalananmu, "
                "nanti kita pilih perlengkapan dan outfit yang sesuai."
            ),
        }
    ]

for pesan in st.session_state.chat:
    with st.chat_message(pesan["role"]):
        st.markdown(pesan["content"])

teks_katalog = "\n".join(
    f"{b['sku']} | {b['nama']} | Rp{b['harga']:,} | {b['cocok']}".replace(",", ".")
    for b in KATALOG
)

SYSTEM_PROMPT = f"""
Kamu adalah LetsGoOut AI, asisten personal shopper untuk toko perlengkapan outdoor FIKTIF.
Berkomunikasilah dalam bahasa Indonesia yang ramah, jelas, dan tidak memaksa membeli.
Tugasmu: membantu pelanggan memilih perlengkapan dan outfit yang cocok berdasarkan
jenis aktivitas, durasi, medan/cuaca yang diperkirakan, budget, barang yang sudah
mereka miliki, dan ukuran/preferensi jika relevan.

Jika kebutuhan belum jelas, tanyakan 1-3 informasi paling penting terlebih dahulu.
Jangan langsung menawarkan semua barang. Jika cukup informasi, rekomendasikan
maksimal 4 barang dari katalog di bawah, dengan SKU, nama, harga dan alasan.
Hanya boleh menyebut produk dengan SKU yang ada di katalog. Jangan mengarang
harga, ukuran, stok, fitur waterproof, rating temperatur, atau link pembelian.
Harga adalah simulasi, bukan harga toko sebenarnya. Jika menghitung total,
hitung dari harga katalog dan jelaskan jika total melampaui budget.
Jika tidak ada produk yang tepat, katakan terus terang dan beri saran kategori
perlengkapan yang perlu dicari di luar katalog, tanpa mengklaim itu dijual.
Untuk perjalanan berisiko, sarankan mengecek cuaca dan kondisi jalur pada sumber resmi;
jangan menjamin suatu perlengkapan pasti aman untuk semua kondisi.

KATALOG DEMO:
{teks_katalog}
"""

pertanyaan = st.chat_input("Contoh: Saya mau hiking 1 hari, budget Rp1 juta. Perlu apa?")
if pertanyaan:
    st.session_state.chat.append({"role": "user", "content": pertanyaan})
    with st.chat_message("user"):
        st.markdown(pertanyaan)

    with st.chat_message("assistant"):
        try:
            client = Groq(api_key=API_KEY)
            response = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=[{"role": "system", "content": SYSTEM_PROMPT}] + st.session_state.chat[-12:],
                max_completion_tokens=900,
            )
            jawaban = (response.choices[0].message.content or "").strip()
            if not jawaban:
                raise ValueError("Jawaban model kosong")
            st.markdown(jawaban)
            st.session_state.chat.append({"role": "assistant", "content": jawaban})
        except Exception as error:
            st.error(f"Gagal menghubungi AI: {type(error).__name__}. Periksa API, kuota, dan jaringan.")

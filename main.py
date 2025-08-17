# main.py
import logging
import os
import pytz

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters
)

import database as db
from config import TELEGRAM_BOT_TOKEN
from exporter import create_excel_export
from apscheduler.schedulers.asyncio import AsyncIOScheduler

scheduler = AsyncIOScheduler()


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# States untuk ConversationHandler
(
    JUMLAH, KETERANGAN,
    PEM_JUMLAH, PEM_KET,
    PENG_JUMLAH, PENG_KET,
    DOMBA_JENIS, DOMBA_UMUR, DOMBA_HARGA, DOMBA_KET,
    STATUS_ID, STATUS_NEW,
    KONTAK_NAMA, KONTAK_NO, KONTAK_KET,
    CARI_KEYWORD
) = range(16)

# menu utama
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    menu_utama = (
        f"Assalamualaikum {user.first_name}! 🐏\n\n"
        "Selamat datang di <b>Bot Pembukuan Banijo Farm</b>.\n\n"
        "Silakan pilih perintah di bawah ini:\n\n"
        "💰 <b>KEUANGAN</b>\n"
        "/tambah_pemasukan - Catat uang masuk\n"
        "/tambah_pengeluaran - Catat uang keluar\n\n"
        "📈 <b>LAPORAN KEUANGAN</b>\n"
        "/laporan - Lihat laporan ringkasan keseluruhan\n"
        "/laporan_harian - Lihat laporan harian\n"
        "/laporan_mingguan - Lihat laporan mingguan\n"
        "/laporan_bulanan - Lihat laporan bulanan\n\n"
        "🐑 <b>STOK DOMBA</b>\n"
        "/tambah_domba - Catat domba baru\n"
        "/cek_stok - Lihat domba tersedia\n"
        "/update_status_domba - Ubah status domba (terjual/mati)\n"
        "/daftar_domba - Lihat riwayat semua domba\n\n"
        "👥 <b>KONTAK</b>\n"
        "/tambah_pelanggan - Tambah pelanggan\n"
        "/tambah_supplier - Tambah supplier\n"
        "/cari_kontak - Cari pelanggan atau supplier\n"
        "/daftar_kontak - Lihat semua kontak\n\n"
        "⚙️ <b>PENGATURAN & EKSPOR</b>\n"
        "/export - Ekspor semua data ke Excel\n"
        "/export_harian - Ekspor laporan harian ke Excel\n"
        "/export_mingguan - Ekspor laporan mingguan ke Excel\n"
        "/export_bulanan - Ekspor laporan bulanan ke Excel\n\n"
        "/batal - Untuk membatalkan operasi saat ini."
    )
    await update.message.reply_text(menu_utama, parse_mode=ParseMode.HTML)
# ---------------- Keuangan ----------------
async def tambah_pemasukan_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Masukkan jumlah pemasukan (contoh: 150000):")
    return PENG_JUMLAH  # kita reuse states

async def pemasukan_jumlah(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip().replace(",", "")
    try:
        jumlah = float(text)
        context.user_data['pemasukan_jumlah'] = jumlah
        await update.message.reply_text("Masukkan keterangan pemasukan (atau ketik - jika tidak ada):")
        return PENG_KET
    except:
        await update.message.reply_text("Format jumlah salah. Masukkan angka (contoh: 150000).")
        return PENG_JUMLAH

async def pemasukan_ket(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ket = update.message.text.strip()
    jumlah = context.user_data.get('pemasukan_jumlah', 0)
    if ket == "-":
        ket = ""
    db.tambah_keuangan("pemasukan", jumlah, ket)
    await update.message.reply_text(f"✅ Pemasukan Rp{jumlah:,.2f} berhasil dicatat.")
    return ConversationHandler.END

async def tambah_pengeluaran_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Masukkan jumlah pengeluaran (contoh: 50000):")
    return JUMLAH

async def pengeluaran_jumlah(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip().replace(",", "")
    try:
        jumlah = float(text)
        context.user_data['pengeluaran_jumlah'] = jumlah
        await update.message.reply_text("Masukkan keterangan pengeluaran (atau ketik - jika tidak ada):")
        return KETERANGAN
    except:
        await update.message.reply_text("Format jumlah salah. Masukkan angka (contoh: 50000).")
        return JUMLAH

async def pengeluaran_ket(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ket = update.message.text.strip()
    jumlah = context.user_data.get('pengeluaran_jumlah', 0)
    if ket == "-":
        ket = ""
    db.tambah_keuangan("pengeluaran", jumlah, ket)
    await update.message.reply_text(f"✅ Pengeluaran Rp{jumlah:,.2f} berhasil dicatat.")
    return ConversationHandler.END

async def laporan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db.get_laporan_keuangan()
    if not rows:
        await update.message.reply_text("Belum ada data keuangan.")
        return
    total_pemasukan = sum([float(r['jumlah']) for r in rows if r['jenis']=='pemasukan'])
    total_pengeluaran = sum([float(r['jumlah']) for r in rows if r['jenis']=='pengeluaran'])
    saldo = total_pemasukan - total_pengeluaran
    teks = (
        f"📊 *Laporan Singkat*\n\n"
        f"Total Pemasukan : Rp{total_pemasukan:,.2f}\n"
        f"Total Pengeluaran: Rp{total_pengeluaran:,.2f}\n"
        f"Saldo           : Rp{saldo:,.2f}\n\n"
        "Ketik /export untuk mengunduh laporan lengkap (.xlsx)."
    )
    await update.message.reply_text(teks, parse_mode=ParseMode.MARKDOWN)

async def laporan_periode(update: Update, context: ContextTypes.DEFAULT_TYPE, period='semua'):
    """Mengambil laporan keuangan berdasarkan periode waktu."""
    
    if period == 'harian':
        rows = db.get_laporan_harian()
        title = "📊 Laporan Singkat Harian"
    elif period == 'mingguan':
        rows = db.get_laporan_mingguan()
        title = "📊 Laporan Singkat Mingguan"
    elif period == 'bulanan':
        rows = db.get_laporan_bulanan()
        title = "📊 Laporan Singkat Bulanan"
    else:
        # Jika period adalah 'semua' (nilai default), ambil semua laporan
        rows = db.get_laporan_keuangan()
        title = "📊 Laporan Singkat Keseluruhan"

    if not rows:
        await update.message.reply_text(f"Belum ada data keuangan untuk periode {period}.")
        return

    total_pemasukan = sum([float(r['jumlah']) for r in rows if r['jenis']=='pemasukan'])
    total_pengeluaran = sum([float(r['jumlah']) for r in rows if r['jenis']=='pengeluaran'])
    saldo = total_pemasukan - total_pengeluaran

    teks = (
        f"{title}\n\n"
        f"Total Pemasukan : Rp{total_pemasukan:,.2f}\n"
        f"Total Pengeluaran: Rp{total_pengeluaran:,.2f}\n"
        f"Saldo            : Rp{saldo:,.2f}\n\n"
        "Ketik /export untuk mengunduh laporan lengkap (.xlsx)."
    )
    await update.message.reply_text(teks, parse_mode=ParseMode.HTML)
    
# ---------------- Domba ----------------
async def tambah_domba_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Masukkan jenis domba (mis. Dorper, Garut):")
    return DOMBA_JENIS

async def domba_jenis(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['domba_jenis'] = update.message.text.strip()
    await update.message.reply_text("Masukkan umur (bulan, tulis angka):")
    return DOMBA_UMUR

async def domba_umur(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        umur = int(update.message.text.strip())
        context.user_data['domba_umur'] = umur
        await update.message.reply_text("Masukkan harga (angka):")
        return DOMBA_HARGA
    except:
        await update.message.reply_text("Umur harus angka (bulan). Coba lagi:")
        return DOMBA_UMUR

async def domba_harga(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        harga = float(update.message.text.strip().replace(",", ""))
        context.user_data['domba_harga'] = harga
        await update.message.reply_text("Keterangan tambahan (atau ketik -):")
        return DOMBA_KET
    except:
        await update.message.reply_text("Format harga salah. Masukkan angka (contoh: 750000).")
        return DOMBA_HARGA

async def domba_ket(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ket = update.message.text.strip()
    if ket == "-":
        ket = ""
    db.tambah_domba(
        jenis=context.user_data.get('domba_jenis'),
        umur=context.user_data.get('domba_umur'),
        harga=context.user_data.get('domba_harga'),
        keterangan=ket
    )
    await update.message.reply_text("✅ Data domba berhasil disimpan.")
    return ConversationHandler.END

async def cek_stok(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db.cek_stok_domba()
    if not rows:
        await update.message.reply_text("Tidak ada domba tersedia saat ini.")
        return
    teks_list = ["🐑 *Stok Domba Tersedia:*"]
    for r in rows:
        teks_list.append(f"ID:{r['id']} | {r['jenis']} | Umur:{r['umur']}bln | Harga:Rp{float(r['harga']):,.0f}")
    await update.message.reply_text("\n".join(teks_list), parse_mode=ParseMode.MARKDOWN)

async def daftar_domba(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db.daftar_domba_all()
    if not rows:
        await update.message.reply_text("Belum ada data domba.")
        return
    teks = ["📜 *Riwayat Semua Domba:*"]
    for r in rows[:50]:  # batasi 50 baris supaya tidak overload
        teks.append(f"ID:{r['id']} | {r['jenis']} | Umur:{r['umur']} | Status:{r['status']} | Harga:Rp{float(r['harga']):,.0f}")
    await update.message.reply_text("\n".join(teks), parse_mode=ParseMode.MARKDOWN)

async def update_status_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Masukkan ID domba yang ingin diubah statusnya:")
    return STATUS_ID

async def update_status_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        domba_id = int(update.message.text.strip())
        context.user_data['update_domba_id'] = domba_id
        await update.message.reply_text("Masukkan status baru: tersedia / terjual / mati")
        return STATUS_NEW
    except:
        await update.message.reply_text("ID harus angka. Coba lagi:")
        return STATUS_ID

async def update_status_new(update: Update, context: ContextTypes.DEFAULT_TYPE):
    status = update.message.text.strip().lower()
    if status not in ("tersedia","terjual","mati"):
        await update.message.reply_text("Status tidak valid. Pilih dari: tersedia / terjual / mati")
        return STATUS_NEW
    domba_id = context.user_data.get('update_domba_id')
    affected = db.update_status_domba(domba_id, status)
    if affected:
        await update.message.reply_text(f"✅ Status domba ID {domba_id} diubah menjadi *{status}*.", parse_mode=ParseMode.MARKDOWN)
    else:
        await update.message.reply_text(f"Tidak ditemukan domba dengan ID {domba_id}.")
    return ConversationHandler.END

# ---------------- Kontak ----------------
async def tambah_pelanggan_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Masukkan nama pelanggan:")
    context.user_data['kontak_jenis'] = 'pelanggan'
    return KONTAK_NAMA

async def tambah_supplier_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Masukkan nama supplier:")
    context.user_data['kontak_jenis'] = 'supplier'
    return KONTAK_NAMA

async def kontak_nama(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['kontak_nama'] = update.message.text.strip()
    await update.message.reply_text("Masukkan nomor HP:")
    return KONTAK_NO

async def kontak_no(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['kontak_no'] = update.message.text.strip()
    await update.message.reply_text("Keterangan tambahan (atau ketik -):")
    return KONTAK_KET

async def kontak_ket(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ket = update.message.text.strip()
    if ket == "-":
        ket = ""
    jenis = context.user_data.get('kontak_jenis', 'pelanggan')
    db.tambah_kontak(context.user_data.get('kontak_nama'), context.user_data.get('kontak_no'), jenis, ket)
    await update.message.reply_text("✅ Kontak berhasil ditambahkan.")
    return ConversationHandler.END

async def cari_kontak_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Masukkan keyword nama atau nomor yang ingin dicari:")
    return CARI_KEYWORD

async def cari_kontak_keyword(update: Update, context: ContextTypes.DEFAULT_TYPE):
    kw = update.message.text.strip()
    rows = db.cari_kontak(kw)
    if not rows:
        await update.message.reply_text("Tidak ditemukan kontak yang cocok.")
        return ConversationHandler.END
    teks = ["🔎 *Hasil Pencarian:*"]
    for r in rows:
        teks.append(f"ID:{r['id']} | {r['nama']} | {r['no_hp']} | {r['jenis']}")
    await update.message.reply_text("\n".join(teks), parse_mode=ParseMode.MARKDOWN)
    return ConversationHandler.END

async def daftar_kontak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db.daftar_kontak_all()
    if not rows:
        await update.message.reply_text("Belum ada kontak.")
        return
    teks = ["📇 *Daftar Kontak:*"]
    for r in rows:
        teks.append(f"ID:{r['id']} | {r['nama']} | {r['no_hp']} | {r['jenis']}")
    await update.message.reply_text("\n".join(teks), parse_mode=ParseMode.MARKDOWN)

# ---------------- Export ----------------
async def export_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    file_path = create_excel_export()
    await update.message.reply_document(open(file_path, "rb"))
    # optionally remove after send

async def export_data(update: Update, context: ContextTypes.DEFAULT_TYPE, period='all'):
    """Mengekspor data keuangan ke Excel."""
    await update.message.reply_text("⏳ Sedang menyiapkan laporan... Mohon tunggu.")
    try:
        file_path = create_excel_export(period)
        await update.message.reply_document(open(file_path, 'rb'))
        os.remove(file_path) # Hapus file setelah dikirim
        await update.message.reply_text("✅ Laporan berhasil diekspor.")
    except Exception as e:
        logging.error(f"Error exporting data: {e}")
        await update.message.reply_text("❌ Maaf, terjadi kesalahan saat mengekspor laporan.")


# ---------------- Cancel ----------------
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Operasi dibatalkan.")
    return ConversationHandler.END

# ---------------- main ----------------
def main():
    # init db
    db.init_db()

    

    app = ApplicationBuilder() \
        .token(TELEGRAM_BOT_TOKEN) \
        .build()

    # Handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("laporan", lambda u, c: laporan_periode(u, c, period='semua')))
    app.add_handler(CommandHandler("laporan_harian", lambda u, c: laporan_periode(u, c, period='harian')))
    app.add_handler(CommandHandler("laporan_mingguan", lambda u, c: laporan_periode(u, c, period='mingguan')))
    app.add_handler(CommandHandler("laporan_bulanan", lambda u, c: laporan_periode(u, c, period='bulanan')))
    app.add_handler(CommandHandler("cek_stok", cek_stok))
    app.add_handler(CommandHandler("daftar_domba", daftar_domba))
    app.add_handler(CommandHandler("daftar_kontak", daftar_kontak))
    app.add_handler(CommandHandler("export", export_data))
    app.add_handler(CommandHandler("export_harian", lambda u, c: export_data(u, c, period='harian')))
    app.add_handler(CommandHandler("export_mingguan", lambda u, c: export_data(u, c, period='mingguan')))
    app.add_handler(CommandHandler("export_bulanan", lambda u, c: export_data(u, c, period='bulanan')))
    app.add_handler(CommandHandler("export", lambda u, c: export_data(u, c, period='all')))
    # Conversation: tambah pemasukan
    conv_pemasukan = ConversationHandler(
        entry_points=[CommandHandler("tambah_pemasukan", tambah_pemasukan_start)],
        states={
            PENG_JUMLAH: [MessageHandler(filters.TEXT & ~filters.COMMAND, pemasukan_jumlah)],
            PENG_KET: [MessageHandler(filters.TEXT & ~filters.COMMAND, pemasukan_ket)],
        },
        fallbacks=[CommandHandler("batal", cancel)]
    )
    app.add_handler(conv_pemasukan)

    # Conversation: tambah pengeluaran
    conv_pengeluaran = ConversationHandler(
        entry_points=[CommandHandler("tambah_pengeluaran", tambah_pengeluaran_start)],
        states={
            JUMLAH: [MessageHandler(filters.TEXT & ~filters.COMMAND, pengeluaran_jumlah)],
            KETERANGAN: [MessageHandler(filters.TEXT & ~filters.COMMAND, pengeluaran_ket)],
        },
        fallbacks=[CommandHandler("batal", cancel)]
    )
    app.add_handler(conv_pengeluaran)

    # Conversation: tambah domba
    conv_domba = ConversationHandler(
        entry_points=[CommandHandler("tambah_domba", tambah_domba_start)],
        states={
            DOMBA_JENIS: [MessageHandler(filters.TEXT & ~filters.COMMAND, domba_jenis)],
            DOMBA_UMUR: [MessageHandler(filters.TEXT & ~filters.COMMAND, domba_umur)],
            DOMBA_HARGA: [MessageHandler(filters.TEXT & ~filters.COMMAND, domba_harga)],
            DOMBA_KET: [MessageHandler(filters.TEXT & ~filters.COMMAND, domba_ket)],
        },
        fallbacks=[CommandHandler("batal", cancel)]
    )
    app.add_handler(conv_domba)

    # Conversation: update status domba
    conv_update_status = ConversationHandler(
        entry_points=[CommandHandler("update_status_domba", update_status_start)],
        states={
            STATUS_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, update_status_id)],
            STATUS_NEW: [MessageHandler(filters.TEXT & ~filters.COMMAND, update_status_new)],
        },
        fallbacks=[CommandHandler("batal", cancel)]
    )
    app.add_handler(conv_update_status)

    # Conversation: tambah kontak (pelanggan & supplier)
    conv_tambah_pelanggan = ConversationHandler(
        entry_points=[CommandHandler("tambah_pelanggan", tambah_pelanggan_start)],
        states={
            KONTAK_NAMA: [MessageHandler(filters.TEXT & ~filters.COMMAND, kontak_nama)],
            KONTAK_NO: [MessageHandler(filters.TEXT & ~filters.COMMAND, kontak_no)],
            KONTAK_KET: [MessageHandler(filters.TEXT & ~filters.COMMAND, kontak_ket)],
        },
        fallbacks=[CommandHandler("batal", cancel)]
    )
    conv_tambah_supplier = ConversationHandler(
        entry_points=[CommandHandler("tambah_supplier", tambah_supplier_start)],
        states={
            KONTAK_NAMA: [MessageHandler(filters.TEXT & ~filters.COMMAND, kontak_nama)],
            KONTAK_NO: [MessageHandler(filters.TEXT & ~filters.COMMAND, kontak_no)],
            KONTAK_KET: [MessageHandler(filters.TEXT & ~filters.COMMAND, kontak_ket)],
        },
        fallbacks=[CommandHandler("batal", cancel)]
    )
    app.add_handler(conv_tambah_pelanggan)
    app.add_handler(conv_tambah_supplier)

    # Conversation: cari kontak
    conv_cari_kontak = ConversationHandler(
        entry_points=[CommandHandler("cari_kontak", cari_kontak_start)],
        states={
            CARI_KEYWORD: [MessageHandler(filters.TEXT & ~filters.COMMAND, cari_kontak_keyword)]
        },
        fallbacks=[CommandHandler("batal", cancel)]
    )
    app.add_handler(conv_cari_kontak)

    # cancel command global
    app.add_handler(CommandHandler("batal", cancel))

    print("Bot berjalan...")
    app.run_polling()

if __name__ == "__main__":
    main()

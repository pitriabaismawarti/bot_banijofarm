# exporter.py
import os
import pandas as pd
from datetime import datetime
from config import EXPORT_PATH
import database as db

os.makedirs(EXPORT_PATH, exist_ok=True)

def create_excel_export(period='all'):
    """Ekspor data keuangan, domba, kontak ke file excel berdasarkan periode. Kembalikan path file."""
    now = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"laporan_banijo_{period}_{now}.xlsx"
    filepath = os.path.join(EXPORT_PATH, filename)

    # Ambil data keuangan sesuai periode
    if period == 'harian':
        keuangan = db.get_laporan_harian()
    elif period == 'mingguan':
        keuangan = db.get_laporan_mingguan()
    elif period == 'bulanan':
        keuangan = db.get_laporan_bulanan()
    else:
        keuangan = db.get_laporan_keuangan()

    # Ambil data
    keuangan = db.get_laporan_keuangan()
    domba = db.daftar_domba_all()
    kontak = db.daftar_kontak_all()

    # DataFrame
    df_keu = pd.DataFrame(keuangan)
    df_domba = pd.DataFrame(domba)
    df_kontak = pd.DataFrame(kontak)

    # Tulis ke Excel
    with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
        if not df_keu.empty:
            df_keu.to_excel(writer, sheet_name="Keuangan", index=False)
        else:
            pd.DataFrame(columns=["id","tanggal","jenis","jumlah","keterangan"]).to_excel(writer, sheet_name="Keuangan", index=False)

        if not df_domba.empty:
            df_domba.to_excel(writer, sheet_name="Domba", index=False)
        else:
            pd.DataFrame(columns=["id","tanggal_masuk","jenis","umur","status","harga","keterangan"]).to_excel(writer, sheet_name="Domba", index=False)

        if not df_kontak.empty:
            df_kontak.to_excel(writer, sheet_name="Kontak", index=False)
        else:
            pd.DataFrame(columns=["id","nama","no_hp","jenis","keterangan"]).to_excel(writer, sheet_name="Kontak", index=False)

    return filepath

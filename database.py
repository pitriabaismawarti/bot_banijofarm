# database.py
import os
import mysql.connector
from mysql.connector import errorcode
from config import DB_CONFIG
from datetime import datetime

def connect_db():
    return mysql.connector.connect(**DB_CONFIG)

def init_db():
    """Buat database/tabel jika belum ada."""
    conn = None
    try:
        conn = connect_db()
        cursor = conn.cursor()

        # Tabel keuangan: menyimpan pemasukan & pengeluaran
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS keuangan (
            id INT AUTO_INCREMENT PRIMARY KEY,
            tanggal DATETIME NOT NULL,
            jenis ENUM('pemasukan','pengeluaran') NOT NULL,
            jumlah DECIMAL(15,2) NOT NULL,
            keterangan TEXT
        ) ENGINE=InnoDB;
        """)

        # Tabel domba
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS domba (
            id INT AUTO_INCREMENT PRIMARY KEY,
            tanggal_masuk DATETIME NOT NULL,
            jenis VARCHAR(100),
            umur INT,
            status ENUM('tersedia','terjual','mati') DEFAULT 'tersedia',
            harga DECIMAL(15,2),
            keterangan TEXT
        ) ENGINE=InnoDB;
        """)

        # Tabel kontak (pelanggan & supplier)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS kontak (
            id INT AUTO_INCREMENT PRIMARY KEY,
            nama VARCHAR(200) NOT NULL,
            no_hp VARCHAR(50),
            jenis ENUM('pelanggan','supplier') NOT NULL,
            keterangan TEXT
        ) ENGINE=InnoDB;
        """)

        conn.commit()
        cursor.close()
    except mysql.connector.Error as err:
        print("Database init error:", err)
    finally:
        if conn:
            conn.close()

# ===== KEUANGAN =====
def tambah_keuangan(jenis, jumlah, keterangan=None):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO keuangan (tanggal, jenis, jumlah, keterangan) VALUES (NOW(), %s, %s, %s)",
        (jenis, jumlah, keterangan)
    )
    conn.commit()
    cursor.close()
    conn.close()

def get_laporan_keuangan():
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM keuangan ORDER BY tanggal DESC")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

def get_laporan_harian():
    """Mengambil laporan keuangan dari 24 jam terakhir."""
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM keuangan WHERE tanggal >= DATE_SUB(NOW(), INTERVAL 1 DAY) ORDER BY tanggal DESC")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

def get_laporan_mingguan():
    """Mengambil laporan keuangan dari 7 hari terakhir."""
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM keuangan WHERE tanggal >= DATE_SUB(NOW(), INTERVAL 7 DAY) ORDER BY tanggal DESC")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

def get_laporan_bulanan():
    """Mengambil laporan keuangan dari 30 hari terakhir."""
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM keuangan WHERE tanggal >= DATE_SUB(NOW(), INTERVAL 30 DAY) ORDER BY tanggal DESC")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

# ===== DOMBA =====
def tambah_domba(jenis, umur, harga, keterangan=None):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO domba (tanggal_masuk, jenis, umur, status, harga, keterangan) VALUES (NOW(), %s, %s, 'tersedia', %s, %s)",
        (jenis, umur, harga, keterangan)
    )
    conn.commit()
    cursor.close()
    conn.close()

def cek_stok_domba():
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM domba WHERE status='tersedia' ORDER BY tanggal_masuk DESC")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

def daftar_domba_all():
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM domba ORDER BY tanggal_masuk DESC")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

def update_status_domba(domba_id, status):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE domba SET status=%s WHERE id=%s", (status, domba_id))
    affected = cursor.rowcount
    conn.commit()
    cursor.close()
    conn.close()
    return affected

# ===== KONTAK =====
def tambah_kontak(nama, no_hp, jenis, keterangan=None):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO kontak (nama, no_hp, jenis, keterangan) VALUES (%s, %s, %s, %s)",
        (nama, no_hp, jenis, keterangan)
    )
    conn.commit()
    cursor.close()
    conn.close()

def cari_kontak(keyword):
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)
    q = "%{}%".format(keyword)
    cursor.execute("SELECT * FROM kontak WHERE nama LIKE %s OR no_hp LIKE %s ORDER BY nama", (q, q))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

def daftar_kontak_all():
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM kontak ORDER BY jenis, nama")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

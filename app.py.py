import sqlite3
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)
app.secret_key = 'KUNCI_RAHASIA_KAMPUS_KITA'

# Fungsi pembantu untuk koneksi ke SQLite
def dapatkan_koneksi_db():
    conn = sqlite3.connect('kampus.db')
    conn.row_factory = sqlite3.Row  # Agar hasil query bisa diakses seperti dictionary
    return conn

# Fungsi inisialisasi database (Sama seperti sebelumnya)
def inisialisasi_database():
    conn = dapatkan_koneksi_db()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ruangan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama_ruang TEXT UNIQUE NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jadwal_resmi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ruangan_id INTEGER,
            jam_mulai TEXT,
            jam_selesai TEXT,
            FOREIGN KEY (ruangan_id) REFERENCES ruangan(id)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS laporan_dadakan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ruangan_id INTEGER,
            jam_mulai TEXT,
            jam_selesai TEXT,
            FOREIGN KEY (ruangan_id) REFERENCES ruangan(id)
        )
    ''')
    
    cursor.execute("SELECT COUNT(*) FROM ruangan")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO ruangan (nama_ruang) VALUES ('Ruang 101'), ('Ruang 102'), ('Ruang 103')")
        cursor.execute("INSERT INTO jadwal_resmi (ruangan_id, jam_mulai, jam_selesai) VALUES (1, '07:00', '09:00')")
        cursor.execute("INSERT INTO jadwal_resmi (ruangan_id, jam_mulai, jam_selesai) VALUES (2, '09:00', '11:00')")
    conn.commit()
    conn.close()

inisialisasi_database()

@app.route('/')
def index():
    return render_template('index.html')


# ==================== API 1: LOGIKA ELIMINASI KELAS KOSONG ====================
@app.route('/api/cari', methods=['POST'])
def api_cari_kelas():
    data = request.json
    mulai = data.get('mulai')      # Contoh: "08:00"
    selesai = data.get('selesai')  # Contoh: "10:00"
    
    if not mulai or not selesai:
        return jsonify({'error': 'Jam mulai dan selesai harus diisi'}), 400

    conn = dapatkan_koneksi_db()
    cursor = conn.cursor()
    
    # RUMUS ELIMINASI:
    # 1. Cari semua ruangan yang ADA KULIAH RESMI di jam tersebut (Daftar Terpakai)
    # 2. KECUALIKAN ruangan yang sudah dilaporkan BATAL oleh mahasiswa pada jam tersebut.
    query = """
        SELECT id, nama_ruang FROM ruangan 
        WHERE id NOT IN (
            -- Langkah A: Cari ruangan yang terpakai di jadwal resmi
            SELECT ruangan_id FROM jadwal_resmi 
            WHERE NOT (jam_selesai <= ? OR jam_mulai >= ?)
            
            -- Langkah B: Eliminasi/Kurangi dengan ruangan yang sudah dilaporkan kosong oleh komunitas
            EXCEPT
            
            SELECT ruangan_id FROM laporan_dadakan
            WHERE NOT (jam_selesai <= ? OR jam_mulai >= ?)
        )
    """
    
    # Kita masukkan parameter (mulai, selesai) dua kali untuk mengecek tabrakan waktu
    cursor.execute(query, (mulai, selesai, mulai, selesai))
    ruangan_kosong = cursor.fetchall()
    
    hasil = [{'id': r['id'], 'nama_ruang': r['nama_ruang']} for r in ruangan_kosong]
    
    conn.close()
    return jsonify({'hasil': hasil})


# ==================== API 2: MENERIMA LAPORAN DADAKAN ====================
@app.route('/api/lapor', methods=['POST'])
def api_lapor_kelas():
    data = request.json
    ruangan_id = data.get('ruangan_id')
    mulai = data.get('mulai')
    selesai = data.get('selesai')
    
    if not ruangan_id or not mulai or not selesai:
        return jsonify({'error': 'Data laporan tidak lengkap'}), 400
        
    conn = dapatkan_koneksi_db()
    cursor = conn.cursor()
    
    # Masukkan laporan mahasiswa ke database
    cursor.execute(
        "INSERT INTO laporan_dadakan (ruangan_id, jam_mulai, jam_selesai) VALUES (?, ?, ?)",
        (ruangan_id, mulai, selesai)
    )
    conn.commit()
    conn.close()
    
    return jsonify({'status': 'sukses', 'pesan': 'Laporan kelas kosong berhasil disimpan!'})

if __name__ == '__main__':
    app.run(debug=True)
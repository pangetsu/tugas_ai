import sys, json, os, pyodbc, pandas as pd, joblib

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(SCRIPT_DIR, "model_rotasi.joblib")

nippos = sys.argv[1]

from dotenv import load_dotenv

# load .env
load_dotenv()

driver = os.getenv("DB_DRIVER")
server = os.getenv("DB_SERVER")
database = os.getenv("DB_NAME")
username = os.getenv("DB_USER")
password = os.getenv("DB_PASSWORD")

conn = pyodbc.connect(
    f"DRIVER={{{driver}}};"
    f"SERVER={server};"
    f"DATABASE={database};"
    f"UID={username};"
    f"PWD={password};"
)

query = """ WITH MutasiTerakhir AS (
    SELECT nippos, MAX(TmT) AS last_mutasi
    FROM h_sdm_mutasi
    WHERE YEAR(TmT) <= 2020 
      AND crt = 'y' 
      AND LEFT(Nippos,2) >= '96'
    GROUP BY nippos
),
KinerjaAgg AS (
    SELECT nippos, MIN(bell_curve_position) AS nilai_kinerja
    FROM pms.m_smki
    WHERE periode_tahun = 2020 
      AND LEFT(Nippos,2) >= '96'
    GROUP BY nippos
),
PresensiAgg AS (
    SELECT
        nippos,
        CAST(
            SUM(CASE WHEN idjenis = '1' THEN 1 ELSE 0 END) * 100.0 
            / COUNT(*) 
        AS DECIMAL(5,2)) AS tingkat_kehadiran
    FROM presensi.h_sdm_absensi
    WHERE YEAR(tanggal) = 2020 
      AND LEFT(Nippos,2) >= '96'
    GROUP BY nippos
),
PelatihanAgg AS (
    SELECT nippos, COUNT(*) AS jumlah_pelatihan
    FROM h_sdm_pelatihan
    WHERE LEN(tglmulai) = '4' 
      AND status = '1'
    GROUP BY nippos
)
SELECT
    p.nippos,
    DATEDIFF(YEAR, p.TglDisumpah, '2020-12-31') AS masa_kerja,
    DATEDIFF(
        YEAR, 
        ISNULL(m.last_mutasi, p.TglDisumpah), 
        '2020-12-31'
    ) AS lama_jabatan_tahun,
    k.nilai_kinerja,
    pr.tingkat_kehadiran,
    ISNULL(pl.jumlah_pelatihan, 0) AS jumlah_pelatihan,
    CASE
        WHEN b.Nama_Sekolah LIKE '%SMA%' THEN 1
        WHEN b.Nama_Sekolah LIKE '%D-3%' THEN 2
        WHEN b.Nama_Sekolah LIKE '%S-1%' THEN 3
        WHEN b.Nama_Sekolah LIKE '%S-2%' THEN 4
        ELSE 0
    END AS jenjang_pendidikan,
    CASE 
        WHEN m.last_mutasi IS NOT NULL THEN 1 
        ELSE 0 
    END AS rotasi
FROM m_sdm p
LEFT JOIN MutasiTerakhir m ON p.nippos = m.nippos
LEFT JOIN KinerjaAgg k ON p.nippos = k.nippos
LEFT JOIN PresensiAgg pr ON p.nippos = pr.nippos
LEFT JOIN PelatihanAgg pl ON p.nippos = pl.nippos
LEFT JOIN h_sdm_pendidikan pd 
       ON p.nippos = pd.nippos 
      AND pd.crt = 'y' 
      AND pd.status = '1'
LEFT JOIN r_institusidik b 
       ON pd.IDsekolah = b.IDsekolah
WHERE
    DATEDIFF(YEAR, CAST(p.TglDisumpah AS DATE), '2020-12-31') >= 2
    AND k.nilai_kinerja = 4
    AND b.Id_grup = '1'
    AND p.nippos = ?
 """

df = pd.read_sql(query, conn, params=[nippos])
conn.close()

if df.empty:
    print(json.dumps({"error":"nippos tidak ditemukan"}))
    sys.exit()

model = joblib.load(MODEL_PATH)

X = df[
    [
        "masa_kerja",
        "lama_jabatan_tahun",
        "nilai_kinerja",
        "tingkat_kehadiran",
        "jumlah_pelatihan",
        "jenjang_pendidikan"
    ]
]

pred = int(model.predict(X)[0])
prob = float(model.predict_proba(X)[0][pred])

print(json.dumps({
    "nippos": nippos,
    "fitur": X.iloc[0].to_dict(),
    "prediksi_rotasi": pred,
    "probabilitas": round(prob,4)
}))

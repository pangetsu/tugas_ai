import pandas as pd
import pyodbc
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

# =========================
# KONEKSI SQL SERVER
# =========================
conn = pyodbc.connect(
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=10.27.0.251;"          # ganti
    "DATABASE=ujilive;"      # ganti
    "UID=sa;"              # ganti
    "PWD=m3led4k3x_;"  
)

query = """
WITH MutasiTerakhir AS (
    SELECT nippos, MAX(TmT) AS last_mutasi
    FROM h_sdm_mutasi
    WHERE YEAR(TmT) <= 2020 AND crt = 'y' AND LEFT(Nippos,2) >= '96'
    GROUP BY nippos
),
KinerjaAgg AS (
    SELECT nippos, MIN(bell_curve_position) AS nilai_kinerja
    FROM pms.m_smki
    WHERE periode_tahun = 2020 AND LEFT(Nippos,2) >= '96'
    GROUP BY nippos
),
PresensiAgg AS (
    SELECT
        nippos,
        CAST(SUM(CASE WHEN idjenis = '1' THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS DECIMAL(5,2)) AS tingkat_kehadiran
    FROM presensi.h_sdm_absensi
    WHERE YEAR(tanggal) = 2020 AND idjenis = '1' AND LEFT(Nippos,2) >= '96'
    GROUP BY nippos
),
PelatihanAgg AS (
    SELECT nippos, COUNT(*) AS jumlah_pelatihan
    FROM h_sdm_pelatihan
    WHERE LEN(tglmulai) = '4' AND status = '1'
    GROUP BY nippos
)
SELECT
    p.nippos,
    DATEDIFF(YEAR, p.TglDisumpah, '2020-12-31') AS masa_kerja,
    DATEDIFF(YEAR, ISNULL(m.last_mutasi, p.TglDisumpah), '2020-12-31') AS lama_jabatan_tahun,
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
    CASE WHEN m.last_mutasi IS NOT NULL THEN 1 ELSE 0 END AS target
FROM m_sdm p
LEFT JOIN MutasiTerakhir m ON p.nippos = m.nippos
LEFT JOIN KinerjaAgg k ON p.nippos = k.nippos
LEFT JOIN PresensiAgg pr ON p.nippos = pr.nippos
LEFT JOIN PelatihanAgg pl ON p.nippos = pl.nippos
LEFT JOIN h_sdm_pendidikan pd ON p.nippos = pd.nippos AND pd.crt = 'y' AND pd.status = '1'
LEFT JOIN r_institusidik b ON pd.IDsekolah = b.IDsekolah
WHERE
    DATEDIFF(YEAR, CAST(p.TglDisumpah AS DATE), '2020-12-31') >= 2
    AND k.nilai_kinerja = 4
    AND b.Id_grup = '1'
"""

df = pd.read_sql(query, conn)
conn.close()

print("Jumlah data:", len(df))

# =========================
# FEATURE & TARGET
# =========================
X = df[
    [
        # 'masa_kerja_tahun',
        # 'lama_jabatan_tahun',
        # 'nilai_kinerja',
        # 'tingkat_kehadiran',
        # 'jumlah_pelatihan',
        # 'jenjang_pendidikan'
        "masa_kerja",
        "lama_jabatan_tahun",
        "nilai_kinerja",
        "tingkat_kehadiran",
        "jumlah_pelatihan",
        "jenjang_pendidikan"
    ]
]

y = df['target'].astype(int)

# =========================
# 5-FOLD CROSS VALIDATION
# =========================
kf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

accuracy_list = []
precision_list = []
recall_list = []
f1_list = []

fold = 1

for train_index, test_index in kf.split(X, y):
    print(f"\nFold ke-{fold}")

    X_train, X_test = X.iloc[train_index], X.iloc[test_index]
    y_train, y_test = y.iloc[train_index], y.iloc[test_index]

    model = DecisionTreeClassifier(
        criterion='entropy',
        max_depth=5,
        random_state=42
    )

    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)

    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred)
    rec = recall_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred)

    accuracy_list.append(acc)
    precision_list.append(prec)
    recall_list.append(rec)
    f1_list.append(f1)

    print(f"Accuracy : {acc:.4f}")
    print(f"Precision: {prec:.4f}")
    print(f"Recall   : {rec:.4f}")
    print(f"F1-Score : {f1:.4f}")

    fold += 1

# =========================
# HASIL RATA-RATA
# =========================
print("\n===== HASIL AKHIR 5-FOLD CV =====")
print(f"Average Accuracy : {sum(accuracy_list)/5:.4f}")
print(f"Average Precision: {sum(precision_list)/5:.4f}")
print(f"Average Recall   : {sum(recall_list)/5:.4f}")
print(f"Average F1-Score : {sum(f1_list)/5:.4f}")

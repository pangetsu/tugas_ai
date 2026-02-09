import joblib
from sklearn.tree import DecisionTreeClassifier
from load_data import df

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
y = df["target"]

model = DecisionTreeClassifier(
    criterion="entropy",
    max_depth=5,
    random_state=42
)

model.fit(X, y)
joblib.dump(model, "model_rotasi.joblib")
print("Model berhasil disimpan")

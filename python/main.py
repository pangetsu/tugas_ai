from load_data import df
from entropy_ig import entropy, information_gain

data = df.to_dict(orient="records")

print("Entropy Dataset:", entropy(data))
features = [
    "masa_kerja",
    "lama_jabatan_tahun",
    "nilai_kinerja",
    "tingkat_kehadiran",
    "jumlah_pelatihan",
    "jenjang_pendidikan"
]

for f in features:
    print(f, ":", round(information_gain(data, f),4))

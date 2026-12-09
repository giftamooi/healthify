"""Katalog nama obat untuk pencarian di form Tambah obat.

Isinya nama generik, bentuk sediaan, satuan hitung, kategori (fisik/mental), dan efek
umum ke tidur atau suasana hati yang tertulis di label obat. Sengaja TANPA dosis anjuran:
Healthify bukan alat resep; dosis tetap diisi pengguna dari resep atau label obat.
"""

CATEGORIES = ("fisik", "mental")

# Efek yang dicocokkan dengan data partner: tidur (TidurKu) dan mood (Teduh)
EFFECTS = {
    "kantuk": "dapat menyebabkan kantuk",
    "susah_tidur": "dapat menyebabkan sulit tidur",
    "pola_tidur": "dapat mengubah pola tidur (mengantuk atau sulit tidur)",
    "mood": "dapat memengaruhi suasana hati",
}
SLEEP_EFFECTS = {"kantuk", "susah_tidur", "pola_tidur"}

# (nama, bentuk, satuan, nama lain untuk pencarian, kategori, efek dipisah spasi)
CATALOG = [
    # pernapasan / asma
    ("Salbutamol", "Inhaler", "semprot", "albuterol ventolin", "fisik", ""),
    ("Salbutamol", "Tablet", "tablet", "albuterol", "fisik", "susah_tidur"),
    ("Budesonide", "Inhaler", "semprot", "", "fisik", ""),
    ("Budesonide + Formoterol", "Inhaler", "semprot", "symbicort", "fisik", ""),
    ("Fluticasone", "Inhaler", "semprot", "flutikason", "fisik", ""),
    ("Ipratropium", "Inhaler", "semprot", "", "fisik", ""),
    ("Terbutalin", "Tablet", "tablet", "terbutaline", "fisik", ""),
    ("Teofilin", "Tablet", "tablet", "theophylline", "fisik", "susah_tidur"),
    ("Aminofilin", "Tablet", "tablet", "aminophylline", "fisik", "susah_tidur"),
    ("Montelukast", "Tablet", "tablet", "", "fisik", "mood pola_tidur"),
    # alergi
    ("Cetirizine", "Tablet", "tablet", "setirizin", "fisik", "kantuk"),
    ("Loratadine", "Tablet", "tablet", "loratadin", "fisik", ""),
    ("Desloratadine", "Tablet", "tablet", "desloratadin", "fisik", ""),
    ("Fexofenadine", "Tablet", "tablet", "feksofenadin", "fisik", ""),
    ("Klorfeniramin (CTM)", "Tablet", "tablet", "chlorpheniramine ctm", "fisik", "kantuk"),
    ("Difenhidramin", "Tablet", "tablet", "diphenhydramine", "fisik", "kantuk"),
    ("Mometasone semprot hidung", "Semprot hidung", "semprot", "mometason", "fisik", ""),
    ("Fluticasone semprot hidung", "Semprot hidung", "semprot", "flutikason", "fisik", ""),
    ("Larutan garam (NaCl) semprot hidung", "Semprot hidung", "semprot", "saline nacl", "fisik", ""),
    # demam, flu, batuk (ISPA)
    ("Paracetamol", "Tablet", "tablet", "parasetamol acetaminophen", "fisik", ""),
    ("Paracetamol", "Sirup", "ml", "parasetamol acetaminophen", "fisik", ""),
    ("Ibuprofen", "Tablet", "tablet", "", "fisik", ""),
    ("Ambroxol", "Tablet", "tablet", "ambroksol", "fisik", ""),
    ("Ambroxol", "Sirup", "ml", "ambroksol", "fisik", ""),
    ("Bromhexine", "Tablet", "tablet", "bromheksin", "fisik", ""),
    ("Guaifenesin (GG)", "Tablet", "tablet", "gliseril guaiakolat gg", "fisik", ""),
    ("Dekstrometorfan", "Tablet", "tablet", "dextromethorphan dmp", "fisik", "kantuk"),
    ("N-asetilsistein", "Kapsul", "kapsul", "acetylcysteine nac", "fisik", ""),
    ("Pseudoefedrin", "Tablet", "tablet", "pseudoephedrine", "fisik", "susah_tidur"),
    ("Fenilefrin", "Tablet", "tablet", "phenylephrine", "fisik", ""),
    ("Oseltamivir", "Kapsul", "kapsul", "tamiflu", "fisik", ""),
    ("Amoksisilin", "Kapsul", "kapsul", "amoxicillin amoxilin", "fisik", ""),
    ("Azitromisin", "Tablet", "tablet", "azithromycin", "fisik", ""),
    ("Sefadroksil", "Kapsul", "kapsul", "cefadroxil", "fisik", ""),
    # vitamin & suplemen
    ("Vitamin C", "Tablet", "tablet", "asam askorbat", "fisik", ""),
    ("Vitamin D3", "Tablet", "tablet", "kolekalsiferol", "fisik", ""),
    ("Vitamin B kompleks", "Tablet", "tablet", "", "fisik", ""),
    ("Zinc", "Tablet", "tablet", "seng", "fisik", ""),
    ("Multivitamin", "Tablet", "tablet", "", "fisik", ""),
    # obat rutin lain
    ("Oralit", "Sachet", "sachet", "ors", "fisik", ""),
    ("Omeprazole", "Kapsul", "kapsul", "omeprazol", "fisik", ""),
    ("Antasida", "Tablet", "tablet", "antacid", "fisik", ""),
    ("Loperamide", "Tablet", "tablet", "loperamid", "fisik", ""),
    ("Metformin", "Tablet", "tablet", "", "fisik", ""),
    ("Amlodipin", "Tablet", "tablet", "amlodipine", "fisik", ""),
    ("Captopril", "Tablet", "tablet", "kaptopril", "fisik", ""),
    ("Simvastatin", "Tablet", "tablet", "", "fisik", ""),
    # obat tidur, cemas, dan antidepresan (kategori mental)
    ("Melatonin", "Tablet", "tablet", "suplemen tidur", "mental", "kantuk"),
    ("Doksilamin", "Tablet", "tablet", "doxylamine obat tidur", "mental", "kantuk"),
    ("Alprazolam", "Tablet", "tablet", "xanax obat cemas", "mental", "kantuk"),
    ("Clonazepam", "Tablet", "tablet", "klonazepam obat cemas", "mental", "kantuk"),
    ("Sertraline", "Tablet", "tablet", "sertralin antidepresan ssri", "mental", "pola_tidur mood"),
    ("Fluoxetine", "Kapsul", "kapsul", "fluoksetin antidepresan ssri", "mental", "pola_tidur mood"),
    ("Escitalopram", "Tablet", "tablet", "esitalopram antidepresan ssri", "mental", "pola_tidur mood"),
    ("Amitriptyline", "Tablet", "tablet", "amitriptilin antidepresan", "mental", "kantuk mood"),
    ("Mirtazapine", "Tablet", "tablet", "mirtazapin antidepresan", "mental", "kantuk mood"),
    # kortikosteroid (sering untuk asma dan alergi berat)
    ("Prednison", "Tablet", "tablet", "prednisone kortikosteroid", "fisik", "susah_tidur mood"),
    ("Metilprednisolon", "Tablet", "tablet", "methylprednisolone kortikosteroid", "fisik", "susah_tidur mood"),
]


def _item(name, form, unit, category, effects):
    tags = effects.split()
    return {"name": name, "form": form, "unit": unit, "category": category,
            "effects": tags, "side_effects": [EFFECTS[t] for t in tags]}


def info(name: str, unit: str | None = None) -> dict | None:
    """Kategori dan efek untuk nama obat di katalog (tanpa beda huruf besar/kecil).

    Bila nama sama tapi bentuknya beda (Salbutamol inhaler vs tablet), satuan dipakai untuk memilih.
    """
    key = name.strip().lower()
    found = [row for row in CATALOG if row[0].lower() == key]
    if not found:
        return None
    if unit:
        found = [row for row in found if row[2] == unit.strip().lower()] or found
    n, form, u, _alias, category, effects = found[0]
    return _item(n, form, u, category, effects)


def search(q: str, limit: int = 8) -> list[dict]:
    """Nama yang diawali kata kunci muncul lebih dulu, lalu yang mengandungnya."""
    q = q.strip().lower()
    if not q:
        return []
    starts, contains = [], []
    for name, form, unit, alias, category, effects in CATALOG:
        item = _item(name, form, unit, category, effects)
        hay = f"{name} {alias}".lower()
        if name.lower().startswith(q) or any(w.startswith(q) for w in hay.split()):
            starts.append(item)
        elif q in hay:
            contains.append(item)
    return (starts + contains)[:limit]

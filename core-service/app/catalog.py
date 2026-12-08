"""Katalog nama obat untuk pencarian di form Tambah obat.

Hanya nama generik, bentuk sediaan, dan satuan hitung. Sengaja TANPA dosis anjuran:
Healthify bukan alat resep; dosis tetap diisi pengguna dari resep atau label obat.
"""

# (nama, bentuk, satuan, nama lain untuk pencarian)
CATALOG = [
    # pernapasan / asma
    ("Salbutamol", "Inhaler", "semprot", "albuterol ventolin"),
    ("Salbutamol", "Tablet", "tablet", "albuterol"),
    ("Budesonide", "Inhaler", "semprot", ""),
    ("Budesonide + Formoterol", "Inhaler", "semprot", "symbicort"),
    ("Fluticasone", "Inhaler", "semprot", "flutikason"),
    ("Ipratropium", "Inhaler", "semprot", ""),
    ("Terbutalin", "Tablet", "tablet", "terbutaline"),
    ("Teofilin", "Tablet", "tablet", "theophylline"),
    ("Aminofilin", "Tablet", "tablet", "aminophylline"),
    ("Montelukast", "Tablet", "tablet", ""),
    # alergi
    ("Cetirizine", "Tablet", "tablet", "setirizin"),
    ("Loratadine", "Tablet", "tablet", "loratadin"),
    ("Desloratadine", "Tablet", "tablet", "desloratadin"),
    ("Fexofenadine", "Tablet", "tablet", "feksofenadin"),
    ("Klorfeniramin (CTM)", "Tablet", "tablet", "chlorpheniramine ctm"),
    ("Difenhidramin", "Tablet", "tablet", "diphenhydramine"),
    ("Mometasone semprot hidung", "Semprot hidung", "semprot", "mometason"),
    ("Fluticasone semprot hidung", "Semprot hidung", "semprot", "flutikason"),
    ("Larutan garam (NaCl) semprot hidung", "Semprot hidung", "semprot", "saline nacl"),
    # demam, flu, batuk (ISPA)
    ("Paracetamol", "Tablet", "tablet", "parasetamol acetaminophen"),
    ("Paracetamol", "Sirup", "ml", "parasetamol acetaminophen"),
    ("Ibuprofen", "Tablet", "tablet", ""),
    ("Ambroxol", "Tablet", "tablet", "ambroksol"),
    ("Ambroxol", "Sirup", "ml", "ambroksol"),
    ("Bromhexine", "Tablet", "tablet", "bromheksin"),
    ("Guaifenesin (GG)", "Tablet", "tablet", "gliseril guaiakolat gg"),
    ("Dekstrometorfan", "Tablet", "tablet", "dextromethorphan dmp"),
    ("N-asetilsistein", "Kapsul", "kapsul", "acetylcysteine nac"),
    ("Pseudoefedrin", "Tablet", "tablet", "pseudoephedrine"),
    ("Fenilefrin", "Tablet", "tablet", "phenylephrine"),
    ("Oseltamivir", "Kapsul", "kapsul", "tamiflu"),
    ("Amoksisilin", "Kapsul", "kapsul", "amoxicillin amoxilin"),
    ("Azitromisin", "Tablet", "tablet", "azithromycin"),
    ("Sefadroksil", "Kapsul", "kapsul", "cefadroxil"),
    # vitamin & suplemen
    ("Vitamin C", "Tablet", "tablet", "asam askorbat"),
    ("Vitamin D3", "Tablet", "tablet", "kolekalsiferol"),
    ("Vitamin B kompleks", "Tablet", "tablet", ""),
    ("Zinc", "Tablet", "tablet", "seng"),
    ("Multivitamin", "Tablet", "tablet", ""),
    # obat rutin lain
    ("Oralit", "Sachet", "sachet", "ors"),
    ("Omeprazole", "Kapsul", "kapsul", "omeprazol"),
    ("Antasida", "Tablet", "tablet", "antacid"),
    ("Loperamide", "Tablet", "tablet", "loperamid"),
    ("Metformin", "Tablet", "tablet", ""),
    ("Amlodipin", "Tablet", "tablet", "amlodipine"),
    ("Captopril", "Tablet", "tablet", "kaptopril"),
    ("Simvastatin", "Tablet", "tablet", ""),
]


def search(q: str, limit: int = 8) -> list[dict]:
    """Nama yang diawali kata kunci muncul lebih dulu, lalu yang mengandungnya."""
    q = q.strip().lower()
    if not q:
        return []
    starts, contains = [], []
    for name, form, unit, alias in CATALOG:
        item = {"name": name, "form": form, "unit": unit}
        hay = f"{name} {alias}".lower()
        if name.lower().startswith(q) or any(w.startswith(q) for w in hay.split()):
            starts.append(item)
        elif q in hay:
            contains.append(item)
    return (starts + contains)[:limit]

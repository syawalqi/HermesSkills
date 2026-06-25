# BAB 2 Content Patterns — Analisis Kebutuhan dan Perancangan

Reusable content patterns for capstone proposal BAB 2 sections.

## 2.1 Analisis Kebutuhan

### Requirement Gathering Methods

| Method | When to Use | Output |
|--------|-------------|--------|
| Wawancara | Understanding user needs deeply | Qualitative insights, quotes |
| Observasi Lapangan | Seeing actual workflows | Process documentation |
| Kuesioner Online | Gathering preferences at scale | Quantitative data |
| Studi Literatur | Finding existing solutions | Reference framework |
| Analisis Kompetitor | Benchmarking existing products | Feature comparison |

**Pattern for describing each method:**
```
[Method Name]. [One sentence what it is].
[Kelompok] melakukan [specific action] untuk [purpose].
[Specific details about what was asked/done].
```

### Persona Table Pattern

```python
# Table structure
table = doc.add_table(rows=6, cols=2)
table.style = 'Table Grid'
# Row 0: headers (Aspek | Persona X)
# Rows 1-5:Nama, Usia, Pekerjaan, Kebutuhan, Kendala
```

**Persona naming:** Use fiktif names (Pak Budi, Sari, etc.) — never real people.

### User Journey Pattern

```add_para('Journey [Role]:', bold=True)
steps = [
    '1. [Role] [action] [system].',
    '2. [System] [response].',
    '3. [Role] [next action].',
    ...
]
for item in steps:
    doc.add_paragraph(item, style='List Bullet')
```

### Requirements Table Pattern

```python
# Functional Requirements
table = doc.add_table(rows=N+1, cols=3)
table.style = 'Table Grid'
# Headers: No | Kebutuhan Fungsional | Deskripsi
# Rows: FR-01, FR-02, ... with descriptions

# Non-Functional Requirements
table2 = doc.add_table(rows=N+1, cols=3)
# Headers: No | Kebutuhan Non-Fungsional | Deskripsi
# Rows: NFR-01, NFR-02, ...
```

## 2.2 Perancangan

### Architecture Description Pattern

```add_para('Sistem ini dibangun menggunakan arsitektur [type] dengan komponen utama:')
components = [
    ('Frontend', 'Description of frontend stack'),
    ('Backend', 'Description of backend framework'),
    ('Database', 'Description of database'),
]
for name, desc in components:
    p = doc.add_paragraph(style='List Bullet')
    run = p.add_run(f'{name}: ')
    run.bold = True
    p.add_run(desc)
```

### ERD Entity Description Pattern

```add_para('Penjelasan Entitas:', bold=True)
entities = [
    ('EntityName', 'Description of what it stores and its purpose'),
    ...
]
for name, desc in entities:
    p = doc.add_paragraph(style='List Bullet')
    run = p.add_run(f'{name}: ')
    run.bold = True
    p.add_run(desc)
```

### Many-to-Many Relationship Pattern

When explaining junction tables:
```add_para('Relasi Many-to-Many:', bold=True)
add_para('Hubungan antara [Entity A] dan [Entity B] menggunakan pola many-to-many melalui tabel junction [JunctionTable]. Artinya:')
points = [
    'Satu [Entity A] dapat [relationship] multiple [Entity B].',
    'Satu [Entity B] dapat [relationship] multiple [Entity A].',
    'Setiap record di tabel [Junction] mencatat [additional info].',
]
for pt in points:
    doc.add_paragraph(pt, style='List Bullet')
```

### Application Flow Pattern

```add_para('Alur [Role]:', bold=True)
flow = [
    '1. [Role] [action].',
    '2. [System] [response].',
    ...
]
for item in flow:
    doc.add_paragraph(item, style='List Bullet')
```

## Common BAB 2 Content

### Functional Requirements for E-Commerce

| Code | Requirement | Description |
|------|-------------|-------------|
| FR-01 | Autentikasi | Registrasi dan login pengguna |
| FR-02 | Katalog Produk | Melihat daftar produk |
| FR-03 | Detail Produk | Melihat detail produk lengkap |
| FR-04 | Manajemen Produk | CRUD produk (petani) |
| FR-05 | Manajemen Stok | Update jumlah stok |
| FR-06 | Pencatatan Pesanan | Sistem pesanan |
| FR-07 | Informasi Pembayaran | Nomor rekening petani |
| FR-08 | Manajemen Ternak | CRUD data ternak |

### Non-Functional Requirements

| Code | Requirement | Description |
|------|-------------|-------------|
| NFR-01 | Kemudahan Penggunaan | Intuitif untuk literasi digital rendah |
| NFR-02 | Responsivitas | Mobile + desktop |
| NFR-03 | Keamanan Data | Enkripsi, autentikasi |
| NFR-04 | Ketersediaan | 24/7 uptime |
| NFR-05 | Skalabilitas | Handle pertumbuhan pengguna |

## Pitfalls

1. **Don't mix proposal and laporan tone** — Proposal uses "Kelompok", laporan uses "Saya"
2. **Always include diagrams** — Proposals REQUIRE Use Case, ERD, Wireframe
3. **Persona must be fiktif** — Never use real names
4. **Tables need style** — Always use `table.style = 'Table Grid'`
5. **Captions are mandatory** — Every image needs "Gambar X.Y [description]"
6. **ERD needs junction tables** — Many-to-many relationships need explicit junction tables

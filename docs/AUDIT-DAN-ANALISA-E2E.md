# Laporan Analisa & Audit Sistem End-to-End (E2E) — KarirAI v1.5.0

Dokumen ini menyajikan **analisa arsitektur sistem, pemodelan alur data end-to-end (Visio `.vsdx`), audit kebenaran matematis algoritma kecerdasan buatan (*White-Box AI*), paritas workbook Excel dinamis (`842` rumus aktif), serta hasil pengujian E2E otomatis** untuk proyek akhir **UAS Artificial Intelligence (S1 Teknik Informatika)**: **KarirAI — Sistem Rekomendasi Lowongan Kerja *Explainable* berbasis *Hybrid Multi-Criteria and Hard Constraint Filtering* (HMC-CF)**.

---

## 1. Artefak Audit & Pemodelan Sistem Terpadu di Repositori

Seluruh berkas pemodelan, dataset, jurnal, presentasi, dan pembuktian algoritma telah disatukan langsung di dalam repositori serta dikemas otomatis ke dalam bundel rilis (`.zip` Windows & `.tar.gz` Linux):

| Artefak Audit UAS AI | Lokasi Berkas | Fungsi dalam Penilaian & Audit Dosen |
|---|---|---|
| **Workbook Microsoft Visio E2E (`.vsdx`)** | [`docs/Analisa-dan-Audit-E2E-KarirAI.vsdx`](Analisa-dan-Audit-E2E-KarirAI.vsdx) | 4 halaman diagram standar OpenXML Visio 2013–2024+ (Swimlane E2E, DFD Level 0 & 1, ERD Cloud Firestore & `RecommenderIndex`, Peta Audit Algoritma & Ablasi). |
| **Pratinjau Vektor Visio (`.svg`)** | [`docs/visio-preview/`](visio-preview/) | 4 gambar vektor resolusi tinggi (`1600×1000`) yang tampil langsung di GitHub & browser tanpa harus menginstal Microsoft Visio. |
| **Workbook Excel Algoritma AI Dinamis (`.xlsx`)** | [`docs/Perhitungan-Algoritma-KarirAI.xlsx`](Perhitungan-Algoritma-KarirAI.xlsx) | **8 Sheet · 842 Rumus Excel Klasik Aktif** (`fullCalcOnLoad=1`, 0 hasil *hardcode*, 0 makro VBA, 3 grafik otomatis) untuk uji ubah data dinamis (*What-If Analysis*) TF-IDF, Pearson CF, MCRS, Hard Filter, Cold-Start, & NDCG@K. |
| **Slide Presentasi Monokrom (`.pptx` & `.pdf`)** | [`docs/Presentasi-KarirAI-Monokrom.pptx`](Presentasi-KarirAI-Monokrom.pptx) · [`.pdf`](Presentasi-KarirAI-Monokrom.pdf) | 15 halaman slide presentasi lengkap dengan *Speaker Notes* per halaman. |
| **Karya Ilmiah & 15 PDF Jurnal Referensi** | [`paper/KARYA_ILMIAH_SISTEM_REKOMENDASI_LOKER.pdf`](../paper/KARYA_ILMIAH_SISTEM_REKOMENDASI_LOKER.pdf) · [`references/journals/`](../references/journals/) | Naskah ilmiah siap kumpul (`.pdf`, `.docx`, `.md`) beserta 15 PDF jurnal asli (`J01..J15`) dan matriks *Research Gap*. |

---

## 2. Empat Diagram Analisa & Audit End-to-End (Microsoft Visio)

### 2.1 Halaman 1 — Cross-Functional Swimlane End-to-End (5 Lapisan)
Memetakan alur tanggung jawab dari interaksi pengguna/dosen di browser hingga mesin inferensi Rust dan persistensi *Dual-Engine* (Cloud Firestore + Mirror Lokal Atomik):

![Diagram 1 Swimlane Alur E2E](visio-preview/01_swimlane_alur_e2e.svg)

### 2.2 Halaman 2 — Data Flow Diagram (DFD Konteks & Level 1 Pipeline AI)
Menunjukkan dekomposisi aliran data dari dataset lowongan riil (`60` loker, `12` persona, `336` interaksi `252 train / 84 test`) melewati proses paralel `Content-Based TF-IDF`, `User-Based Pearson CF`, `Multi-Criteria Utility`, redistribusi bobot *Cold-Start*, hingga gerbang non-kompensatoris `Hard Constraint Gate`:

![Diagram 2 DFD Konteks dan Level 1](visio-preview/02_dfd_konteks_dan_level_1.svg)

### 2.3 Halaman 3 — ERD Konseptual Cloud Firestore & Arsitektur `RecommenderIndex`
Memvisualisasikan relasi antar-koleksi NoSQL di Google Firebase (`users`, `jobs`, `interactions`, `recommendation_logs`, `system_meta`) serta struktur indeks memori terprakomputasi `Arc<RecommenderIndex>` di Rust yang memangkas latensi inferensi ke `~0,50 ms`:

![Diagram 3 ERD dan Skema Firestore](visio-preview/03_erd_dan_skema_firestore.svg)

### 2.4 Halaman 4 — Peta Audit Algoritma AI, Paritas Excel Dinamis & Bukti Ablasi
Merangkum titik kontrol kualitas sistem, bukti kesesuaian 100% terhadap Slide 01–18 materi perkuliahan, penanganan *Cold-Start*, serta lonjakan akurasi pada pengujian ablasi 5 metode:

![Diagram 4 Audit Algoritma dan Ablasi](visio-preview/04_audit_algoritma_dan_ablasi.svg)

---

## 3. Matriks Audit Kebenaran Fungsional, Ketahanan Sistem & Keamanan Input

| ID Kontrol | Area Audit | Mekanisme Pengamanan & Bukti Implementasi | Status |
|---|---|---|---:|
| **AUD-01** | **Zero-Setup & Dual-Engine Failover** | `src/firebase.rs` menyematkan seed dataset (`include_str!`) langsung ke dalam biner `karir-ai` dan menyinkronkan data secara paralel (`Semaphore(24)`) ke Cloud Firestore Emulator (`:8088`), Firebase Auth (`:9098`), serta mirror atomik (`data/runtime_firestore_mirror.json` via `.tmp -> rename`). Jika Java 21 / Firebase CLI tidak tersedia di laptop anggota kelompok, `run.ps1` & `run.sh` otomatis beralih mulus ke mode Mirror Lokal tanpa gagal. | **LULUS** |
| **AUD-02** | **Anti-JVM OOM pada Windows** | `run.ps1` mengonfigurasi `JAVA_TOOL_OPTIONS` hemat memori (`-Xms16m -Xmx160m -XX:+UseSerialGC -XX:TieredStopAtLevel=1 -XX:CICompilerCount=1 -XX:ReservedCodeCacheSize=32m -XX:CompressedClassSpaceSize=32m -XX:MaxMetaspaceSize=96m -Xss512k`) agar Firestore Emulator stabil di laptop dengan RAM terbatas. | **LULUS** |
| **AUD-03** | **Paritas Penuh Koleksi Firestore** | Seluruh `60` dokumen `jobs`, `12` dokumen `users` (+ akun Auth), dan seluruh `336` dokumen `interactions` disinkronkan utuh ke Firestore Emulator sehingga jumlah dokumen di dashboard `:4040` cocok 100% dengan indikator status aplikasi. | **LULUS** |
| **AUD-04** | **Sanitasi Input & Anti-HTTP 422** | `static/app.js` menormalisasi pembagian bobot saat seluruh slider bernilai `0` menjadi `25%` merata (konsisten dengan `CriteriaWeights::normalized()` di Rust) serta membulatkan batas tahun pengalaman ke bilangan bulat non-negatif (`u32`) sehingga bebas dari galat deserialisasi `HTTP 422`. | **LULUS** |
| **AUD-05** | **Transparansi White-Box AI 4 Desimal** | Setiap kartu rekomendasi menampilkan rincian kata kunci TF-IDF (`tfidf_user × tfidf_job`), norma L2 vektor, daftar tetangga Pearson, jejak perkalian 4 aspek multikriteria, bobot efektif Hybrid/Cold-Start, serta daftar kandidat yang gugur syarat wajib beserta alasan pelanggarannya. | **LULUS** |
| **AUD-06** | **Paritas Matematis Kode Rust vs Excel Dinamis** | `docs/Perhitungan-Algoritma-KarirAI.xlsx` (`842` rumus aktif) menghasilkan angka identik dengan unit test Rust (`4,40 vs 3,60` pada Slide 12–13; `Lowongan B` pada Slide 16–17; `R_MC = 4,41` & `S_MC = 0,8525` untuk Dina pada `JOB-055`). | **LULUS** |
| **AUD-07** | **Audit UI/UX Multi-Viewport & Aksesibilitas** | Diuji otomatis dengan Chromium Playwright pada resolusi Desktop (`1440×900`) serta Mobile (`390×844` & `375×812`) pada mode Gelap & Terang: `0` console error, `0` JS exception, `0` HTTP error, dan `0` *horizontal overflow*. | **LULUS** |

#!/usr/bin/env bash
set -euo pipefail

VERSION="${1:-v1.5.0}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "=== Membangun Paket Rilis Linux ($VERSION) ==="
cargo build --release

PKG_NAME="karir-ai-${VERSION}-linux-x86_64"
DIST_DIR="$ROOT/dist"
STAGE_DIR="$DIST_DIR/$PKG_NAME"

rm -rf "$STAGE_DIR"
mkdir -p "$STAGE_DIR/data/processed" "$STAGE_DIR/docs/visio-preview" "$STAGE_DIR/paper"

cp "$ROOT/target/release/karir-ai" "$STAGE_DIR/"
cp -r "$ROOT/static" "$STAGE_DIR/static"
cp "$ROOT/data/processed/"* "$STAGE_DIR/data/processed/"
cp "$ROOT/firebase.json" "$ROOT/.firebaserc" "$ROOT/firestore.rules" "$ROOT/.env.example" "$ROOT/README.md" "$STAGE_DIR/"
cp "$ROOT/run.sh" "$STAGE_DIR/start.sh"
for f in \
  "docs/Perhitungan-Algoritma-KarirAI.xlsx" \
  "docs/Analisa-dan-Audit-E2E-KarirAI.vsdx" \
  "docs/AUDIT-DAN-ANALISA-E2E.md" \
  "docs/Presentasi-KarirAI-Monokrom.pptx" \
  "docs/Presentasi-KarirAI-Monokrom.pdf" \
  "docs/PENJELASAN_ALGORITMA_DAN_BUKTI.md" \
  "docs/PEMETAAN_MATERI_PDF_DOSEN.md" \
  "docs/PANDUAN_TANYA_JAWAB_DOSEN.md" \
  "docs/PANDUAN_WINDOWS_DAN_FIREBASE.md"; do
  [ -f "$ROOT/$f" ] && cp "$ROOT/$f" "$STAGE_DIR/docs/"
done
if compgen -G "$ROOT/docs/visio-preview/*.svg" > /dev/null; then
  cp "$ROOT/docs/visio-preview/"*.svg "$STAGE_DIR/docs/visio-preview/"
fi
for pf in "paper/KARYA_ILMIAH_SISTEM_REKOMENDASI_LOKER.pdf" "paper/KARYA_ILMIAH_SISTEM_REKOMENDASI_LOKER.docx"; do
  [ -f "$ROOT/$pf" ] && cp "$ROOT/$pf" "$STAGE_DIR/paper/"
done
chmod +x "$STAGE_DIR/karir-ai" "$STAGE_DIR/start.sh"

mkdir -p "$DIST_DIR"
TAR_PATH="$DIST_DIR/${PKG_NAME}.tar.gz"
STABLE_TAR_PATH="$DIST_DIR/karir-ai-linux-x86_64.tar.gz"
tar -C "$DIST_DIR" -czf "$TAR_PATH" "$PKG_NAME"
cp -f "$TAR_PATH" "$STABLE_TAR_PATH"
(cd "$DIST_DIR" && sha256sum "${PKG_NAME}.tar.gz" > "${PKG_NAME}.tar.gz.sha256")
(cd "$DIST_DIR" && sha256sum "karir-ai-linux-x86_64.tar.gz" > "karir-ai-linux-x86_64.tar.gz.sha256")

echo "[OK] Arsip rilis Linux siap: $TAR_PATH (+ alias $STABLE_TAR_PATH)"

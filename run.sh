#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

USE_EMULATOR=1
USE_RELEASE=0
IS_CLI=0
APP_ARGS=()

for arg in "$@"; do
  case "$arg" in
    --emulator) USE_EMULATOR=1 ;;
    --offline|--no-emulator) USE_EMULATOR=0 ;;
    --release)  USE_RELEASE=1 ;;
    --eval|--case-study|--audit)
      IS_CLI=1
      APP_ARGS+=("$arg")
      ;;
    --reset) APP_ARGS+=("$arg") ;;
    *) APP_ARGS+=("$arg") ;;
  esac
done

export JAVA_TOOL_OPTIONS="${JAVA_TOOL_OPTIONS:--Xms16m -Xmx160m -XX:+UseSerialGC -XX:TieredStopAtLevel=1 -XX:CICompilerCount=1 -XX:ReservedCodeCacheSize=32m -XX:CompressedClassSpaceSize=32m -XX:MaxMetaspaceSize=96m -Xss512k}"

EMU_PID=""
cleanup() {
  if [[ -n "$EMU_PID" ]] && kill -0 "$EMU_PID" 2>/dev/null; then
    echo "Mematikan Firebase Emulator (PID $EMU_PID)..."
    kill "$EMU_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

if [[ "$USE_EMULATOR" -eq 1 ]] && [[ "$IS_CLI" -eq 0 ]]; then
  if curl -sf http://127.0.0.1:8088/ >/dev/null 2>&1; then
    export FIRESTORE_EMULATOR_HOST="127.0.0.1:8088"
    export FIREBASE_AUTH_EMULATOR_HOST="127.0.0.1:9098"
    export FIREBASE_PROJECT_ID="demo-karir-ai"
    echo "[OK] Menggunakan Firebase Emulator Suite aktif (:8088, Auth :9098, UI :4040)"
  elif command -v firebase >/dev/null 2>&1 && command -v java >/dev/null 2>&1; then
    echo "[INFO] Menyalakan Firebase Emulator Suite (Auth :9098, Firestore :8088, UI :4040)..."
    firebase emulators:start --project demo-karir-ai >/tmp/karir_ai_firebase.log 2>&1 &
    EMU_PID=$!
    READY=0
    for _ in $(seq 1 35); do
      if ! kill -0 "$EMU_PID" 2>/dev/null; then
        break
      fi
      if curl -sf http://127.0.0.1:8088/ >/dev/null 2>&1; then
        READY=1
        break
      fi
      sleep 1
    done
    if [[ "$READY" -eq 1 ]]; then
      export FIRESTORE_EMULATOR_HOST="127.0.0.1:8088"
      export FIREBASE_AUTH_EMULATOR_HOST="127.0.0.1:9098"
      export FIREBASE_PROJECT_ID="demo-karir-ai"
      echo "[OK] Cloud Firestore Emulator siap! Dashboard UI: http://127.0.0.1:4040"
    else
      echo "[INFO] Emulator tidak siap -> Beralih otomatis ke Dual-Engine Mirror Lokal Atomik."
      unset FIRESTORE_EMULATOR_HOST FIREBASE_AUTH_EMULATOR_HOST || true
    fi
  else
    echo "[INFO] Java / Firebase CLI tidak ditemukan -> Beralih otomatis ke Dual-Engine Mirror Lokal Atomik."
    unset FIRESTORE_EMULATOR_HOST FIREBASE_AUTH_EMULATOR_HOST || true
  fi
fi

if [[ -x "./karir-ai" ]] && [[ ! -f "./Cargo.toml" ]]; then
  ./karir-ai "${APP_ARGS[@]}"
elif [[ "$USE_RELEASE" -eq 1 ]]; then
  cargo run --release -- "${APP_ARGS[@]}"
else
  cargo run -- "${APP_ARGS[@]}"
fi

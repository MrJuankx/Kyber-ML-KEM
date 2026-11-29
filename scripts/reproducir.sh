#!/usr/bin/env bash
# Reproduce la compilación, las pruebas y las mediciones (Git Bash en Windows + MSYS2/MinGW).
# Solo orquesta herramientas externas; no contiene criptografía propia.
#
# Variables (con valores por defecto):
#   WORK   carpeta de trabajo FUERA de OneDrive para build/venv (la sincronización de OneDrive
#          consume CPU y distorsiona las mediciones)
#   PY     intérprete CPython de Windows usado para crear el venv
#   MINGW  carpeta bin de MSYS2 MinGW64 (gcc 14 + OpenSSL)
# Uso:  bash scripts/reproducir.sh [build|test|bench|all]
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${WORK:-$HOME/kyber-mlkem-work}"
PY="${PY:-$LOCALAPPDATA/Programs/Python/Python312/python.exe}"
MINGW="${MINGW:-/c/msys64/mingw64/bin}"
OUT="$REPO/results"
WORK_WIN="$(cygpath -m "$WORK")"
export PATH="$WORK/venv/Scripts:$WORK/install/bin:$MINGW:$PATH"
export OQS_INSTALL_PATH="$WORK_WIN/install"
export OQS_BUILD_DIR="$WORK_WIN/build/liboqs"
VPY="$WORK/venv/Scripts/python.exe"
# Ocultar la ruta local en las salidas que se guardan en el repo
anon() { sed -E "s#$(cygpath -m "$REPO")#<repo>#g; s#$(cygpath -w "$REPO" | sed 's#\\#\\\\#g')#<repo>#g; s#$WORK_WIN#<work>#g; s#$(cygpath -w "$WORK" | sed 's#\\#\\\\#g')#<work>#g"; }

build() {
  "$PY" -m venv "$WORK/venv"
  "$VPY" -m pip install -q -r "$REPO/requirements.txt" "$REPO/third_party/liboqs-python"
  cmake -S "$REPO/third_party/liboqs" -B "$WORK/build/liboqs" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=gcc \
    -DBUILD_SHARED_LIBS=ON -DCMAKE_WINDOWS_EXPORT_ALL_SYMBOLS=TRUE \
    -DOQS_USE_OPENSSL=ON -DOPENSSL_ROOT_DIR="$(cygpath -m "$MINGW/..")" \
    "-DOQS_MINIMAL_BUILD=KEM_ml_kem_512;KEM_ml_kem_768;KEM_ml_kem_1024" \
    -DCMAKE_INSTALL_PREFIX="$WORK_WIN/install"
  # -k 0: seguir aunque fallen 3 pruebas de firmas con estado (usan un flag de MSVC); no afectan a ML-KEM
  cmake --build "$WORK/build/liboqs" -j 3 -- -k 0 || true
  for t in test_kem kat_kem vectors_kem speed_kem example_kem test_kem_mem dump_alg_info; do
    test -f "$WORK/build/liboqs/tests/$t.exe" || { echo "falta $t.exe"; exit 1; }
  done
  cmake --install "$WORK/build/liboqs"
  # liboqs.dll depende de libcrypto-3-x64.dll (OpenSSL de MSYS2). Python >= 3.8 no busca
  # dependencias de DLL en el PATH, pero sí en la carpeta de la propia DLL: se copia ahí.
  cp "$MINGW/libcrypto-3-x64.dll" "$WORK/install/bin/"
}

test_() {
  mkdir -p "$OUT/raw"
  # Pruebas oficiales de liboqs (KAT, vectores NIST ACVP, Wycheproof, etc.) restringidas a KEM
  (cd "$REPO/third_party/liboqs" && "$VPY" -m pytest -p no:cacheprovider -v -rs \
      tests/test_kat.py tests/test_acvp_vectors.py tests/test_wycheproof_vectors.py \
      tests/test_cmdline.py tests/test_mem.py tests/test_alg_info.py -k "kem or KEM") 2>&1 \
    | grep -v "SKIPPED" | anon | tee "$OUT/raw/liboqs_pytest_mlkem.txt" | tail -3
  # Pruebas y ejemplo oficiales de liboqs-python. Con nose2 (runner upstream) en Windows solo
  # corren 5 pruebas: las parametrizadas por algoritmo están desactivadas para Windows en
  # tests/test_kem.py; run_liboqs_python_tests.py las reactiva sin modificar el archivo.
  "$VPY" -m nose2 -s "$REPO/third_party/liboqs-python" --verbose tests.test_kem 2>&1 \
    | anon > "$OUT/raw/liboqs_python_nose2.txt"
  "$VPY" "$REPO/scripts/run_liboqs_python_tests.py" "$REPO/third_party/liboqs-python" 2>&1 \
    | anon | tee "$OUT/raw/liboqs_python_tests.txt" | tail -1
  "$VPY" "$REPO/third_party/liboqs-python/examples/kem.py" 2>&1 | anon > "$OUT/raw/liboqs_python_example_kem.txt"
}

bench() {
  mkdir -p "$OUT/raw"
  "$WORK/build/liboqs/tests/speed_kem.exe" -d 5 -i 2>&1 | tee "$OUT/raw/speed_kem.txt"
  { "$MINGW/openssl.exe" version -a; echo
    "$MINGW/openssl.exe" speed -seconds 5 ecdhx25519 ecdhx448 ecdhp256 ecdhp384 ecdhp521 \
      ffdh2048 ffdh3072 ffdh4096 ffdh8192; } > "$OUT/raw/openssl_speed.txt" 2>&1
  tail -14 "$OUT/raw/openssl_speed.txt"
  "$VPY" "$REPO/scripts/benchmark.py" --reps "${REPS:-1000}" --warmup 50 --out "$OUT" --plot 2>&1 \
    | grep -v faulthandler | anon > "$OUT/raw/benchmark_python_stdout.txt"
  "$VPY" "$REPO/scripts/graficas.py" "$OUT"
  anon < "$OUT/resultados_python.md" > "$OUT/tmp.md" && mv "$OUT/tmp.md" "$OUT/resultados_python.md"
}

case "${1:-all}" in
  build) build ;;
  test) test_ ;;
  bench) bench ;;
  all) build; test_; bench ;;
  *) echo "uso: $0 [build|test|bench|all]"; exit 2 ;;
esac

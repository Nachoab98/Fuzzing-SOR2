#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
mkdir -p target experiment/activity1

# ASan: detección de desbordamientos y acceso inválido en memoria.
gcc -O1 -g -fsanitize=address -fno-omit-frame-pointer \
  target/insert.c -o target/insert_asan

# Cobertura: instrumentación gcov sin ASan para medir una dimensión por separado.
gcc -O0 -g --coverage target/insert.c -o target/insert_cov

# Binario existente de trabajo normal.
gcc -O2 target/insert.c -o target/insert

printf 'Compilaciones creadas:\n'
printf '  target/insert       (normal)\n'
printf '  target/insert_asan  (AddressSanitizer)\n'
printf '  target/insert_cov   (gcov)\n'

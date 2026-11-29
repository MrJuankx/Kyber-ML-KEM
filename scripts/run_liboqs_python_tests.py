"""Ejecuta las pruebas oficiales de KEM de liboqs-python (tests/test_kem.py) en Windows.

Motivo: en la versión fijada (0.16.0.2), tests/test_kem.py define
`disabled_KEM_patterns = [""]` cuando platform.system() == "Windows", lo que
desactiva TODAS las pruebas parametrizadas por algoritmo (son generadores estilo
nose2 que hacen `yield check_x, alg_name`). Este script NO modifica el archivo
upstream: lo importa, vacía esa lista en memoria y ejecuta cada caso generado.

Uso (con OQS_INSTALL_PATH apuntando a la instalación de liboqs):
    python scripts/run_liboqs_python_tests.py third_party/liboqs-python
"""

import importlib
import inspect
import sys
import traceback
from pathlib import Path

repo = Path(sys.argv[1] if len(sys.argv) > 1 else "third_party/liboqs-python").resolve()
sys.path.insert(0, str(repo))
test_kem = importlib.import_module("tests.test_kem")
test_kem.disabled_KEM_patterns = []  # reactivar las pruebas desactivadas en Windows

ok = fail = 0
for name, func in inspect.getmembers(test_kem, inspect.isfunction):
    if not name.startswith("test_"):
        continue
    # Las funciones generadoras producen tuplas (check_fn, alg_name); las demás se ejecutan tal cual.
    casos = func() if inspect.isgeneratorfunction(func) else [(func,)]
    for caso in casos:
        f, *args = caso
        etiqueta = f"{name}{tuple(args) if args else ''}"
        try:
            f(*args)
            ok += 1
            print(f"OK    {etiqueta}")
        except Exception:  # noqa: BLE001
            fail += 1
            print(f"FALLO {etiqueta}")
            traceback.print_exc()

print(f"\nResultado: {ok} correctas, {fail} fallidas")
sys.exit(1 if fail else 0)

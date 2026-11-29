# ML-KEM (Kyber) frente a ECDH y FFDH: pruebas y rendimiento con liboqs

Parte práctica del proyecto final (Variante B) del curso de criptografía: tomar una
implementación pública de **ML-KEM** (FIPS 203, el estándar derivado de CRYSTALS-Kyber),
comprobar que es correcta con las pruebas del propio proyecto y con vectores oficiales, y
comparar su rendimiento (tiempo y tamaños) con intercambios de claves **pre-cuánticos**
equivalentes: Diffie–Hellman de campo finito (FFDH, grupos RFC 7919) y de curva elíptica
(ECDH: X25519, X448, P-256, P-384, P-521).

> Regla seguida: **toda la criptografía es código externo, público y oficial**. El código
> propio se limita a un script de medición, un runner de pruebas y un script de orquestación
> (ver [Procedencia](#procedencia-del-código-y-licencias)).

## Resumen

- **Corrección**: la implementación de ML-KEM de liboqs 0.16.0 pasa **todas** las pruebas
  oficiales aplicables: 31/31 de liboqs (KAT, vectores **NIST ACVP** de FIPS 203 para keygen y
  encaps/decaps, vectores **Wycheproof**, ejemplos, memoria e información del algoritmo) y
  20/20 de liboqs-python. En los tres niveles, encapsular y desencapsular dan el mismo secreto.
- **Tiempo**: con una implementación C portable (sin AVX2, ver limitaciones), un intercambio
  completo con ML-KEM-512 (≈88 µs) es del orden de X25519/P-256 (≈130–210 µs), y en niveles
  altos ML-KEM es **mucho más rápido**: ML-KEM-768 ≈29× más rápido que P-384 y ≈240× más rápido
  que ffdhe8192; ML-KEM-1024 ≈41× más rápido que P-521.
- **Tamaño**: es el coste de ML-KEM. Se transmiten 1 568 B (ML-KEM-512) frente a 64 B
  (X25519) o 130 B (P-256): ≈12–25× más. Frente a FFDH la diferencia es menor
  (ffdhe3072 transmite 768 B).

![Comparación](results/comparacion.png)

## Pruebas (puesta a prueba de la implementación)

Todas las pruebas son las del propio proyecto, sin modificar. Salidas completas en `results/raw/`.

| Conjunto | Qué comprueba | ML-KEM-512 | ML-KEM-768 | ML-KEM-1024 |
|---|---|:-:|:-:|:-:|
| liboqs `test_kat.py` | La salida de `kat_kem` coincide (hash SHA-256) con los KAT de `tests/KATs/kem/kats.json` | ✅ | ✅ | ✅ |
| liboqs `test_acvp_vectors.py` | Vectores **oficiales de NIST** (ACVP-Server v1.1.0.41, FIPS 203): keygen, encaps/decaps AFT y VAL | ✅ ×3 | ✅ ×3 | ✅ ×3 |
| liboqs `test_wycheproof_vectors.py` | Vectores Wycheproof (C2SP, commit `032b56a`): keygen, encaps, decaps (incl. casos inválidos) | ✅ ×3 | ✅ ×3 | ✅ ×3 |
| liboqs `test_cmdline.py` | `test_kem` (secreto compartido igual, rechazo implícito con texto cifrado alterado) y `example_kem` | ✅ | ✅ | ✅ |
| liboqs `test_mem.py`, `test_alg_info.py` | Uso de memoria y metadatos (tamaños, nivel NIST) | ✅ | ✅ | ✅ |
| liboqs-python `tests/test_kem.py` | Corrección, keygen con semilla, texto cifrado erróneo, longitudes incorrectas, etc. | ✅ | ✅ | ✅ |
| liboqs-python `examples/kem.py` | "Shared secretes coincide: True" | ✅ | — | — |

Resultado: `31 passed` en liboqs (`results/raw/liboqs_pytest_mlkem.txt`; los 380 "skipped" son
algoritmos no compilados en este build mínimo) y `20 correctas, 0 fallidas` en liboqs-python
(`results/raw/liboqs_python_tests.txt`).

### Pruebas de liboqs-python en Windows

El runner upstream (`nose2`) en Windows solo ejecuta 5 pruebas genéricas
(`results/raw/liboqs_python_nose2.txt`), porque `tests/test_kem.py` contiene
`if platform.system() == "Windows": disabled_KEM_patterns = [""]`, lo que desactiva todas las
pruebas por algoritmo. `scripts/run_liboqs_python_tests.py` importa ese mismo archivo, vacía la
lista en memoria y ejecuta los 20 casos, sin modificar el código upstream.

## Rendimiento

### 1. ML-KEM con la herramienta oficial `speed_kem` (liboqs)

`speed_kem -d 5 -i` (salida completa en `results/raw/speed_kem.txt`). Tiempo medio por
operación = tiempo total / iteraciones durante 5 s.

| Algoritmo | keygen (µs) | encaps (µs) | decaps (µs) | Clave pública (B) | Clave secreta (B) | Texto cifrado (B) | Secreto (B) | Nivel NIST |
|---|---:|---:|---:|---:|---:|---:|---:|:-:|
| ML-KEM-512 | 48,0 | 53,0 | 66,4 | 800 | 1 632 | 768 | 32 | 1 |
| ML-KEM-768 | 64,1 | 77,7 | 79,9 | 1 184 | 2 400 | 1 088 | 32 | 3 |
| ML-KEM-1024 | 80,5 | 86,8 | 106,5 | 1 568 | 3 168 | 1 568 | 32 | 5 |

> La columna de desviación típica de `speed_kem` es muy grande en Windows (el reloj y las
> interrupciones del sistema dan saltos de ~ms) y la columna "CPU cycles" no es fiable en esta
> plataforma; por eso se usa la media global y, para comparar, la **mediana** del benchmark Python.

### 2. ECDH y FFDH con la herramienta oficial `openssl speed` (OpenSSL 3.4.1)

`openssl speed -seconds 5 ecdhx25519 ecdhx448 ecdhp256 ecdhp384 ecdhp521 ffdh2048 ffdh3072 ffdh4096 ffdh8192`
(salida en `results/raw/openssl_speed.txt`). `openssl speed` mide **solo la derivación del secreto
compartido** (no la generación de claves), en tiempo de CPU.

| Esquema | op/s | µs por derivación |
|---|---:|---:|
| X25519 | 23 227 | 43,1 |
| X448 | 4 667 | 214,3 |
| ECDH P-256 | 15 947 | 62,7 |
| ECDH P-384 | 707 | 1 414,2 |
| ECDH P-521 | 382 | 2 619,2 |
| FFDH 2048 (ffdhe2048) | 2 643 | 378,4 |
| FFDH 3072 (ffdhe3072) | 1 159 | 862,5 |
| FFDH 4096 (ffdhe4096) | 487 | 2 053,4 |
| FFDH 8192 (ffdhe8192) | 118 | 8 453,1 |

### 3. Comparación con la misma metodología (`scripts/benchmark.py`)

ML-KEM vía liboqs-python y ECDH/FFDH vía `cryptography` 50.0.2 (OpenSSL 4.0.3 empaquetado).
Para cada operación: 50 repeticiones de calentamiento y **1 000 repeticiones cronometradas una a
una** con `time.perf_counter_ns()`; se reporta la **mediana** en µs (percentiles 25/75 y media en
`results/tiempos_python.csv`). Ambos lados incluyen la sobrecarga de llamar desde Python.

Equivalencia de operaciones en un intercambio entre A y B:

| | Paso de A | Paso de B | Paso final de A |
|---|---|---|---|
| KEM | keygen | encaps(pk_A) → (ct, K) | decaps(ct) → K |
| DH / ECDH | keygen | keygen + derivar(pk_A) | derivar(pk_B) |

Total del intercambio: KEM = keygen + encaps + decaps; DH = 2·keygen + 2·derivar.

| Esquema | Nivel clásico (bits) | keygen | encaps ‖ keygen+derivar | decaps ‖ derivar | **Total intercambio** |
|---|---|---:|---:|---:|---:|
| ML-KEM-512 | 128 (cat. 1) | 23,3 | 26,3 | 38,5 | **88,1** |
| ML-KEM-768 | 192 (cat. 3) | 36,9 | 38,8 | 67,5 | **143,2** |
| ML-KEM-1024 | 256 (cat. 5) | 82,2 | 82,3 | 66,8 | **231,2** |
| X25519 | 128 | 57,9 | 103,4 | 45,5 | **206,8** |
| X448 | 224 | 346,3 | 825,0 | 478,7 | **1 650,0** |
| ECDH P-256 | 128 | 16,0 | 63,3 | 47,3 | **126,6** |
| ECDH P-384 | 192 | 1 065,4 | 2 056,7 | 991,3 | **4 113,4** |
| ECDH P-521 | 256 | 2 395,6 | 4 724,9 | 2 329,3 | **9 449,9** |
| FFDH ffdhe2048 | 112 | 349,1 | 753,6 | 404,4 | **1 507,2** |
| FFDH ffdhe3072 | 128 | 1 034,5 | 1 997,9 | 963,4 | **3 995,8** |
| FFDH ffdhe4096 | ~150 | 2 057,6 | 3 922,1 | 1 864,5 | **7 844,2** |
| FFDH ffdhe8192 | ~192 | 9 455,4 | 17 485,5 | 8 030,2 | **34 971,1** |

(Tiempos en µs, mediana de 1 000 repeticiones.)

### 4. Tamaños (bytes)

En DH/ECDH no hay "texto cifrado": lo que B envía es su clave pública efímera, que cumple el
mismo papel. Claves públicas EC en formato SEC1 sin comprimir; FFDH con `y` de |p| bytes. La
clave secreta FFDH es el exponente corto que OpenSSL usa con los grupos RFC 7919.

| Esquema | Nivel (bits) | Clave pública (A→B) | Clave secreta | Texto cifrado / clave efímera (B→A) | Secreto compartido | **Total transmitido** |
|---|---|---:|---:|---:|---:|---:|
| ML-KEM-512 | 128 | 800 | 1 632 | 768 | 32 | **1 568** |
| ML-KEM-768 | 192 | 1 184 | 2 400 | 1 088 | 32 | **2 272** |
| ML-KEM-1024 | 256 | 1 568 | 3 168 | 1 568 | 32 | **3 136** |
| X25519 | 128 | 32 | 32 | 32 | 32 | **64** |
| X448 | 224 | 56 | 56 | 56 | 56 | **112** |
| P-256 | 128 | 65 | 32 | 65 | 32 | **130** |
| P-384 | 192 | 97 | 48 | 97 | 48 | **194** |
| P-521 | 256 | 133 | 66 | 133 | 66 | **266** |
| ffdhe2048 | 112 | 256 | ~29 | 256 | 256 | **512** |
| ffdhe3072 | 128 | 384 | ~35 | 384 | 384 | **768** |
| ffdhe4096 | ~150 | 512 | ~41 | 512 | 512 | **1 024** |
| ffdhe8192 | ~192 | 1 024 | ~50 | 1 024 | 1 024 | **2 048** |

### 5. Emparejamiento por nivel de seguridad

| Nivel | ML-KEM | ECDH | FFDH |
|---|---|---|---|
| 128 bits (≈AES-128, categoría NIST 1) | ML-KEM-512 | X25519, P-256 | ffdhe3072 |
| 192 bits (≈AES-192, categoría NIST 3) | ML-KEM-768 | P-384 (X448 ≈224) | 7680 bits (no hay grupo RFC 7919; ffdhe8192 ≈192 es el más cercano) |
| 256 bits (≈AES-256, categoría NIST 5) | ML-KEM-1024 | P-521 | 15360 bits (sin grupo RFC 7919 estándar) |

Fuentes: FIPS 203, §8 (ML-KEM-512/768/1024 ↔ categorías 1/3/5); NIST SP 800-57 Parte 1 Rev. 5,
Tabla 2 (FFC L=3072 / 7680 / 15360 y ECC f=256–383 / 384–511 / 512+ para 128 / 192 / 256 bits);
RFC 7748 (X25519 ≈128, X448 ≈224 bits); RFC 7919, Apéndice A (estimaciones de ffdhe4096 y
ffdhe8192). Nota: el nivel de ML-KEM se refiere también a ataques cuánticos; ECDH y FFDH tienen
seguridad **nula** frente a un computador cuántico (algoritmo de Shor), sea cual sea el tamaño.

## Limitaciones y decisiones

1. **Sin AVX2 para ML-KEM en Windows.** liboqs solo habilita el backend x86_64 optimizado de
   mlkem-native en Linux/macOS (`.CMake/alg_support.cmake`, línea 560); aquí se usa la
   implementación C portable (`mlkem-native_*_ref`). En Linux con AVX2 ML-KEM sería varias veces
   más rápido, así que la comparación es **conservadora** para ML-KEM.
2. **`OQS_USE_OPENSSL=ON` (el valor por defecto de liboqs).** Un primer build con OpenSSL
   desactivado y GCC/MinGW usaba la API heredada `CryptAcquireContext`/`CryptGenRandom` (la
   variante BCrypt solo se activa con MSVC, `src/common/CMakeLists.txt`), que añadía ~0,4 ms
   a keygen/encaps; con OpenSSL, liboqs obtiene la aleatoriedad y SHA-2 de OpenSSL 3.4.1.
3. **Build mínimo** (`OQS_MINIMAL_BUILD` con solo ML-KEM): compilar los ~1 500 objetos de todos
   los algoritmos en este portátil de 2 núcleos era muy lento. Tres pruebas de firmas con estado
   (XMSS/LMS) no enlazan con MinGW porque usan un flag de MSVC (`/FORCE:MULTIPLE`); no afectan
   a ML-KEM y se ignoran (`ninja -k 0`).
4. **Build y venv fuera de OneDrive** (`~/kyber-mlkem-work`): la sincronización de OneDrive de
   miles de ficheros de compilación consumía más de un núcleo y distorsionaba las mediciones.
5. **Energía.** Una primera corrida se hizo con batería (tiempos 1,4–2× mayores y con más
   ruido); los resultados publicados son de la corrida con el portátil **conectado a la corriente**.
6. **Dos OpenSSL distintos**: `openssl speed` y liboqs usan OpenSSL 3.4.1 (MSYS2); `cryptography`
   trae su propio OpenSSL 4.0.3. Por eso las cifras de las secciones 2 y 3 no son idénticas; la
   comparación justa ML-KEM vs clásicos es la de la sección 3 (misma metodología y mismo
   intérprete).
7. `cryptography` 50 marca FFDH como obsoleto (*deprecated*); se usa igualmente para la
   comparación. Los parámetros RFC 7919 los genera OpenSSL
   (`openssl genpkey -genparam -algorithm DH -pkeyopt group:ffdheNNNN`), no se copian a mano.
8. `libcrypto-3-x64.dll` de MSYS2 se copia junto a `liboqs.dll` en la carpeta de instalación,
   porque Python ≥ 3.8 no busca dependencias de DLL en el `PATH`.

## Procedencia del código y licencias

| Pieza | Origen | Versión fijada | Licencia | Cómo se incluye |
|---|---|---|---|---|
| **liboqs** (implementación C de ML-KEM; internamente usa *mlkem-native*) | <https://github.com/open-quantum-safe/liboqs> | tag `0.16.0`, commit `5a1a854b0dc9f2141bdc771c555ee60c37950183` | MIT (ML-KEM: mlkem-native, Apache-2.0 / ISC / MIT) | submódulo git `third_party/liboqs` |
| **liboqs-python** (wrapper oficial, módulo `oqs`) | <https://github.com/open-quantum-safe/liboqs-python> | tag `0.16.0.2`, commit `64c76ad0a80d6c69f2003219eb27b253782a3d68` | MIT | submódulo git `third_party/liboqs-python`, instalado con `pip install` |
| **cryptography** (pyca): X25519, X448, ECDH, FFDH | <https://github.com/pyca/cryptography> (PyPI) | 50.0.2 (enlaza OpenSSL 4.0.3 empaquetado en la rueda) | Apache-2.0 / BSD-3-Clause | `pip` (`requirements.txt`) |
| **OpenSSL** (`openssl speed`, parámetros RFC 7919 y SHA-2/RNG de liboqs) | paquete MSYS2 `mingw-w64-x86_64-openssl` | 3.4.1 | Apache-2.0 | ya instalado en la máquina (`C:\msys64\mingw64`) |
| Vectores de prueba **NIST ACVP** (FIPS 203) | <https://github.com/usnistgov/ACVP-Server> (`gen-val/json-files`) | tag `v1.1.0.41` (lo fija `tests/test_acvp_vectors.py` de liboqs) | dominio público (NIST) | los descarga la propia prueba de liboqs |
| Vectores **Wycheproof** (ML-KEM) | C2SP/Wycheproof (URL fijada en `tests/test_wycheproof_vectors.py` de liboqs) | la fijada por liboqs 0.16.0 | Apache-2.0 | los descarga la propia prueba de liboqs |
| KAT de liboqs (`tests/KATs/kem/kats.json`) | repositorio liboqs | 0.16.0 | MIT | dentro del submódulo |

**Código propio** (todo en `scripts/`, en español, sin criptografía):

| Archivo | Qué hace |
|---|---|
| `scripts/benchmark.py` | Llama a `oqs` (liboqs-python) y a `cryptography` con la misma metodología y genera los CSV, la tabla Markdown y el gráfico. |
| `scripts/run_liboqs_python_tests.py` | Ejecuta las pruebas oficiales `tests/test_kem.py` de liboqs-python sin modificarlas (ver [nota](#pruebas-de-liboqs-python-en-windows)). |
| `scripts/reproducir.sh` | Orquesta compilación, pruebas y mediciones (comandos de CMake, pytest, `speed_kem`, `openssl speed`). |

## Máquina y herramientas

- CPU: Intel Core i3-1115G4 @ 3.00 GHz (Tiger Lake, 2 núcleos / 4 hilos; AVX2, AVX-512, AES-NI), 7,7 GB de RAM.
- Windows 11 Home 10.0.26200, plan de energía "Equilibrado", **funcionando con batería** durante las mediciones (ver [limitaciones](#limitaciones-y-decisiones)).
- Compilador: GCC 14.2.0 (MSYS2 MinGW-w64), CMake 4.4.5 y Ninja 1.13.2 (desde PyPI, dentro del venv).
- Python 3.12 (CPython oficial de Windows), en un entorno virtual.
- No se instaló software a nivel de sistema: se usaron MSYS2 (ya presente) y paquetes de `pip` en un venv.

## Cómo reproducir

Requisitos: Git Bash, MSYS2 con `mingw-w64-x86_64-gcc` y `mingw-w64-x86_64-openssl`, y Python 3.12 de python.org.

```bash
git clone --recurse-submodules --shallow-submodules <url-de-este-repo>
cd Kyber-ML-KEM
bash scripts/reproducir.sh build   # venv + compilación de liboqs en $HOME/kyber-mlkem-work
bash scripts/reproducir.sh test    # pruebas oficiales -> results/raw/*.txt
bash scripts/reproducir.sh bench   # speed_kem, openssl speed y benchmark.py -> results/
```

Variables opcionales: `WORK` (carpeta de build; por defecto `~/kyber-mlkem-work`, **fuera de
OneDrive**), `PY` (Python), `MINGW` (bin de MSYS2), `REPS` (repeticiones, por defecto 1000).

Configuración de liboqs usada (ver `scripts/reproducir.sh`):

```
cmake -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=gcc \
  -DBUILD_SHARED_LIBS=ON -DCMAKE_WINDOWS_EXPORT_ALL_SYMBOLS=TRUE \
  -DOQS_USE_OPENSSL=ON -DOPENSSL_ROOT_DIR=C:/msys64/mingw64 \
  "-DOQS_MINIMAL_BUILD=KEM_ml_kem_512;KEM_ml_kem_768;KEM_ml_kem_1024"
```

## Estructura

```
third_party/liboqs/          submódulo (liboqs 0.16.0)
third_party/liboqs-python/   submódulo (liboqs-python 0.16.0.2)
scripts/                     código propio (medición, runner de pruebas, orquestación)
results/tiempos_python.csv   tiempos del benchmark Python (mediana, p25, p75, media)
results/tamanos.csv          tamaños de claves, texto cifrado y secreto compartido
results/resultados_python.md tabla generada por benchmark.py (incluye versiones)
results/comparacion.png      gráfico (tiempo total del intercambio y bytes transmitidos)
results/raw/                 salidas crudas: pytest de liboqs, pruebas de liboqs-python,
                             speed_kem, openssl speed
```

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

## Gráficas

Generadas con `scripts/graficas.py` a partir de `results/*.csv` y `results/raw/`. Azul = ML-KEM (liboqs), naranja = ECDH, verde = FFDH (`cryptography`/OpenSSL). Datos numéricos en `results/tiempos_python.csv`, `results/tamanos.csv`, `results/resultados_python.md` y `results/raw/muestras_python.csv` (las 1000 mediciones de cada operación).

![Tiempo total por nivel](results/graficas/01_tiempo_total_por_nivel.png)
Tiempo de un intercambio completo (mediana de 1000), agrupado por nivel de seguridad.

![Tiempo por operación](results/graficas/02_tiempo_por_operacion.png)
Tiempo de cada paso: keygen, encaps (o keygen+derivar) y decaps (o derivar).

![Reparto del tiempo](results/graficas/14_reparto_tiempo_pasos.png)
Porcentaje del tiempo total que se va en cada paso.

![Bytes transmitidos](results/graficas/03_bytes_transmitidos.png)
Bytes enviados en cada dirección del intercambio.

![Tamaños](results/graficas/04_tamanos.png)
Clave pública, clave secreta, texto cifrado / clave efímera y secreto compartido.

![Compromiso tiempo-bytes](results/graficas/05_compromiso_tiempo_bytes.png)
Cada esquema como punto: tiempo frente a bytes transmitidos.

![Aceleración](results/graficas/08_aceleracion_ml_kem.png)
Cuántas veces más rápido es ML-KEM que cada esquema clásico del mismo nivel.

![Razón de tamaño](results/graficas/09_razon_tamano_ml_kem.png)
Cuántas veces más bytes transmite ML-KEM que cada esquema clásico del mismo nivel.

![Escalado del tiempo](results/graficas/12_escalado_tiempo.png)
Cómo crece el tiempo al pasar de 128 a 192 y 256 bits de seguridad.

![Escalado de bytes](results/graficas/13_escalado_bytes.png)
Cómo crecen los bytes transmitidos con el nivel de seguridad.

![Distribución](results/graficas/06_distribucion_tiempos.png)
Distribución de las 1000 mediciones de cada operación (caja p25–p75, bigotes p5–p95).

![Distribución acumulada](results/graficas/07_distribucion_acumulada_128bits.png)
Distribución acumulada de tiempos de los esquemas de 128 bits.

![speed_kem](results/graficas/10_speed_kem_liboqs.png)
Herramienta oficial de liboqs `speed_kem` (C puro, sin Python).

![openssl speed](results/graficas/11_openssl_speed.png)
Herramienta oficial `openssl speed`: derivaciones por segundo de ECDH y FFDH.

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

## Emparejamiento por nivel de seguridad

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
| `ENTORNO.md` | Máquina, herramientas y versiones exactas (incluye `pip freeze`). |
| `scripts/graficas.py` | Genera las 14 gráficas de `results/graficas/` a partir de los CSV y las salidas crudas. |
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
results/comparacion.png      gráfico resumen generado por benchmark.py --plot
results/graficas/            14 gráficas generadas por scripts/graficas.py
results/raw/                 salidas crudas: pytest de liboqs, pruebas de liboqs-python,
                             speed_kem, openssl speed
```

# Entorno de las mediciones

Datos de la máquina y versiones exactas con que se generaron `results/` (28-nov-2026).

## Máquina

- CPU: 11th Gen Intel(R) Core(TM) i3-1115G4 @ 3.00GHz
- Núcleos / hilos: 2 / 4
- Frecuencia máx.: 2995 MHz
- RAM: 7.7 GB
- SO: Microsoft Windows 11 Home Single Language 10.0.26200 (build durante las mediciones, según speed_kem)
- Plan de energía: Equilibrado; mediciones finales con el portátil conectado a la corriente
- Build y entorno virtual fuera de OneDrive (`~/kyber-mlkem-work`)

## Herramientas

- GCC: gcc.exe (Rev3, Built by MSYS2 project) 14.2.0
- OpenSSL (CLI, enlazada por liboqs): OpenSSL 3.4.1 11 Feb 2025 (Library: OpenSSL 3.4.1 11 Feb 2025)
- Python: Python 3.12.2
- OpenSSL dentro de `cryptography`: OpenSSL 4.0.3 29 Sep 2026
- CMake: cmake version 4.4.5
- Ninja: 1.13.2.git.kitware.jobserver-pipe-1

## Código externo fijado

- 5a1a854b0dc9f2141bdc771c555ee60c37950183 third_party/liboqs (0.16.0)
- 64c76ad0a80d6c69f2003219eb27b253782a3d68 third_party/liboqs-python (0.16.0.2)

## Configuración de liboqs (salida de `speed_kem`)

```
Configuration info
==================
Target platform:  AMD64-Windows-10.0.26200
Compiler:         gcc (14.2.0)
Compile options:  [-fomit-frame-pointer;-fdata-sections;-ffunction-sections;-Wl,--gc-sections;-Wno-maybe-uninitialized;-Wbad-function-cast;-Wno-unknown-pragmas;-Wno-unused-parameter]
OQS version:      0.16.0 (major: 0, minor: 16, patch: 0)
OpenSSL enabled:  Yes (OpenSSL 3.4.1 11 Feb 2025)
AES:              NI
SHA-2:            OpenSSL
SHA-3:            C
OQS build flags:  BUILD_SHARED_LIBS OQS_DIST_BUILD OQS_LIBJADE_BUILD OQS_OPT_TARGET=generic CMAKE_BUILD_TYPE=Release 
CPU exts active:  ADX AES AVX AVX2 AVX512 BMI1 BMI2 PCLMULQDQ VPCLMULQDQ POPCNT SSE SSE2 SSE3
```

## Paquetes Python (`pip freeze`)

```
certifi==2026.11.20
cffi==2.1.1
charset-normalizer==3.5.3
cmake==4.4.5
colorama==0.4.6
contourpy==1.4.0
cryptography==50.0.2
cycler==0.12.1
execnet==2.1.2
fonttools==4.69.1
idna==3.20
iniconfig==2.3.1
kiwisolver==1.5.1
liboqs-python @ <repo>/third_party/liboqs-python
matplotlib==3.11.2
ninja==1.13.2
nose2==0.15.1
numpy==2.5.5
packaging==26.4
pillow==13.0.0
pluggy==1.7.0
pycparser==3.12
Pygments==2.21.0
pyparsing==3.3.3
pytest==9.2.0
pytest-xdist==3.8.0
python-dateutil==4.0.0
PyYAML==6.0.4
requests==2.34.2
tzdata==2026.6
urllib3==2.8.0
```

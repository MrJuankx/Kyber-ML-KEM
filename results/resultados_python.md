# Resultados del benchmark en Python

## Entorno

- **python**: 3.12.2
- **plataforma**: Windows-11-10.0.26200-SP0
- **cpu**: Intel64 Family 6 Model 140 Stepping 1, GenuineIntel
- **liboqs**: 0.16.0
- **liboqs-python**: 0.16.0.2
- **cryptography**: 50.0.2
- **openssl (de cryptography)**: OpenSSL 4.0.3 29 Sep 2026
- **reps**: 1000
- **warmup**: 50

## Tiempos (mediana en µs; menor es mejor)

| Esquema | Nivel (bits) | keygen | encaps / (keygen+derivar) | decaps / derivar | Total intercambio |
|---|---|---:|---:|---:|---:|
| ML-KEM-512 | 128 (cat. 1) | 23.3 | 26.3 | 38.5 | 88.1 |
| ML-KEM-768 | 192 (cat. 3) | 36.9 | 38.8 | 67.5 | 143.2 |
| ML-KEM-1024 | 256 (cat. 5) | 82.2 | 82.3 | 66.8 | 231.2 |
| X25519 | 128 | 57.9 | 103.4 | 45.5 | 206.8 |
| X448 | 224 | 346.3 | 825.0 | 478.7 | 1650.0 |
| P-256 | 128 | 16.0 | 63.3 | 47.3 | 126.6 |
| P-384 | 192 | 1065.4 | 2056.7 | 991.3 | 4113.4 |
| P-521 | 256 | 2395.6 | 4724.9 | 2329.3 | 9449.9 |
| ffdhe2048 | 112 | 349.1 | 753.6 | 404.4 | 1507.2 |
| ffdhe3072 | 128 | 1034.5 | 1997.9 | 963.4 | 3995.8 |
| ffdhe4096 | ~150 | 2057.6 | 3922.1 | 1864.5 | 7844.2 |
| ffdhe8192 | ~192 | 9455.4 | 17485.5 | 8030.2 | 34971.1 |

## Tamaños (bytes)

| Esquema | Nivel (bits) | Clave pública | Clave secreta | Texto cifrado / clave pública efímera | Secreto compartido |
|---|---|---:|---:|---:|---:|
| ML-KEM-512 | 128 (cat. 1) | 800 | 1632 | 768 | 32 |
| ML-KEM-768 | 192 (cat. 3) | 1184 | 2400 | 1088 | 32 |
| ML-KEM-1024 | 256 (cat. 5) | 1568 | 3168 | 1568 | 32 |
| X25519 | 128 | 32 | 32 | 32 | 32 |
| X448 | 224 | 56 | 56 | 56 | 56 |
| P-256 | 128 | 65 | 32 | 65 | 32 |
| P-384 | 192 | 97 | 48 | 97 | 48 |
| P-521 | 256 | 133 | 66 | 133 | 66 |
| ffdhe2048 | 112 | 256 | 29 | 256 | 256 |
| ffdhe3072 | 128 | 384 | 35 | 384 | 384 |
| ffdhe4096 | ~150 | 512 | 41 | 512 | 512 |
| ffdhe8192 | ~192 | 1024 | 50 | 1024 | 1024 |

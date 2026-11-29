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
| ML-KEM-512 | 128 (cat. 1) | 35.1 | 38.3 | 29.7 | 103.1 |
| ML-KEM-768 | 192 (cat. 3) | 54.0 | 38.5 | 43.4 | 135.9 |
| ML-KEM-1024 | 256 (cat. 5) | 54.3 | 53.9 | 61.3 | 169.5 |
| X25519 | 128 | 32.6 | 63.2 | 30.6 | 126.4 |
| X448 | 224 | 352.1 | 830.2 | 478.1 | 1660.3 |
| P-256 | 128 | 15.7 | 68.0 | 52.3 | 136.0 |
| P-384 | 192 | 838.5 | 2060.4 | 1221.9 | 4120.7 |
| P-521 | 256 | 2209.6 | 4133.2 | 1923.7 | 8266.4 |
| ffdhe2048 | 112 | 276.8 | 554.6 | 277.9 | 1109.3 |
| ffdhe3072 | 128 | 655.3 | 1430.9 | 775.6 | 2861.9 |
| ffdhe4096 | ~150 | 1393.3 | 2711.8 | 1318.5 | 5423.5 |
| ffdhe8192 | ~192 | 6250.1 | 12381.1 | 6130.9 | 24762.2 |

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

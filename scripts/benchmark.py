"""Benchmark comparativo: ML-KEM (liboqs-python) frente a ECDH y FFDH (pyca/cryptography).

Toda la criptografía viene de bibliotecas externas:
  * ML-KEM-512/768/1024 -> liboqs (vía el wrapper oficial liboqs-python, módulo `oqs`).
  * X25519, X448, ECDH P-256/P-384/P-521, FFDH ffdhe2048/3072/4096/8192 -> `cryptography`
    (pyca), que usa OpenSSL internamente.
Este script solo mide, con la MISMA metodología para todos los esquemas:
  - `--warmup` ejecuciones de calentamiento (descartadas) y luego `--reps` ejecuciones
    cronometradas una a una con time.perf_counter_ns();
  - se reporta la mediana (y percentiles 25/75 y la media) en microsegundos.

Correspondencia de operaciones (lo que hace cada parte en un intercambio de claves):
  KEM:     keygen (A)      | encaps (B)                        | decaps (A)
  DH/ECDH: keygen (A)      | keygen (B) + derivar secreto (B)  | derivar secreto (A)
Por eso, además de las operaciones sueltas, se calcula el "total del intercambio":
  KEM = keygen + encaps + decaps ;  DH = 2*keygen + 2*derivar.

Uso:
    python scripts/benchmark.py --reps 1000 --out results
Requiere OQS_INSTALL_PATH apuntando a la instalación de liboqs (ver README).
"""

import argparse
import csv
import platform
import statistics
import subprocess
import time
from pathlib import Path

import cryptography
import oqs
from cryptography.hazmat.backends.openssl.backend import backend as openssl_backend
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, x448, x25519

# Nivel de seguridad clásico aproximado (bits) y categoría NIST.
# Fuentes: FIPS 203 §8 (categorías 1/3/5 de ML-KEM); NIST SP 800-57 Parte 1 Rev. 5,
# Tabla 2 (ECC 256-383 -> 128, 384-511 -> 192, >=512 -> 256 bits; FFC L=2048 -> 112,
# 3072 -> 128, 7680 -> 192, 15360 -> 256); RFC 7748 (X25519 ~128, X448 ~224);
# RFC 7919 Apéndice A (ffdhe4096 ~150, ffdhe8192 ~192 bits estimados).
NIVEL = {
    "ML-KEM-512": "128 (cat. 1)", "ML-KEM-768": "192 (cat. 3)", "ML-KEM-1024": "256 (cat. 5)",
    "X25519": "128", "P-256": "128", "X448": "224", "P-384": "192", "P-521": "256",
    "ffdhe2048": "112", "ffdhe3072": "128", "ffdhe4096": "~150", "ffdhe8192": "~192",
}


def medir(fn, reps, warmup):
    """Ejecuta fn() warmup+reps veces y devuelve la lista de tiempos (us) de las reps."""
    for _ in range(warmup):
        fn()
    tiempos = []
    for _ in range(reps):
        t0 = time.perf_counter_ns()
        fn()
        tiempos.append((time.perf_counter_ns() - t0) / 1000.0)
    return tiempos


def resumen(tiempos):
    q = statistics.quantiles(tiempos, n=4)
    return {"mediana_us": statistics.median(tiempos), "p25_us": q[0], "p75_us": q[2],
            "media_us": statistics.fmean(tiempos)}


def bench_mlkem(alg, reps, warmup):
    with oqs.KeyEncapsulation(alg) as cliente, oqs.KeyEncapsulation(alg) as servidor:
        pk = cliente.generate_keypair()
        ct, ss_servidor = servidor.encap_secret(pk)
        assert cliente.decap_secret(ct) == ss_servidor, "los secretos compartidos no coinciden"
        d = cliente.details
        tam = {"clave_publica_B": d["length_public_key"], "clave_secreta_B": d["length_secret_key"],
               "texto_cifrado_B": d["length_ciphertext"], "secreto_compartido_B": d["length_shared_secret"]}
        ops = {
            "keygen": medir(lambda: servidor.generate_keypair(), reps, warmup),
            "encaps": medir(lambda: servidor.encap_secret(pk), reps, warmup),
            "decaps": medir(lambda: cliente.decap_secret(ct), reps, warmup),
        }
    return tam, ops


def tam_publica(pub):
    """Bytes que se transmiten: clave pública efímera en codificación estándar
    (Raw para X25519/X448, punto SEC1 sin comprimir para curvas NIST, entero de |p| bytes para DH)."""
    if isinstance(pub, (x25519.X25519PublicKey, x448.X448PublicKey)):
        return len(pub.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw))
    if isinstance(pub, ec.EllipticCurvePublicKey):
        return len(pub.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint))
    return (pub.key_size + 7) // 8  # DH: y < p


def tam_secreta(priv):
    if isinstance(priv, (x25519.X25519PrivateKey, x448.X448PrivateKey)):
        return len(priv.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                                      serialization.NoEncryption()))
    if isinstance(priv, ec.EllipticCurvePrivateKey):
        return (priv.curve.key_size + 7) // 8
    return (priv.private_numbers().x.bit_length() + 7) // 8  # exponente privado DH


def bench_dh(nombre, generar, intercambiar, reps, warmup):
    a, b = generar(), generar()
    ss = intercambiar(a, b.public_key())
    assert ss == intercambiar(b, a.public_key()), "los secretos compartidos no coinciden"
    pub_b = b.public_key()
    tam = {"clave_publica_B": tam_publica(a.public_key()), "clave_secreta_B": tam_secreta(a),
           "texto_cifrado_B": tam_publica(pub_b), "secreto_compartido_B": len(ss)}
    ops = {
        "keygen": medir(generar, reps, warmup),
        "derivar": medir(lambda: intercambiar(a, pub_b), reps, warmup),
    }
    return tam, ops


def parametros_ffdhe(grupo):
    """Parámetros RFC 7919 generados por OpenSSL (no copiados a mano):
    `openssl genpkey -genparam -algorithm DH -pkeyopt group:<grupo>`."""
    pem = subprocess.run(["openssl", "genpkey", "-genparam", "-algorithm", "DH", "-pkeyopt", f"group:{grupo}"],
                         check=True, capture_output=True).stdout
    return serialization.load_pem_parameters(pem)


def esquemas_clasicos():
    ecdh = lambda priv, pub: priv.exchange(ec.ECDH(), pub)  # noqa: E731
    xdh = lambda priv, pub: priv.exchange(pub)  # noqa: E731
    lista = [
        ("X25519", x25519.X25519PrivateKey.generate, xdh),
        ("X448", x448.X448PrivateKey.generate, xdh),
        ("P-256", lambda: ec.generate_private_key(ec.SECP256R1()), ecdh),
        ("P-384", lambda: ec.generate_private_key(ec.SECP384R1()), ecdh),
        ("P-521", lambda: ec.generate_private_key(ec.SECP521R1()), ecdh),
    ]
    for g in ("ffdhe2048", "ffdhe3072", "ffdhe4096", "ffdhe8192"):
        params = parametros_ffdhe(g)
        lista.append((g, params.generate_private_key, xdh))
    return lista


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reps", type=int, default=1000, help="repeticiones cronometradas por operación")
    ap.add_argument("--warmup", type=int, default=50, help="repeticiones de calentamiento descartadas")
    ap.add_argument("--out", default="results", help="carpeta de salida")
    ap.add_argument("--plot", action="store_true", help="generar gráfico PNG con matplotlib")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    entorno = {
        "python": platform.python_version(), "plataforma": platform.platform(),
        "cpu": platform.processor(), "liboqs": oqs.oqs_version(), "liboqs-python": oqs.oqs_python_version(),
        "cryptography": cryptography.__version__, "openssl (de cryptography)": openssl_backend.openssl_version_text(),
        "reps": args.reps, "warmup": args.warmup,
    }

    filas_t, filas_s = [], []
    resultados = [(alg, "ML-KEM (liboqs)", *bench_mlkem(alg, args.reps, args.warmup))
                  for alg in ("ML-KEM-512", "ML-KEM-768", "ML-KEM-1024")]
    for nombre, gen, inter in esquemas_clasicos():
        familia = "FFDH (cryptography)" if nombre.startswith("ffdhe") else "ECDH (cryptography)"
        resultados.append((nombre, familia, *bench_dh(nombre, gen, inter, args.reps, args.warmup)))

    for nombre, familia, tam, ops in resultados:
        print(f"{nombre:12s} listo")
        filas_s.append({"esquema": nombre, "familia": familia, "nivel_bits": NIVEL[nombre], **tam})
        med = {}
        for op, ts in ops.items():
            r = resumen(ts)
            med[op] = r["mediana_us"]
            filas_t.append({"esquema": nombre, "familia": familia, "nivel_bits": NIVEL[nombre],
                            "operacion": op, "n": len(ts), **{k: round(v, 2) for k, v in r.items()}})
        total = (med["keygen"] + med["encaps"] + med["decaps"]) if "encaps" in med \
            else 2 * med["keygen"] + 2 * med["derivar"]
        filas_t.append({"esquema": nombre, "familia": familia, "nivel_bits": NIVEL[nombre],
                        "operacion": "total_intercambio", "n": args.reps, "mediana_us": round(total, 2),
                        "p25_us": "", "p75_us": "", "media_us": ""})

    # Muestras individuales (para gráficas de distribución)
    (out / "raw").mkdir(exist_ok=True)
    with open(out / "raw" / "muestras_python.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["esquema", "familia", "operacion", "tiempo_us"])
        for nombre, familia, _, ops in resultados:
            w.writerows((nombre, familia, op, round(t, 2)) for op, ts in ops.items() for t in ts)

    for nombre_csv, filas in (("tiempos_python.csv", filas_t), ("tamanos.csv", filas_s)):
        with open(out / nombre_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(filas[0]))
            w.writeheader()
            w.writerows(filas)

    # Tabla Markdown
    md = ["# Resultados del benchmark en Python", "", "## Entorno", ""]
    md += [f"- **{k}**: {v}" for k, v in entorno.items()]
    md += ["", "## Tiempos (mediana en µs; menor es mejor)", "",
           "| Esquema | Nivel (bits) | keygen | encaps / (keygen+derivar) | decaps / derivar | Total intercambio |",
           "|---|---|---:|---:|---:|---:|"]
    for nombre, _, _, ops in resultados:
        m = {r["operacion"]: r["mediana_us"] for r in filas_t if r["esquema"] == nombre}
        if "encaps" in m:
            md.append(f"| {nombre} | {NIVEL[nombre]} | {m['keygen']:.1f} | {m['encaps']:.1f} | "
                      f"{m['decaps']:.1f} | {m['total_intercambio']:.1f} |")
        else:
            md.append(f"| {nombre} | {NIVEL[nombre]} | {m['keygen']:.1f} | {m['keygen'] + m['derivar']:.1f} | "
                      f"{m['derivar']:.1f} | {m['total_intercambio']:.1f} |")
    md += ["", "## Tamaños (bytes)", "",
           "| Esquema | Nivel (bits) | Clave pública | Clave secreta | Texto cifrado / clave pública efímera | Secreto compartido |",
           "|---|---|---:|---:|---:|---:|"]
    md += [f"| {s['esquema']} | {s['nivel_bits']} | {s['clave_publica_B']} | {s['clave_secreta_B']} | "
           f"{s['texto_cifrado_B']} | {s['secreto_compartido_B']} |" for s in filas_s]
    (out / "resultados_python.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))

    if args.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        nombres = [r[0] for r in resultados]
        tot = [next(r["mediana_us"] for r in filas_t if r["esquema"] == n and r["operacion"] == "total_intercambio")
               for n in nombres]
        bytes_tx = [s["clave_publica_B"] + s["texto_cifrado_B"] for s in filas_s]
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.5))
        colores = ["#3b6fb6" if n.startswith("ML-KEM") else "#999999" for n in nombres]
        a1.barh(nombres, tot, color=colores)
        a1.set_xscale("log")
        a1.set_xlabel("Tiempo total del intercambio (µs, mediana, escala log)")
        a1.invert_yaxis()
        a2.barh(nombres, bytes_tx, color=colores)
        a2.set_xlabel("Bytes transmitidos (clave pública + texto cifrado / clave efímera)")
        a2.invert_yaxis()
        fig.suptitle(f"ML-KEM (liboqs {entorno['liboqs']}) vs ECDH/FFDH ({entorno['openssl (de cryptography)']})")
        fig.tight_layout()
        fig.savefig(out / "comparacion.png", dpi=150)


if __name__ == "__main__":
    main()

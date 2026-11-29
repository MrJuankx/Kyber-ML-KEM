"""Genera las gráficas de results/graficas/ a partir de los resultados ya medidos.

Entradas (producidas por benchmark.py, speed_kem y openssl speed):
  results/tiempos_python.csv, results/tamanos.csv, results/raw/muestras_python.csv,
  results/raw/speed_kem.txt, results/raw/openssl_speed.txt
Uso:  python scripts/graficas.py [carpeta_results]
"""

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
from matplotlib.colors import to_rgb  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

RES = Path(sys.argv[1] if len(sys.argv) > 1 else "results")
OUT = RES / "graficas"
OUT.mkdir(parents=True, exist_ok=True)

# ---------- estilo: un color por familia, tonos por nivel/paso ----------
FAM = {"ML-KEM": "#2a78d6", "ECDH": "#eb6834", "FFDH": "#1baf7a"}
TINTA, TINTA2, REJILLA, FONDO = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
plt.rcParams.update({
    "figure.facecolor": FONDO, "axes.facecolor": FONDO, "savefig.facecolor": FONDO,
    "axes.edgecolor": "#b9b8b2", "axes.labelcolor": TINTA2, "text.color": TINTA,
    "xtick.color": TINTA2, "ytick.color": TINTA2, "axes.grid": True, "grid.color": REJILLA,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "axes.spines.top": False,
    "axes.spines.right": False, "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold",
    "legend.frameon": False,
})


def tono(color, k):
    """Mezcla el color con blanco: k=1 color pleno, k=0 blanco."""
    r, g, b = to_rgb(color)
    return (1 - k + k * r, 1 - k + k * g, 1 - k + k * b)


def familia(esq):
    return "ML-KEM" if esq.startswith("ML-KEM") else "FFDH" if esq.startswith("ffdhe") else "ECDH"


# Emparejamiento por nivel (FIPS 203, NIST SP 800-57 Parte 1 Rev. 5 Tabla 2, RFC 7748/7919)
NIVELES = {
    "128 bits": ["ML-KEM-512", "X25519", "P-256", "ffdhe3072"],
    "192 bits": ["ML-KEM-768", "P-384", "ffdhe8192"],
    "256 bits": ["ML-KEM-1024", "P-521"],
    "Otros": ["ffdhe2048", "ffdhe4096", "X448"],
}
NIVEL_DE = {e: n for n, lista in NIVELES.items() for e in lista}
TONO_NIVEL = {"128 bits": 0.45, "192 bits": 0.72, "256 bits": 1.0, "Otros": 0.3}
ETQ_NIVEL = {"ffdhe8192": "ffdhe8192 (≈192)", "X448": "X448 (≈224)", "ffdhe2048": "ffdhe2048 (112)",
             "ffdhe4096": "ffdhe4096 (≈150)"}
PASOS = ["A: keygen", "B: encaps | keygen+derivar", "A: decaps | derivar"]


def guardar(fig, nombre):
    fig.savefig(OUT / nombre, dpi=170, bbox_inches="tight")
    plt.close(fig)
    print("  ", nombre)


def leyenda_familias(ax, **kw):
    ax.legend(handles=[Patch(color=c, label=f) for f, c in FAM.items()], **kw)


def leyenda_clasicos(ax, **kw):
    ax.legend(handles=[Patch(color=FAM[f], label=f) for f in ("ECDH", "FFDH")], title="Esquema clásico",
              fontsize=8, title_fontsize=8, **kw)


# ---------- lectura de datos ----------
def leer_csv(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


med = defaultdict(dict)  # med[esquema][operacion] = mediana_us
for r in leer_csv(RES / "tiempos_python.csv"):
    med[r["esquema"]][r["operacion"]] = float(r["mediana_us"])
tam = {r["esquema"]: {k: int(v) for k, v in r.items() if k.endswith("_B")} for r in leer_csv(RES / "tamanos.csv")}
muestras = defaultdict(list)  # muestras[(esquema, operacion)] = [us, ...]
for r in leer_csv(RES / "raw" / "muestras_python.csv"):
    muestras[(r["esquema"], r["operacion"])].append(float(r["tiempo_us"]))
ESQ = [e for lista in NIVELES.values() for e in lista]


def pasos(e):
    """Tiempo (µs) de los tres pasos del intercambio para un esquema."""
    m = med[e]
    if "encaps" in m:
        return [m["keygen"], m["encaps"], m["decaps"]]
    return [m["keygen"], m["keygen"] + m["derivar"], m["derivar"]]


def bytes_tx(e):
    return tam[e]["clave_publica_B"] + tam[e]["texto_cifrado_B"]


def speed_kem():
    datos, alg = {}, None
    for linea in (RES / "raw" / "speed_kem.txt").read_text(encoding="utf-8").splitlines():
        cols = [c.strip() for c in linea.split("|")]
        if cols[0].startswith("ML-KEM"):
            alg = cols[0]
        elif alg and cols[0] in ("keygen", "encaps", "decaps"):
            datos.setdefault(alg, {})[cols[0]] = float(cols[3])  # media en µs
    return datos


def openssl_speed():
    nombres = {"nistp256": "P-256", "nistp384": "P-384", "nistp521": "P-521", "X25519": "X25519",
               "X448": "X448"}
    datos = {}
    for linea in (RES / "raw" / "openssl_speed.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*\d+ bits ecdh \((\w+)\)\s+\S+\s+([\d.]+)", linea)
        if m:
            datos[nombres[m.group(1)]] = float(m.group(2))
        m = re.match(r"\s*(\d+) bits ffdh\s+\S+\s+([\d.]+)", linea)
        if m:
            datos[f"ffdhe{m.group(1)}"] = float(m.group(2))
    return datos


def fmt_us(v):
    return f"{v / 1000:.1f} ms" if v >= 1000 else f"{v:.0f} µs"


# ---------- 1. tiempo total del intercambio, agrupado por nivel ----------
def g01():
    fig, ax = plt.subplots(figsize=(9, 6.5))
    y, ticks, etiquetas = 0, [], []
    for nivel, lista in NIVELES.items():
        ax.text(0.005, y, nivel, transform=ax.get_yaxis_transform(), ha="left", va="center",
                fontweight="bold", color=TINTA)
        y += 0.6
        for e in lista:
            total = med[e]["total_intercambio"]
            ax.barh(y, total, height=0.62, color=FAM[familia(e)])
            ax.text(total * 1.08, y, fmt_us(total), va="center", fontsize=9, color=TINTA2)
            ticks.append(y)
            etiquetas.append(ETQ_NIVEL.get(e, e))
            y += 1
        y += 0.5
    ax.set_yticks(ticks, etiquetas)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xlim(right=max(med[e]["total_intercambio"] for e in ESQ) * 4)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Tiempo total del intercambio (µs, mediana de 1000, escala log)")
    ax.set_title("Tiempo de un intercambio de claves completo, por nivel de seguridad")
    leyenda_familias(ax, loc="lower right")
    guardar(fig, "01_tiempo_total_por_nivel.png")


# ---------- 2. tiempo por operación (tres pasos), un panel por nivel ----------
def g02():
    niveles = ["128 bits", "192 bits", "256 bits"]
    fig, axs = plt.subplots(1, 3, figsize=(14, 5), sharey=True,
                            gridspec_kw={"width_ratios": [len(NIVELES[n]) for n in niveles]})
    w = 0.26
    for ax, nivel in zip(axs, niveles):
        lista = NIVELES[nivel]
        for i, e in enumerate(lista):
            for j, v in enumerate(pasos(e)):
                ax.bar(i + (j - 1) * (w + 0.02), v, width=w, color=tono(FAM[familia(e)], [0.4, 0.7, 1.0][j]))
        ax.set_xticks(range(len(lista)), lista)
        ax.set_title(nivel)
        ax.set_yscale("log")
        ax.grid(axis="x", visible=False)
    axs[0].set_ylabel("Tiempo (µs, mediana, escala log)")
    gris = "#7a7974"
    axs[-1].legend(handles=[Patch(color=tono(gris, k), label=p) for k, p in zip([0.4, 0.7, 1.0], PASOS)],
                   loc="upper left", title="Paso (tono; color = familia)", fontsize=8, title_fontsize=8)
    fig.suptitle("Tiempo por operación en cada paso del intercambio", fontweight="bold")
    guardar(fig, "02_tiempo_por_operacion.png")


# ---------- 3. bytes transmitidos, apilados por dirección ----------
def g03():
    fig, ax = plt.subplots(figsize=(9, 6))
    for i, e in enumerate(ESQ):
        c = FAM[familia(e)]
        a, b = tam[e]["clave_publica_B"], tam[e]["texto_cifrado_B"]
        ax.barh(i, a, height=0.62, color=tono(c, 0.55))
        ax.barh(i, b, left=a + 8, height=0.62, color=c)
        ax.text(a + b + 40, i, f"{a + b} B", va="center", fontsize=9, color=TINTA2)
    ax.set_yticks(range(len(ESQ)), [f"{ETQ_NIVEL.get(e, e)}  [{NIVEL_DE[e]}]" for e in ESQ])
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Bytes transmitidos en el intercambio")
    ax.set_title("Bytes en la red: A→B (claro) + B→A (oscuro)")
    ax.legend(handles=[Patch(color=tono("#7a7974", 0.55), label="A→B: clave pública"),
                       Patch(color="#7a7974", label="B→A: texto cifrado / clave efímera")]
              + [Patch(color=c, label=f) for f, c in FAM.items()], loc="lower right", fontsize=8)
    guardar(fig, "03_bytes_transmitidos.png")


# ---------- 4. tamaños: clave pública, secreta, texto cifrado y secreto compartido ----------
def g04():
    campos = [("clave_publica_B", "Clave pública"), ("clave_secreta_B", "Clave secreta"),
              ("texto_cifrado_B", "Texto cifrado / clave efímera"), ("secreto_compartido_B", "Secreto compartido")]
    fig, axs = plt.subplots(2, 2, figsize=(13, 8), sharey=True)
    for ax, (campo, titulo) in zip(axs.flat, campos):
        vals = [tam[e][campo] for e in ESQ]
        ax.bar(range(len(ESQ)), vals, width=0.65, color=[FAM[familia(e)] for e in ESQ])
        for i, v in enumerate(vals):
            ax.text(i, v * 1.12, str(v), ha="center", fontsize=7.5, color=TINTA2)
        ax.set_yscale("log")
        ax.set_xticks(range(len(ESQ)), ESQ, rotation=45, ha="right", fontsize=8)
        ax.set_title(titulo)
        ax.grid(axis="x", visible=False)
        ax.set_ylabel("Bytes (escala log)")
    leyenda_familias(axs[0, 0], loc="upper right", fontsize=8)
    fig.suptitle("Tamaños de claves, texto cifrado y secreto compartido", fontweight="bold")
    fig.tight_layout()
    guardar(fig, "04_tamanos.png")


# ---------- 5. compromiso tiempo vs bytes ----------
def g05():
    marcadores = {"128 bits": "o", "192 bits": "s", "256 bits": "D", "Otros": "^"}
    fig, ax = plt.subplots(figsize=(9, 6.5))
    for e in ESQ:
        x, y = bytes_tx(e), med[e]["total_intercambio"]
        ax.scatter(x, y, s=70, marker=marcadores[NIVEL_DE[e]], color=FAM[familia(e)],
                   edgecolor=FONDO, linewidth=1.5, zorder=3)
        ax.annotate(e, (x, y), xytext=(6, 4), textcoords="offset points", fontsize=8.5, color=TINTA2)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Bytes transmitidos (escala log)")
    ax.set_ylabel("Tiempo total del intercambio (µs, escala log)")
    ax.set_title("Compromiso: ML-KEM es rápido pero transmite más bytes")
    h = [Patch(color=c, label=f) for f, c in FAM.items()]
    h += [Line2D([], [], marker=m, linestyle="", color="#7a7974", label=n) for n, m in marcadores.items()]
    ax.legend(handles=h, loc="upper left", fontsize=8.5)
    guardar(fig, "05_compromiso_tiempo_bytes.png")


# ---------- 6. distribución de tiempos por operación (boxplot) ----------
def g06():
    ops = [("keygen", "Generación de claves (keygen)"),
           ("encaps|derivar", "Encapsular (ML-KEM) / derivar secreto (DH)"),
           ("decaps", "Desencapsular (solo ML-KEM)")]
    fig, axs = plt.subplots(3, 1, figsize=(12, 12))
    for ax, (op, titulo) in zip(axs, ops):
        lista = [e for e in ESQ if op != "decaps" or familia(e) == "ML-KEM"]
        datos = []
        for e in lista:
            clave = op if "|" not in op else ("encaps" if familia(e) == "ML-KEM" else "derivar")
            datos.append(muestras[(e, clave)])
        bp = ax.boxplot(datos, whis=(5, 95), showfliers=False, patch_artist=True,
                        widths=0.55 if op != "decaps" else 0.2,
                        medianprops={"color": TINTA, "linewidth": 1.5})
        for caja, e in zip(bp["boxes"], lista):
            caja.set_facecolor(tono(FAM[familia(e)], 0.75))
            caja.set_edgecolor(FAM[familia(e)])
        ax.set_xticks(range(1, len(lista) + 1), lista, fontsize=9)
        if op == "decaps":
            ax.set_ylim(bottom=0)
            ax.set_ylabel("µs")
        else:
            ax.set_yscale("log")
            ax.set_ylabel("µs (escala log)")
        ax.set_title(titulo)
        ax.grid(axis="x", visible=False)
    leyenda_familias(axs[0], loc="upper left", fontsize=8)
    fig.suptitle("Distribución de 1000 mediciones por operación (caja: p25–p75, bigotes: p5–p95)",
                 fontweight="bold")
    fig.tight_layout()
    guardar(fig, "06_distribucion_tiempos.png")


# ---------- 7. función de distribución acumulada, nivel 128 bits ----------
def g07():
    lista = NIVELES["128 bits"]
    estilos = ["-", "--", "-.", ":"]
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
    for ax, (titulo, op_kem, op_dh) in zip(axs, [("Generación de claves", "keygen", "keygen"),
                                                 ("Encapsular / derivar secreto", "encaps", "derivar")]):
        for e, ls in zip(lista, estilos):
            ts = sorted(muestras[(e, op_kem if familia(e) == "ML-KEM" else op_dh)])
            ax.plot(ts, [(i + 1) / len(ts) for i in range(len(ts))], ls, color=FAM[familia(e)], lw=2, label=e)
        ax.set_xscale("log")
        ax.set_xlabel("µs (escala log)")
        ax.set_title(titulo)
    axs[0].set_ylabel("Fracción de mediciones ≤ x")
    axs[1].legend(loc="lower right")
    fig.suptitle("Distribución acumulada de tiempos — esquemas de 128 bits", fontweight="bold")
    guardar(fig, "07_distribucion_acumulada_128bits.png")


# ---------- 8 y 9. ML-KEM frente a cada clásico del mismo nivel ----------
def comparaciones():
    filas = []
    for nivel in ["128 bits", "192 bits", "256 bits"]:
        kem = NIVELES[nivel][0]
        filas += [(nivel, kem, c) for c in NIVELES[nivel][1:]]
    return filas


def g08():
    filas = comparaciones()
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for i, (nivel, kem, c) in enumerate(filas):
        r = med[c]["total_intercambio"] / med[kem]["total_intercambio"]
        ax.barh(i, r, height=0.6, color=FAM[familia(c)])
        ax.text(r * 1.1, i, f"{r:.1f}×", va="center", fontsize=9, color=TINTA2)
    ax.axvline(1, color=TINTA2, lw=1)
    ax.set_yticks(range(len(filas)), [f"{k} vs {c}  [{n}]" for n, k, c in filas])
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Tiempo del clásico / tiempo de ML-KEM (>1: ML-KEM más rápido; escala log)")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}×"))
    ax.set_title("Aceleración de ML-KEM frente al esquema clásico del mismo nivel")
    leyenda_clasicos(ax, loc="upper right")
    guardar(fig, "08_aceleracion_ml_kem.png")


def g09():
    filas = comparaciones()
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for i, (nivel, kem, c) in enumerate(filas):
        r = bytes_tx(kem) / bytes_tx(c)
        ax.barh(i, r, height=0.6, color=FAM[familia(c)])
        ax.text(r * 1.05 if r > 1 else r + 0.3, i, f"{r:.1f}×", va="center", fontsize=9, color=TINTA2)
    ax.axvline(1, color=TINTA2, lw=1)
    ax.set_yticks(range(len(filas)), [f"{k} vs {c}  [{n}]" for n, k, c in filas])
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Bytes de ML-KEM / bytes del clásico (>1: ML-KEM transmite más)")
    ax.set_title("Coste en tamaño de ML-KEM frente al esquema clásico del mismo nivel")
    leyenda_clasicos(ax, loc="lower right")
    guardar(fig, "09_razon_tamano_ml_kem.png")


# ---------- 10. herramienta oficial speed_kem ----------
def g10():
    d = speed_kem()
    algs = list(d)
    fig, ax = plt.subplots(figsize=(9, 5))
    w = 0.26
    for j, op in enumerate(["keygen", "encaps", "decaps"]):
        vals = [d[a][op] for a in algs]
        xs = [i + (j - 1) * (w + 0.02) for i in range(len(algs))]
        ax.bar(xs, vals, width=w, color=tono(FAM["ML-KEM"], [0.4, 0.7, 1.0][j]), label=op)
        for x, v in zip(xs, vals):
            ax.text(x, v + 1.5, f"{v:.0f}", ha="center", fontsize=8, color=TINTA2)
    ax.set_xticks(range(len(algs)), algs)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Tiempo medio por operación (µs)")
    ax.set_title("liboqs speed_kem (C, sin Python): ML-KEM por operación")
    ax.legend()
    guardar(fig, "10_speed_kem_liboqs.png")


# ---------- 11. herramienta oficial openssl speed ----------
def g11():
    d = openssl_speed()
    orden = ["X25519", "P-256", "X448", "P-384", "P-521", "ffdhe2048", "ffdhe3072", "ffdhe4096", "ffdhe8192"]
    fig, ax = plt.subplots(figsize=(9, 5))
    for i, e in enumerate(orden):
        ax.barh(i, d[e], height=0.6, color=FAM[familia(e)])
        ax.text(d[e] * 1.08, i, f"{d[e]:,.0f}".replace(",", " "), va="center", fontsize=9, color=TINTA2)
    ax.set_yticks(range(len(orden)), orden)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xlim(right=max(d.values()) * 4)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Derivaciones del secreto compartido por segundo (más es mejor, escala log)")
    ax.set_title("openssl speed (OpenSSL 3.4.1): ECDH y FFDH")
    leyenda_clasicos(ax, loc="lower right")
    guardar(fig, "11_openssl_speed.png")


# ---------- 12 y 13. escalado con el nivel de seguridad ----------
SERIES = {"ML-KEM": ["ML-KEM-512", "ML-KEM-768", "ML-KEM-1024"],
          "ECDH": ["P-256", "P-384", "P-521"],
          "FFDH": ["ffdhe3072", "ffdhe8192", None]}  # no hay grupo RFC 7919 de 15360 bits


def escalado(valor, ylabel, titulo, nombre, log=True):
    fig, ax = plt.subplots(figsize=(8, 5))
    xs = [128, 192, 256]
    for fam, lista in SERIES.items():
        pts = [(x, valor(e), e) for x, e in zip(xs, lista) if e]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], "-o", color=FAM[fam], lw=2, ms=8,
                markeredgecolor=FONDO, markeredgewidth=1.5, label=fam)
        for x, y, e in pts:
            dy = 6 if fam == "ECDH" else -12  # evita que P-256 y ML-KEM-512 se solapen
            ax.annotate(e, (x, y), xytext=(6, dy), textcoords="offset points", fontsize=8, color=TINTA2)
    ax.set_xticks(xs, ["128 bits\n(cat. 1)", "192 bits\n(cat. 3)", "256 bits\n(cat. 5)"])
    ax.set_xlim(110, 285)
    if log:
        ax.set_yscale("log")
    ax.set_ylabel(ylabel)
    ax.set_title(titulo)
    ax.legend(loc="upper left")
    guardar(fig, nombre)


# ---------- 14. tiempo de cada paso, apilado (dónde se va el tiempo) ----------
def g14():
    fig, ax = plt.subplots(figsize=(9, 6))
    for i, e in enumerate(ESQ):
        c, izq = FAM[familia(e)], 0
        p = pasos(e)
        for j, v in enumerate(p):
            ax.barh(i, v / sum(p) * 100, left=izq, height=0.62, color=tono(c, [0.4, 0.7, 1.0][j]),
                    edgecolor=FONDO, linewidth=2)
            izq += v / sum(p) * 100
    ax.set_yticks(range(len(ESQ)), ESQ)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("% del tiempo total del intercambio")
    ax.set_title("Reparto del tiempo entre los tres pasos")
    ax.legend(handles=[Patch(color=tono("#7a7974", k), label=p) for k, p in zip([0.4, 0.7, 1.0], PASOS)],
              loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3, fontsize=8)
    guardar(fig, "14_reparto_tiempo_pasos.png")


if __name__ == "__main__":
    print("Generando gráficas en", OUT)
    g01(); g02(); g03(); g04(); g05(); g06(); g07(); g08(); g09(); g10(); g11()  # noqa: E702
    escalado(lambda e: med[e]["total_intercambio"], "Tiempo total del intercambio (µs, escala log)",
             "Escalado del tiempo con el nivel de seguridad", "12_escalado_tiempo.png")
    escalado(bytes_tx, "Bytes transmitidos", "Escalado de los bytes transmitidos con el nivel de seguridad",
             "13_escalado_bytes.png", log=False)
    g14()

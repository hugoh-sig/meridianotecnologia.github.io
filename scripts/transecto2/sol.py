"""Posição do sol em cada foto e conferência do alinhamento da câmera.
Azimute e elevação solares pelo algoritmo da NOAA (Solar Calculator, baseado em Meeus,
Astronomical Algorithms). O azimute relativo à câmera usa o rumo do percurso: supõe-se que
o centro da foto aponta para a frente do veículo. A conferência compara a posição prevista
com o ponto mais brilhante da foto, quando o sol está visível."""
import csv, datetime, math, os, sys
import numpy as np
RAIZ = os.environ.get("TRANSECTO_RAIZ", os.path.expanduser("~/mnt/2026-11-28")); T = RAIZ + "/_transecto"
DATA = datetime.date(2026, 11, 28); TZ = -3

def sol(lat, lon, quando_utc):
    """Azimute (0 = norte, horário) e elevação do sol, em graus."""
    jd = quando_utc.timestamp() / 86400 + 2440587.5; t = (jd - 2451545) / 36525
    L0 = (280.46646 + t * (36000.76983 + t * 0.0003032)) % 360
    M = math.radians(357.52911 + t * (35999.05029 - 0.0001537 * t)); e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    C = math.sin(M) * (1.914602 - t * (0.004817 + 0.000014 * t)) + math.sin(2 * M) * (0.019993 - 0.000101 * t) + math.sin(3 * M) * 0.000289
    lam = math.radians(L0 + C - 0.00569 - 0.00478 * math.sin(math.radians(125.04 - 1934.136 * t)))
    eps0 = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60
    eps = math.radians(eps0 + 0.00256 * math.cos(math.radians(125.04 - 1934.136 * t)))
    decl = math.asin(math.sin(eps) * math.sin(lam)); y = math.tan(eps / 2) ** 2; L0r = math.radians(L0)
    eqt = 4 * math.degrees(y * math.sin(2 * L0r) - 2 * e * math.sin(M) + 4 * e * y * math.sin(M) * math.cos(2 * L0r) - 0.5 * y * y * math.sin(4 * L0r) - 1.25 * e * e * math.sin(2 * M))
    minutos = quando_utc.hour * 60 + quando_utc.minute + quando_utc.second / 60
    ha = math.radians(((minutos + eqt + 4 * lon) % 1440) / 4 - 180); la = math.radians(lat)
    cz = math.sin(la) * math.sin(decl) + math.cos(la) * math.cos(decl) * math.cos(ha); zen = math.acos(max(-1, min(1, cz)))
    az = (math.degrees(math.atan2(math.sin(ha), math.cos(ha) * math.sin(la) - math.tan(decl) * math.cos(la))) + 180) % 360
    return az, 90 - math.degrees(zen)

def fotos():
    out = []
    for r in csv.DictReader(open(T + "/trilha/fotos.csv")):
        if r["manter"] != "True": continue
        h, m, s = map(int, r["hora"].split(":")); q = datetime.datetime(DATA.year, DATA.month, DATA.day, h, m, s, tzinfo=datetime.timezone(datetime.timedelta(hours=TZ)))
        az, el = sol(float(r["lat"]), float(r["lon"]), q.astimezone(datetime.timezone.utc))
        r["sol_az"], r["sol_el"] = round(az, 2), round(el, 2); r["sol_rel"] = round(((az - float(r["rumo"]) + 180) % 360) - 180, 2); out.append(r)
    return out

if __name__ == "__main__":
    import cv2
    F = fotos(); print("sol: azimute %.1f a %.1f, elevação %.1f a %.1f" % (F[0]["sol_az"], F[-1]["sol_az"], F[0]["sol_el"], F[-1]["sol_el"]))
    erros = []
    for r in F[::max(1, len(F) // 90)]:
        if float(r["vel_kmh"] or 0) < 15: continue                       # rumo só é confiável em movimento
        im = cv2.imread("%s/DCIM/%s/%s" % (RAIZ, r["pasta"], r["arquivo"]), cv2.IMREAD_REDUCED_GRAYSCALE_8); h, w = im.shape
        b = cv2.GaussianBlur(im[: h // 2].astype(np.float32), (0, 0), 6); _, mx, _, pos = cv2.minMaxLoc(b)
        if mx < 250: continue                                            # sol encoberto
        az = (pos[0] + .5) / w * 360 - 180; el = 90 - (pos[1] + .5) / h * 180
        erros.append((((az - r["sol_rel"] + 180) % 360) - 180, el - r["sol_el"], r["arquivo"]))
    da = np.array([e[0] for e in erros]); de = np.array([e[1] for e in erros])
    print("fotos com sol visível em movimento:", len(erros))
    if len(erros): print("erro em azimute: mediana %+.1f°, quartis %+.1f a %+.1f | erro em elevação: mediana %+.1f°, quartis %+.1f a %+.1f" % (np.median(da), *np.percentile(da, [25, 75]), np.median(de), *np.percentile(de, [25, 75])))

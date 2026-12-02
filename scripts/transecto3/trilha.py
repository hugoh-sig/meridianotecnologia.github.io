"""Trilha do Transecto (escrito para 28/11/2026; reutilizado em 01/12/2026) (câmera no teto).
Lê EXIF das fotos .36P e o FIT do Garmin; estima a defasagem entre os dois relógios;
posiciona cada foto; corta as pontas por privacidade; divide em segmentos de 50 m.
Saídas em _transecto/trilha/: fotos.csv, fotos.geojson, segmentos.geojson, resumo.json"""
import bisect, csv, datetime, glob, json, math, os, statistics as st
import exifread, fitdecode
RAIZ = os.environ.get("TRANSECTO_RAIZ", os.path.expanduser("~/mnt/2026-12-01")); OUT = RAIZ + "/_transecto/trilha"
TZ = datetime.timezone(datetime.timedelta(hours=-3))
SEG_M, CORTE_M, RAIO_PARTIDA_M, AVANCO_MIN_M, PAUSA_S = 50.0, 500.0, 300.0, 3.0, 30.0

def hav(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0]); dl = math.radians(b[1] - a[1])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))
def rumo(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0]); dl = math.radians(b[1] - a[1])
    return (math.degrees(math.atan2(math.sin(dl) * math.cos(p2), math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl))) + 360) % 360
def dms(v):
    a = [x.num / x.den for x in v.values]; return a[0] + a[1] / 60 + a[2] / 3600

# ---- Garmin
G = []
with fitdecode.FitReader(glob.glob(RAIZ + "/garmin/*.fit")[0]) as fr:
    for m in fr:
        if isinstance(m, fitdecode.FitDataMessage) and m.name == "record":
            r = {f.name: f.value for f in m.fields}
            if r.get("position_lat") is not None:
                G.append((r["timestamp"].timestamp(), r["position_lat"] * 180 / 2 ** 31, r["position_long"] * 180 / 2 ** 31,
                          r.get("enhanced_altitude"), r.get("enhanced_speed"), r.get("distance")))
gt = [g[0] for g in G]
def garmin(t):
    i = bisect.bisect_left(gt, t)
    if i == 0 or i >= len(G) or gt[i] - gt[i - 1] > 5: return None
    a, b = G[i - 1], G[i]; w = (t - a[0]) / (b[0] - a[0])
    return [a[k] + w * (b[k] - a[k]) if a[k] is not None and b[k] is not None else None for k in (1, 2, 3, 4, 5)]

# ---- fotos
cache = os.path.expanduser("~/work/t01/exif.json")
if os.path.exists(cache): F = json.load(open(cache))
else:
    F = []
    for p in glob.glob(RAIZ + "/DCIM/*/*.36P"):
        with open(p, "rb") as f: t = exifread.process_file(f, details=False)
        r = dict(arquivo=os.path.basename(p), pasta=os.path.basename(os.path.dirname(p)))
        r["t_cam"] = datetime.datetime.strptime(str(t["EXIF DateTimeOriginal"]), "%Y:%m:%d %H:%M:%S").replace(tzinfo=TZ).timestamp() + int(str(t.get("EXIF SubSecTimeOriginal", "0")).strip() or 0) / 10000
        try:
            r["lat"] = dms(t["GPS GPSLatitude"]) * (-1 if str(t["GPS GPSLatitudeRef"]) == "S" else 1)
            r["lon"] = dms(t["GPS GPSLongitude"]) * (-1 if str(t["GPS GPSLongitudeRef"]) == "W" else 1)
            h, m_, s = [x.num / x.den for x in t["GPS GPSTimeStamp"].values]
            r["t_gps"] = datetime.datetime.strptime(str(t["GPS GPSDate"]), "%Y:%m:%d").replace(tzinfo=datetime.timezone.utc).timestamp() + h * 3600 + m_ * 60 + s
        except Exception:
            r["lat"] = r["lon"] = r["t_gps"] = None
        F.append(r)
    json.dump(F, open(cache, "w"))
F.sort(key=lambda r: (r["t_cam"], r["arquivo"]))
rel = st.median(r["t_gps"] - r["t_cam"] for r in F if r["t_gps"])           # relógio da câmera -> tempo GPS
lags = {}
for lag in [x / 2 for x in range(-8, 13)]:
    d = [hav((r["lat"], r["lon"]), g[:2]) for r in F if r["t_gps"] for g in [garmin(r["t_gps"] + lag)] if g]
    lags[lag] = (st.median(d), sorted(d)[int(.9 * len(d))])
LAG = min(lags, key=lambda k: lags[k][0])
print("relógio da câmera -> GPS: %+.2f s | defasagem Garmin escolhida: %+.1f s | resíduo mediano %.1f m, p90 %.1f m (sem defasagem: %.1f m)" % (rel, LAG, lags[LAG][0], lags[LAG][1], lags[0.0][0]))

pts = []
for r in F:
    t = r["t_gps"] if r["t_gps"] else r["t_cam"] + rel
    g = garmin(t + LAG)
    if r["lat"] is not None: la, lo, fonte = r["lat"], r["lon"], "gopro"
    elif g: la, lo, fonte = g[0], g[1], "garmin"
    else: continue
    pts.append(dict(arquivo=r["arquivo"], pasta=r["pasta"], t=t, lat=la, lon=lo, fonte_pos=fonte,
                    alt_m=round(g[2], 1) if g and g[2] is not None else None, vel_kmh=round(g[3] * 3.6, 1) if g and g[3] is not None else None))
print("fotos:", len(F), "| posicionadas:", len(pts), "| pelo Garmin:", sum(p["fonte_pos"] == "garmin" for p in pts), "| sem posição:", len(F) - len(pts))

# ---- distância ao longo do percurso; pausa da câmera = quebra de trecho
d = 0.0; trecho = 0
for i, p in enumerate(pts):
    if i:
        passo = hav((pts[i - 1]["lat"], pts[i - 1]["lon"]), (p["lat"], p["lon"]))
        if p["t"] - pts[i - 1]["t"] > PAUSA_S:
            trecho += 1; p["salto_m"] = round(passo); print("pausa da câmera de %.0f s; o veículo andou %.0f m em linha reta" % (p["t"] - pts[i - 1]["t"], passo))
        d += passo
    p["dist_m"] = round(d, 1); p["trecho"] = trecho; p["hora"] = datetime.datetime.fromtimestamp(p["t"], TZ).strftime("%H:%M:%S")
TOTAL = d
ini, fim = (pts[0]["lat"], pts[0]["lon"]), (pts[-1]["lat"], pts[-1]["lon"])
for i, p in enumerate(pts):
    a = b = i
    while a > 0 and p["dist_m"] - pts[a]["dist_m"] < 8: a -= 1
    while b < len(pts) - 1 and pts[b]["dist_m"] - p["dist_m"] < 8: b += 1
    p["rumo"] = round(rumo((pts[a]["lat"], pts[a]["lon"]), (pts[b]["lat"], pts[b]["lon"])))
    q = (p["lat"], p["lon"])
    p["publicavel"] = (p["dist_m"] >= CORTE_M and TOTAL - p["dist_m"] >= CORTE_M and hav(q, ini) >= RAIO_PARTIDA_M and hav(q, fim) >= RAIO_PARTIDA_M)
pub = [p for p in pts if p["publicavel"]]
d0 = pub[0]["dist_m"]; ult = -1e9
for p in pts:
    p["dist_pub_m"] = round(p["dist_m"] - d0, 1) if p["publicavel"] else None
    p["seg"] = int((p["dist_m"] - d0) // SEG_M) if p["publicavel"] else None
    p["manter"] = bool(p["publicavel"] and p["dist_m"] - ult >= AVANCO_MIN_M)
    if p["manter"]: ult = p["dist_m"]
keep = [p for p in pts if p["manter"]]
cols = ["arquivo", "pasta", "hora", "lat", "lon", "alt_m", "vel_kmh", "rumo", "dist_m", "dist_pub_m", "trecho", "seg", "fonte_pos", "publicavel", "manter"]
with open(OUT + "/fotos.csv", "w", newline="") as f:
    w = csv.DictWriter(f, cols, extrasaction="ignore"); w.writeheader(); w.writerows(pts)
fc = lambda feats: {"type": "FeatureCollection", "features": feats}
json.dump(fc([{"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(p["lon"], 7), round(p["lat"], 7)]}, "properties": {k: p[k] for k in cols}} for p in pub]), open(OUT + "/fotos.geojson", "w"))
segs = {}
for p in pub: segs.setdefault(p["seg"], []).append(p)
feats = []
for s in sorted(segs):
    ps = segs[s][:]
    if s + 1 in segs and segs[s + 1][0]["trecho"] == ps[-1]["trecho"]: ps.append(segs[s + 1][0])
    if len(ps) < 2: continue
    al = [p["alt_m"] for p in segs[s] if p["alt_m"] is not None]; ve = [p["vel_kmh"] for p in segs[s] if p["vel_kmh"] is not None]
    ut = [p for p in segs[s] if p["manter"]]
    feats.append({"type": "Feature", "geometry": {"type": "LineString", "coordinates": [[round(p["lon"], 7), round(p["lat"], 7)] for p in ps]},
                  "properties": {"seg": s, "dist_ini_m": int(s * SEG_M), "trecho": segs[s][0]["trecho"], "n_fotos": len(segs[s]), "n_uteis": len(ut),
                                 "alt_m": round(st.mean(al), 1) if al else None, "vel_kmh": round(st.mean(ve), 1) if ve else None,
                                 "rumo": segs[s][len(segs[s]) // 2]["rumo"], "hora": segs[s][0]["hora"],
                                 "foto_ref": (ut[len(ut) // 2] if ut else segs[s][0])["arquivo"]}})
json.dump(fc(feats), open(OUT + "/segmentos.geojson", "w"))
al = [p["alt_m"] for p in pub if p["alt_m"] is not None]
resumo = dict(fotos=len(F), posicionadas=len(pts), publicaveis=len(pub), uteis=len(keep), segmentos=len(feats), segmentos_sem_foto_util=sum(f["properties"]["n_uteis"] == 0 for f in feats),
              percurso_total_m=round(TOTAL), percurso_publicavel_m=round(pub[-1]["dist_m"] - d0), hora_ini=pub[0]["hora"], hora_fim=pub[-1]["hora"],
              altitude_min_m=min(al), altitude_max_m=max(al), defasagem_garmin_s=LAG, relogio_camera_gps_s=round(rel, 2), residuo_mediano_m=round(lags[LAG][0], 1),
              corte_m=CORTE_M, raio_partida_m=RAIO_PARTIDA_M, dist_reta_inicio_publicavel_m=round(hav((pub[0]["lat"], pub[0]["lon"]), ini)), dist_reta_fim_publicavel_m=round(hav((pub[-1]["lat"], pub[-1]["lon"]), fim)),
              bbox=[min(p["lon"] for p in pub), min(p["lat"] for p in pub), max(p["lon"] for p in pub), max(p["lat"] for p in pub)])
json.dump(resumo, open(OUT + "/resumo.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(resumo, ensure_ascii=False))

# make_maps.py — 立体地図の元データ：Natural Earth（パブリックドメイン）とベルリンの地区界（Open Data Berlin 由来）から、占領区域と占領地区の形を作る
#   ドイツの区域は現在の州界からの近似。バーデン＝ヴュルテンベルクは高速道路 A8（カールスルーエ〜ウルム）で南北に分け、ブレーメンは米国
import json, math, sys
import shapely, shapely.geometry as G
from shapely.ops import unary_union, split, transform
S = "build_dio/"; LON, LAT = 13.377, 52.516; KX = 111.32 * math.cos(math.radians(LAT)); KXE = 111.32 * math.cos(math.radians(50))
P = lambda k, kx=KXE: (lambda x, y, z=None: ((x - LON) * kx * k, -(y - LAT) * 111.2 * k))
st = {f["properties"]["name"]: G.shape(f["geometry"]).buffer(0) for f in json.load(open(S + "ne_10m_admin_1_states_provinces.geojson"))["features"] if f["properties"]["adm0_a3"] == "DEU"}
bw = st["Baden-Württemberg"]; line = G.LineString([(7.0, 48.97), (8.2, 48.97), (8.6, 48.88), (9.1, 48.72), (9.6, 48.60), (10.0, 48.44), (11, 48.40)]); parts = list(split(bw, line).geoms); N = unary_union([p for p in parts if p.representative_point().y > 48.75]); Z = unary_union([p for p in parts if p.representative_point().y <= 48.75])
zone = dict(US=[st["Bayern"], st["Hessen"], N, st["Bremen"]], UK=[st[k] for k in ("Schleswig-Holstein", "Hamburg", "Niedersachsen", "Nordrhein-Westfalen")], FR=[st["Rheinland-Pfalz"], st["Saarland"], Z], SU=[st[k] for k in ("Mecklenburg-Vorpommern", "Brandenburg", "Sachsen-Anhalt", "Sachsen", "Thüringen", "Berlin")])
Zs = {k: transform(P(1 / 50), unary_union(v).buffer(.004)) for k, v in zone.items()}
def big(g, a): gs = list(g.geoms) if hasattr(g, "geoms") else [g]; return [G.Polygon(p.exterior, [h for h in p.interiors if G.Polygon(h).area > a]) for p in gs if p.geom_type == "Polygon" and p.area > a]
ks = list(Zs); prev = None; cl = []
for k in ks: g = Zs[k]; [g := g.difference(q) for q in cl]; cl.append(g)
fl = [(k, p) for k, g in zip(ks, cl) for p in big(g, .02)]; sm = shapely.coverage_simplify([p for _, p in fl], .09)
enc = lambda p, n=3: [[[round(x, n), round(y, n)] for x, y in r.coords[:-1]] for r in [p.exterior, *p.interiors]]
out = dict(zones={k: [enc(p) for (q, _), p in zip(fl, sm) if q == k] for k in ks})
box = G.box(-12, 36, 42, 63); eu = [G.shape(f["geometry"]).buffer(0) for f in json.load(open(S + "ne_50m_admin_0_countries.geojson"))["features"] if f["properties"]["ADM0_A3"] != "DEU"]; land = unary_union([g.intersection(box) for g in eu if g.intersects(box)]).buffer(.01); de = unary_union([p for _, p in fl]).buffer(.05)
land = transform(P(1 / 50), land).difference(de); out["land"] = [enc(p.simplify(.12), 2) for p in big(land, .35)]
FR = "Reinickendorf,Tegel,Konradshöhe,Heiligensee,Frohnau,Hermsdorf,Waidmannslust,Lübars,Wittenau,Märkisches Viertel,Borsigwalde,Wedding,Gesundbrunnen".split(","); UK = "Spandau,Haselhorst,Siemensstadt,Staaken,Gatow,Kladow,Hakenfelde,Falkenhagener Feld,Wilhelmstadt,Charlottenburg,Charlottenburg-Nord,Westend,Wilmersdorf,Schmargendorf,Grunewald,Halensee,Tiergarten,Hansaviertel,Moabit".split(","); US = "Zehlendorf,Dahlem,Nikolassee,Wannsee,Schlachtensee,Steglitz,Lichterfelde,Lankwitz,Schöneberg,Friedenau,Tempelhof,Mariendorf,Marienfelde,Lichtenrade,Kreuzberg,Neukölln,Britz,Buckow,Rudow,Gropiusstadt".split(",")
ot = {f["properties"]["name"]: G.shape(f["geometry"]).buffer(0) for f in json.load(open(S + "ort.json"))["features"]}; assert all(n in ot for n in FR + UK + US), [n for n in FR + UK + US if n not in ot]
sec = dict(FR=FR, UK=UK, US=US, SU=[n for n in ot if n not in FR + UK + US]); cl = []; fs = []
for k, v in sec.items():
    g = transform(P(1.15, KX), unary_union([ot[n].buffer(.0003) for n in v]))
    for q in cl: g = g.difference(q)
    cl.append(g); fs += [(k, p) for p in big(g, 1.5)]
sm = shapely.coverage_simplify([p for _, p in fs], .5); out["berlin"] = {k: [enc(p, 2) for (q, _), p in zip(fs, sm) if q == k] for k in sec}
json.dump(out, open("nazo/diorama/data/maps.json", "w"), separators=(",", ":")); print({k: (len(v), sum(len(r) for p in v for r in p)) for k, v in {**out["zones"], **{"B" + k: v for k, v in out["berlin"].items()}, "land": out["land"]}.items()})
if len(sys.argv) > 1:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as p; f, a = p.subplots(1, 2, figsize=(14, 7)); C = dict(US="#263D50", UK="#87947B", FR="#C39A52", SU="#A84435")
    for q in out["land"]: a[0].fill(*zip(*q[0]), color="#ddd")
    for ax, d in ((a[0], out["zones"]), (a[1], out["berlin"])):
        for k, v in d.items():
            for q in v: ax.fill(*zip(*q[0]), color=C[k], ec="w")
        ax.plot(0, 0, "k+"); ax.set_aspect("equal"); ax.invert_yaxis()
    a[0].set_xlim(-16, 16); a[0].set_ylim(14, -10); f.savefig(sys.argv[1], dpi=60)

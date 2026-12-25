"""Mamak market dağılımı: 250 m ızgara, market sayısı + en yakın market uzaklığı, K-means.
Çalıştırma:  python analiz.py   (veri: data/, çıktılar: cikti/)
Veri © OpenStreetMap contributors, ODbL 1.0. Çekim tarihi: 11.12.2026."""
import json, math, numpy as np, pandas as pd
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import Polygon as MplPoly
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score, adjusted_rand_score

DATA = 'data/'
OUT  = 'cikti/'
SEED = 42
CELL = 250          # m, ana analiz ızgarası
MIN_FRAC = 0.25     # hücrenin en az %25'i mahalle içinde kalmalı

def utm36(lon, lat):
    a=6378137.0; f=1/298.257223563; k0=0.9996
    e2=f*(2-f); ep2=e2/(1-e2)
    phi=math.radians(lat); lam=math.radians(lon-33.0)
    N=a/math.sqrt(1-e2*math.sin(phi)**2); T=math.tan(phi)**2; C=ep2*math.cos(phi)**2; A=lam*math.cos(phi)
    M=a*((1-e2/4-3*e2**2/64-5*e2**3/256)*phi-(3*e2/8+3*e2**2/32+45*e2**3/1024)*math.sin(2*phi)
         +(15*e2**2/256+45*e2**3/1024)*math.sin(4*phi)-(35*e2**3/3072)*math.sin(6*phi))
    x=k0*N*(A+(1-T+C)*A**3/6+(5-18*T+T**2+72*C-58*ep2)*A**5/120)+500000
    y=k0*(M+N*math.tan(phi)*(A**2/2+(5-T+9*C+4*C**2)*A**4/24+(61-58*T+T**2+600*C-330*ep2)*A**6/720))
    return x, y

# Doğrulama: bilinen bir nokta (Kızılay ~ 32.8541E, 39.9208N) UTM36N'de x≈487.5 km, y≈4419.0 km civarında olmalı
print('Kızılay yaklaşık UTM36N:', [round(v) for v in utm36(32.8541, 39.9208)])

mh = json.load(open(DATA+'Mahalleler.geojson'))
hoods = {}
for f in mh['features']:
    ring = [utm36(*p) for poly in f['geometry']['coordinates'] for r in poly[:1] for p in r]
    hoods[f['properties']['name']] = np.array(ring)

def ring_area(r):
    x,y=r[:,0],r[:,1]; return 0.5*abs(np.dot(x,np.roll(y,-1))-np.dot(y,np.roll(x,-1)))

rows = []
for kind, fn in [('supermarket','supermarket_nokta.geojson'),('convenience','convenience.geojson')]:
    for f in json.load(open(DATA+fn))['features']:
        x,y = utm36(*f['geometry']['coordinates'])
        rows.append(dict(osm_id=f['properties']['osm_id'], name=f['properties']['name'], shop=kind, x=x, y=y))
for f in json.load(open(DATA+'supermarket_poligon.geojson'))['features']:
    ring = np.array([utm36(*p) for p in f['geometry']['coordinates'][0][0]])
    rows.append(dict(osm_id=f['properties']['osm_id'], name=f['properties']['name'], shop='supermarket (poligon->merkez)', x=ring[:,0].mean(), y=ring[:,1].mean()))
pois = pd.DataFrame(rows)

paths = {n: Path(r) for n,r in hoods.items()}
def which_hood(x, y):
    for n,p in paths.items():
        if p.contains_point((x,y)): return n
    return None
pois['mahalle'] = [which_hood(x,y) for x,y in zip(pois.x, pois.y)]

print('Toplam market POI (Mamak çekimi):', len(pois))
print(pois.shop.value_counts().to_string())
print()
summary = pd.DataFrame({
    'alan_km2': {n: ring_area(r)/1e6 for n,r in hoods.items()},
    'market_sayisi': pois.dropna(subset=['mahalle']).groupby('mahalle').size()}).fillna(0)
summary['market_per_km2'] = summary.market_sayisi/summary.alan_km2
print(summary.round(2).to_string())

def build_grid(cell, min_frac=MIN_FRAC, n_sub=12):
    allr = np.vstack(list(hoods.values()))
    x0 = math.floor(allr[:,0].min()/cell)*cell; x1 = math.ceil(allr[:,0].max()/cell)*cell
    y0 = math.floor(allr[:,1].min()/cell)*cell; y1 = math.ceil(allr[:,1].max()/cell)*cell
    t = (np.arange(n_sub)+0.5)/n_sub
    out = []
    for gx in np.arange(x0, x1, cell):
        for gy in np.arange(y0, y1, cell):
            sx, sy = np.meshgrid(gx+t*cell, gy+t*cell); s = np.c_[sx.ravel(), sy.ravel()]
            inside = np.zeros(len(s), bool); hood_of = np.array([None]*len(s), object)
            for n,p in paths.items():
                m = p.contains_points(s); inside |= m; hood_of[m] = n
            frac = inside.mean()
            pm = (pois.x>=gx)&(pois.x<gx+cell)&(pois.y>=gy)&(pois.y<gy+cell)&pois.mahalle.notna()
            if frac >= min_frac or pm.any():          # market içeren hücre, kapsama oranı düşük olsa da tutulur
                if inside.any():
                    rep = s[inside].mean(0)
                    names, cnt = np.unique(hood_of[inside].astype(str), return_counts=True); hn = names[cnt.argmax()]
                else:
                    rep = np.array([pois[pm].x.mean(), pois[pm].y.mean()]); hn = pois[pm].mahalle.iloc[0]
                out.append(dict(x0=gx, y0=gy, size=cell, frac_in=frac, cx=rep[0], cy=rep[1], mahalle=hn))
    return pd.DataFrame(out)

def cell_features(g):
    g = g.copy()
    cnt = []
    for _, r in g.iterrows():
        m = ((pois.x>=r.x0)&(pois.x<r.x0+r['size'])&(pois.y>=r.y0)&(pois.y<r.y0+r['size'])&pois.mahalle.notna())
        cnt.append(int(m.sum()))
    g['market_sayisi'] = cnt
    d = np.sqrt((g.cx.values[:,None]-pois.x.values[None,:])**2 + (g.cy.values[:,None]-pois.y.values[None,:])**2)
    g['en_yakin_m'] = d.min(1).round(1)
    return g

grid = cell_features(build_grid(CELL))
grid.insert(0, 'hucre_id', [f'H{i+1:02d}' for i in range(len(grid))])
print(f'{CELL} m ızgara: {len(grid)} hücre')
print(grid[['market_sayisi','en_yakin_m']].describe().round(1).to_string())

def run_kmeans(df, kmax=6, seed=SEED):
    X = StandardScaler().fit_transform(df[['market_sayisi','en_yakin_m']].values)
    res = []
    for k in range(2, min(kmax, len(df)-1)+1):
        km = KMeans(n_clusters=k, n_init=50, random_state=seed).fit(X)
        if len(set(km.labels_)) > 1:
            res.append((k, silhouette_score(X, km.labels_), km))
    return X, res

X, res = run_kmeans(grid)
sil = pd.DataFrame([(k, s) for k,s,_ in res], columns=['k','silhouette'])
print(sil.round(3).to_string(index=False))
smax = max(s for _, s, _ in res)
best_k, best_s, best_km = min([t for t in res if t[1] >= smax - 0.02], key=lambda t: t[0])
print(f'\nEn yüksek silhouette = {smax:.3f}; sadelik kuralıyla seçilen k = {best_k} (silhouette = {best_s:.3f})')

ref = best_km.labels_
aris = []
for s in range(0, 30):
    lab = KMeans(n_clusters=best_k, n_init=1, random_state=s).fit(X).labels_
    aris.append(adjusted_rand_score(ref, lab))
print(f'30 farklı tohum, n_init=1: ARI ortalama={np.mean(aris):.3f}, en düşük={np.min(aris):.3f}')

# Küme adlandırma: kümeler ortalama market sayısına göre (arz yoğunluğu) sıralanır
grid['kume_ham'] = best_km.labels_
prof = grid.groupby('kume_ham')[['market_sayisi','en_yakin_m']].mean()
order = prof.sort_values(['market_sayisi','en_yakin_m'], ascending=[False, True]).index.tolist()
remap = {old:i+1 for i,old in enumerate(order)}
grid['kume'] = grid.kume_ham.map(remap)
profile = grid.groupby('kume').agg(hucre=('hucre_id','count'), ort_market=('market_sayisi','mean'),
                                  ort_en_yakin_m=('en_yakin_m','mean'), toplam_market=('market_sayisi','sum')).round(2)
print(profile.to_string())

cols = ['hucre_id','mahalle','market_sayisi','en_yakin_m','kume','frac_in','x0','y0','size','cx','cy']
grid[cols].to_csv(OUT+'hucre_sonuclari_250m.csv', index=False, encoding='utf-8')
pois.to_csv(OUT+'market_poi_utm36n.csv', index=False, encoding='utf-8')

feats = []
for _, r in grid.iterrows():
    x0,y0,s = r.x0, r.y0, r['size']
    ring = [[x0,y0],[x0+s,y0],[x0+s,y0+s],[x0,y0+s],[x0,y0]]
    feats.append({'type':'Feature','properties':{k:(float(r[k]) if isinstance(r[k],(np.floating,float)) else (int(r[k]) if isinstance(r[k],(np.integer,int)) else r[k])) for k in ['hucre_id','mahalle','market_sayisi','en_yakin_m','kume']},
                  'geometry':{'type':'Polygon','coordinates':[ring]}})
json.dump({'type':'FeatureCollection','name':'hucreler_250m',
           'crs':{'type':'name','properties':{'name':'urn:ogc:def:crs:EPSG::32636'}},'features':feats},
          open(OUT+'hucreler_250m.geojson','w'), ensure_ascii=False)
print(grid[cols[:5]].to_string(index=False))

palette = {1:'#1b7837', 2:'#fdb863', 3:'#b2182b', 4:'#5e3c99', 5:'#2166ac', 6:'#878787'}
fig, ax = plt.subplots(figsize=(9,10))
for n,r in hoods.items():
    ax.add_patch(MplPoly(r, closed=True, fill=False, ec='black', lw=1.6, zorder=3))
    c = grid[grid.mahalle==n][['cx','cy']].median().values; ax.text(c[0], c[1], n.replace(' Mahallesi',''), ha='center', fontsize=10, weight='bold', zorder=6,
                           bbox=dict(fc='white', ec='none', alpha=.7, pad=1))
for _, r in grid.iterrows():
    ax.add_patch(MplPoly([[r.x0,r.y0],[r.x0+r['size'],r.y0],[r.x0+r['size'],r.y0+r['size']],[r.x0,r.y0+r['size']]],
                         closed=True, fc=palette[int(r.kume)], ec='white', lw=.8, alpha=.75, zorder=2))
inside = pois[pois.mahalle.notna()]
ax.scatter(inside.x, inside.y, s=32, c='black', marker='o', zorder=5, label='Market POI (OSM)')
allr = np.vstack(list(hoods.values())); pad=150
ax.set_xlim(allr[:,0].min()-pad, allr[:,0].max()+pad); ax.set_ylim(allr[:,1].min()-pad, allr[:,1].max()+pad)
ax.set_aspect('equal'); ax.ticklabel_format(useOffset=False, style='plain'); ax.set_xlabel('Doğu (m) — EPSG:32636'); ax.set_ylabel('Kuzey (m) — EPSG:32636')
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
h = [Patch(fc=palette[k], alpha=.75, label=f'Küme {k}: ort. {profile.loc[k,"ort_market"]:.1f} market, en yakın {profile.loc[k,"ort_en_yakin_m"]:.0f} m (n={profile.loc[k,"hucre"]})') for k in profile.index]
h.append(Line2D([],[],marker='o',ls='',color='black',label='Market POI (OSM)'))
ax.legend(handles=h, loc='upper center', bbox_to_anchor=(0.5,-0.10), ncol=1, fontsize=8, title='Hizmet arzı kümeleri (K-means, k=%d)'%best_k, framealpha=.95)
ax.set_title('Balkiraz, Demirlibahçe ve Şafaktepe: 250 m ızgarada market arzı kümeleri\n(Nüfus talebini temsil etmez)', fontsize=11)
# ölçek çubuğu ve kuzey oku
bx, by = allr[:,0].min()-pad+60, allr[:,1].min()-pad+60
ax.plot([bx,bx+500],[by,by], 'k-', lw=4); ax.text(bx+250, by+25, '500 m', ha='center', fontsize=9)
ax.annotate('K', xy=(allr[:,0].max()+pad-80, allr[:,1].max()+pad-60), xytext=(allr[:,0].max()+pad-80, allr[:,1].max()+pad-260),
            arrowprops=dict(arrowstyle='-|>', color='k'), ha='center', fontsize=11, weight='bold')
fig.text(0.01, 0.005, 'Veri: © OpenStreetMap contributors (ODbL), QuickOSM, 11.12.2026 · Sınırlar: OSM admin_level=8 · CRS: EPSG:32636', fontsize=7)
fig.tight_layout(rect=(0,0.02,1,1))
fig.savefig(OUT+'sonuc_haritasi_250m.png', dpi=200)
plt.show()

g1 = cell_features(build_grid(1000, min_frac=0.05))
print('1 km ızgara (hücrenin ≥%5\'i alan içinde):', len(g1), 'hücre')
print(g1[['mahalle','frac_in','market_sayisi','en_yakin_m']].round(2).to_string(index=False))
X1, res1 = run_kmeans(g1)
print('\nK-means çalıştırılabilir k değerleri:', [(k, round(s,3)) for k,s,_ in res1] or 'yok (hücre sayısı çok az)')

rows = []
for c in (200, 250, 300, 400):
    gg = cell_features(build_grid(c))
    Xc, rc = run_kmeans(gg)
    if rc:
        k, s, km = max(rc, key=lambda t: t[1])
        rows.append((c, len(gg), k, round(s,3)))
print(pd.DataFrame(rows, columns=['hücre_m','hücre_sayısı','en_iyi_k','silhouette']).to_string(index=False))

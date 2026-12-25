# Süpermarketlerin mahalle içi mekânsal dağılımı: Ankara, Mamak

AI-Enhanced Geographic Information Systems dersi, bireysel dönem projesi (Ankara Bilim Üniversitesi).
Hazırlayan: Bengü Ertaş, 230303014.

Üç komşu mahallede (Balkiraz, Demirlibahçe, Şafaktepe) OpenStreetMap'te kayıtlı market noktaları 250 m × 250 m hücrelere bölünür.
Her hücre için **market sayısı** ve **en yakın markete Öklid uzaklığı** hesaplanır, iki özellik standartlaştırılır ve **K-means** (k = 4) ile kümelenir.
Kümeler yalnızca market *arzının* örüntüsünü gösterir, nüfus talebini temsil etmez.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `analiz.py` | Tüm analiz: UTM 36N dönüşümü, ızgara, özellikler, K-means, silhouette, ARI kararlılığı, hücre boyu duyarlılığı, 1 km ızgara |
| `mamak_market_kmeans.ipynb` | Aynı analizin çalıştırılmış not defteri (çıktılar kayıtlı) |
| `Mahalleler.geojson`, `supermarket_nokta.geojson`, `supermarket_poligon.geojson`, `convenience.geojson` | Girdi verisi: OSM'den alınan katmanlar (EPSG:4326) |
| `hucre_sonuclari_250m.csv`, `hucreler_250m.geojson`, `market_poi_utm36n.csv`, `sonuc_haritasi_250m.png` | Analiz çıktıları |
| `requirements.txt` | Python bağımlılıkları |

## Çalıştırma

```bash
pip install -r requirements.txt
python analiz.py
```

Betik, girdi dosyalarını kendi klasöründen okur ve çıktıları aynı klasöre yazar (var olan çıktıların üzerine yazar). Rastgelelik tohumu sabittir (`SEED = 42`), aynı veriyle aynı sonuç çıkar.
Not defterindeki `DATA` ve `OUT` yolları yazıldığı ortama aittir, çalıştırmak için `''` (aynı klasör) olarak değiştirilmelidir.

Koordinat dönüşümü (EPSG:4326 → EPSG:32636) `pyproj` kullanılmadan, enine Mercator seri formülüyle elle yazılmıştır ve Kızılay noktasıyla sınanmıştır.

## Veri ve lisans

- Veri: © OpenStreetMap contributors, [ODbL 1.0](https://www.openstreetmap.org/copyright). Çekim: QGIS 3.44 + QuickOSM, 11.12.2026.
- OSM gönüllü katkıya dayanır, market tamlığı ölçülmemiştir. Ayrıntılar raporun sınırlılıklar bölümündedir.
- Kod için lisans, depo sahibi tarafından seçilmelidir (bu dosyada belirtilmemiştir).

## Üretken yapay zekâ beyanı

Kod ve metin taslakları Claude (Anthropic) yardımıyla hazırlanmıştır. Kod çalıştırılmış, raporlanan sayılar çıktılardan alınmıştır.

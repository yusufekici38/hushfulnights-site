# hushfulnights.com — site kaynağı

Hushful Nights'ın köprü sitesi. Amazon Associates incelemesi için kayıtlı "Site" ve Pinterest pinlerinin hedefi olacak. Python ile üretilen statik bir site: içerik Markdown + front matter, şablonlar Jinja2, tek ayar dosyası `site.yaml`. Çıktı `dist/` klasöründe ve GitHub Pages'e hazır (CNAME, .nojekyll, 404.html dahil).

Site içeriği İngilizce (ABD kitlesi), bu not Türkçe.

## Klasörler

| Yol | Ne var |
|---|---|
| `site.yaml` | **Tek ayar dosyası**: alan adı, Amazon tracking ID, ifşa metinleri, iletişim e-postası, sosyal linkler, kategoriler, ana sayfa sıralaması |
| `content/guides/*.md` | 13 rehber (front matter + Markdown) |
| `content/pages/*.md` | About, Affiliate Disclosure, Privacy, Terms, Contact |
| `data/products.yaml` | Sitede gösterilen ürünler: ASIN, ad, tür, ikon ve `facts` (üreticinin kendi sayfasından doğrulanmış kısa bilgiler, kimlikli). Fiyat/yıldız/yorum alanı **yok**. Kart metinleri burada değil, her rehberin kendi front matter'ında |
| `data/videos.yaml` | Hushful videoları: YouTube ID, yayın saati, poster görseli |
| `data/images.json` | `media.py`'nin ürettiği görsel listesi (elle düzenlenmez) |
| `templates/` | Jinja2 şablonları (`base`, `home`, `guide`, `guides`, `category`, `watch`, `page`, `404`, `partials`) |
| `assets/` | CSS, JS, fontlar, görseller, rehberlerin ana pin görselleri (`assets/pins/<slug>.jpg`), hero videosu, favicon seti |
| `pins/` | **Pinterest'e elle yüklenecek tüm pin varyantları** (dist dışında). Rehber başına 3, Valentine's için 4 (`pins/valentines/`). Her klasördeki `-a` varyantı aynı zamanda rehberin kendi pin görseli |
| `media/src/stock/` | Pexels stok fotoğraflarının orijinalleri. Kaynak ve lisans: `media/CREDITS.md` |
| `tools/build.py` | Siteyi `dist/`'e üretir |
| `tools/check.py` | QA: kırık link/görsel, affiliate link kuralları, yasak ifadeler, başlık sırası, JSON-LD |
| `tools/media.py` | Kendi görüntülerimizden ve stok fotoğraflardan 16:9 kareler, AVIF/WebP/JPG, Pinterest varyantları, hero döngüsü, faviconlar (ffmpeg gerekir) |
| `tools/fonts.py` | Fraunces + Inter fontlarını alt kümeleyip woff2 üretir (OFL lisansları `assets/fonts/` içinde) |
| `.github/workflows/pages.yml` | GitHub Actions: her push'ta ve 6 saatte bir build + check + Pages'e yayın |
| `qa/` | QA ekran görüntüleri ve Lighthouse raporları |

## Kurulum ve build

Proje kendi sanal ortamını kullanıyor (`.venv`, global Python'a dokunulmadı):

```powershell
cd "C:\Users\yusuf\OneDrive\Masaüstü\ek işler\hushfulnights_site"
.venv\Scripts\python.exe tools\build.py      # dist/ üretir
.venv\Scripts\python.exe tools\check.py      # QA; "OK" yazmalı
```

`.venv` yoksa: `python -m venv .venv --system-site-packages` ve ardından `python -m pip --python .venv\Scripts\python.exe install -r requirements.txt`.

Yerelde bakmak için: `python -m http.server 8000 -d dist --bind 127.0.0.1` ve tarayıcıda `http://127.0.0.1:8000/`.

İleri tarihli bir durumu görmek için (örneğin tüm prömiyerler bitmiş gibi): `tools\build.py --as-of 2027-01-13T00:00:00+03:00`.

## Tracking ID'yi değiştirme

Bütün Amazon linkleri `site.yaml` içindeki **tek bir satırdan** üretiliyor:

```yaml
amazon_tag: hushfulnights-20
```

Associates Central'da siteye özel bir tracking ID (örneğin `hushfulsite-20`) açınca sadece bu satırı değiştirip build alın. Linkler her zaman şu biçimde: `https://www.amazon.com/dp/<ASIN>?tag=<amazon_tag>`, `rel="sponsored nofollow noopener"`, yeni sekmede, kısaltıcı ve yönlendirme yok. `check.py` her linkin bu kalıba uyduğunu ve yanında "(paid link)" yazdığını doğrular.

## Yeni rehber ekleme

1. `content/guides/<slug>.md` oluşturun. Dosya adı = slug. En hızlı yol mevcut bir rehberi kopyalamak.
2. Front matter alanları:

```yaml
title: "Başlık (Title Case)"
short_title: Kısa başlık (kartlar, breadcrumb)
seo_title: "İsteğe bağlı, 60 karakterden kısa <title>"
slug: dosya-adi
description: "140–160 karakter meta açıklama"
dek: "Başlığın altındaki 1–2 cümle"
category: sleep-atmosphere | cozy-home | bedtime-reading | night-journeys | gifts
also_in: [başka-kategori]            # isteğe bağlı
date: 2027-01-10
updated: 2027-01-10
hero: train-wide                     # data/images.json'daki bir anahtar
hero_alt: "Görselin dürüst tarifi"
video: cabin-10h                     # data/videos.yaml anahtarı
video_fallback: fireplace-10h        # ana video henüz yayında değilse
video_note: "Videonun üstündeki tek cümle"
products: [mask, earplugs, throw]    # 3–7 ürün, data/products.yaml anahtarları (compact: true ile en çok 12)
compact: true                        # isteğe bağlı, uzun hediye rehberleri: kartta ayrıntılar katlanır, mobilde listeler sıkışır
cards:                               # HER ürün için, bu rehbere özel kart metni (zorunlu)
  mask:
    pick: "Kısa liste etiketi (kime/ne için)"
    why: "Why it's here: 1 cümle, bu rehberin bağlamında"
    facts: [cups, nose]              # products.yaml > facts kimliklerinden en çok 3
    good_for: [2–3 etiket]
    consider: "Worth knowing: tek uyarı cümlesi; 'below/above' gibi sıraya bağlı ifade yok"
    summary: "Rehber sonundaki 'Everything in this guide' satırı"
pin_title: "≤ 50 karakter, aranan ifade + mümkünse sayı"
pin_subtitle: "≤ 60 karakter"
pin_description: "≤ 480 karakter ... (Guide contains paid links.)"
pin_cta: "Pinterest kutusundaki rehbere özel cümle"
pin_folder: valentines               # isteğe bağlı, pins/ altındaki klasör adı (yoksa slug)
pin_accent: rose                     # isteğe bağlı, rose | (varsayılan amber)
pins:                                # ilki rehberin ana pin görseli
  - layout: panel-dark               # panel-dark | panel-light | top-light | full
    image: "stock:pexels-123.jpg@0.5,0.6"   # stock:DOSYA | frame:fire|train|cabin|bus|flight | kare:trenV_a.jpg | stack; @odak-x,odak-y[,zoom]
    title: "Başlık, iki kelimeyi~birbirine bağlamak için ~"
    subtitle: "Alt başlık"
keywords: [5 ifade]
faq:
  - q: "Soru?"
    a: "2–4 cümlelik düz metin cevap."
related: [slug1, slug2, slug3]
```

3. Gövde (Markdown) içinde kullanılabilen kısa kodlar:

| Yazım | Sonuç |
|---|---|
| `## Başlık` | Bölüm (içindekiler tablosuna girer). H1 yazmayın |
| `[[shortlist]]` | "The short list" kutusu (girişten sonra, bir kez) |
| `[[product mask]]` | Ürün kartı; `products` listesindeki her ürün tam bir kez. Kart metni front matter'daki `cards.mask`'tan gelir |
| `[[video]]` | Hushful video önizlemesi (bir kez; tıklanınca youtube-nocookie yüklenir) |
| `:::pull` … `:::` | Büyük alıntı (bir tane) |
| `:::tip` … `:::` | İpucu kutusu |
| `[metin](amazon:mask)` | Metin içi Amazon linki; "(paid link)" otomatik eklenir |
| `[metin](guide:slug)` | Başka rehbere link |
| `[metin](watch:cabin-10h)` | Watch sayfasındaki videoya link |

4. Görsel: kendi render'ımızdan yeni bir kare için `tools/media.py` > `STILLS`; stok fotoğraf için `STOCK_STILLS` + `CREDITS` (bkz. `media/CREDITS.md`). Pinler rehberin `pins:` listesinden üretilir. Sonra `.venv\Scripts\python.exe tools\media.py stills pins`.
5. `[[shortlist]]` ilk kısa paragraftan hemen sonra gelsin (≤ 50 kelime). Mobilde ilk Amazon linki ~1,5 ekran içinde kalmalı; kısa listeden sonra "In this guide" açılır menüsü otomatik eklenir.
6. Ana sayfadaki sırası için `site.yaml` > `featured` listesine slug'ı ekleyin (ilk sıradaki büyük kart olur).
7. `tools\build.py` + `tools\check.py` çalıştırın. `check.py` "OK" demeden yayınlamayın. `build.py`, aynı ürünün iki rehberde aynı kart metnini (pick, why, consider, good_for) kullanmasını hata sayar.

### Yazım kuralları (Amazon + FTC)

- Fiyat, "$", "under $X", "cheap/budget/deal" yok. Yıldız, puan, yorum sayısı, "best seller", "#1" yok.
- "I use / we tested / my favorite" gibi kullanım iddiası yok. Ürünleri denemedik; araştırılmış rehberlik yazıyoruz. Ürünler alınıp gerçekten kullanıldıktan sonra bu, açıkça ve süresiyle birlikte yazılabilir.
- Sağlık iddiası yok (insomnia, anxiety, cure, treat, melatonin, "deep sleep" vb.). Sadece konfor, ışık, ses, sıcaklık, atmosfer.
- Ürün görseli ve Amazon görseli yok; kartlar kendi çizdiğimiz SVG ikonlarla. Stok fotoğraf yalnız oda/ortam için (Pexels, `media/CREDITS.md`).
- Ürün bilgisi (`facts`) yalnız üreticinin kendi sayfasında doğrulanabilen şeyler; doğrulanamayan sayı yazılmaz (ör. MZOO ve MUSICOZY'nin resmi sitesi yok, onlarda yalnız ürün adından çıkan genel tarifler var).
- `check.py` bu kelimelerin çoğunu otomatik yakalar ama bağlamı siz de okuyun.

## SEO ve arama motorları

- `<title>`: rehberde `seo_title` (yoksa `title`). Marka (" | Hushful Nights") yalnız toplam ≤ 60 karakterse eklenir. Kategori sayfaları için `site.yaml > categories > seo_title / meta_description`, ana sayfa için `home_title`.
- Sitemap `<lastmod>` build gününe değil içeriğe bağlı: rehberde `updated` (ya da rehberin videosunun yayına girdiği gün), sayfalarda front matter `updated` (zorunlu). `updated`'ı yalnız gerçek içerik değişikliğinde ileri alın.
- JSON-LD: her sayfada Organization + WebSite; rehberlerde Article (saatli tarih), BreadcrumbList, FAQPage, varsa VideoObject. Product/Review/Rating işaretlemesi bilerek yok ve `check.py` eklenirse hata verir.
- IndexNow (Bing, Yandex vb.): anahtar `site.yaml > indexnow_key`, build bunu `/<anahtar>.txt` olarak yayınlar. GitHub Actions her deploy'dan sonra sitemap'te `lastmod`'u değişen URL'leri `tools/indexnow.py` ile bildirir. Hepsini bir kez göndermek için: Actions > "Build and deploy site" > Run workflow > "indexnow_all" işaretli. Google IndexNow kullanmaz; Google için Search Console'a sitemap gönderin.
- `check.py` ayrıca şunları denetler: self-canonical, og:url, yinelenen title/description, sitemap ↔ indekslenebilir sayfa eşleşmesi, JSON-LD `@id` referansları, Article alanları, robots.txt ve IndexNow anahtar dosyası. Kök dizindeki `google<kod>.html` doğrulama dosyaları sayfa sayılmaz.

## Ürün ekleme

`data/products.yaml` içine yeni bir anahtar ekleyin: `asin`, `name`, `type`, `icon` (mask, earplugs, fan, sunrise, blanket, throw, saltlamp, diffuser, necklight, candles, sleepphones, book, popcorn, cards, journal, robe, pillow, readingpillow, tray, carafe, mug, neckpillow, smores, heatedthrow, heatedpad, wearable) ve `facts` (kimlik: metin; üreticinin sayfasında doğrulanmış, "the maker lists…" diliyle). Kart metinleri (`pick`, `why`, `good_for`, `consider`) ürünün geçtiği her rehberde ayrı yazılır. Kitaplar için `format: Paperback/Hardcover`. Yeni ikon gerekirse `tools/icons.py` içindeki `ART` sözlüğüne 64×64 çizgi çizimi ekleyin.

## Videolar ve prömiyerler

`data/videos.yaml` içinde her videonun `id` ve `publish_at` alanı var. Kural:

- `id` boşsa video Watch sayfasında "Premieres <tarih>" kartı olarak görünür, rehberlerde `video_fallback` kullanılır.
- `id` var ama yayın saati gelmediyse rehber yine `video_fallback`'i gösterir; Watch sayfasında önizleme "Premieres …" rozetiyle durur ve saat gelince tarayıcıda kendiliğinden oynatılabilir hâle gelir.
- Yayın saati geçince yeniden build alındığında video rehberlere geçer ve VideoObject yapılandırılmış verisi eklenir. GitHub Actions iş akışı bunu 6 saatte bir kendisi yapar.

**Yapılacak:** Otobüs (29.12) ve uçak (05.01) videoları yüklenince ID'lerini `bus-10h` ve `flight-10h` satırlarına yazın. Kulübe, otobüs ve uçak POV'leri için de yeni kayıt ekleyebilirsiniz (örnek: `train-pov-1h`).

## Yayına alma (GitHub Pages + Turhost DNS)

Ben yayına almadım ve DNS'e dokunmadım. Adımlar:

1. **Kodu repoya gönderin** (`yusufekici38/hushfulnights-site`, şu an boş):
   ```powershell
   cd "C:\Users\yusuf\OneDrive\Masaüstü\ek işler\hushfulnights_site"
   git init -b main
   git add .
   git commit -m "Hushful Nights site"
   git remote add origin https://github.com/yusufekici38/hushfulnights-site.git
   git push -u origin main
   ```
   `.venv`, `dist`, `media/build` ve `qa/lighthouse` `.gitignore` ile dışarıda kalır.
2. **GitHub > repo > Settings > Pages**: "Build and deployment > Source" = **GitHub Actions**. İlk push'ta `.github/workflows/pages.yml` siteyi kurar, `check.py`'yi çalıştırır ve yayınlar.
3. **Custom domain**: aynı sayfada `hushfulnights.com` yazın. Önerilen: GitHub hesap ayarlarında (Settings > Pages > "Add a domain") alan adını doğrulayın; GitHub bir TXT kaydı verir (`_github-pages-challenge-yusufekici38.hushfulnights.com`).
4. **Turhost DNS** (yalnızca hushfulnights.com; şirket alan adlarına dokunmayın):

   | Tür | Ad | Değer |
   |---|---|---|
   | A | @ | 185.199.108.153 |
   | A | @ | 185.199.109.153 |
   | A | @ | 185.199.110.153 |
   | A | @ | 185.199.111.153 |
   | AAAA | @ | 2606:50c0:8000::153 |
   | AAAA | @ | 2606:50c0:8001::153 |
   | AAAA | @ | 2606:50c0:8002::153 |
   | AAAA | @ | 2606:50c0:8003::153 |
   | CNAME | www | yusufekici38.github.io. |
   | TXT | _github-pages-challenge-yusufekici38 | (GitHub'ın verdiği kod) |

5. DNS oturunca (birkaç dakika ile 24 saat) Pages ayarında **Enforce HTTPS** kutusunu işaretleyin.
6. **E-posta**: sitede `contact@hushfulnights.com` yazıyor (`site.yaml` > `contact_email`). Turhost panelinden bu adresi kişisel adresinize yönlendirin; yoksa gelen mailler kaybolur.
7. **Amazon Associates**: Associates Central > Account Settings > "Edit Your Website and Mobile App List" bölümüne `https://hushfulnights.com` ekleyin. Signal Clips hesaplarını eklemeyin.
8. **Pinterest**: Pinterest'te alan adını sahiplenin (Settings > Claimed accounts > Websites). HTML etiketi yöntemini seçerseniz koddaki `content` değerini `site.yaml` içine `pinterest_domain_verify: "<kod>"` olarak ekleyip build alın. Rich Pins Open Graph etiketleriyle çalışır; site yayına girince Pinterest'in Rich Pins doğrulayıcısında bir rehber URL'si deneyin. Pinlerin hedef linki rehber URL'si, görseli `https://hushfulnights.com/assets/pins/<slug>.jpg` (1000×1500).

Actions kullanmak istemezseniz: `tools\build.py` sonrası `dist/` içeriğini repodaki `gh-pages` dalına koyup Pages kaynağını "Deploy from a branch > gh-pages / root" yapın.

## Medyayı yeniden üretme

```powershell
.venv\Scripts\python.exe tools\media.py            # hepsi (kareler, hero, pinler, ikonlar)
.venv\Scripts\python.exe tools\media.py pins       # sadece Pinterest görselleri
.venv\Scripts\python.exe tools\fonts.py            # fontlar (nadiren)
```

Kaynaklar: `uyku_kanali/videolar/*` master videoları, `C:/Users/yusuf/clip_is/hushful_*` masterları ve `amazon_affiliate/kareler/` dikey kareleri. `media/build/` önbellektir; silinebilir, gerekince yeniden üretilir.

## Gizlilik ve teknik notlar

- Çerez, analitik, üçüncü taraf script veya font yok. CSP meta etiketi yalnızca kendi alan adımıza ve `youtube-nocookie.com` iframe'ine izin veriyor.
- CSS sayfaya gömülü (render'ı engelleyen istek yok); CSP'de SHA-256 hash'iyle izinli. CSS değişince hash'i build kendisi hesaplar.
- Hero videosu sayfa yüklendikten sonra başlar; "reduced motion" ve "data saver" açıksa hiç yüklenmez; durdur/oynat düğmesi var. Telefonda dikey, küçük bir döngü yüklenir.
- Toplam JS yaklaşık 3 KB, framework yok.

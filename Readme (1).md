# Collatz Analiz Laboratuvarı (`collatz_analiz.py`)

Collatz ($3n + 1$) varsayımını yalnızca temel adımlarla değil; **2-adik sıkıştırma**, **döngü denklemi taraması**, **tersine desen inşası** ve **modüler kuyruk takibi** yöntemleriyle incelemek için hazırlanmış, harici kütüphane gerektirmeyen bir Python aracı.

## Özellikler

Program menü üzerinden 6 farklı analiz modu sunar:

1. **Döngü Denklemi Taraması (`dongu_tara`):**
   $n_0(2^S - 3^k) = \sum_{i=0}^{k-1} 3^{k-1-i} 2^{A_i}$ döngü denklemini **Ortada Buluşma (Meet-in-the-Middle)** algoritması ve **Mod 3** filtresi ile tarar.
2. **Kendi Sayını Dene (`sayi_dene`):**
   AST tabanlı güvenli ifade çözücüsü ile çok büyük sayıları test eder. Desteklenen operatörler (`+`, `-`, `*`, `//`, `**`, `^`) ve fonksiyonlar:
   - `tet(a, b)` — Tetrasyon ($a \uparrow\uparrow b$)
   - `ack(m, n)` — Ackermann fonksiyonu
   - `fib(n)` — Hızlı ikiye katlama ile $n$. Fibonacci sayısı
   - `binom(n, k)` — Binom katsayısı $\binom{n}{k}$
   - `fakt(n)` ve `cfakt(n)` — Faktöriyel ($n!$) ve çift faktöriyel ($n!!$)
3. **Desenden Sayı Üret (`desen_modu`):**
   İstediğin `(k, m)` adım çiftlerini sırayla vererek, Collatz yörüngesinin başında birebir o deseni izleyen sayıyı 2-adik kongrüanslarla üretir.
4. **Ortalama Kayma Deneyi (`kayma_deneyi`):**
   Rastgele büyük sayılar üzerinde ortalama $k$, $m$, $k=1$ oranı ve tur başına beklenen bit kaymasını ($2\log_2 3 - 4 \approx -0.830$ bit/tur) ölçerek standart sapma analizi yapar.
5. **Kule ve Kuyruk Penceresi (`kule_kuyruk_modu`):**
   Belleğe sığmayan dev üs kulelerinin (ör. $10^{10^{8900}}$) tek kısmını $\pmod{2^W}$ penceresi üzerinden takip eder ve her turda kaybedilen $k+m$ bit hassasiyetini izler.
6. **Aday Avcısı (`aday_avcisi_modu`):**
   İlk $T$ tur boyunca $m=1$ tırmanma deseni zorlayıp rastgele kuyruklar dener; **zirve oranı** (`zirve_bit / bas_bit`) ve **adım yoğunluğu** (`adim / bas_bit`) en yüksek adayları puanlayıp sıralar.

Bir sayı belirlenen `TUR_LIMITI` içinde $1$'e inmezse otomatik olarak **Aday İncelemesi (`aday_incele`)** devreye girer ve Brent döngü yakalama algoritması kullanan bağımsız sade Collatz doğrulayıcısı ile kontrol yapar.

## Kurulum ve Çalıştırma

Harici bir paket kurulumu gerekmez; yalnızca standart Python kütüphanelerini kullanır. Çok büyük sayılar için Python 3.11+ önerilir.

**Menüyü açmak için:**

```bash
python3 collatz_analiz.py
```

**Komut satırından doğrudan tek bir ifade test etmek için:**

```bash
python3 collatz_analiz.py "tet(3,3)"
```

## Yapılandırma Sabitleri

Dosyanın başındaki sabitleri ihtiyacına göre düzenleyebilirsin:

| Sabit | Varsayılan | Açıklama |
| :--- | :--- | :--- |
| `TUR_LIMITI` | `100_000` | Bir sayının "aday" sayılması için minimum tur sınırı |
| `MAKS_SAYI_BIT` | `10_000_000` | İfade çözücüde izin verilen en yüksek bit boyutu |
| `MAKS_DESEN_KM` | `3000` | Desen modunda `k` ve `m` için üst sınır |
| `MAKS_DESEN_TUR` | `500` | Desen ve aday avcısı modlarında maksimum tırmanma turu |
| `VARSAYILAN_PENCERE_BIT` | `4096` | Mod $2^W$ kule penceresi için varsayılan bit genişliği |

## Matematiksel Notlar

* **Sıkıştırılmış Adım:** Tek bir $n$ sayısı için $n + 1 = 2^k \cdot a$ ($a$ tek) ayrıştırması yapıldığında $k$ adet $(3n+1)/2$ adımı tek seferde $3^k a - 1$ değerine indirgenir; ardından gelen $2^m$ çarpanları atılır.
* **Hassasiyet Sınırı:** Kule penceresi modunda başlangıçtaki $W$ bitlik pencereden her turda $k + m$ bit tüketilir; bu nedenle pencere ortalama $W / 4$ tur boyunca gerçek sayıyla birebir uyumlu kalır.

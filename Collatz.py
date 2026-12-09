
import ast
import math
import operator
import random
import re
import statistics
import sys
import time
from collections import defaultdict
from itertools import combinations

# Cok uzun sayilari yazdirirken/okurken Python'un 4300 basamak sinirini kaldir
try:
    sys.set_int_max_str_digits(0)
except AttributeError:
    pass

TUR_LIMITI = 100_000      # bu kadar turda 1'e inmezse "ADAY" sayilir
                          # (sayi buyudukce kod bunu kendisi artirir: en az 3 x bit sayisi)

# --- BUYUK SAYI AYARLARI: cok buyuk sayilar icin bunlari arttir ---
MAKS_SAYI_BIT = 10_000_000   # yazdigin ifadenin en fazla kac bit olabilecegi
MAKS_DESEN_KM = 3000         # desen modunda k ve m'nin ust siniri
MAKS_DESEN_TUR = 500         # desen modunda en fazla kac tur
VARSAYILAN_PENCERE_BIT = 4096


# ======================================================================
# 1) COLLATZ ANALIZI (sikistirilmis: n+1 = 2^k * a)
# ======================================================================
def analiz(n, tur_limiti=TUR_LIMITI, goster=0, iz=None):
    if n <= 0:
        raise ValueError("n pozitif bir tam sayi olmali")
    n >>= (n & -n).bit_length() - 1        # cift ise ikiye bol, tek kisim kalsin
    bas_bit = n.bit_length()
    tur = adim = 0
    zirve_bit = bas_bit

    while n > 1:
        if tur >= tur_limiti:
            return {"indi": False, "tur": tur, "adim": adim,
                    "bas_bit": bas_bit, "zirve_bit": zirve_bit}
        tur += 1
        g = n + 1
        k = (g & -g).bit_length() - 1
        x = (g >> k) * 3 ** k - 1
        zirve_bit = max(zirve_bit, x.bit_length() + 1)
        m = (x & -x).bit_length() - 1
        n = x >> m
        adim += 2 * k + m
        if iz is not None:
            iz.append(n.bit_length())
        if tur <= goster:
            print(f"   tur {tur:3d}: k={k:3d}, m={m:3d} -> {n.bit_length()} bit")

    return {"indi": True, "tur": tur, "adim": adim,
            "bas_bit": bas_bit, "zirve_bit": zirve_bit}


# ======================================================================
# 2) DONGU DENKLEMI TARAMASI (Meet-in-the-Middle + Mod 3 Filtresi)
# ======================================================================
def _dongu_dogrula(n0, k):
    n = n0
    elemanlar = [n0]
    for _ in range(k):
        n = 3 * n + 1
        while n % 2 == 0:
            n //= 2
        elemanlar.append(n)
    return n == n0, elemanlar


def _dongu_mitm_tara_s(k, S, us3, payda, bulunan):
    """Ortada bulusma (Meet-in-the-Middle) ile k-1 elemani iki yariya boler.
    A_{mid} degerini sabitleyip sol ve sag toplamlari mod payda uzerinden eslestirir."""
    kontrol = 0
    if k <= 3:
        for secim in combinations(range(1, S), k - 1):
            kontrol += 1
            pay = us3[0]
            for i, A in enumerate(secim, start=1):
                pay += us3[i] << A
            if pay % payda == 0:
                n0 = pay // payda
                if n0 % 2 == 1 and n0 % 3 != 0:
                    tamam, elemanlar = _dongu_dogrula(n0, k)
                    if tamam:
                        bulunan.setdefault(min(elemanlar), (k, S, elemanlar))
        return kontrol

    mid_idx = (k - 1) // 2          # A_{mid_idx} orta eleman (1-tabanli: 1 <= mid_idx <= k-1)
    sol_adet = mid_idx - 1          # {1..p-1} icinden secilecek
    sag_adet = (k - 1) - mid_idx    # {p+1..S-1} icinden secilecek

    for p in range(mid_idx, S - sag_adet):
        sol_harita = defaultdict(list)
        sabit_sol = us3[0] + (us3[mid_idx] << p)
        for sol_sec in combinations(range(1, p), sol_adet):
            kontrol += 1
            pay_sol = sabit_sol
            for i, A in enumerate(sol_sec, start=1):
                pay_sol += us3[i] << A
            sol_harita[pay_sol % payda].append(pay_sol)

        for sag_sec in combinations(range(p + 1, S), sag_adet):
            kontrol += 1
            pay_sag = 0
            for j, A in enumerate(sag_sec, start=mid_idx + 1):
                pay_sag += us3[j] << A
            hedef = (-pay_sag) % payda
            if hedef in sol_harita:
                for pay_sol in sol_harita[hedef]:
                    n0 = (pay_sol + pay_sag) // payda
                    if n0 % 2 == 1 and n0 % 3 != 0:
                        tamam, elemanlar = _dongu_dogrula(n0, k)
                        if tamam:
                            bulunan.setdefault(min(elemanlar), (k, S, elemanlar))
    return kontrol


def dongu_tara(k_maks=18, fazla_s=2):
    bulunan = {}
    toplam_kontrol = 0
    t0 = time.perf_counter()
    print(f"Hizli dongu taramasi (Meet-in-the-Middle): k = 1..{k_maks} (S_min + {fazla_s})\n")

    for k in range(1, k_maks + 1):
        pow3_k = 3 ** k
        # 3^k hicbir zaman 2'nin kuvveti olmadigi icin bit_length() tam olarak ceil(k * log2(3)) verir
        s_min = pow3_k.bit_length()
        us3 = [3 ** (k - 1 - i) for i in range(k)]
        kontrol = 0
        for S in range(s_min, s_min + fazla_s + 1):
            payda = (1 << S) - pow3_k
            if payda <= 0:
                continue
            kontrol += _dongu_mitm_tara_s(k, S, us3, payda, bulunan)
        toplam_kontrol += kontrol
        oran = ((1 << s_min) - pow3_k) / pow3_k
        yakin_isaret = " *" if oran < 0.05 else ""
        print(f"k={k:2d}  S>={s_min:2d}  2^S/3^k-1 = {oran:.5f}{yakin_isaret:2s}  {kontrol:9d} alt-desen")

    print(f"\n{toplam_kontrol} alt-desen islendi, {time.perf_counter() - t0:.2f} saniye\n")
    print("=== BULUNAN DONGULER ===")
    for kucuk, (k, S, elemanlar) in sorted(bulunan.items()):
        if kucuk == 1:
            print(f"  en kucuk eleman 1  (k={k}, S={S})  -> bilinen 4-2-1 dongusu")
        else:
            print(f"  !!! YENI DONGU !!! en kucuk eleman {kucuk}  (k={k}, S={S})")
            print(f"      tek elemanlar: {elemanlar[:-1]}")
    if list(bulunan) == [1]:
        print("\nBu aralikta 4-2-1'den baska dongu yok.")


# ======================================================================
# 2b) ADAY INCELEME ARACLARI
# ======================================================================
def _sade_adim(x):
    return x // 2 if x % 2 == 0 else 3 * x + 1


def bagimsiz_dogrula(n, adim_limiti=2_000_000):
    guc = lam = 1
    kaplumbaga = n
    tavsan = _sade_adim(n)
    adim = 1
    while tavsan != 1 and tavsan != kaplumbaga and adim < adim_limiti:
        if guc == lam:
            kaplumbaga = tavsan
            guc *= 2
            lam = 0
        tavsan = _sade_adim(tavsan)
        lam += 1
        adim += 1
    if tavsan == 1:
        return ("indi", adim)
    if tavsan == kaplumbaga:
        elemanlar = [kaplumbaga]
        x = _sade_adim(kaplumbaga)
        while x != kaplumbaga and len(elemanlar) < 1000:
            elemanlar.append(x)
            x = _sade_adim(x)
        return ("dongu", lam, elemanlar)
    return ("limit", adim)


def bit_grafigi(iz, satir=14, genislik=36):
    if not iz:
        return
    n = len(iz)
    adet = min(satir, n)
    maks = max(iz)
    print("     Bit sayisinin gidisi (tur / bit):")
    for j in range(adet):
        idx = j * (n - 1) // max(adet - 1, 1)
        b = iz[idx]
        cubuk = "#" * max(1, round(b / maks * genislik))
        print(f"      {idx + 1:7d} | {cubuk} {b}")


def aday_incele(n, tur_limiti=TUR_LIMITI):
    print("  --- ADAY INCELEMESI ---")

    print(f"  1) Limit 10 kat artirilip ({tur_limiti * 10} tur) tekrar deneniyor...")
    iz = []
    s = analiz(n, tur_limiti=tur_limiti * 10, iz=iz)
    if s["indi"]:
        print(f"     -> 1'e indi ({s['tur']} tur, {s['adim']} adim).")
    else:
        print("     -> yine inmedi.")

    print("  2) Bagimsiz sade Collatz ile dogrulama (dongu tespitli)...")
    limit = s["adim"] + 5 if s["indi"] else max(2_000_000, s["adim"] + 1000)
    sade = bagimsiz_dogrula(n, adim_limiti=limit)
    if sade[0] == "indi":
        print(f"     -> sade kod da 1'e indi ({sade[1]} adim).")
    elif sade[0] == "dongu":
        print(f"     -> DONGU bulundu! Uzunluk {sade[1]}.")
    else:
        print(f"     -> {sade[1]} adimda 1'e inmedi (limit doldu).")

    print("  3) Gidis:")
    bit_grafigi(iz)

    print("  --- DEGERLENDIRME ---")
    if sade[0] == "dongu":
        el = sade[2]
        print("  !!! 1'den baska bir DONGU yakalandi. Dogruysa bu cok onemli bir sonuc.")
        print(f"  Dongu elemanlari (ilk 10): {el[:10]}")
        print("  Bu sayiyi bagimsiz bir kodla ve matematikcilerle mutlaka dogrulat.")
    elif s["indi"] and sade[0] == "indi":
        if s["adim"] == sade[1]:
            print("  Aday DEGIL. Sayi sadece yavas iniyormus; iki yontem de ayni adim sayisini verdi.")
        else:
            print(f"  TUTARSIZ: sikistirilmis kod {s['adim']}, sade kod {sade[1]} adim buldu. Kodda hata olabilir!")
    elif s["indi"] != (sade[0] == "indi"):
        print("  TUTARSIZ: iki yontem farkli sonuc verdi. Once kodda hata ara.")
    else:
        print("  Hala belirsiz: iki yontem de limitte kaldi. Grafikte bit sayisi dusuyorsa")
        print("  buyuk olasilikla sadece cok yavas iniyor; TUR_LIMITI'ni daha da arttir.")
    print()


# ======================================================================
# 2c) DESENDEN SAYI URETME: k ve m'yi sen sec
# ======================================================================
def _v2(x):
    return (x & -x).bit_length() - 1


def _sabit(c, d, v):
    e = _v2(d)
    if c != 0 and _v2(c) < e:
        if _v2(c) == v:
            return 0, 1
        raise ValueError("bu desen gerceklestirilemiyor")
    if v < e:
        raise ValueError("bu desen gerceklestirilemiyor")
    c1, d1 = c >> e, d >> e
    mod = 1 << (v - e + 1)
    t0 = ((1 << (v - e)) - c1) * pow(d1, -1, mod) % mod
    return t0, mod


def desen_tabani(desen):
    c0, d0 = 1, 2
    c, d = 1, 2
    for k, m in desen:
        t0, mod = _sabit(c + 1, d, k)
        c0, d0 = c0 + d0 * t0, d0 * mod
        c, d = c + d * t0, d * mod
        ca, da = (c + 1) >> k, d >> k
        cx, dx = 3 ** k * ca - 1, 3 ** k * da
        t0, mod = _sabit(cx, dx, m)
        c0, d0 = c0 + d0 * t0, d0 * mod
        cx, dx = cx + dx * t0, dx * mod
        c, d = cx >> m, dx >> m
    return c0, d0


def desenden_sayi(desen, ekstra_bit=0):
    c0, d0 = desen_tabani(desen)
    t = random.getrandbits(ekstra_bit) if ekstra_bit > 0 else 0
    return c0 + d0 * t


def km_listesi(n, adet):
    sonuc = []
    n >>= (n & -n).bit_length() - 1
    while n > 1 and len(sonuc) < adet:
        g = n + 1
        k = (g & -g).bit_length() - 1
        x = (g >> k) * 3 ** k - 1
        m = (x & -x).bit_length() - 1
        n = x >> m
        sonuc.append((k, m))
    return sonuc


def desen_modu():
    print("\n--- DESENDEN SAYI URET (k ve m'yi sen sec) ---")
    print("Her tur icin (k, m) ciftleri gir. Ornek: 1,2 3,1 2,4  (veya 1:2 3:1)")
    print(f"Sinirlar: 1 <= k, m <= {MAKS_DESEN_KM}, en fazla {MAKS_DESEN_TUR} tur.\n")

    metin = input("Desen (k,m ciftleri, bos = iptal): ").strip()
    if not metin:
        print()
        return

    parcalar = re.findall(r"(\d+)\s*[,:/]\s*(\d+)", metin)
    if not parcalar:
        print("  Desen anlasilmadi. Ornek format: 1,2 3,1 2,4\n")
        return

    desen = [(int(k), int(m)) for k, m in parcalar]
    if len(desen) > MAKS_DESEN_TUR:
        print(f"  En fazla {MAKS_DESEN_TUR} tur girebilirsin (MAKS_DESEN_TUR).\n")
        return

    for idx, (k, m) in enumerate(desen, start=1):
        if not (1 <= k <= MAKS_DESEN_KM and 1 <= m <= MAKS_DESEN_KM):
            print(f"  {idx}. tur ({k}, {m}) sinir disi: 1..{MAKS_DESEN_KM} araliginda olmali.\n")
            return

    ekstra_bit = sayi_oku("Ekstra rastgele ust bit (bos = 0): ", 0, alt=0)

    try:
        n = desenden_sayi(desen, ekstra_bit=ekstra_bit)
    except ValueError as e:
        print(f"  Uretilemedi: {e}.\n")
        return

    bit = n.bit_length()
    print(f"\n  Uretilen sayi: {bit} bit (~{int(bit * 0.30103) + 1} basamak)")
    if bit <= 512:
        print(f"  Deger: {n}")
    else:
        s_n = str(n)
        print(f"  Deger (bas/son): {s_n[:24]}...{s_n[-24:]}")

    gercek_km = km_listesi(n, len(desen))
    eslesti = gercek_km == desen
    print(f"  Ilk {len(desen)} tur dogrulamasi: {'TAM ESLEME' if eslesti else f'FARKLI -> {gercek_km}'}")

    s = analiz(n, tur_limiti=max(TUR_LIMITI, 3 * bit + 1000), goster=min(len(desen) + 5, 20))
    if s["indi"]:
        print(f"  Collatz sonucu: 1'e indi ({s['tur']} tur, {s['adim']} adim, zirve {s['zirve_bit']} bit)\n")
    else:
        print(f"  !!! ADAY: {s['tur']} turda 1'e inmedi !!!\n")
        aday_incele(n)


# ======================================================================
# 3) KENDI SAYINI DENE
# ======================================================================
def _pow_guvenli(a, b):
    if b < 0 or (abs(a) > 1 and (b > MAKS_SAYI_BIT or math.log2(abs(a)) * b > MAKS_SAYI_BIT)):
        raise ValueError("us cok buyuk ya da negatif")
    return a ** b


def _tet(a, b):
    """tet(a,b) = a ↑↑ b = a^(a^(a^...)), b tane a. Ornek: tet(3,3) = 3^(3^3)"""
    if a < 1 or b < 1:
        raise ValueError("tet(a,b): a ve b en az 1 olmali")
    sonuc = a
    for _ in range(b - 1):
        if a == 1:
            break
        sonuc = _pow_guvenli(a, sonuc)
    return sonuc


def _ack(m, n):
    if m < 0 or n < 0:
        raise ValueError("ack(m,n): m ve n negatif olamaz")
    if m == 0:
        return n + 1
    if m == 1:
        return n + 2
    if m == 2:
        return 2 * n + 3
    if m == 3:
        return _pow_guvenli(2, n + 3) - 3
    if m == 4:
        return _tet(2, n + 3) - 3
    if m == 5 and n == 0:
        return 65533
    raise ValueError("ack(m,n) bu degerler icin cok buyuk")


def _fib(n):
    if n < 0 or n * 0.694 > MAKS_SAYI_BIT:
        raise ValueError("fib(n): n cok buyuk")

    def cift(k):
        if k == 0:
            return (0, 1)
        a, b = cift(k >> 1)
        c = a * (2 * b - a)
        d = a * a + b * b
        return (d, c + d) if k & 1 else (c, d)

    return cift(n)[0]


def _binom(n, k):
    if n < 0 or k < 0 or k > n:
        raise ValueError("binom(n,k): 0 <= k <= n olmali")
    bit = (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)) / math.log(2)
    if bit > MAKS_SAYI_BIT:
        raise ValueError("binom(n,k) cok buyuk")
    return math.comb(n, k)


def _fakt(n):
    if n < 0 or math.lgamma(n + 1) / math.log(2) > MAKS_SAYI_BIT:
        raise ValueError("fakt(n): n cok buyuk")
    return math.factorial(n)


def _cfakt(n):
    """Cift faktoriyel n!! = n * (n-2) * (n-4) * ..."""
    if n < 0 or math.lgamma(n + 1) / math.log(2) > MAKS_SAYI_BIT:
        raise ValueError("cfakt(n): n cok buyuk")
    return math.prod(range(n, 0, -2))


FONKSIYONLAR = {"tet": _tet, "ack": _ack, "fib": _fib,
                "binom": _binom, "fakt": _fakt, "cfakt": _cfakt}


_IZIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
         ast.FloorDiv: operator.floordiv, ast.Pow: _pow_guvenli}


def degerlendir(ifade):
    ifade = ifade.replace("^", "**").replace(" ", "").replace("_", "")

    def ev(d):
        if isinstance(d, ast.Expression):
            return ev(d.body)
        if isinstance(d, ast.Constant) and type(d.value) is int:
            return d.value
        if isinstance(d, ast.UnaryOp) and isinstance(d.op, (ast.UAdd, ast.USub)):
            v = ev(d.operand)
            return -v if isinstance(d.op, ast.USub) else v
        if isinstance(d, ast.BinOp) and type(d.op) in _IZIN:
            return _IZIN[type(d.op)](ev(d.left), ev(d.right))
        if (isinstance(d, ast.Call) and isinstance(d.func, ast.Name)
                and d.func.id.lower() in FONKSIYONLAR and not d.keywords):
            return FONKSIYONLAR[d.func.id.lower()](*[ev(a) for a in d.args])
        raise ValueError("anlasilmayan ifade")

    return ev(ast.parse(ifade, mode="eval"))


def sayi_dene(ifade, tur_limiti=TUR_LIMITI, etiket=None, goster=10):
    try:
        n = degerlendir(ifade)
    except Exception as e:
        if re.search(r"tree|rayo|graham", ifade, re.I):
            print("  TREE(3), Rayo sayisi ve Graham sayisi bilgisayara yazilamaz: bunlar o kadar")
            print("  buyuk ki basamak sayilarini bile hicbir bellekte saklayamazsin (Rayo ise")
            print("  hesaplanabilir bile degil). Onun yerine tet(a,b), ack(m,n) gibi hesaplanabilir")
            print("  buyuk sayilari dene. Ornek: tet(3,3)   ack(4,2)   tet(2,5)\n")
            return
        print(f"  Anlayamadim ({e}).")
        print("  Ornek: 2^100+1   3**200-1   tet(3,3)   ack(4,2)   fib(1000)   binom(200,100)   fakt(500)   cfakt(301)\n")
        return
    if n < 1:
        print("  Pozitif bir tam sayi gir.")
        return

    bit = n.bit_length()
    tur_limiti = max(tur_limiti, 3 * bit + 1000)
    print(f"\n  Sayi: {etiket or ifade}")
    print(f"  Boyut: {bit} bit (yaklasik {int(bit * 0.30103) + 1} basamak)")
    s = analiz(n, tur_limiti=tur_limiti, goster=goster)
    if s["indi"]:
        print(f"  SONUC: 1'e indi")
        print(f"  {s['tur']} tur, {s['adim']} gercek Collatz adimi, "
              f"zirve {s['zirve_bit']} bit (baslangic {s['bas_bit']} bit)\n")
    else:
        print(f"  !!! ADAY: {s['tur']} turda 1'e inmedi !!!\n")
        aday_incele(n, tur_limiti)


# ======================================================================
# 3b) ORTALAMA KAYMA DENEYI
# ======================================================================
def kayma_olc(n):
    n >>= (n & -n).bit_length() - 1
    tur = top_k = top_m = k1 = 0
    while n > 1:
        g = n + 1
        k = (g & -g).bit_length() - 1
        x = (g >> k) * 3 ** k - 1
        m = (x & -x).bit_length() - 1
        n = x >> m
        tur += 1
        top_k += k
        top_m += m
        if k == 1:
            k1 += 1
    return tur, top_k, top_m, k1


def kayma_deneyi(adet=200, bit=2000, seed=None):
    if seed is not None:
        random.seed(seed)
    log23 = math.log2(3)
    beklenen = 2 * log23 - 4
    t0 = time.perf_counter()

    T = K = M = K1 = 0
    sayilar = []
    for _ in range(adet):
        n = random.getrandbits(bit) | (1 << (bit - 1)) | 1
        tur, tk, tm, k1 = kayma_olc(n)
        T += tur
        K += tk
        M += tm
        K1 += k1
        sayilar.append((-math.log2(n) / tur, tur, bit))

    ort_k, ort_m = K / T, M / T
    kayma = (K * (log23 - 1) - M) / T
    kaymalar = [x[0] for x in sayilar]
    ort, sapma = statistics.mean(kaymalar), statistics.pstdev(kaymalar)
    ort_tur = T / adet

    print(f"\nDeney: {adet} rastgele sayi, her biri {bit} bit, toplam {T} tur "
          f"({time.perf_counter() - t0:.1f} sn)\n")
    print("                          gozlenen   beklenen")
    print(f"  ortalama k              {ort_k:8.3f}   {2:8.3f}")
    print(f"  ortalama m              {ort_m:8.3f}   {2:8.3f}")
    print(f"  k = 1 orani             {100 * K1 / T:7.2f}%   {50:7.2f}%")
    print(f"  tur basina kayma (bit)  {kayma:8.3f}   {beklenen:8.3f}")
    print(f"  sayi basina ort. tur    {ort_tur:8.0f}   {bit / -beklenen:8.0f}\n")

    sirali = sorted(sayilar, key=lambda x: x[0], reverse=True)
    print("  En yavas kuculen 3 sayi (tur basina kayma, tur, ortalamadan sapma):")
    for kay, tur, _ in sirali[:3]:
        z = (kay - ort) / sapma if sapma else 0.0
        print(f"    {kay:7.3f} bit/tur, {tur:6d} tur, {z:+.2f} standart sapma")
    en_z = (sirali[0][0] - ort) / sapma if sapma else 0.0
    print()
    if en_z > 5:
        print("  DIKKAT: bir sayi ortalamadan cok uzak kuculuyor. Bu sayiyi ayrica incele.")
    else:
        print("  Hicbir sayi ortalamadan belirgin bicimde sapmadi: hepsi ayni hizla kuculuyor.")
        print("  (Bu bir ispat degil; sadece 'tipik' sayilarin neden 1'e indigini gosterir.)\n")


# ======================================================================
# 5) KULE VE KUYRUK PENCERESI (MODULER TAKIP)
# ======================================================================
def kule_kuyruk_izle(taban, ust, pencere_bit=VARSAYILAN_PENCERE_BIT, tur_sayisi=25):
    """Taban^ust sayisinin tek kismini mod 2^W uzerinden takip eder ve
    her turda kaybedilen (k + m) bit hassasiyetini gecerli_bit ile izler."""
    v_taban = _v2(taban)
    taban_tek = taban >> v_taban
    if taban_tek == 1:
        return {
            "durum": "bir_kuvveti",
            "bilgi": f"taban={taban} bir 2 kuvveti; tek kisim dogrudan 1'e duser",
            "turlar": [],
        }

    mod = 1 << pencere_bit
    n_pencere = pow(taban_tek, ust, mod)
    gecerli_bit = pencere_bit
    bilgi = (
        f"taban={taban} = 2^{v_taban} * {taban_tek}; tek kisim ({taban_tek}^ust) izleniyor"
        if v_taban > 0
        else "taban tek; tam moduler us alindi"
    )

    turlar = []
    durum = "tamamlandi"
    for t in range(1, tur_sayisi + 1):
        if gecerli_bit < 2:
            durum = "hassasiyet_bitti"
            break
        maske = (1 << gecerli_bit) - 1
        g = (n_pencere + 1) & maske
        if g == 0:
            durum = "k_sinira_dayandi"
            break
        k = _v2(g)
        if k >= gecerli_bit - 1:
            durum = "k_sinira_yaklasti"
            break

        a = g >> k
        gecerli_bit -= k
        x_maske = (a * (3 ** k) - 1) & ((1 << gecerli_bit) - 1)
        if x_maske == 0:
            durum = "m_sinira_dayandi"
            break
        m = _v2(x_maske)
        if m >= gecerli_bit - 1:
            durum = "m_sinira_yaklasti"
            break

        gecerli_bit -= m
        n_pencere = (x_maske >> m) & ((1 << gecerli_bit) - 1)
        turlar.append((t, k, m, gecerli_bit, n_pencere))

    return {"durum": durum, "bilgi": bilgi, "turlar": turlar}


def kule_kuyruk_modu():
    """Tam degeri bellekte tutulamayan kulelerde en sagdaki W biti mod 2^W
    uzerinden takip eder. Ornek: 10^10^8900 icin taban=10, us_kulesi='10^8900'."""
    print("\n--- KULE VE KUYRUK PENCERESI (MOD 2^W) ---")
    print("Bu mod sayinin tamamini degil, en sagdaki W bitlik kuyrugu izler.")
    print("Her turda k+m bit hassasiyet tukendigi icin yaklasik W/4 tur izlenebilir.")
    print("Ornek: 10^10^8900 icin taban=10, us_kulesi=10^8900 yazabilirsin.\n")

    taban = sayi_oku("Taban (ornek 10 veya 2): ", 10, alt=2)
    kule_ifade = input("Ust kulesi (ornek 10^8900 veya 2^20): ").strip()
    if not kule_ifade:
        kule_ifade = "10^8900"
    try:
        ust = degerlendir(kule_ifade)
    except Exception as e:
        print(f"  Ust kulesi anlasilmadi ({e}).\n")
        return
    if ust < 1:
        print("  Us en az 1 olmali.\n")
        return

    pencere_bit = sayi_oku(
        f"Pencere genisligi W (bit, bos = {VARSAYILAN_PENCERE_BIT}): ",
        VARSAYILAN_PENCERE_BIT,
        alt=64,
    )
    tur_sayisi = sayi_oku("Kac pencere turu izlensin? (bos = 25): ", 25, alt=1)

    sonuc = kule_kuyruk_izle(taban, ust, pencere_bit=pencere_bit, tur_sayisi=tur_sayisi)
    print(f"\n  Hedef: {taban}^({kule_ifade})  [baslangic pencere: {pencere_bit} bit, {sonuc['bilgi']}]")
    if sonuc["durum"] == "bir_kuvveti":
        print("  Tek kisim 1 oldugu icin dogrudan 1'e iner.\n")
        return

    for t, k, m, gecerli_bit, _ in sonuc["turlar"]:
        print(f"  tur {t:3d}: k={k:3d}, m={m:3d} -> kalan gecerli pencere: {gecerli_bit} bit")

    if sonuc["durum"] != "tamamlandi":
        print(f"  Durduruldu ({sonuc['durum']}): daha fazla tur icin W degerini arttir.")
    print()


# ======================================================================
# 6) ADAY AVCISI: TIRMANMA VE GECIKME REKORU PUANLAMASI
# ======================================================================
def aday_puani(n, tur_limiti=TUR_LIMITI):
    """Bir sayiyi Collatz davranisina gore puanlar:
    - zirve_orani = zirve_bit / bas_bit (ne kadar buyudugu)
    - adim_yogunlugu = adim / bas_bit (tipik ~7.23; yuksegi daha inatci)
    """
    s = analiz(n, tur_limiti=tur_limiti)
    zirve_orani = s["zirve_bit"] / max(s["bas_bit"], 1)
    adim_yogunlugu = s["adim"] / max(s["bas_bit"], 1)
    # 1'e inmezse en yuksek oncelik; inerse yogunluk + zirve orani birlesimi
    skor = (1e9 if not s["indi"] else 0.0) + adim_yogunlugu + 10.0 * (zirve_orani - 1.0)
    return {
        "n": n,
        "skor": skor,
        "zirve_orani": zirve_orani,
        "adim_yogunlugu": adim_yogunlugu,
        **s,
    }


def aday_avcisi(adet=100, tirmanma_turu=30, ekstra_bit=64, k_degeri=1, ilerleme=False):
    """Ilk `tirmanma_turu` boyunca m=1 (tirmanma) zorlayip farkli rastgele
    kuyruklarla en inatci / en yuksek zirveli adaylari avlar."""
    desen = [(k_degeri, 1)] * tirmanma_turu
    c0, d0 = desen_tabani(desen)
    sonuclar = []
    t0 = time.perf_counter()
    adim_bildir = max(1, adet // 10)

    for i in range(1, adet + 1):
        t = random.getrandbits(ekstra_bit) if ekstra_bit > 0 else 0
        n = c0 + d0 * t
        sonuclar.append(aday_puani(n, tur_limiti=max(TUR_LIMITI, 3 * n.bit_length() + 1000)))
        if ilerleme and (i % adim_bildir == 0 or i == adet):
            gecen = time.perf_counter() - t0
            print(f"  ilerleme: {i:6d} / {adet} ({100 * i // adet:3d}%) - {gecen:.1f} sn", flush=True)

    sonuclar.sort(key=lambda r: r["skor"], reverse=True)
    return sonuclar, time.perf_counter() - t0


def aday_avcisi_modu():
    print("\n--- ADAY AVCISI (TIRMANMA + GECIKME PUANLAMASI) ---")
    print("Ilk T tur boyunca m=1 tirmanma deseni kurar ve rastgele kuyruklarla")
    print("en inatci (en yuksek zirve ve adim yogunluguna sahip) adaylari siralar.\n")

    tirmanma_turu = sayi_oku("Kac tur tirmanma zorlansin? (bos = 30): ", 30, alt=1)
    if tirmanma_turu > MAKS_DESEN_TUR:
        print(f"  En fazla {MAKS_DESEN_TUR} tur olabilir.\n")
        return
    k_degeri = sayi_oku("Tirmanma turlarinda k kac olsun? (bos = 1): ", 1, alt=1)
    ekstra_bit = sayi_oku("Ekstra rastgele kuyruk bit sayisi (bos = 64): ", 64, alt=0)
    adet = sayi_oku("Kac aday denensin? (bos = 100): ", 100, alt=1)

    sonuclar, sure = aday_avcisi(
        adet=adet,
        tirmanma_turu=tirmanma_turu,
        ekstra_bit=ekstra_bit,
        k_degeri=k_degeri,
        ilerleme=True,
    )

    print(f"\n  {adet} aday {sure:.2f} sn icinde tarandi. En yuksek skorlu ilk 5:")
    for idx, r in enumerate(sonuclar[:5], start=1):
        durum = "ADAY (inmedi!)" if not r["indi"] else f"{r['tur']} tur, {r['adim']} adim"
        print(
            f"  {idx}) skor={r['skor']:6.2f} | bas={r['bas_bit']} bit -> zirve={r['zirve_bit']} bit "
            f"(x{r['zirve_orani']:.2f}) | yogunluk={r['adim_yogunlugu']:.2f} | {durum}"
        )
    if not sonuclar[0]["indi"]:
        aday_incele(sonuclar[0]["n"])
    else:
        print()


def sayi_oku(soru, varsayilan, alt=1):
    while True:
        metin = input(soru).strip()
        if not metin:
            return varsayilan
        if re.fullmatch(r"\d{1,3}([.,_ ]\d{3})+", metin):
            deger = int(re.sub(r"[.,_ ]", "", metin))
        elif metin.isdigit():
            deger = int(metin)
        else:
            try:
                deger = degerlendir(metin)
            except Exception:
                print("  Anlayamadim. Sadece sayi yaz (ornek: 5000, 5.000 veya 2^14).")
                continue
        if deger < alt:
            print(f"  En az {alt} olmali.")
            continue
        return deger


def kayma_modu():
    adet = sayi_oku("Kac sayi denensin? (bos = 200): ", 200)
    bit = sayi_oku("Her sayi kac bit olsun? (bos = 2000): ", 2000, alt=2)
    print(f"  -> {adet} sayi, her biri {bit} bit olarak anlasildi.")
    if bit > MAKS_SAYI_BIT:
        print(f"  Bit sayisi en fazla {MAKS_SAYI_BIT} olabilir (MAKS_SAYI_BIT).\n")
        return
    kayma_deneyi(adet, bit)


# ======================================================================
# MENU
# ======================================================================
def menu():
    while True:
        print("1) Dongu denklemi taramasi (Meet-in-the-Middle)")
        print("2) Kendi sayimi dene")
        print("3) Desenden sayi uret (k ve m'yi ben secerim)")
        print("4) Ortalama kayma deneyi (neden hep 1'e iniyor?)")
        print("5) Kule ve kuyruk penceresi (dev ustler / mod 2^W)")
        print("6) Aday avcisi (tirmanma + gecikme rekoru puanlamasi)")
        print("0) Cikis")
        sec = input("Secim: ").strip()
        if sec == "1":
            dongu_tara()
        elif sec == "2":
            print("Sayini ya da ifadeni yaz (bos birakirsan menuye donersin).")
            print("Kullanabilirsin: + - * // ** (veya ^), parantez ve fonksiyonlar:")
            print("  tet(a,b)  ack(m,n)  fib(n)  binom(n,k)  fakt(n)  cfakt(n)")
            while True:
                ifade = input("Sayi> ").strip()
                if not ifade:
                    break
                sayi_dene(ifade)
        elif sec == "3":
            desen_modu()
        elif sec == "4":
            kayma_modu()
        elif sec == "5":
            kule_kuyruk_modu()
        elif sec == "6":
            aday_avcisi_modu()
        elif sec == "0":
            break


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sayi_dene(" ".join(sys.argv[1:]))
    else:
        menu()

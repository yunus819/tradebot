# Kripto Trade Botu

EMA trend, market structure, likidite sweep, hacim, open interest ve funding verilerini puanlayarak long/short sinyali ureten dry-run odakli bir bot.

> Bu proje finansal tavsiye degildir. Varsayilan mod emir acmaz. Gercek para ile kullanmadan once uzun sure paper trading ve kucuk sermaye testi yapin.

## Ozellikler

- 15m, 1h ve 4h coklu zaman dilimi analizi
- EMA 20 / 50 / 200 trend puanlamasi
- HH/HL ve LH/LL market structure okuma
- Equal high / equal low ve wick bazli likidite sweep tespiti
- Volume spike dogrulamasi
- Open interest ve funding puanlamasi
- Risk bazli pozisyon boyutu hesaplama
- Top 200 USDT perpetual parite taramasi
- Varsayilan olarak dry-run calisma
- CCXT ile Binance USDT perpetual verisi okuma

## Kurulum

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Test araclarini da kurmak icin:

```powershell
pip install -r requirements-dev.txt
```

## Kullanim

Tek seferlik analiz:

```powershell
python -m crypto_trade_bot.main --symbol BTC/USDT:USDT --once
```

Dongu halinde takip:

```powershell
python -m crypto_trade_bot.main --symbol BTC/USDT:USDT --interval 300
```

Top 200 tarama:

```powershell
python -m crypto_trade_bot.main --top 200 --once
```

Top 200'u surekli tarama:

```powershell
python -m crypto_trade_bot.main --top 200 --interval 300
```

Varsayilan olarak emir gondermez. Gercek emir destegi eklenmeden once `DRY_RUN=true` kalmalidir.

## Vercel Uygulamasi

Bu proje Vercel'de web paneli olarak da calisir.

```powershell
npm i -g vercel
vercel
```

Panel acildiginda `Taramayi Baslat` dugmesi top 200 pariteyi kucuk gruplar halinde tarar. Bu yontem Vercel Function sure limitlerine daha uygundur.

Vercel import ayarlari:

- Framework Preset: `Other`
- Build Command: bos birak
- Output Directory: bos birak
- Install Command: bos birakilabilir

Vercel Environment Variables:

- `EXCHANGE_ID=binanceusdm`
- `DRY_RUN=true`
- `MIN_SCORE=85`
- `ACCOUNT_EQUITY_USDT=1000`
- `RISK_PER_TRADE=0.01`
- `MAX_LEVERAGE=3`

## Puanlama

Bot iki yon icin ayri skor hesaplar:

| Analiz | Puan |
| --- | ---: |
| Trend uyumu | 20 |
| Market structure | 20 |
| Volume guclu | 15 |
| Likidite sweep | 20 |
| Open interest destekliyor | 15 |
| Funding saglikli | 10 |

Skor `MIN_SCORE` degerinin ustundeyse sinyal uretir. Varsayilan esik 85.

## Ayarlar

`.env` dosyasinda:

- `EXCHANGE_ID`: varsayilan `binanceusdm`
- `DRY_RUN`: varsayilan `true`
- `MIN_SCORE`: varsayilan `85`
- `ACCOUNT_EQUITY_USDT`: pozisyon boyutu icin sermaye
- `RISK_PER_TRADE`: islem basina risk, varsayilan `0.01`
- `BINANCE_API_KEY` / `BINANCE_API_SECRET`: public veri icin gerekmez, gercek emir icin gerekir

## Test

```powershell
python -m pytest
```

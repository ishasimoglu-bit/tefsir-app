# Tefsir Uygulaması

Çoklu tefsir kaynaklarını okuyan bir Streamlit uygulaması.

- Ayet numarası (sure + ayet) ile bölümü getirir.
- Sure numarası veya adıyla sure bölümlerini listeler.
- Tüm bölümlerde kelime arar.
- Seçili bölüm için yapay zekâ yorumu sorulabilir.

## Kurulum

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tefsir kaynağı ekleme

`data/` altına her tefsir için bir klasör koyun:

```
data/<kaynak-id>/
  manifest.json      # id, name, translation, note
  index.json         # "sure:ayet" -> [{"cilt": n, "file": "sure-002/ayet-255.md"}]
  sure-NNN/ayet-NNN.md
```

Uygulama `data/` altında `manifest.json` bulunan tüm klasörleri otomatik listeler.

## Yapay zekâ yorumu

`ANTHROPIC_API_KEY` ortam değişkenini tanımlayın. İsteğe bağlı olarak `TEFSIR_AI_MODEL` ile model seçilebilir.
Anahtarı koda veya depoya yazmayın.

## Veri hakkında

Tefsir metinleri telifli çevirilerdir. Bu depo veri içermez, `data/` klasörü `.gitignore` ile dışarıda bırakılmıştır.

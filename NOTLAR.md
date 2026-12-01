# Ribbon Sohbet Botu – Proje Notları

## Neler Öğrendim?
- Streamlit ile arayüz oluşturmayı ve `st.session_state` kullanarak sohbet geçmişi ile seçili karakter bilgisini oturum boyunca korumayı öğrendim.
- `google-genai` SDK ile `generate_content_stream` kullanarak yanıtları akışlı (streaming) şekilde ekrana yansıtmayı deneyimledim.
- Özel CSS ve SVG/görsel yedekleriyle pembe temalı, karakter odaklı bir sohbet arayüzü kurguladım.

## Nerede Takıldım ve Nasıl Çözdüm?
- **Çalıştırma / hata ayıklama uyarısı:** `.gitignore` seçiliyken hata ayıklama başlatıldığında eklenti uyarısı çıktı; pencereyi kapatıp asıl proje dosyasına geçerek ve `streamlit run app.py` komutuyla ilerledim.
- **API anahtarı güvenliği:** Anahtarı koda yazmak yerine `.env` içinde tutup `.gitignore` ile repo dışında bırakarak anahtar sızıntısını engelledim.
- **Görsel yedekleme:** `assets/kitty.png` bulunamadığında arayüzün bozulmaması için yedek SVG çizimine düşen yapıyı inceledim.
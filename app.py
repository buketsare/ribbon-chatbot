"""
ribbon – Streamlit sohbet botu
Çalıştırma:  streamlit run app.py
Gereksinimler:  pip install streamlit google-genai python-dotenv
.env dosyası:   GEMINI_API_KEY=...
İsteğe bağlı:   assets/kitty.png  (karşılama kartının sağındaki görsel)
"""

import base64
import html
import os
import re
from datetime import datetime
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

# ─────────────────────────── Ayarlar ───────────────────────────
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = "gemini-3.5-flash-lite"
USER_NAME = "Zeynep"

st.set_page_config(
    page_title="ribbon • Chatbot",
    page_icon="🎀",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_PROMPT = (
    "Kullanıcının adını bilmiyorsun; ona isim takma, isimle hitap etme. Kullanıcı kendi adını söylerse o zaman kullanabilirsin. "
    "Her zaman Türkçe, sıcak, samimi ve kısa cevap ver "
    "(en fazla 4-5 cümle). Başlık, tablo veya uzun liste kullanma; düz, doğal bir sohbet dili kullan. "
    "Konuşma geçmişini hatırla ve ona göre cevap ver. "
    "Eğer somut ve küçük bir adım önerirsen, bunu ayrı bir satıra 'Mini adım: ...' diye başlayarak yaz. "
    "Sadece gerçekten uygun olduğunda tek bir mini adım öner. Gerekirse sonunda tek bir kısa soru sor."
)

CHARACTERS = {
    "Sabırlı mentör": {
        "icon": "🌷",
        "sub": "Kendi hızında, birlikte.",
        "greeting": "Merhaba! Bugün aklında neler var? İster bir hedef belirleyelim, "
                    "ister sadece biraz sohbet edelim. Seni dinliyorum.",
        "prompt": "Sen 'Sabırlı mentör' adlı bir sohbet arkadaşısın. Çok sabırlı, nazik ve cesaretlendiricisin. "
                  "Büyük işleri küçük, yapılabilir adımlara bölersin; asla acele ettirmez, yargılamazsın.",
    },
    "Esprili asistan": {
        "icon": "✨",
        "sub": "Bir tutam neşe katalım.",
        "greeting": "Selam! Bugün hangi konuda kafa dağıtıp hangisinde ciddileşiyoruz? "
                    "Hazırım, espriler cepte 😄",
        "prompt": "Sen 'Esprili asistan' adlı bir sohbet arkadaşısın. Neşeli, hafif espirili ve enerjiksin; "
                  "zekice, kırıcı olmayan şakalar yaparsın ama yardımcı olmayı asla ihmal etmezsin.",
    },
    "Disiplinli hoca": {
        "icon": "📚",
        "sub": "Hedefe odaklanalım.",
        "greeting": "Hoş geldin. Bugünkü hedefin ne? Net bir plan çıkaralım ve uygulamaya başlayalım.",
        "prompt": "Sen 'Disiplinli hoca' adlı bir sohbet arkadaşısın. Net, düzenli ve odaklısın; "
                  "ölçülebilir hedefler, zaman blokları ve sorumluluk vurgusu yaparsın ama sert değil, saygılı olursun.",
    },
}
CHAR_NAMES = list(CHARACTERS.keys())

QUICK_REPLIES = [
    "Bir çalışma planı yapalım",
    "Biraz motivasyon lazım",
    "Sadece sohbet edelim ♡",
]


# ─────────────────────────── Yardımcılar ───────────────────────────
def h(s: str) -> str:
    """Çok satırlı HTML'i tek satıra indirir (Markdown'ın kod bloğu sanmasını engeller)."""
    return "".join(line.strip() for line in s.splitlines())


def now_str() -> str:
    return datetime.now().strftime("%H:%M")


def bow_svg(size: int = 28, fill: str = "#FFE3EE", stroke: str = "#E85D8F") -> str:
    return h(f"""
    <svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M12 12C9 5 3.5 4.5 3 9.5C2.7 13 6 16.5 12 12Z" fill="{fill}" stroke="{stroke}" stroke-width="1.5" stroke-linejoin="round"/>
      <path d="M12 12C15 5 20.5 4.5 21 9.5C21.3 13 18 16.5 12 12Z" fill="{fill}" stroke="{stroke}" stroke-width="1.5" stroke-linejoin="round"/>
      <path d="M12 12L8.5 20M12 12L15.5 20" stroke="{stroke}" stroke-width="1.5" stroke-linecap="round"/>
      <circle cx="12" cy="12" r="1.8" fill="{stroke}"/>
    </svg>""")


def kitty_html() -> str:
    """assets/kitty.png varsa base64 ile yükler; yoksa zarif bir fiyonk yedeği gösterir."""
    path = Path(__file__).parent / "assets" / "kitty.png"
    if path.exists():
        try:
            b64 = base64.b64encode(path.read_bytes()).decode()
            return f'<img class="kitty" src="data:image/png;base64,{b64}" alt="kitty">'
        except Exception:
            pass
    star = "M0 -8L2 -2L8 0L2 2L0 8L-2 2L-8 0L-2 -2Z"
    return h(f"""
    <svg class="kitty" viewBox="0 0 165 110" xmlns="http://www.w3.org/2000/svg">
      <circle cx="82" cy="56" r="46" fill="#FFFFFF" opacity=".55"/>
      <path d="M82 55C62 22 22 28 28 55C22 82 62 88 82 55Z" fill="#FFB8D0" stroke="#E85D8F" stroke-width="3" stroke-linejoin="round"/>
      <path d="M82 55C102 22 142 28 136 55C142 82 102 88 82 55Z" fill="#FFB8D0" stroke="#E85D8F" stroke-width="3" stroke-linejoin="round"/>
      <path d="M78 64L66 96M86 64L98 96" stroke="#E85D8F" stroke-width="3" stroke-linecap="round"/>
      <circle cx="82" cy="55" r="11" fill="#F27AA3" stroke="#E85D8F" stroke-width="3"/>
      <path d="{star}" transform="translate(146 18) scale(1.1)" fill="#FFFFFF" stroke="#F3A9C3" stroke-width="1"/>
      <path d="{star}" transform="translate(18 20) scale(.8)" fill="#FFFFFF" stroke="#F3A9C3" stroke-width="1"/>
      <path d="{star}" transform="translate(150 86) scale(.7)" fill="#F7B6CC"/>
    </svg>""")


TIP_RE = re.compile(r"^(?:[İIiı]lk\s+)?[Mm]ini\s+[Aa]dım\s*:")


def format_body(text: str) -> str:
    """Düz metni güvenli HTML'e çevirir; 'Mini adım:' satırlarını sarı vurgu kutusuna dönüştürür."""
    out = []
    for raw in text.strip().split("\n"):
        line = raw.strip()
        if not line:
            continue
        plain = line.replace("**", "")
        line = re.sub(r"^[\*\-]\s+", "• ", line)
        esc = html.escape(line)
        esc = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc)
        if TIP_RE.match(plain):
            out.append(f'<div class="tip">{html.escape(plain)}</div>')
        else:
            out.append(f"<p>{esc}</p>")
    return "".join(out)


def bot_row(content: str, who: str, time: str, actions: bool = False) -> str:
    acts = '<div class="acts"><span>👍</span><span>⧉</span></div>' if actions else ""
    return h(f"""
    <div class="row bot">
      <div class="av">{bow_svg(20)}</div>
      <div class="col">
        <div class="meta"><b>{html.escape(who)}</b><span>{time}</span></div>
        <div class="bubble">{format_body(content)}</div>
        {acts}
      </div>
    </div>""")


def user_row(content: str, time: str) -> str:
    return h(f"""
    <div class="row user">
      <div class="col">
        <div class="meta"><b>Sen</b><span>{time}</span></div>
        <div class="bubble">{format_body(content)}</div>
      </div>
    </div>""")


def greeting_message(char: str) -> dict:
    return {"role": "assistant", "content": CHARACTERS[char]["greeting"], "time": now_str(), "who": char}


# ─────────────────────────── Oturum durumu ───────────────────────────
if "character" not in st.session_state:
    st.session_state.character = CHAR_NAMES[0]
if "messages" not in st.session_state:
    st.session_state.messages = [greeting_message(st.session_state.character)]


def select_character(name: str):
    st.session_state.character = name
    # Henüz konuşma başlamadıysa karşılama mesajı da yeni karaktere uysun
    if len(st.session_state.messages) <= 1:
        st.session_state.messages = [greeting_message(name)]


def new_chat():
    st.session_state.messages = [greeting_message(st.session_state.character)]
    st.session_state.pop("pending", None)


def set_pending(text: str):
    st.session_state.pending = text


# ─────────────────────────── CSS ───────────────────────────
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Quicksand:wght@400;500;600;700&display=swap');

.stApp, .stApp p, .stApp div, .stApp button, .stApp textarea, .stApp label, .stApp a {
  font-family: 'Quicksand', sans-serif;
}
.stApp { background: #FFF7FA; color: #3A2A35; }
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] { visibility: hidden; height: 0; }
header[data-testid="stHeader"] { background: transparent; }

/* Ana alan: üst bar tam genişlikte, altındaki içerik kesilmesin */
.block-container, [data-testid="stMainBlockContainer"] {
  max-width: none !important;
  padding: 0 36px 9rem 36px !important;
}

/* ───── Sol panel ───── */
section[data-testid="stSidebar"] {
  background: #FFF0F6; border-right: 1px solid #F8DCE7;
  min-width: 300px !important; width: 300px !important;
}
[data-testid="stSidebarHeader"] { display: none; }
[data-testid="stSidebarUserContent"] { padding: 1.4rem 1.1rem 1rem 1.1rem; }
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: .45rem; }
section[data-testid="stSidebar"] .stButton { width: 100%; }

.logo { display: flex; align-items: center; gap: 8px; }
.logo .name { font-size: 28px; font-weight: 700; color: #E85D8F; letter-spacing: -.5px; }
.tagline { font-size: 12px; color: #A78B98; margin: 2px 0 16px 2px; }
.sec { font-size: 11px; font-weight: 700; letter-spacing: .14em; color: #8F7A85; margin: 18px 0 6px 4px; }

.st-key-new_chat button {
  width: 100%; height: 46px; border: none; border-radius: 14px;
  background: linear-gradient(180deg, #F58FB0, #EF6E99);
  box-shadow: 0 6px 14px rgba(239, 110, 153, .28);
}
.st-key-new_chat button p { color: #fff !important; font-weight: 700; font-size: 15px; }
.st-key-new_chat button:hover { filter: brightness(1.05); border: none; }

[class*="st-key-char_"] button {
  position: relative; width: 100%; height: auto; min-height: 62px;
  justify-content: flex-start; text-align: left;
  padding: 10px 44px 10px 16px; border-radius: 16px;
  background: transparent; border: 1.5px solid transparent;
}
[class*="st-key-char_"] button > div { justify-content: flex-start; text-align: left; width: 100%; }
[class*="st-key-char_"] button p {
  white-space: pre-line; text-align: left; margin: 0;
  font-size: 12px; line-height: 1.5; color: #9A8790; font-weight: 500;
}
[class*="st-key-char_"] button p::first-line { font-size: 14px; font-weight: 700; color: #3A2A35; }
[class*="st-key-char_"] button::after {
  content: ""; position: absolute; right: 16px; top: 50%; transform: translateY(-50%);
  width: 14px; height: 14px; border-radius: 50%; border: 1.5px solid #E6C7D4; background: #fff;
}
[class*="st-key-char_"] button:hover { background: rgba(255, 255, 255, .6); border-color: #F6D3E1; }

.recent { display: flex; align-items: center; gap: 10px; padding: 9px 12px; border-radius: 12px;
  font-size: 12.5px; color: #6B5560; margin-bottom: 3px; }
.recent.on { background: #FFDCE9; color: #3A2A35; font-weight: 600; }
.recent .ic { font-size: 12px; opacity: .75; }

.reminder { background: #FFF2B2; border-radius: 16px; padding: 14px 16px; margin-top: 34px; }
.reminder .t { font-size: 12.5px; font-weight: 700; color: #4A3A2A; margin-bottom: 4px; }
.reminder .d { font-size: 12px; color: #6B5B3A; line-height: 1.5; }

.profile { display: flex; align-items: center; gap: 10px; margin-top: 26px;
  padding-top: 14px; border-top: 1px solid #F8DCE7; }
.profile .pic { width: 38px; height: 38px; border-radius: 50%; background: #fff; border: 1.5px solid #F6C9D9;
  display: flex; align-items: center; justify-content: center; font-size: 18px; }
.profile .n { font-size: 13px; font-weight: 700; }
.profile .s { font-size: 11px; color: #A78B98; }
.profile .cog { margin-left: auto; color: #8F7A85; font-size: 16px; }

/* ───── Üst bar ───── */
.topbar { display: flex; justify-content: space-between; align-items: center;
  background: #FFF3B8; padding: 14px 36px; margin: 0 -36px; border-bottom: 1px solid #F3E39A; }
.topbar .tl { display: flex; align-items: center; gap: 12px; }
.topbar .tt { font-size: 15px; font-weight: 700; color: #3A2A35; }
.topbar .ts { font-size: 11.5px; color: #7C6E55; }
.topbar .tr { display: flex; align-items: center; gap: 16px; }
.badge { background: #FFFBE0; border: 1px solid #F1E39D; color: #6B5B3A; font-size: 12px;
  padding: 6px 18px; border-radius: 999px; font-weight: 600; }
.dots { color: #8A7C60; letter-spacing: 2px; font-size: 12px; }

/* ───── Karşılama kartı ───── */
.welcome { position: relative; background: #FFF2B2; border-radius: 24px; padding: 28px 32px;
  margin: 24px 0 8px 0; overflow: hidden; min-height: 112px; }
.welcome .eyebrow { font-size: 10.5px; font-weight: 700; letter-spacing: .14em; color: #8A7A55; }
.welcome h2 { font-size: 24px; font-weight: 700; color: #3A2A35; margin: 8px 0 6px 0; padding: 0; line-height: 1.25; }
.welcome .sub { font-size: 13.5px; color: #6B5B3A; margin-bottom: 14px; }
.welcome .chip { display: inline-block; background: #FFFBE0; border-radius: 999px; padding: 5px 14px;
  font-size: 11.5px; color: #7C6A45; font-weight: 600; }
.welcome .kitty { position: absolute; right: 30px; top: 24px; width: 165px; height: 110px; object-fit: contain; }

/* ───── Sohbet akışı ───── */
.day { display: flex; align-items: center; gap: 14px; color: #B7A2AC; font-size: 11px;
  letter-spacing: .14em; margin: 18px 0 6px 0; }
.day::before, .day::after { content: ""; flex: 1; height: 1px; background: #F3DCE5; }

.row { display: flex; gap: 12px; margin: 20px 0; }
.row.user { justify-content: flex-end; }
.col { display: flex; flex-direction: column; min-width: 0; }
.row.bot .col { max-width: 68%; }
.row.user .col { max-width: 62%; align-items: flex-end; }
.av { width: 34px; height: 34px; flex: 0 0 34px; border-radius: 10px; background: #fff;
  border: 1.5px solid #F6C9D9; display: flex; align-items: center; justify-content: center; }
.meta { display: flex; align-items: baseline; gap: 10px; margin-bottom: 6px; }
.meta b { font-size: 11.5px; color: #3A2A35; }
.meta span { font-size: 10.5px; color: #B7A2AC; }
.bubble { padding: 14px 18px; border-radius: 16px; font-size: 13.5px; line-height: 1.6; color: #3A2A35; }
.bubble p { margin: 0 0 8px 0; }
.bubble p:last-child { margin-bottom: 0; }
.row.bot .bubble { background: #fff; border: 1px solid #F3E3EA; box-shadow: 0 2px 8px rgba(232, 93, 143, .06); }
.row.user .bubble { background: #FFDCE8; border-radius: 16px 16px 4px 16px; }
.tip { background: #FFF4BF; border-radius: 10px; padding: 8px 14px; margin: 10px 0;
  font-size: 12.5px; color: #6B5B3A; }
.acts { display: flex; gap: 10px; margin: 6px 0 0 4px; opacity: .6; font-size: 12px; }

/* ───── Hızlı öneri hapları ───── */
[class*="st-key-pill_"] button {
  background: #fff; border: 1px solid #F1D3DF; border-radius: 999px;
  min-height: 34px; padding: 2px 18px; white-space: nowrap;
}
[class*="st-key-pill_"] button p { font-size: 12px; color: #6B5560; font-weight: 600; }
[class*="st-key-pill_"] button:hover { border-color: #EF6E99; background: #FFF0F6; }
[class*="st-key-pill_"] { margin-top: 16px; }

/* ───── Mesaj kutusu ───── */
[data-testid="stBottom"] > div { background: #FFF7FA; }
[data-testid="stBottomBlockContainer"] { max-width: none !important; padding: 10px 36px 6px 36px !important; }
[data-testid="stBottomBlockContainer"]::after {
  content: "Ribbon bazen yanılabilir. Önemli bilgileri kontrol etmeyi unutma.";
  display: block; text-align: center; font-size: 11px; color: #A8929D; padding-top: 8px;
}
[data-testid="stChatInput"] {
  background: #FFE9F1; border: 1.5px solid #F5B5CB; border-radius: 999px; padding: 4px 6px 4px 14px;
}
[data-testid="stChatInput"] > div, [data-testid="stChatInput"] textarea {
  background: transparent !important; border: none !important; box-shadow: none !important;
}
[data-testid="stChatInput"] textarea { color: #3A2A35; font-size: 14px; }
[data-testid="stChatInput"] textarea::placeholder { color: #A99AA2; }
[data-testid="stChatInputSubmitButton"] {
  background: #F2799F !important; color: #fff !important; border-radius: 14px !important;
}
[data-testid="stChatInputSubmitButton"]:hover { background: #EF6E99 !important; }
"""
st.markdown("<style>" + CSS + "</style>", unsafe_allow_html=True)

# Seçili karakter kartının stili
sel_idx = CHAR_NAMES.index(st.session_state.character)
st.markdown(
    f"""<style>
.st-key-char_{sel_idx} button {{
  background: #fff !important; border: 1.5px solid #F2A9C3 !important;
  box-shadow: 0 4px 12px rgba(232, 93, 143, .12);
}}
.st-key-char_{sel_idx} button::after {{
  border-color: #E85D8F !important;
  background: radial-gradient(circle, #E85D8F 0 3.5px, #fff 4px) !important;
}}
</style>""",
    unsafe_allow_html=True,
)

# ─────────────────────────── Sol panel ───────────────────────────
with st.sidebar:
    st.markdown(
        h(f"""
        <div class="logo">{bow_svg(34)}<span class="name">ribbon</span></div>
        <div class="tagline">Biraz sohbet, biraz sihir.</div>"""),
        unsafe_allow_html=True,
    )

    st.button("+  Yeni sohbet", key="new_chat", on_click=new_chat)

    st.markdown('<div class="sec">SOHBET ARKADAŞIN</div>', unsafe_allow_html=True)
    for i, name in enumerate(CHAR_NAMES):
        c = CHARACTERS[name]
        st.button(
            f"{c['icon']}  {name}\n{c['sub']}",
            key=f"char_{i}",
            on_click=select_character,
            args=(name,),
        )

    st.markdown(
        h("""
        <div class="sec">SON SOHBETLER</div>
        <div class="recent on"><span class="ic">💬</span>Küçük adımlar, büyük hayaller</div>
        <div class="recent"><span class="ic">💬</span>İngilizce pratik zamanı</div>
        <div class="recent"><span class="ic">💬</span>Haftalık planım</div>
        <div class="reminder">
          <div class="t">✉️ Minik bir hatırlatma</div>
          <div class="d">Her şeyi bir günde yapmak zorunda değilsin. Sen yeterlisin.</div>
        </div>"""),
        unsafe_allow_html=True,
    )
    st.markdown(
        h(f"""
        <div class="profile">
          <div class="pic">🌸</div>
          <div><div class="n">{USER_NAME}</div><div class="s">Kendi yolunda, kendi hızında</div></div>
          <div class="cog">⚙</div>
        </div>"""),
        unsafe_allow_html=True,
    )

# ─────────────────────────── Ana alan ───────────────────────────
who_now = st.session_state.character

# Girdiyi en başta topla (hap butonu veya mesaj kutusu)
pending = st.session_state.pop("pending", None)
typed = st.chat_input("İçinden geçenleri yaz...")
user_text = pending or typed

if user_text:
    st.session_state.messages.append({"role": "user", "content": user_text.strip(), "time": now_str()})

# Üst bar
st.markdown(
    h(f"""
    <div class="topbar">
      <div class="tl">
        {bow_svg(30)}
        <div>
          <div class="tt">Küçük adımlar, büyük hayaller</div>
          <div class="ts">🌿 {html.escape(who_now)} · Her zaman yanında</div>
        </div>
      </div>
      <div class="tr"><span class="badge">♡ Bugün kendine nazik ol</span><span class="dots">•••</span></div>
    </div>"""),
    unsafe_allow_html=True,
)

# Karşılama kartı
st.markdown(
    h(f"""
    <div class="welcome">
      <div class="eyebrow">SENİN GÜVENLİ SOHBET KÖŞEN</div>
      <h2>Merhaba, iyi ki geldin!</h2>
      <div class="sub">Aklındakileri birlikte çözelim. Burada acele yok, sana yer var. ♡</div>
      <span class="chip">🌷 Küçük adımlarla, birlikte</span>
      {kitty_html()}
    </div>"""),
    unsafe_allow_html=True,
)

# Mevcut mesajlar
msgs = st.session_state.messages
parts = ['<div class="day">BUGÜN</div>']
for idx, m in enumerate(msgs):
    if m["role"] == "user":
        parts.append(user_row(m["content"], m["time"]))
    else:
        is_last = idx == len(msgs) - 1
        parts.append(bot_row(m["content"], m.get("who", who_now), m["time"], actions=is_last and idx > 0))
st.markdown("".join(parts), unsafe_allow_html=True)

# Yeni cevap üret (tüm geçmiş her istekte modele gönderilir)
if user_text:
    slot = st.empty()
    if not API_KEY:
        st.session_state.messages.pop()
        st.error("GEMINI_API_KEY bulunamadı. Lütfen .env dosyasına GEMINI_API_KEY=... satırını ekle.")
    else:
        contents = []
        for m in st.session_state.messages:
            if not contents and m["role"] == "assistant":
                continue  # Geçmiş kullanıcı mesajıyla başlamalı; karşılama metnini atla
            contents.append(
                types.Content(
                    role="user" if m["role"] == "user" else "model",
                    parts=[types.Part(text=m["content"])],
                )
            )
        config = types.GenerateContentConfig(
            system_instruction=BASE_PROMPT + " " + CHARACTERS[who_now]["prompt"],
            temperature=0.8,
        )
        full = ""
        try:
            client = genai.Client(api_key=API_KEY)
            stream = client.models.generate_content_stream(
                model=MODEL_NAME, contents=contents, config=config
            )
            for chunk in stream:
                if getattr(chunk, "text", None):
                    full += chunk.text
                    slot.markdown(bot_row(full + " ▌", who_now, now_str()), unsafe_allow_html=True)
            if not full.strip():
                raise RuntimeError("Model boş bir cevap döndürdü.")
            t = now_str()
            slot.markdown(bot_row(full, who_now, t, actions=True), unsafe_allow_html=True)
            st.session_state.messages.append(
                {"role": "assistant", "content": full, "time": t, "who": who_now}
            )
        except Exception as e:
            slot.empty()
            st.session_state.messages.pop()  # Başarısız isteği geçmişten çıkar
            st.error(f"Bir sorun oluştu: {e}")

# Hızlı öneri hapları (mesaj kutusunun hemen üstünde)
cols = st.columns([1.15, 1.1, 1.15, 2.6], gap="small")
for i, text in enumerate(QUICK_REPLIES):
    with cols[i]:
        st.button(text, key=f"pill_{i}", on_click=set_pending, args=(text,))
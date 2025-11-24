import streamlit as st
import requests
import concurrent.futures
import time

# Настройка страницы
st.set_page_config(page_title="Gemini Key Checker", page_icon="💎", layout="centered")

# Стилизация
st.markdown("""
    <style>
    .stButton>button {
        width: 100%;
        background-color: #007acc;
        color: white;
    }
    .success-box {padding: 10px; background-color: #d4edda; color: #155724; border-radius: 5px;}
    .warning-box {padding: 10px; background-color: #fff3cd; color: #856404; border-radius: 5px;}
    .error-box {padding: 10px; background-color: #f8d7da; color: #721c24; border-radius: 5px;}
    </style>
""", unsafe_allow_html=True)

st.title("💎 Gemini Key Checker")
st.write("Онлайн проверка валидности и лимитов (Free vs Paid)")

# Ввод ключа
api_key = st.text_input("Вставьте API Key (AI Studio)", type="password")
MODEL = "gemini-2.5-flash"

# === ФУНКЦИИ ПРОВЕРКИ ===

def check_validity(key):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={key}"
    headers = {"Content-Type": "application/json"}
    data = {"contents": [{"parts": [{"text": "Hi"}]}], "generationConfig": {"maxOutputTokens": 1}}
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=10)
        return response.status_code, response.text
    except Exception as e:
        return 0, str(e)

def check_tier(key):
    requests_count = 20
    success = 0
    limited = 0
    errors = 0
    
    def make_req(i):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={key}"
        data = {"contents": [{"parts": [{"text": "x"}]}], "generationConfig": {"maxOutputTokens": 1}}
        try:
            r = requests.post(url, json=data, timeout=5)
            return r.status_code
        except:
            return 0

    status_placeholder = st.empty()
    bar = st.progress(0)
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
        futures = [executor.submit(make_req, i) for i in range(requests_count)]
        completed = 0
        
        results = []
        for future in concurrent.futures.as_completed(futures):
            code = future.result()
            results.append(code)
            completed += 1
            bar.progress(completed / requests_count)
            
            if code == 200: success += 1
            elif code == 429: limited += 1
            else: errors += 1

    bar.empty()
    return success, limited, errors

# === ИНТЕРФЕЙС ===

col1, col2 = st.columns(2)

with col1:
    if st.button("🔍 Проверить Валидность"):
        if not api_key:
            st.warning("Сначала введите ключ!")
        else:
            with st.spinner('Проверяю...'):
                code, text = check_validity(api_key)
                
                if code == 200:
                    st.success(f"✅ VALID (Рабочий) | Код 200")
                elif code == 429:
                    st.warning(f"⚠️ QUOTA (Лимиты исчерпаны) | Код 429")
                elif code == 400:
                    st.error(f"❌ INVALID (Неверный ключ) | Код 400")
                elif code == 403:
                    st.error(f"⛔ BLOCKED (Гео/Права) | Код 403")
                else:
                    st.error(f"Ошибка {code}")

with col2:
    if st.button("🚀 Проверить ТИР (Free/Paid)"):
        if not api_key:
            st.warning("Сначала введите ключ!")
        else:
            st.info("Отправляю 20 одновременных запросов...")
            s, l, e = check_tier(api_key)
            
            st.write(f"Успешно: **{s}** | Лимиты: **{l}** | Ошибки: **{e}**")
            
            if s == 20:
                st.balloons()
                st.success("💎 PAID TIER (Платный/Высокий) - 0 ошибок")
            elif l > 0:
                st.warning("🆓 FREE TIER (Лимит 15 RPM сработал)")
            elif e == 20:
                st.error("💀 Ключ мертв")
            else:
                st.warning("Непонятный результат (смешанный)")
import streamlit as st
import sqlite3
import datetime as dt
import os
import shutil
import re

st.set_page_config(page_title="Алабуга Маркет", page_icon="🛍", layout="wide")

CATEGORIES = ["Электроника", "Одежда", "Мебель", "Авто", "Детям", "Спорт", "Другое"]
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

conn = sqlite3.connect("market.db", check_same_thread=False)
cols = [r[1] for r in conn.execute("PRAGMA table_info(items)").fetchall()]
if cols and "max_link" not in cols:
    conn.execute("DROP TABLE items")
    cols = []
if not cols:
    conn.execute("""CREATE TABLE IF NOT EXISTS items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT, category TEXT, price REAL,
        desc TEXT, max_link TEXT, photo TEXT,
        status TEXT DEFAULT 'Активен',
        date TEXT)""")

def add_item(title, category, price, desc, max_link, photo):
    if max_link and not max_link.startswith("http"):
        max_link = "https://" + max_link
    conn.execute("INSERT INTO items (title, category, price, desc, max_link, photo, date) VALUES (?,?,?,?,?,?,?)",
                 (title, category, price, desc, max_link, photo, dt.date.today().strftime("%d.%m.%Y")))
    conn.commit()

def get_items(category="Все", search=""):
    q = "SELECT * FROM items WHERE status = 'Активен'"
    params = []
    if category != "Все":
        q += " AND category = ?"
        params.append(category)
    if search:
        q += " AND (title LIKE ? OR desc LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    q += " ORDER BY id DESC"
    return conn.execute(q, params).fetchall()

# Логотип Алабуги Политех (файл logo.png рядом с app.py; если файла нет — текстовый заголовок)
if os.path.exists("logo.png"):
    c_logo, c_title = st.columns([1, 4])
    with c_logo:
        st.image("logo.png", width=120)
    with c_title:
        st.markdown("## 🛍 Алабуга Маркет")
        st.caption("Покупай и продавай вещи в Алабуге")
else:
    st.title("🛍 Алабуга Маркет")
    st.caption("Покупай и продавай вещи в Алабуге · положи logo.png рядом с app.py, чтобы показать логотип Алабуги Политех")

tab_catalog, tab_add, tab_admin = st.tabs(["📢 Каталог", "➕ Продать вещь", "🔒 Админ"])

with tab_catalog:
    c1, c2 = st.columns([2, 3])
    search = c1.text_input("Поиск", placeholder="Например: велосипед")
    category = c2.selectbox("Категория", ["Все"] + CATEGORIES)
    items = get_items(category, search)
    if not items:
        st.info("Пока ничего не найдено. Добавь первое объявление во вкладке «Продать вещь»!")
    cols = st.columns(3)
    for i, (id_, title, cat, price, desc, max_link, photo, status, date) in enumerate(items):
        with cols[i % 3]:
            with st.container(border=True):
                if photo and os.path.exists(photo):
                    st.image(photo, use_container_width=True)
                st.subheader(title)
                st.write(f"📂 {cat} · 📅 {date}")
                st.markdown(f"### {price:,.0f} ₽".replace(",", " "))
                st.write(desc[:120] + ("…" if len(desc) > 120 else ""))
                if max_link and st.link_button("💬 Написать в MAX", max_link):
                    pass

with tab_add:
    st.header("Новое объявление")
    title = st.text_input("Что продаёшь?")
    cat = st.selectbox("Категория", CATEGORIES)
    price = st.number_input("Цена, ₽", min_value=0, step=100)
    desc = st.text_area("Описание")
    max_link = st.text_input("Ссылка на MAX", placeholder="max.ru/u/твой_профиль")
    photo_file = st.file_uploader("Фото товара", type=["jpg", "jpeg", "png", "webp"])
    if st.button("Опубликовать", type="primary"):
        if not title or not max_link:
            st.error("Заполни название и ссылку на MAX")
        else:
            photo_path = ""
            if photo_file:
                ext = os.path.splitext(photo_file.name)[1].lower() or ".jpg"
                photo_path = os.path.join(UPLOAD_DIR, f"{dt.datetime.now().strftime('%Y%m%d%H%M%S%f')}{ext}")
                with open(photo_path, "wb") as f:
                    shutil.copyfileobj(photo_file, f)
            add_item(title, cat, price, desc, max_link, photo_path)
            st.success("Объявление опубликовано! Смотри во вкладке «Каталог»")

with tab_admin:
    st.header("Панель администратора")
    pwd = st.text_input("Пароль админа", type="password")
    if pwd == "alabuga2026":
        rows = conn.execute("SELECT id, title, price, status, photo FROM items ORDER BY id DESC").fetchall()
        for id_, title, price, status, photo in rows:
            c1, c2, c3 = st.columns([4, 1, 1])
            c1.write(f"**{title}** — {price:,.0f} ₽ ({status})".replace(",", " "))
            if c2.button("Продан", key=f"sold_{id_}"):
                conn.execute("UPDATE items SET status='Продан' WHERE id=?", (id_,))
                conn.commit()
                st.rerun()
            if c3.button("🗑", key=f"del_{id_}"):
                if photo and os.path.exists(photo):
                    os.remove(photo)
                conn.execute("DELETE FROM items WHERE id=?", (id_,))
                conn.commit()
                st.rerun()
    elif pwd:
        st.warning("Неверный пароль")

conn.close()

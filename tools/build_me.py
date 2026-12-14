#!/usr/bin/env python3
"""Собирает черногорский раздел сайта: site/me/ (русский) и site/me/sr/ (сербский, латиница, иекавица).

Запуск: python3 tools/build_me.py
Правка цен и контактов — в константах ниже (PRICES — общие для обоих языков), затем перезапуск и push в main.
Скрипт также ставит переключатель «Грузия / Черногория» и hreflang на грузинские страницы
(повторный запуск ничего не дублирует).
"""
import html
import json
import re
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
BASE = "https://montebuild.com"
TODAY = "2026-12-14"

# ---------- контакты Черногории ----------
WA = "995595019615"         # WhatsApp Олега, только цифры с кодом страны (тот же, что в Грузии)
TG = "+995595019615"        # Telegram Олега: ник без @ или номер с +
ADDRESS_SR = "Ulica Stjepana Mitrova Ljubiše 54, Sutomore 85355, Crna Gora"
ADDRESS_RU = "ул. Стьепана Митрова Любише, 54, Сутоморе 85355, Черногория"
CITIES = ["Sutomore", "Bar", "Budva", "Tivat", "Kotor"]
TG_URL = f"https://t.me/{TG}"
TG_IS_PHONE = TG.startswith("+")

esc = lambda s: html.escape(s, quote=True)

# ---------- адреса страниц: ключ → (русский URL, сербский URL) ----------
URLS = {
    "home": ("/me/", "/me/sr/"),
    "paint": ("/me/malyarnye-raboty/", "/me/sr/molerski-radovi/"),
    "deco": ("/me/shtukaturka/", "/me/sr/dekorativne-tehnike/"),
    "elec": ("/me/elektroprovodka/", "/me/sr/elektroinstalacije/"),
    "mold": ("/me/udalenie-pleseni/", "/me/sr/uklanjanje-budji/"),
    "reno": ("/me/upravlenie-remontom/", "/me/sr/upravljanje-renoviranjem/"),
    "watch": ("/me/prismotr-za-kvartiroj/", "/me/sr/nadzor-stana/"),
    "rent": ("/me/upravlenie-arendoj/", "/me/sr/upravljanje-izdavanjem/"),
    "prices": ("/me/ceny/", "/me/sr/cjenovnik/"),
    "contacts": ("/me/kontakty/", "/me/sr/kontakt/"),
}
LANGS = ("ru", "sr")
U = lambda key, lang: URLS[key][LANGS.index(lang)]

# грузинская страница ↔ черногорская (ключ)
GE_PAIRS = {"/": "home", "/malyarnye-raboty/": "paint", "/venecianskaya-shtukaturka/": "deco",
            "/dekorativnaya-shtukaturka/": "deco", "/elektroprovodka/": "elec", "/udalenie-pleseni/": "mold",
            "/upravlenie-remontom/": "reno", "/prismotr-za-kvartiroj/": "watch", "/ceny/": "prices", "/kontakty/": "contacts"}
KEY_TO_GE = {}
for _ge, _k in GE_PAIRS.items():
    KEY_TO_GE.setdefault(_k, _ge)

# ---------- цены (за работу, «от», евро) ----------
# (ключ страницы, (ru название, ru единица), (sr название, sr единица), цена ru, цена sr)
PRICES = [
    ("paint", ("Покраска стен по готовому основанию (2 слоя)", "за м²"), ("Krečenje zidova na pripremljenoj podlozi (2 ruke)", "po m²"), "от 4 €", "od 4 €"),
    ("paint", ("Подготовка и покраска стен, уровень Q3", "за м² стены"), ("Priprema i krečenje zidova, nivo Q3", "po m² zida"), "от 12 €", "od 12 €"),
    ("paint", ("Уровень Q3+ (Q3 со стеклохолстом)", "за м² стены"), ("Nivo Q3+ (Q3 sa staklenim voalom)", "po m² zida"), "от 20 €", "od 20 €"),
    ("paint", ("Уровень Q4 (под косой свет и глянец)", "за м² стены"), ("Nivo Q4 (za bočno svjetlo i sjajne boje)", "po m² zida"), "от 28 €", "od 28 €"),
    ("paint", ("Покраска потолка (2 слоя)", "за м²"), ("Krečenje plafona (2 ruke)", "po m²"), "от 4 €", "od 4 €"),
    ("deco", ("Венецианская и декоративная штукатурка", "за м²"), ("Venecijaner i dekorativne tehnike", "po m²"), "от 25 €", "od 25 €"),
    ("mold", ("Удаление плесени с обработкой и восстановлением отделки", "за м²"), ("Uklanjanje buđi sa tretmanom i obnovom zida", "po m²"), "от 15 €", "od 15 €"),
    ("elec", ("Установка розетки или выключателя", "за шт"), ("Ugradnja utičnice ili prekidača", "po komadu"), "от 10 €", "od 10 €"),
    ("elec", ("Электропроводка в квартире под ключ", "за м² квартиры"), ("Elektroinstalacije u stanu po sistemu ključ u ruke", "po m² stana"), "от 25 €", "od 25 €"),
    ("reno", ("Управление ремонтом под ключ", "от сметы ремонта"), ("Upravljanje renoviranjem", "od predračuna renoviranja"), "15%", "15%"),
    ("watch", ("Присмотр за квартирой: 1 / 2 / 4 визита", "в месяц"), ("Nadzor stana: 1 / 2 / 4 obilaska", "mjesečno"), "60 / 100 / 180 €", "60 / 100 / 180 €"),
    ("rent", ("Управление долгосрочной арендой", "от ежемесячной аренды"), ("Upravljanje dugoročnim izdavanjem", "od mjesečne zakupnine"), "10%", "10%"),
    ("rent", ("Поиск жильца для долгосрочной аренды", "разово"), ("Pronalazak zakupca za dugoročni zakup", "jednokratno"), "50% первого месяца", "50% prve zakupnine"),
    ("rent", ("Управление посуточной арендой: базовый / полный", "от дохода с аренды"), ("Upravljanje kratkoročnim izdavanjem: osnovni / puni", "od prihoda od izdavanja"), "15% / 25%", "15% / 25%"),
]

# ---------- интерфейс ----------
UI = {
    "ru": dict(
        html_lang="ru", hreflang="ru-ME", og_locale="ru_RU", skip="Перейти к содержанию", crumbs_label="Навигационная цепочка",
        home_crumb="Черногория", menu_label="Основное меню", menu_btn="Меню", menu_open="Открыть меню",
        logo_alt="MonteBuild Черногория — главная", faq_h="Частые вопросы", others_h="Другие услуги в Черногории",
        form_h="Напишите нам", form_p="Опишите задачу и пришлите фото — ответим в WhatsApp или Telegram, договоримся об осмотре и пришлём смету в евро.",
        f_name="Ваше имя", f_phone="Телефон, WhatsApp или Telegram", f_service="Что нужно сделать", f_choose="Выберите услугу",
        f_msg="Город, площадь, сроки — по желанию", f_btn="Отправить в WhatsApp", wa_write="Написать в WhatsApp", wa_write_short="написать в WhatsApp", tg_write="написать в Telegram",
        footer_brand="MonteBuild · Черногория", footer_p="Отделочные работы, управление ремонтом и арендой на побережье Черногории. Работаем по договору, цены в евро.",
        address=ADDRESS_RU, area="Побережье Черногории: Сутоморе, Бар, Будва, Тиват, Котор. Подгорица — по договорённости.",
        footer_svc_h="Услуги в Черногории", footer_co_h="Компания",
        footer_links=[("/me/ceny/", "Цены в евро"), ("/me/kontakty/", "Контакты"), ("/portfolio/", "Портфолио"), ("/blog/", "Блог"), ("/me/sr/", "Verzija na srpskom"), ("/", "MonteBuild в Грузии")],
        privacy="Политика конфиденциальности", wa_text="Здравствуйте! Пишу с сайта MonteBuild (Черногория).",
        hero_place="Черногория · цены в евро", all_prices="Все цены", country="Страна:", ge="Грузия", me="Черногория", lang_label="Язык:",
        menu=[("paint", "Малярные работы"), ("reno", "Управление ремонтом"), ("rent", "Управление арендой"), ("elec", "Электрика"), ("prices", "Цены"), ("contacts", "Контакты")],
        services=[("paint", "Малярные работы Q3–Q4", "Шпатлёвка, шлифовка и покраска стен и потолков с проверкой в косом свете. От 12 €/м²."),
                  ("deco", "Венецианская и декоративная штукатурка", "Мрамор, шёлк, бетон, травертин. От 25 €/м²."),
                  ("elec", "Электропроводка", "Разводка, замена проводки, щит, розетки и свет. От 25 €/м²."),
                  ("mold", "Удаление плесени", "Ищем причину сырости, снимаем поражённые слои, восстанавливаем отделку. От 15 €/м²."),
                  ("reno", "Управление ремонтом под ключ", "Подрядчики, материалы, контроль и фотоотчёты по этапам. 15% от сметы."),
                  ("watch", "Присмотр за квартирой", "1–4 осмотра в месяц с фото- и видеоотчётом. От 60 €/мес."),
                  ("rent", "Управление арендой", "Долгосрочная и посуточная аренда вашей квартиры. От 10% от аренды.")],
        options=["Малярные работы", "Венецианская / декоративная штукатурка", "Электропроводка", "Удаление плесени",
                 "Управление ремонтом", "Присмотр за квартирой", "Управление арендой", "Другое"],
        steps_h="Как проходят работы",
        steps=[("Заявка", "Пишете в WhatsApp или Telegram, присылаете фото и описание задачи."),
               ("Осмотр и смета", "Приезжаем на объект, снимаем размеры и присылаем смету в евро."),
               ("Договор", "Фиксируем цену, сроки и уровень качества в договоре — можно дистанционно."),
               ("Работы", "Выполняем работы и присылаем фото- и видеоотчёты по ходу."),
               ("Сдача", "Принимаем работу вместе с вами или по видео, подписываем акт.")],
        price_head=("Работа", "Цена работы"),
        biz_desc="Малярные работы, декоративная штукатурка, электропроводка, удаление плесени, управление ремонтом, присмотр за квартирой и управление арендой на побережье Черногории. Цены в евро, работа по договору.",
    ),
    "sr": dict(
        html_lang="sr-Latn", hreflang="sr-ME", og_locale="sr_RS", skip="Pređi na sadržaj", crumbs_label="Navigacija",
        home_crumb="Crna Gora", menu_label="Glavni meni", menu_btn="Meni", menu_open="Otvori meni",
        logo_alt="MonteBuild Crna Gora — početna", faq_h="Česta pitanja", others_h="Ostale usluge u Crnoj Gori",
        form_h="Pišite nam", form_p="Opišite posao i pošaljite fotografije — odgovaramo na WhatsApp-u ili Telegramu, dogovaramo pregled i šaljemo predračun u eurima.",
        f_name="Vaše ime", f_phone="Telefon, WhatsApp ili Telegram", f_service="Šta je potrebno uraditi", f_choose="Izaberite uslugu",
        f_msg="Grad, površina, rokovi — po želji", f_btn="Pošalji na WhatsApp", wa_write="Pišite na WhatsApp", wa_write_short="pišite na WhatsApp", tg_write="pišite na Telegram",
        footer_brand="MonteBuild · Crna Gora", footer_p="Završni radovi, upravljanje renoviranjem i izdavanjem na crnogorskom primorju. Radimo po ugovoru, cijene su u eurima.",
        address=ADDRESS_SR, area="Crnogorsko primorje: Sutomore, Bar, Budva, Tivat, Kotor. Podgorica — po dogovoru.",
        footer_svc_h="Usluge u Crnoj Gori", footer_co_h="Kompanija",
        footer_links=[("/me/sr/cjenovnik/", "Cjenovnik u eurima"), ("/me/sr/kontakt/", "Kontakt"), ("/me/", "Verzija na ruskom"), ("/", "MonteBuild u Gruziji")],
        privacy="Politika privatnosti", wa_text="Zdravo! Pišem sa sajta MonteBuild (Crna Gora).",
        hero_place="Crna Gora · cijene u eurima", all_prices="Sve cijene", country="Država:", ge="Gruzija", me="Crna Gora", lang_label="Jezik:",
        menu=[("paint", "Molerski radovi"), ("reno", "Renoviranje"), ("rent", "Izdavanje stana"), ("elec", "Elektroinstalacije"), ("prices", "Cjenovnik"), ("contacts", "Kontakt")],
        services=[("paint", "Molerski radovi Q3–Q4", "Gletovanje, brušenje i krečenje zidova i plafona uz provjeru bočnim svjetlom. Od 12 €/m²."),
                  ("deco", "Venecijaner i dekorativne tehnike", "Mermer, svila, beton, travertino. Od 25 €/m²."),
                  ("elec", "Elektroinstalacije", "Razvod, zamjena instalacija, razvodna tabla, utičnice i rasvjeta. Od 25 €/m²."),
                  ("mold", "Uklanjanje buđi", "Tražimo uzrok vlage, skidamo oštećene slojeve i obnavljamo zid. Od 15 €/m²."),
                  ("reno", "Upravljanje renoviranjem", "Izvođači, materijal, kontrola i foto-izvještaji po fazama. 15% od predračuna."),
                  ("watch", "Nadzor stana", "1–4 obilaska mjesečno uz foto i video izvještaj. Od 60 € mjesečno."),
                  ("rent", "Upravljanje izdavanjem", "Dugoročno i kratkoročno izdavanje vašeg stana. Od 10% od zakupnine.")],
        options=["Molerski radovi", "Venecijaner / dekorativne tehnike", "Elektroinstalacije", "Uklanjanje buđi",
                 "Upravljanje renoviranjem", "Nadzor stana", "Upravljanje izdavanjem", "Drugo"],
        steps_h="Kako teku radovi",
        steps=[("Upit", "Pišete na WhatsApp ili Telegram i šaljete fotografije i opis posla."),
               ("Pregled i predračun", "Dolazimo na objekat, mjerimo i šaljemo predračun u eurima."),
               ("Ugovor", "Cijenu, rokove i nivo kvaliteta definišemo ugovorom — može i na daljinu."),
               ("Radovi", "Izvodimo radove i šaljemo foto i video izvještaje tokom posla."),
               ("Predaja", "Radove preuzimate sa nama ili putem video poziva, potpisujemo zapisnik.")],
        price_head=("Rad", "Cijena rada"),
        biz_desc="Molerski radovi, dekorativne tehnike, elektroinstalacije, uklanjanje buđi, upravljanje renoviranjem, nadzor stana i upravljanje izdavanjem na crnogorskom primorju. Cijene u eurima, rad po ugovoru.",
    ),
}

WA_SVG = ('<svg viewBox="0 0 24 24" width="28" height="28" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18.2a8.2 8.2 0 0 1-4.2-1.1l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.8 11.8 0 0 0 4.5 4c1.7.7 2.3.8 3.2.6a2.7 2.7 0 0 0 1.8-1.2 2.2 2.2 0 0 0 .1-1.3c0-.1-.2-.2-.4-.3Z"/></svg>')


def wa_url(lang):
    return f"https://wa.me/{WA}?text={quote(UI[lang]['wa_text'])}"


def tg_label():
    return "Telegram" if TG_IS_PHONE else f"Telegram @{TG}"


def _a(href, txt, on, hl):
    cur = ' aria-current="true"' if on else ""
    return f'<a href="{href}" hreflang="{hl}"{cur}>{txt}</a>'


def switch(current, key=None, lang=None):
    """Полоса «Страна» (и «Язык» на черногорских страницах). Для грузинских страниц key/lang не передаются."""
    if lang is None:
        k = GE_PAIRS.get(current)
        me_href = U(k, "ru") if k else "/me/"
        return ('<div class="country-bar"><div class="wrap country-row"><span class="country-label">Страна:</span>'
                + _a(current, "Грузия", True, "ru") + _a(me_href, "Черногория", False, "ru-ME") + "</div></div>")
    ui = UI[lang]
    ge_href = KEY_TO_GE.get(key, "/")
    return ('<div class="country-bar"><div class="wrap country-row">'
            f'<span class="country-label">{ui["country"]}</span>' + _a(ge_href, ui["ge"], False, "ru") + _a(U(key, lang), ui["me"], True, ui["hreflang"])
            + f'<span class="country-sep" aria-hidden="true"></span><span class="country-label">{ui["lang_label"]}</span>'
            + _a(U(key, "ru"), "RU", lang == "ru", "ru-ME") + _a(U(key, "sr"), "SR", lang == "sr", "sr-ME")
            + "</div></div>")


def business_ld(lang):
    return {
        "@type": "HomeAndConstructionBusiness", "@id": f"{BASE}/me/#business", "name": "MonteBuild Montenegro",
        "url": f"{BASE}{U('home', lang)}", "logo": f"{BASE}/assets/logo.png", "image": [f"{BASE}/assets/og-image.jpg"],
        "description": UI[lang]["biz_desc"],
        "address": {"@type": "PostalAddress", "streetAddress": "Ulica Stjepana Mitrova Ljubiše 54", "addressLocality": "Sutomore",
                    "postalCode": "85355", "addressCountry": "ME"},
        "areaServed": [{"@type": "City", "name": c} for c in CITIES] + [{"@type": "Country", "name": "Montenegro"}],
        "currenciesAccepted": "EUR", "parentOrganization": {"@id": f"{BASE}/#business"},
        "sameAs": ["https://instagram.com/monte_build_", TG_URL],
    }


def page(key, lang, p):
    ui = UI[lang]
    url = U(key, lang)
    full = BASE + url
    ge = KEY_TO_GE.get(key)
    alt = (f'<link rel="alternate" hreflang="ru-ME" href="{BASE}{U(key, "ru")}">\n'
           f'<link rel="alternate" hreflang="sr-ME" href="{BASE}{U(key, "sr")}">\n'
           + (f'<link rel="alternate" hreflang="ru" href="{BASE}{ge}">\n<link rel="alternate" hreflang="x-default" href="{BASE}{ge}">\n'
              if ge else f'<link rel="alternate" hreflang="x-default" href="{BASE}{U(key, "ru")}">\n'))
    graph = [business_ld(lang)]
    crumbs = [{"@type": "ListItem", "position": 1, "name": ui["home_crumb"], "item": f"{BASE}{U('home', lang)}"}]
    if key != "home":
        crumbs.append({"@type": "ListItem", "position": 2, "name": p["crumb"], "item": full})
    graph.append({"@type": "BreadcrumbList", "itemListElement": crumbs})
    faq = p.get("faq")
    if faq:
        graph.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    if p.get("ld"):
        graph.append(p["ld"])
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    menu = "".join(f'<li><a href="{U(k, lang)}"' + (' aria-current="page"' if k == key else "") + f'>{t}</a></li>' for k, t in ui["menu"])
    crumbs_html = "" if key == "home" else (f'<nav class="crumbs wrap" aria-label="{ui["crumbs_label"]}"><a href="{U("home", lang)}">{ui["home_crumb"]}</a> '
                                            f'<span aria-hidden="true">/</span> <span>{p["crumb"]}</span></nav>\n')
    opts = "".join(("<option selected>" if o == p.get("option") else "<option>") + f"{o}</option>" for o in ui["options"])
    faq_html = ""
    if faq:
        faq_html = (f'<section class="band"><div class="wrap narrow"><h2>{ui["faq_h"]}</h2><div class="faq">'
                    + "".join(f"<details><summary><h3>{esc(q)}</h3></summary><p>{esc(a)}</p></details>" for q, a in faq)
                    + "</div></div></section>\n")
    others = "".join(f'<a class="svc" href="{U(k, lang)}"><h3>{t}</h3><p>{d}</p></a>' for k, t, d in ui["services"] if k != key)
    others_html = "" if key in ("home", "prices", "contacts") else f'<section class="band band-soft"><div class="wrap"><h2>{ui["others_h"]}</h2><div class="svc-grid">{others}</div></div></section>\n'
    WAU = wa_url(lang)
    svc_links = "".join(f'<li><a href="{U(k, lang)}">{t}</a></li>' for k, t, _ in ui["services"])
    co_links = "".join(f'<li><a href="{h}">{t}</a></li>' for h, t in ui["footer_links"])
    return f"""<!doctype html>
<html lang="{ui['html_lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(p['title'])}</title>
<meta name="description" content="{esc(p['desc'])}">
<link rel="canonical" href="{full}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
{alt}<meta property="og:type" content="website">
<meta property="og:site_name" content="MonteBuild">
<meta property="og:locale" content="{ui['og_locale']}">
<meta property="og:title" content="{esc(p['title'])}">
<meta property="og:description" content="{esc(p['desc'])}">
<meta property="og:url" content="{full}">
<meta property="og:image" content="{BASE}/assets/og-image.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="geo.region" content="ME">
<meta name="geo.placename" content="Sutomore">
<meta name="theme-color" content="#121613">
<link rel="icon" type="image/png" sizes="48x48" href="/assets/favicon-48.png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Onest:wght@400;500;700;800&display=swap">
<link rel="stylesheet" href="/assets/site.css">
<script type="application/ld+json">{ld}</script>
</head>
<body>
<a class="skip" href="#main">{ui['skip']}</a>
<header class="site-header">
{switch(url, key, lang)}
<div class="wrap header-row">
<a class="logo" href="{U('home', lang)}"><img src="/assets/logo-240.webp" alt="{ui['logo_alt']}" width="52" height="44"></a>
<nav aria-label="{ui['menu_label']}"><details class="menu"><summary aria-label="{ui['menu_open']}">{ui['menu_btn']}</summary><ul>{menu}</ul></details><ul class="menu-inline">{menu}</ul></nav>
<a class="btn btn-green header-cta" href="{WAU}">WhatsApp</a>
</div>
</header>
<main id="main">
{crumbs_html}{p['main']}{faq_html}{others_html}<section class="band band-dark" id="zayavka">
<div class="wrap form-grid">
<div>
<h2>{ui['form_h']}</h2>
<p>{ui['form_p']}</p>
<p class="form-alt"><a href="{WAU}">WhatsApp</a> · <a href="{TG_URL}" rel="noopener">{tg_label()}</a></p>
</div>
<form class="lead-form" data-wa="{WA}">
<label>{ui['f_name']}<input name="name" autocomplete="name" required></label>
<label>{ui['f_phone']}<input name="phone" autocomplete="tel" required></label>
<label>{ui['f_service']}<select name="service"><option value="">{ui['f_choose']}</option>{opts}</select></label>
<label>{ui['f_msg']}<textarea name="msg" rows="3"></textarea></label>
<button class="btn btn-green" type="submit">{ui['f_btn']}</button>
<noscript><p><a href="{WAU}">{ui['wa_write']}</a></p></noscript>
</form>
</div>
</section>
</main>
<footer class="site-footer">
<div class="wrap footer-grid">
<div><p class="footer-brand">{ui['footer_brand']}</p><p>{ui['footer_p']}</p>
<p>{ui['address']}</p><p>{ui['area']}</p>
<p><a href="{WAU}">WhatsApp</a> · <a href="{TG_URL}" rel="noopener">{tg_label()}</a><br><a href="https://instagram.com/monte_build_" rel="noopener">Instagram @monte_build_</a></p></div>
<div><p class="footer-h">{ui['footer_svc_h']}</p><ul>{svc_links}</ul></div>
<div><p class="footer-h">{ui['footer_co_h']}</p><ul>{co_links}</ul></div>
</div>
<div class="wrap footer-bottom">© 2019–2026 MonteBuild · <a href="/privacy/">{ui['privacy']}</a></div>
</footer>
<a class="wa-float" href="{WAU}" aria-label="{ui['wa_write']}">{WA_SVG}</a>
<script src="/assets/site.js" defer></script>
</body>
</html>
"""


# ---------- помощники разметки ----------
def hero(lang, h1, lead, img, alt, cta, w=960, h=1280):
    ui = UI[lang]
    return (f'<section class="page-hero wrap">\n<div class="page-hero-text">\n<p class="hero-place">{ui["hero_place"]}</p>\n<h1>{h1}</h1>\n<p class="lead">{lead}</p>\n'
            f'<div class="actions"><a class="btn btn-green" href="#zayavka">{cta}</a><a class="btn btn-line" href="{U("prices", lang)}">{ui["all_prices"]}</a></div>\n</div>\n'
            f'<figure class="page-hero-img"><img src="/assets/{img}" alt="{esc(alt)}" width="{w}" height="{h}" fetchpriority="high"></figure>\n</section>\n')


def two_col(left_h, left_items, right_h, right_items, price_h=None, price_text=None):
    li = lambda items: "".join(f"<li>{x}</li>" for x in items)
    price = f'<h2 class="mt">{price_h}</h2><p>{price_text}</p>' if price_h else ""
    return (f'<section class="band"><div class="wrap two-col">\n<div><h2>{left_h}</h2><ul class="checks">{li(left_items)}</ul></div>\n'
            f'<div><h2>{right_h}</h2><ul class="checks">{li(right_items)}</ul>{price}</div>\n</div></section>\n')


def text_band(h, paras, soft=True):
    return (f'<section class="band{" band-soft" if soft else ""}"><div class="wrap narrow"><h2>{h}</h2>'
            + "".join(f"<p>{p}</p>" for p in paras) + "</div></section>\n")


def steps(lang, h=None):
    ui = UI[lang]
    return (f'<section class="band"><div class="wrap"><h2>{h or ui["steps_h"]}</h2><ol class="steps">'
            + "".join(f"<li><h3>{t}</h3><p>{d}</p></li>" for t, d in ui["steps"]) + "</ol></div></section>\n")


def table2(rows, head):
    """Две колонки: название + мелкая подпись, цена — не уезжает за экран на телефоне."""
    body = "".join(f"<tr><th scope='row'>{a}<br><span class=\"unit\">{b}</span></th><td>{c}</td></tr>" for a, b, c in rows)
    return (f'<div class="table-scroll"><table class="ptable ptable2"><thead><tr>' + "".join(f'<th scope="col">{x}</th>' for x in head)
            + f"</tr></thead><tbody>{body}</tbody></table></div>")


def table(rows, head):
    body = "".join(f"<tr><th scope='row'>{a}</th><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return (f'<div class="table-scroll"><table class="ptable"><thead><tr>' + "".join(f'<th scope="col">{x}</th>' for x in head)
            + f"</tr></thead><tbody>{body}</tbody></table></div>")


def service_ld(key, lang, name, desc, stype, offers=None):
    d = {"@type": "Service", "name": name, "url": BASE + U(key, lang), "description": desc, "serviceType": stype,
         "provider": {"@id": f"{BASE}/me/#business"}, "areaServed": [{"@type": "City", "name": c} for c in CITIES]}
    if offers:
        d["offers"] = offers
    return d


def offer(price, unit, name=None):
    o = {"@type": "Offer", "priceCurrency": "EUR", "priceSpecification": {"@type": "UnitPriceSpecification", "minPrice": str(price), "priceCurrency": "EUR", "unitText": unit}}
    if name:
        o["name"] = name
    return o


def pct_offer(name, desc):
    return {"@type": "Offer", "name": name, "description": desc, "priceCurrency": "EUR"}


def services_grid(lang):
    return "".join(f'<a class="svc" href="{U(k, lang)}"><h3>{t}</h3><p>{d}</p></a>' for k, t, d in UI[lang]["services"])


def prices_table(lang):
    i = LANGS.index(lang)
    rows = [(f'<a href="{U(k, lang)}">{(ru, sr)[i][0]}</a>', (ru, sr)[i][1], (pru, psr)[i]) for k, ru, sr, pru, psr in PRICES]
    return table2(rows, UI[lang]["price_head"])


def contacts_main(lang, h1, lead, addr_dt, area_dt, map_title, addr_html):
    ui = UI[lang]
    tg_txt = ui["tg_write"] if TG_IS_PHONE else "@" + TG
    q = quote("Stjepana Mitrova Ljubiše 54, Sutomore, Montenegro")
    return ('<section class="page-hero wrap single"><div class="page-hero-text">\n'
            f'<h1>{h1}</h1>\n<p class="lead">{lead}</p>\n</div></section>\n'
            f'<section class="band"><div class="wrap two-col">\n<dl class="contacts">\n<dt>WhatsApp</dt><dd><a href="{wa_url(lang)}">{ui["wa_write_short"]}</a></dd>\n'
            f'<dt>Telegram</dt><dd><a href="{TG_URL}" rel="noopener">{tg_txt}</a></dd>\n<dt>Instagram</dt><dd><a href="https://instagram.com/monte_build_" rel="noopener">@monte_build_</a></dd>\n'
            f'<dt>{addr_dt}</dt><dd>{addr_html}</dd>\n<dt>{area_dt}</dt><dd>{ui["area"]}</dd>\n</dl>\n'
            f'<div><iframe class="map" title="{map_title}" src="https://www.google.com/maps?q={q}&output=embed" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe></div>\n</div></section>\n')


# =====================================================================
# РУССКИЙ
# =====================================================================
def pages_ru():
    L = "ru"
    P = {}
    P["home"] = dict(
        title="Ремонт и управление недвижимостью в Черногории — цены в евро | MonteBuild",
        desc="MonteBuild в Черногории: покраска Q3 от 12 €/м², декоративная штукатурка, электрика, удаление плесени, управление ремонтом и арендой. Будва, Бар, Тиват, Котор.",
        crumb="Черногория",
        main=f"""<section class="hero">
<div class="wrap hero-grid">
<div class="hero-text">
<p class="hero-place">Черногория · Сутоморе, Бар, Будва, Тиват, Котор</p>
<h1>Ремонт, отделка и управление недвижимостью в Черногории</h1>
<p class="lead">Красим стены уровней Q3–Q4, делаем декоративную штукатурку, электрику и удаляем плесень. Берём на себя ремонт целиком, присматриваем за квартирой, пока вас нет, и сдаём её в аренду. Цены в евро, работа по договору, фото- и видеоотчёты.</p>
<div class="actions"><a class="btn btn-green" href="#zayavka">Получить смету</a><a class="btn btn-ghost" href="/me/ceny/">Цены в евро</a></div>
<dl class="facts-row">
<div><dt>с 2019</dt><dd>MonteBuild работает в Грузии</dd></div>
<div><dt>от 12 €</dt><dd>покраска Q3 за м²</dd></div>
<div><dt>RU, EN</dt><dd>языки общения</dd></div>
</dl>
</div>
<figure class="hero-img"><img src="/assets/work-05.webp" alt="Квартира в новостройке с панорамными окнами на море после покраски стен — объект MonteBuild" width="960" height="1280" fetchpriority="high"><figcaption>Покраска стен в квартире у моря — работа MonteBuild</figcaption></figure>
</div>
</section>
<section class="band"><div class="wrap">
<h2>Услуги в Черногории</h2>
<p class="narrow">Отдельные работы или полный цикл: от отделки до сдачи квартиры в аренду. Работаем с владельцами, которые живут в Черногории и за её пределами.</p>
<div class="svc-grid">{services_grid(L)}</div>
</div></section>
<section class="band band-soft"><div class="wrap two-col">
<div><h2>Для владельцев, которые живут не в Черногории</h2>
<p>Многие квартиры на побережье пустуют большую часть года. Мы закрываем весь цикл: ремонт под контролем с фотоотчётами, регулярный присмотр за квартирой и сдача в аренду с ежемесячным отчётом. Решения согласуем с вами онлайн.</p>
<p><a class="link" href="/me/upravlenie-arendoj/">Управление арендой</a> · <a class="link" href="/me/prismotr-za-kvartiroj/">Присмотр за квартирой</a></p></div>
<div><h2>Сырость у моря — наш профиль</h2>
<p>Квартиры у Адриатики зимой страдают от конденсата и плесени, особенно закрытые и без отопления. В Батуми, самом влажном городе Грузии, мы много лет работаем с той же проблемой: ищем причину, а не закрашиваем пятно.</p>
<p><a class="link" href="/me/udalenie-pleseni/">Удаление плесени</a></p></div>
</div></section>
{steps(L, "Как мы работаем")}""",
        faq=[("В каких городах вы работаете?", "На побережье Черногории: Сутоморе, Бар, Будва, Тиват, Котор. Подгорица — по договорённости."),
             ("Цены указаны с материалами?", "Нет, цены указаны за работу. Материалы оплачиваются отдельно — можем подобрать и закупить их сами."),
             ("Можно ли сделать ремонт, если я не в Черногории?", "Да. Смету и договор согласуем онлайн, по ходу работ присылаем фото- и видеоотчёты.")])

    P["paint"] = dict(
        title="Малярные работы в Черногории — покраска стен от 12 €/м² | MonteBuild",
        desc="Подготовка и покраска стен в Черногории: уровни Q3 от 12 €/м², Q3+ от 20 €/м², Q4 от 28 €/м². Будва, Бар, Тиват, Котор, Сутоморе. Работа по договору.",
        crumb="Малярные работы", option="Малярные работы",
        main=hero(L, "Малярные работы в Черногории: Q3, Q3+ и Q4",
                  "Шпатлюем, шлифуем и красим стены и потолки так, чтобы поверхность выдерживала проверку боковым светом. Уровень качества фиксируем в договоре. Цены за работу: Q3 — от 12 €/м², Q4 — от 28 €/м².",
                  "work-03-crop.webp", "Стена после покраски уровня Q4 под прожектором в косом свете — проверка качества поверхности", "Получить смету")
        + two_col("Что входит в работу", ["Защита пола, окон и мебели плёнкой", "Грунтовка и шпатлёвка в нужное число слоёв", "Шлифовка и контроль лампой бокового света", "Стеклохолст против трещин для уровня Q3+", "Покраска в 2 слоя и уборка"],
                  "Какой уровень выбрать", ["Покраска по готовому основанию — от 4 €/м²: освежить стены перед арендой", "Q3 — от 12 €/м²: гладкие стены для жилого ремонта", "Q3+ — от 20 €/м²: Q3 со стеклохолстом для новостроек", "Q4 — от 28 €/м²: под глянцевую краску и подсветку"],
                  "Сколько стоит", "Цены указаны за работу без материалов. Точную стоимость считаем после осмотра стен и фиксируем в договоре.")
        + text_band("Почему мы проверяем стены в косом свете", ["При обычном освещении стена может казаться ровной, а вечером под бра проявятся волны и следы шпателя. Поэтому мы принимаем каждую стену лампой бокового света, прежде чем красить.", "В новостройках на побережье дом даёт усадку первые годы — для них советуем уровень Q3+ со стеклохолстом, он заметно снижает риск волосяных трещин."])
        + steps(L),
        faq=[("Почему у вас дороже, чем у частного маляра?", "Мы работаем по уровням качества с проверкой в косом свете и фиксируем результат в договоре. Простая покраска по готовым стенам стоит от 4 €/м²."),
             ("Входит ли краска в цену?", "Нет, цены за работу. Можем подобрать и купить материалы или работать с вашими."),
             ("Сколько длится покраска квартиры?", "Зависит от площади и уровня: срок называем в смете после осмотра.")],
        ld=service_ld("paint", L, "Малярные работы Q3–Q4 в Черногории", "Подготовка и покраска стен уровней Q3, Q3+ и Q4.", "House painting",
                      [offer(12, "м²", "Q3"), offer(20, "м²", "Q3+"), offer(28, "м²", "Q4"), offer(4, "м²", "Покраска по готовому основанию")]))

    P["deco"] = dict(
        title="Венецианская и декоративная штукатурка в Черногории от 25 €/м² | MonteBuild",
        desc="Венецианская штукатурка, шёлк, бетон, травертин в Черногории — от 25 €/м² за работу. Подготовка основания, нанесение, полировка и воск. Будва, Бар, Тиват.",
        crumb="Декоративная штукатурка", option="Венецианская / декоративная штукатурка",
        main=hero(L, "Венецианская и декоративная штукатурка в Черногории",
                  "Наносим венецианскую штукатурку под мрамор с ручной полировкой и декоративные покрытия: шёлк, бетон, травертин. Готовим основание по уровню Q3 и выше, чтобы покрытие легло без волн. От 25 €/м² за работу.",
                  "work-06.webp", "Коридор с декоративной штукатуркой с шёлковым эффектом и скрытыми дверями — работа MonteBuild", "Обсудить проект", 828, 944)
        + two_col("Что делаем", ["Венецианская штукатурка под мрамор, полировка и воск", "Шёлк, бетон, травертин, микроцемент", "Выкраски на объекте до начала работ", "Подготовка основания под декоративное покрытие"],
                  "Где уместно", ["Гостиные, коридоры и спальни", "Апартаменты под аренду премиум-класса", "Рестораны, отели, шоурумы", "Акцентные стены и ниши"],
                  "Сколько стоит", "От 25 €/м² за работу. Цена зависит от техники, количества слоёв и состояния стен — называем её после осмотра и выкраски.")
        + steps(L),
        faq=[("Подходит ли венецианская штукатурка для влажного климата?", "Да, если основание сухое и правильно подготовлено. Перед нанесением мы проверяем влажность стены."),
             ("Можно ли посмотреть образцы?", "Да, делаем выкраски на вашей стене или на образце до начала работ.")],
        ld=service_ld("deco", L, "Венецианская и декоративная штукатурка в Черногории", "Венецианская штукатурка и декоративные покрытия.", "Decorative plastering", [offer(25, "м²")]))

    P["elec"] = dict(
        title="Электропроводка в квартире в Черногории — от 25 €/м² | MonteBuild",
        desc="Электромонтаж в Черногории: проводка под ключ от 25 €/м², розетка или выключатель от 10 €, сборка щита, освещение. Будва, Бар, Тиват, Котор, Сутоморе.",
        crumb="Электропроводка", option="Электропроводка",
        main=hero(L, "Электропроводка и электромонтаж в Черногории",
                  "Делаем разводку в новостройках, меняем старую проводку, собираем щиты, ставим розетки и свет. Скрытую проводку снимаем на фото и видео до закрытия стен. Проводка под ключ — от 25 €/м² квартиры.",
                  "work-04.webp", "Собранный электрощит с модульными автоматами и реле напряжения после монтажа электропроводки", "Получить смету")
        + two_col("Что делаем", ["Проект расстановки розеток и света", "Штробление, прокладка кабеля, распаечные коробки", "Сборка щита с автоматами, УЗО и реле напряжения", "Установка розеток, выключателей, светильников", "Фото и схема скрытой проводки для вас"],
                  "Цены за работу", ["Электропроводка под ключ — от 25 €/м² квартиры", "Розетка или выключатель — от 10 €", "Сборка щита — по замеру", "Монтаж освещения — по замеру"]),
        faq=[("Зачем схема и фото проводки?", "Чтобы через годы вы знали, где идёт кабель, и не попали в него при сверлении."),
             ("Работаете в квартирах без мебели и в пустых новостройках?", "Да, это основная часть наших объектов.")],
        ld=service_ld("elec", L, "Электропроводка в Черногории", "Электромонтажные работы в квартирах.", "Electrical installation", [offer(25, "м²", "Проводка под ключ"), offer(10, "шт", "Розетка/выключатель")]))

    P["mold"] = dict(
        title="Удаление плесени в квартире в Черногории — от 15 €/м² | MonteBuild",
        desc="Удаление плесени и грибка в квартирах на побережье Черногории от 15 €/м²: поиск причины сырости, снятие поражённых слоёв, антисептик, восстановление отделки.",
        crumb="Удаление плесени", option="Удаление плесени",
        main=hero(L, "Удаление плесени в квартирах на побережье Черногории",
                  "Зимой в квартирах у моря часто появляются пятна плесени: в углах, у окон, за мебелью. Мы находим причину, снимаем поражённые слои до здорового основания, обрабатываем антисептиком и восстанавливаем отделку. От 15 €/м².",
                  "work-05.webp", "Окрашенная белая стена в квартире новостройки с панорамными окнами на море", "Прислать фото")
        + two_col("Что входит в работу", ["Осмотр и поиск причины: конденсат, протечка, холодный угол, вентиляция", "Замер влажности стены", "Снятие поражённой краски и шпатлёвки", "Антисептическая обработка и противогрибковый грунт", "Восстановление шпатлёвки и покраска влагостойкой краской", "Советы, как не допустить повторного появления"],
                  "Кому подходит", ["Квартирам, которые стоят закрытыми зимой", "Угловым квартирам и первым этажам", "Ванным без нормальной вытяжки", "Квартирам после протечки от соседей"],
                  "Сколько стоит", "От 15 €/м² за работу. Точную цену называем после осмотра — она зависит от глубины поражения.")
        + text_band("Почему плесень возвращается", ["Если просто закрасить пятно, споры остаются в материале стены, а влага никуда не уходит. Поэтому мы всегда говорим, что изменить: проветривание, вытяжку, утепление угла или ремонт протечки.", "Для закрытых на зиму квартир советуем регулярный <a class=\"link\" href=\"/me/prismotr-za-kvartiroj/\">присмотр с проветриванием</a>."]),
        faq=[("Можно ли просто закрасить плесень?", "Нет: краска скрывает пятно на время, споры остаются в стене. Нужно снять поражённые слои и обработать основание."),
             ("Опасна ли плесень?", "Споры плесени могут вызывать аллергию. При симптомах обратитесь к врачу, а обработку стены лучше не откладывать.")],
        ld=service_ld("mold", L, "Удаление плесени в Черногории", "Удаление плесени и восстановление отделки.", "Mold removal", [offer(15, "м²")]))

    P["reno"] = dict(
        title="Управление ремонтом в Черногории под ключ — 15% от сметы | MonteBuild",
        desc="Управление ремонтом квартиры в Черногории за 15% от сметы: подбор подрядчиков, закупка материалов, приёмка этапов, фото- и видеоотчёты. Ремонт без вашего участия.",
        crumb="Управление ремонтом", option="Управление ремонтом",
        main=hero(L, "Управление ремонтом под ключ в Черногории",
                  "Берём ремонт на себя целиком: смета, подбор и проверка подрядчиков, закупка материалов, приёмка каждого этапа, фото- и видеоотчёты. Вы согласуете решения онлайн и платите подрядчикам только за принятые работы. Стоимость — 15% от сметы.",
                  "blog/kak-prinyat-remont-udalenno-1.webp", "Коридор квартиры после ремонта: ровные светлые стены, входная дверь и ламинат — объект готов к приёмке", "Обсудить ремонт")
        + two_col("Что входит", ["Осмотр, план работ и смета", "Поиск и проверка подрядчиков, переговоры по ценам", "Подбор, закупка и доставка материалов, все чеки — вам", "Контроль сроков и качества, приёмка каждого этапа", "Фото- и видеоотчёт по этапам, отдельно — скрытые работы", "Финальная приёмка, уборка, передача ключей"],
                  "Кому подходит", ["Владельцам, которые живут за пределами Черногории", "Покупателям новостроек без отделки", "Инвесторам, которые готовят квартиру под аренду", "Тем, у кого нет времени ездить на объект"],
                  "Сколько стоит", "<strong>15% от сметы ремонта.</strong> Смету согласуем с вами до начала работ, процент фиксируем в договоре.")
        + steps(L, "Как проходит работа"),
        faq=[("Сколько стоит управление ремонтом?", "15% от сметы ремонта. Смету составляем и согласуем до начала работ."),
             ("Можно ли сделать ремонт, если я живу в другой стране?", "Да. Договор и смета согласуются онлайн, по каждому этапу вы получаете отчёт, оплата подрядчикам — после приёмки."),
             ("После ремонта можете сдать квартиру?", "Да, переходим к управлению арендой — долгосрочной или посуточной.")],
        ld=service_ld("reno", L, "Управление ремонтом в Черногории", "Организация и контроль ремонта под ключ.", "Renovation project management",
                      pct_offer("Управление ремонтом", "15% от сметы ремонта")))

    P["watch"] = dict(
        title="Присмотр за квартирой в Черногории — от 60 € в месяц | MonteBuild",
        desc="Присмотр за квартирой в Черногории от 60 € в месяц: 1–4 визита, проверка на протечки, сырость и плесень, проветривание, фото- и видеоотчёт в WhatsApp или Telegram.",
        crumb="Присмотр за квартирой", option="Присмотр за квартирой",
        main=hero(L, "Присмотр за квартирой в Черногории, пока вас нет",
                  "Регулярно приезжаем в вашу квартиру, проверяем её и присылаем фото- и видеоотчёт. Закрытая на зиму квартира у моря быстро набирает сырость: мы проветриваем, ищем протечки и плесень и сообщаем о проблеме сразу. От 60 € в месяц.",
                  "work-05.webp", "Квартира в новостройке с панорамными окнами на море", "Подключить присмотр")
        + two_col("Что делаем при каждом визите", ["Осматриваем комнаты, балкон, окна и входную дверь", "Проверяем на протечки, сырость, конденсат и плесень", "Проверяем щит, свет, сантехнику и бойлер", "Проветриваем квартиру", "Забираем почту и счета", "Присылаем фото- и видеоотчёт в WhatsApp или Telegram"],
                  "Кому подходит", ["Владельцам, которые приезжают только летом", "Инвесторам между арендаторами", "Тем, у кого идёт или закончился ремонт", "Тем, кто хочет вовремя узнать о протечке от соседей"])
        + f'<section class="band band-soft"><div class="wrap narrow"><h2>Цены на присмотр</h2>{table([("Базовый", "1 раз в месяц", "60 €/мес"), ("Стандарт", "2 раза в месяц", "100 €/мес"), ("Плюс", "4 раза в месяц", "180 €/мес")], ("Пакет", "Визиты", "Цена"))}<p>Ремонт, материалы, уборка и срочный выезд оплачиваются отдельно после согласования.</p></div></section>\n',
        faq=[("Сколько стоит присмотр?", "60 € в месяц за 1 визит, 100 € — за 2 визита, 180 € — за 4 визита в месяц."),
             ("Где хранятся ключи?", "Комплект ключей передаётся нам по договору — без них регулярные визиты невозможны."),
             ("Можно ли совместить с арендой?", "Да, если квартира сдаётся через нас, осмотры входят в управление арендой.")],
        ld=service_ld("watch", L, "Присмотр за квартирой в Черногории", "Регулярный осмотр квартиры с фото- и видеоотчётом.", "Property monitoring",
                      [offer(60, "месяц", "1 визит"), offer(100, "месяц", "2 визита"), offer(180, "месяц", "4 визита")]))

    P["rent"] = dict(
        title="Управление арендой квартиры в Черногории — от 10% | MonteBuild",
        desc="Сдадим вашу квартиру в Черногории: долгосрочная аренда — 10% от платы, посуточная — 15% или 25% от дохода. Поиск жильцов, заселение, уборка, ремонт, отчёты.",
        crumb="Управление арендой", option="Управление арендой",
        main=hero(L, "Управление арендой квартиры в Черногории",
                  "Сдаём вашу квартиру и берём на себя всё: поиск жильцов или гостей, договоры, оплату, уборку, мелкий ремонт и ежемесячный отчёт. Долгосрочная аренда — 10% от ежемесячной платы, посуточная — 15% или 25% от дохода.",
                  "work-02.webp", "Квартира с серыми окрашенными стенами и рамками из молдингов после ремонта MonteBuild", "Обсудить квартиру", 797, 1009)
        + f'''<section class="band"><div class="wrap narrow"><h2>Тарифы</h2>
{table2([("Долгосрочная аренда", "сопровождение жильца, оплата, осмотры, мелкий ремонт", "10% от ежемесячной аренды"), ("Поиск жильца (долгосрочно)", "фото, объявления, показы, проверка, договор", "50% первого месяца, разово"), ("Посуточная — базовый", "объявления на площадках, цены, бронирования, общение с гостями", "15% от дохода"), ("Посуточная — полный", "базовый + заселение, уборка и бельё, мелкий ремонт, отчёты", "25% от дохода")], ("Тариф", "Стоимость"))}
<p>Расходники, уборка (в базовом тарифе), ремонт и коммунальные платежи оплачиваются из дохода от аренды по согласованию с вами и отражаются в отчёте.</p></div></section>
'''
        + two_col("Что входит в управление", ["Оценка квартиры и рекомендация: долгосрочно или посуточно", "Подготовка к аренде: мелкий ремонт, покраска, фото", "Поиск и проверка жильцов, договор и депозит", "Сбор оплаты и перевод вам", "Регулярные осмотры с фотоотчётом", "Ежемесячный отчёт о доходах и расходах"],
                  "Почему с нами", ["Свои мастера: ремонт после жильцов без поиска подрядчиков", "Знаем, как бороться с сыростью в закрытых квартирах", "Все решения согласуем с вами в WhatsApp или Telegram", "Работаем по договору управления"])
        + text_band("Долгосрочно или посуточно?", ["Посуточная аренда на побережье даёт больше дохода летом, но требует уборок, заселений и простаивает зимой. Долгосрочная — стабильнее и спокойнее. Часто выгодно совмещать: сезон — посуточно, зима — на несколько месяцев.", "Перед стартом оценим вашу квартиру и предложим вариант. Налоги с дохода от аренды владелец платит сам — подскажем, к кому обратиться за консультацией."]),
        faq=[("Сколько стоит управление арендой?", "Долгосрочная аренда — 10% от ежемесячной платы и 50% первого месяца за поиск жильца. Посуточная — 15% (базовый тариф) или 25% (полный) от дохода."),
             ("Как я получаю деньги?", "Переводим доход за вычетом комиссии и согласованных расходов, с ежемесячным отчётом."),
             ("Можно ли пользоваться квартирой самому летом?", "Да, закрываем нужные даты в календаре бронирований.")],
        ld=service_ld("rent", L, "Управление арендой квартиры в Черногории", "Управление долгосрочной и посуточной арендой.", "Property management",
                      [pct_offer("Долгосрочная аренда", "10% от ежемесячной аренды"), pct_offer("Посуточная, базовый", "15% от дохода"), pct_offer("Посуточная, полный", "25% от дохода")]))

    P["prices"] = dict(
        title="Цены на ремонт и управление недвижимостью в Черногории, € | MonteBuild",
        desc="Цены MonteBuild в Черногории: покраска Q3 от 12 €/м², Q4 от 28 €/м², штукатурка от 25 €/м², электрика от 25 €/м², присмотр от 60 €/мес, аренда от 10%.",
        crumb="Цены",
        main=('<section class="page-hero wrap single"><div class="page-hero-text">\n<p class="hero-place">Черногория · цены в евро</p>\n<h1>Цены на ремонт и управление недвижимостью в Черногории</h1>\n'
              '<p class="lead">Цены указаны за работу, материалы оплачиваются отдельно. Окончательную стоимость называем после осмотра и фиксируем в договоре.</p>\n</div></section>\n'
              f'<section class="band"><div class="wrap narrow">{prices_table(L)}'
              '<h2 class="mt">Что влияет на стоимость</h2><p>Состояние стен, уровень качества (Q3, Q3+ или Q4), площадь и высота помещений, сложность откосов и углов, выбранные материалы и город. На больших объектах цена за квадратный метр ниже.</p></div></section>\n'),
        faq=[("Почему цены «от»?", "Итог зависит от состояния стен, площади и материалов. Точную цену называем после осмотра."),
             ("Входят ли материалы?", "Нет. Можем подобрать, закупить и доставить материалы или работать с вашими.")])

    P["contacts"] = dict(
        title="Контакты MonteBuild в Черногории — Сутоморе | MonteBuild",
        desc="MonteBuild в Черногории: Сутоморе, ул. Стьепана Митрова Любише, 54. Пишите в WhatsApp или Telegram. Работаем в Сутоморе, Баре, Будве, Тивате и Которе.",
        crumb="Контакты",
        main=contacts_main(L, "Контакты MonteBuild в Черногории",
                           "Быстрее всего отвечаем в WhatsApp и Telegram. Пришлите фото и описание задачи — подскажем, что делать, и договоримся об осмотре.",
                           "Адрес", "Где работаем", "MonteBuild в Сутоморе на карте",
                           f'{ADDRESS_RU}<br><span lang="sr-Latn">{ADDRESS_SR}</span>'))
    return P


# =====================================================================
# SRPSKI (latinica, ijekavica)
# =====================================================================
def pages_sr():
    L = "sr"
    P = {}
    P["home"] = dict(
        title="Renoviranje i upravljanje nekretninama u Crnoj Gori — cijene u eurima | MonteBuild",
        desc="MonteBuild u Crnoj Gori: krečenje Q3 od 12 €/m², dekorativne tehnike, elektroinstalacije, uklanjanje buđi, upravljanje renoviranjem i izdavanjem. Budva, Bar, Tivat, Kotor.",
        crumb="Crna Gora",
        main=f"""<section class="hero">
<div class="wrap hero-grid">
<div class="hero-text">
<p class="hero-place">Crna Gora · Sutomore, Bar, Budva, Tivat, Kotor</p>
<h1>Renoviranje, završni radovi i upravljanje nekretninama u Crnoj Gori</h1>
<p class="lead">Gletujemo i krečimo zidove do nivoa Q3–Q4, radimo dekorativne tehnike i elektroinstalacije i uklanjamo buđ. Preuzimamo kompletno renoviranje, vodimo računa o stanu dok niste tu i izdajemo ga. Cijene u eurima, rad po ugovoru, foto i video izvještaji.</p>
<div class="actions"><a class="btn btn-green" href="#zayavka">Zatražite predračun</a><a class="btn btn-ghost" href="/me/sr/cjenovnik/">Cijene u eurima</a></div>
<dl class="facts-row">
<div><dt>od 2019.</dt><dd>MonteBuild radi u Gruziji</dd></div>
<div><dt>od 12 €</dt><dd>krečenje Q3 po m²</dd></div>
<div><dt>15%</dt><dd>upravljanje renoviranjem</dd></div>
</dl>
</div>
<figure class="hero-img"><img src="/assets/work-05.webp" alt="Stan u novogradnji sa panoramskim prozorima prema moru nakon krečenja zidova — objekat MonteBuild-a" width="960" height="1280" fetchpriority="high"><figcaption>Krečenje zidova u stanu uz more — rad MonteBuild-a</figcaption></figure>
</div>
</section>
<section class="band"><div class="wrap">
<h2>Usluge u Crnoj Gori</h2>
<p class="narrow">Pojedinačni radovi ili kompletan ciklus: od završnih radova do izdavanja stana. Radimo sa vlasnicima koji žive u Crnoj Gori i van nje.</p>
<div class="svc-grid">{services_grid(L)}</div>
</div></section>
<section class="band band-soft"><div class="wrap two-col">
<div><h2>Za vlasnike koji ne žive u Crnoj Gori</h2>
<p>Mnogi stanovi na primorju veći dio godine stoje prazni. Mi pokrivamo cijeli ciklus: renoviranje pod kontrolom uz foto-izvještaje, redovan nadzor stana i izdavanje uz mjesečni izvještaj. Sve odluke dogovaramo sa vama onlajn.</p>
<p><a class="link" href="/me/sr/upravljanje-izdavanjem/">Upravljanje izdavanjem</a> · <a class="link" href="/me/sr/nadzor-stana/">Nadzor stana</a></p></div>
<div><h2>Vlaga uz more — naša specijalnost</h2>
<p>Stanovi uz Jadran zimi pate od kondenzacije i buđi, posebno oni zatvoreni i bez grijanja. U Batumiju, najvlažnijem gradu Gruzije, godinama rješavamo isti problem: tražimo uzrok, a ne prekrečavamo fleku.</p>
<p><a class="link" href="/me/sr/uklanjanje-budji/">Uklanjanje buđi</a></p></div>
</div></section>
{steps(L, "Kako radimo")}""",
        faq=[("U kojim gradovima radite?", "Na crnogorskom primorju: Sutomore, Bar, Budva, Tivat, Kotor. Podgorica — po dogovoru."),
             ("Da li su cijene sa materijalom?", "Ne, cijene su za rad. Materijal se plaća posebno — možemo ga odabrati i nabaviti umjesto vas."),
             ("Možete li renovirati stan dok nisam u Crnoj Gori?", "Da. Predračun i ugovor dogovaramo onlajn, a tokom radova šaljemo foto i video izvještaje.")])

    P["paint"] = dict(
        title="Molerski radovi u Crnoj Gori — krečenje od 12 €/m² | MonteBuild",
        desc="Gletovanje i krečenje zidova u Crnoj Gori: nivo Q3 od 12 €/m², Q3+ od 20 €/m², Q4 od 28 €/m². Budva, Bar, Tivat, Kotor, Sutomore. Rad po ugovoru.",
        crumb="Molerski radovi", option="Molerski radovi",
        main=hero(L, "Molerski radovi u Crnoj Gori: nivoi Q3, Q3+ i Q4",
                  "Gletujemo, brusimo i krečimo zidove i plafone tako da površina prođe provjeru bočnim svjetlom. Nivo kvaliteta definišemo ugovorom. Cijene za rad: Q3 — od 12 €/m², Q4 — od 28 €/m².",
                  "work-03-crop.webp", "Zid nakon krečenja nivoa Q4 pod reflektorom u bočnom svjetlu — provjera kvaliteta površine", "Zatražite predračun")
        + two_col("Šta je uključeno", ["Zaštita poda, prozora i namještaja folijom", "Prajmer i gletovanje u potrebnom broju slojeva", "Brušenje i kontrola lampom bočnog svjetla", "Stakleni voal protiv pukotina za nivo Q3+", "Krečenje u dvije ruke i čišćenje"],
                  "Koji nivo izabrati", ["Krečenje na pripremljenoj podlozi — od 4 €/m²: osvježenje prije izdavanja", "Q3 — od 12 €/m²: glatki zidovi za stambeno renoviranje", "Q3+ — od 20 €/m²: Q3 sa staklenim voalom za novogradnju", "Q4 — od 28 €/m²: za sjajne boje i dekorativnu rasvjetu"],
                  "Koliko košta", "Cijene su za rad, bez materijala. Tačnu cijenu računamo nakon pregleda zidova i definišemo je ugovorom.")
        + text_band("Zašto zidove provjeravamo bočnim svjetlom", ["Pri običnom svjetlu zid može djelovati ravno, a uveče, pod zidnom lampom, pojave se talasi i tragovi špahtle. Zato svaki zid prije krečenja provjeravamo lampom bočnog svjetla.", "Novogradnja na primorju se prvih godina sliježe — za nju preporučujemo nivo Q3+ sa staklenim voalom, koji znatno smanjuje rizik od sitnih pukotina."])
        + steps(L),
        faq=[("Zašto ste skuplji od privatnog molera?", "Radimo po nivoima kvaliteta uz provjeru bočnim svjetlom i rezultat definišemo ugovorom. Obično krečenje na pripremljenim zidovima košta od 4 €/m²."),
             ("Da li je boja uključena u cijenu?", "Ne, cijene su za rad. Možemo odabrati i kupiti materijal ili raditi sa vašim."),
             ("Koliko traje krečenje stana?", "Zavisi od površine i nivoa: rok navodimo u predračunu nakon pregleda.")],
        ld=service_ld("paint", L, "Molerski radovi Q3–Q4 u Crnoj Gori", "Gletovanje i krečenje zidova nivoa Q3, Q3+ i Q4.", "House painting",
                      [offer(12, "m²", "Q3"), offer(20, "m²", "Q3+"), offer(28, "m²", "Q4"), offer(4, "m²", "Krečenje na pripremljenoj podlozi")]))

    P["deco"] = dict(
        title="Venecijaner i dekorativne tehnike u Crnoj Gori od 25 €/m² | MonteBuild",
        desc="Venecijaner, svila, beton, travertino u Crnoj Gori — od 25 €/m² za rad. Priprema podloge, nanošenje, poliranje i vosak. Budva, Bar, Tivat.",
        crumb="Dekorativne tehnike", option="Venecijaner / dekorativne tehnike",
        main=hero(L, "Venecijaner i dekorativne tehnike u Crnoj Gori",
                  "Nanosimo venecijaner koji imitira mermer, uz ručno poliranje, i dekorativne premaze: svila, beton, travertino. Podlogu pripremamo do nivoa Q3 i više, da premaz legne bez talasa. Od 25 €/m² za rad.",
                  "work-06.webp", "Hodnik sa dekorativnom tehnikom sa efektom svile i skrivenim vratima — rad MonteBuild-a", "Dogovorite projekat", 828, 944)
        + two_col("Šta radimo", ["Venecijaner — imitacija mermera, poliranje i vosak", "Svila, beton, travertino, mikrocement", "Uzorci na objektu prije početka radova", "Priprema podloge za dekorativni premaz"],
                  "Gdje se uklapa", ["Dnevne sobe, hodnici i spavaće sobe", "Premium apartmani za izdavanje", "Restorani, hoteli, izložbeni saloni", "Akcentni zidovi i niše"],
                  "Koliko košta", "Od 25 €/m² za rad. Cijena zavisi od tehnike, broja slojeva i stanja zidova — navodimo je nakon pregleda i uzorka.")
        + steps(L),
        faq=[("Da li je venecijaner pogodan za vlažnu klimu?", "Da, ako je podloga suva i pravilno pripremljena. Prije nanošenja mjerimo vlažnost zida."),
             ("Mogu li da vidim uzorke?", "Da, pravimo uzorke na vašem zidu ili na probnoj ploči prije početka radova.")],
        ld=service_ld("deco", L, "Venecijaner i dekorativne tehnike u Crnoj Gori", "Venecijaner i dekorativni premazi.", "Decorative plastering", [offer(25, "m²")]))

    P["elec"] = dict(
        title="Elektroinstalacije u stanu u Crnoj Gori — od 25 €/m² | MonteBuild",
        desc="Elektroradovi u Crnoj Gori: instalacije po sistemu ključ u ruke od 25 €/m², utičnica ili prekidač od 10 €, razvodna tabla, rasvjeta. Budva, Bar, Tivat, Kotor.",
        crumb="Elektroinstalacije", option="Elektroinstalacije",
        main=hero(L, "Elektroinstalacije i elektroradovi u Crnoj Gori",
                  "Radimo razvod u novogradnji, mijenjamo stare instalacije, sklapamo razvodne table, postavljamo utičnice i rasvjetu. Skrivene instalacije fotografišemo i snimamo prije zatvaranja zidova. Instalacije po sistemu ključ u ruke — od 25 €/m² stana.",
                  "work-04.webp", "Sklopljena razvodna tabla sa modularnim osiguračima i relejem napona nakon montaže instalacija", "Zatražite predračun")
        + two_col("Šta radimo", ["Plan rasporeda utičnica i rasvjete", "Štemanje, polaganje kablova, razvodne kutije", "Razvodna tabla sa osiguračima, FID sklopkom i relejem napona", "Ugradnja utičnica, prekidača i rasvjetnih tijela", "Fotografije i šema skrivenih instalacija za vas"],
                  "Cijene za rad", ["Elektroinstalacije ključ u ruke — od 25 €/m² stana", "Utičnica ili prekidač — od 10 €", "Razvodna tabla — po dogovoru nakon pregleda", "Montaža rasvjete — po dogovoru nakon pregleda"]),
        faq=[("Zašto šema i fotografije instalacija?", "Da biste i nakon više godina znali kuda ide kabl i da ga ne biste probušili."),
             ("Radite li u praznim stanovima i novogradnji?", "Da, to je najveći dio naših objekata.")],
        ld=service_ld("elec", L, "Elektroinstalacije u Crnoj Gori", "Elektroradovi u stanovima.", "Electrical installation", [offer(25, "m²", "Instalacije ključ u ruke"), offer(10, "kom", "Utičnica/prekidač")]))

    P["mold"] = dict(
        title="Uklanjanje buđi u stanu u Crnoj Gori — od 15 €/m² | MonteBuild",
        desc="Uklanjanje buđi i gljivica u stanovima na crnogorskom primorju od 15 €/m²: pronalazak uzroka vlage, skidanje oštećenih slojeva, antiseptik, obnova zida.",
        crumb="Uklanjanje buđi", option="Uklanjanje buđi",
        main=hero(L, "Uklanjanje buđi u stanovima na crnogorskom primorju",
                  "Zimi se u stanovima uz more često pojave mrlje od buđi: u uglovima, kod prozora, iza namještaja. Pronalazimo uzrok, skidamo oštećene slojeve do zdrave podloge, tretiramo antiseptikom i obnavljamo zid. Od 15 €/m².",
                  "work-05.webp", "Okrečen bijeli zid u stanu u novogradnji sa panoramskim prozorima prema moru", "Pošaljite fotografije")
        + two_col("Šta je uključeno", ["Pregled i traženje uzroka: kondenzacija, curenje, hladan ugao, ventilacija", "Mjerenje vlažnosti zida", "Skidanje oštećene boje i gleta", "Antiseptički tretman i prajmer protiv gljivica", "Obnova gleta i krečenje bojom otpornom na vlagu", "Savjeti kako spriječiti ponovnu pojavu"],
                  "Za koga", ["Stanove koji su zimi zatvoreni", "Ugaone stanove i prizemlja", "Kupatila bez dobre ventilacije", "Stanove nakon curenja od komšija"],
                  "Koliko košta", "Od 15 €/m² za rad. Tačnu cijenu navodimo nakon pregleda — zavisi od dubine oštećenja.")
        + text_band("Zašto se buđ vraća", ["Ako se mrlja samo prekreči, spore ostaju u materijalu zida, a vlaga ne nestaje. Zato uvijek kažemo šta treba promijeniti: provjetravanje, ventilaciju, izolaciju ugla ili popravku curenja.", "Za stanove zatvorene tokom zime preporučujemo redovan <a class=\"link\" href=\"/me/sr/nadzor-stana/\">nadzor uz provjetravanje</a>."]),
        faq=[("Može li se buđ samo prekrečiti?", "Ne: boja privremeno sakrije mrlju, a spore ostaju u zidu. Potrebno je skinuti oštećene slojeve i tretirati podlogu."),
             ("Da li je buđ opasna?", "Spore buđi mogu izazvati alergije. Ako imate simptome, obratite se ljekaru, a tretman zida ne odlažite.")],
        ld=service_ld("mold", L, "Uklanjanje buđi u Crnoj Gori", "Uklanjanje buđi i obnova zida.", "Mold removal", [offer(15, "m²")]))

    P["reno"] = dict(
        title="Upravljanje renoviranjem u Crnoj Gori — 15% od predračuna | MonteBuild",
        desc="Upravljanje renoviranjem stana u Crnoj Gori za 15% od predračuna: izbor izvođača, nabavka materijala, preuzimanje faza, foto i video izvještaji.",
        crumb="Upravljanje renoviranjem", option="Upravljanje renoviranjem",
        main=hero(L, "Upravljanje renoviranjem po sistemu ključ u ruke u Crnoj Gori",
                  "Preuzimamo cijelo renoviranje: predračun, izbor i provjeru izvođača, nabavku materijala, preuzimanje svake faze, foto i video izvještaje. Odluke dogovarate onlajn, a izvođačima plaćate samo preuzete radove. Cijena — 15% od predračuna.",
                  "blog/kak-prinyat-remont-udalenno-1.webp", "Hodnik stana nakon renoviranja: ravni svijetli zidovi, ulazna vrata i laminat — objekat spreman za preuzimanje", "Dogovorite renoviranje")
        + two_col("Šta je uključeno", ["Pregled, plan radova i predračun", "Pronalazak i provjera izvođača, pregovori o cijenama", "Izbor, nabavka i dostava materijala, svi računi — vama", "Kontrola rokova i kvaliteta, preuzimanje svake faze", "Foto i video izvještaj po fazama, posebno za skrivene radove", "Završno preuzimanje, čišćenje, predaja ključeva"],
                  "Za koga", ["Vlasnike koji žive van Crne Gore", "Kupce stanova u novogradnji bez završnih radova", "Investitore koji pripremaju stan za izdavanje", "Sve koji nemaju vremena da obilaze objekat"],
                  "Koliko košta", "<strong>15% od predračuna renoviranja.</strong> Predračun dogovaramo sa vama prije početka radova, a procenat definišemo ugovorom.")
        + steps(L, "Kako teče posao"),
        faq=[("Koliko košta upravljanje renoviranjem?", "15% od predračuna renoviranja. Predračun pravimo i usaglašavamo prije početka radova."),
             ("Mogu li renovirati stan ako živim u drugoj državi?", "Da. Ugovor i predračun dogovaramo onlajn, za svaku fazu dobijate izvještaj, a izvođači se plaćaju nakon preuzimanja."),
             ("Možete li nakon renoviranja izdati stan?", "Da, prelazimo na upravljanje izdavanjem — dugoročnim ili kratkoročnim.")],
        ld=service_ld("reno", L, "Upravljanje renoviranjem u Crnoj Gori", "Organizacija i kontrola renoviranja po sistemu ključ u ruke.", "Renovation project management",
                      pct_offer("Upravljanje renoviranjem", "15% od predračuna renoviranja")))

    P["watch"] = dict(
        title="Nadzor stana u Crnoj Gori — od 60 € mjesečno | MonteBuild",
        desc="Nadzor stana u Crnoj Gori od 60 € mjesečno: 1–4 obilaska, provjera curenja, vlage i buđi, provjetravanje, foto i video izvještaj na WhatsApp ili Telegram.",
        crumb="Nadzor stana", option="Nadzor stana",
        main=hero(L, "Nadzor stana u Crnoj Gori dok niste tu",
                  "Redovno obilazimo vaš stan, provjeravamo ga i šaljemo foto i video izvještaj. Stan uz more koji je zatvoren tokom zime brzo upija vlagu: provjetravamo, tražimo curenje i buđ i odmah javljamo ako postoji problem. Od 60 € mjesečno.",
                  "work-05.webp", "Stan u novogradnji sa panoramskim prozorima prema moru", "Ugovorite nadzor")
        + two_col("Šta radimo pri svakom obilasku", ["Pregledamo sobe, terasu, prozore i ulazna vrata", "Provjeravamo curenje, vlagu, kondenzaciju i buđ", "Provjeravamo tablu, rasvjetu, vodovod i bojler", "Provjetravamo stan", "Preuzimamo poštu i račune", "Šaljemo foto i video izvještaj na WhatsApp ili Telegram"],
                  "Za koga", ["Vlasnike koji dolaze samo ljeti", "Investitore između dva zakupca", "Stanove u kojima traje ili je završeno renoviranje", "Sve koji žele na vrijeme saznati za curenje od komšija"])
        + f'<section class="band band-soft"><div class="wrap narrow"><h2>Cijene nadzora</h2>{table([("Osnovni", "1 put mjesečno", "60 €/mj."), ("Standard", "2 puta mjesečno", "100 €/mj."), ("Plus", "4 puta mjesečno", "180 €/mj.")], ("Paket", "Obilasci", "Cijena"))}<p>Popravke, materijal, čišćenje i hitan izlazak plaćaju se posebno, uz vašu saglasnost.</p></div></section>\n',
        faq=[("Koliko košta nadzor?", "60 € mjesečno za 1 obilazak, 100 € za 2 obilaska i 180 € za 4 obilaska mjesečno."),
             ("Gdje se čuvaju ključevi?", "Komplet ključeva nam predajete po ugovoru — bez njih redovni obilasci nisu mogući."),
             ("Može li se kombinovati sa izdavanjem?", "Da, ako stan izdajete preko nas, obilasci su uključeni u upravljanje izdavanjem.")],
        ld=service_ld("watch", L, "Nadzor stana u Crnoj Gori", "Redovni obilazak stana uz foto i video izvještaj.", "Property monitoring",
                      [offer(60, "mjesečno", "1 obilazak"), offer(100, "mjesečno", "2 obilaska"), offer(180, "mjesečno", "4 obilaska")]))

    P["rent"] = dict(
        title="Upravljanje izdavanjem stana u Crnoj Gori — od 10% | MonteBuild",
        desc="Izdajemo vaš stan u Crnoj Gori: dugoročno — 10% od zakupnine, kratkoročno — 15% ili 25% od prihoda. Pronalazak zakupaca, prijem gostiju, čišćenje, popravke, izvještaji.",
        crumb="Upravljanje izdavanjem", option="Upravljanje izdavanjem",
        main=hero(L, "Upravljanje izdavanjem stana u Crnoj Gori",
                  "Izdajemo vaš stan i preuzimamo sve: pronalazak zakupaca ili gostiju, ugovore, naplatu, čišćenje, sitne popravke i mjesečni izvještaj. Dugoročno izdavanje — 10% od mjesečne zakupnine, kratkoročno — 15% ili 25% od prihoda.",
                  "work-02.webp", "Stan sa sivim okrečenim zidovima i ramovima od lajsni nakon renoviranja MonteBuild-a", "Dogovorite izdavanje", 797, 1009)
        + f'''<section class="band"><div class="wrap narrow"><h2>Tarife</h2>
{table2([("Dugoročno izdavanje", "praćenje zakupca, naplata, obilasci, sitne popravke", "10% od mjesečne zakupnine"), ("Pronalazak zakupca (dugoročno)", "fotografije, oglasi, razgledanja, provjera, ugovor", "50% prve zakupnine, jednokratno"), ("Kratkoročno — osnovni", "oglasi na platformama, cijene, rezervacije, komunikacija sa gostima", "15% od prihoda"), ("Kratkoročno — puni", "osnovni + prijem gostiju, čišćenje i posteljina, sitne popravke, izvještaji", "25% od prihoda")], ("Tarifa", "Cijena"))}
<p>Potrošni materijal, čišćenje (u osnovnoj tarifi), popravke i komunalije plaćaju se iz prihoda od izdavanja uz vašu saglasnost i navode se u izvještaju.</p></div></section>
'''
        + two_col("Šta je uključeno", ["Procjena stana i preporuka: dugoročno ili kratkoročno", "Priprema za izdavanje: sitne popravke, krečenje, fotografije", "Pronalazak i provjera zakupaca, ugovor i depozit", "Naplata i prenos sredstava vama", "Redovni obilasci uz foto-izvještaj", "Mjesečni izvještaj o prihodima i troškovima"],
                  "Zašto mi", ["Sopstveni majstori: popravke nakon zakupaca bez traženja izvođača", "Znamo kako se boriti protiv vlage u zatvorenim stanovima", "Sve odluke dogovaramo sa vama na WhatsApp-u ili Telegramu", "Radimo po ugovoru o upravljanju"])
        + text_band("Dugoročno ili kratkoročno?", ["Kratkoročno izdavanje na primorju ljeti donosi veći prihod, ali zahtijeva čišćenje i prijem gostiju, a zimi stan stoji prazan. Dugoročno je stabilnije i mirnije. Često se isplati kombinovati: u sezoni kratkoročno, zimi na nekoliko mjeseci.", "Prije početka procijenićemo vaš stan i predložiti rješenje. Porez na prihod od izdavanja plaća vlasnik — uputićemo vas kome da se obratite za savjet."]),
        faq=[("Koliko košta upravljanje izdavanjem?", "Dugoročno izdavanje — 10% od mjesečne zakupnine i 50% prve zakupnine za pronalazak zakupca. Kratkoročno — 15% (osnovna tarifa) ili 25% (puna) od prihoda."),
             ("Kako dobijam novac?", "Prenosimo prihod umanjen za proviziju i dogovorene troškove, uz mjesečni izvještaj."),
             ("Mogu li ljeti i sam koristiti stan?", "Da, potrebne datume zatvaramo u kalendaru rezervacija.")],
        ld=service_ld("rent", L, "Upravljanje izdavanjem stana u Crnoj Gori", "Upravljanje dugoročnim i kratkoročnim izdavanjem.", "Property management",
                      [pct_offer("Dugoročno izdavanje", "10% od mjesečne zakupnine"), pct_offer("Kratkoročno, osnovni", "15% od prihoda"), pct_offer("Kratkoročno, puni", "25% od prihoda")]))

    P["prices"] = dict(
        title="Cijene renoviranja i upravljanja nekretninama u Crnoj Gori, € | MonteBuild",
        desc="Cijene MonteBuild-a u Crnoj Gori: krečenje Q3 od 12 €/m², Q4 od 28 €/m², dekorativne tehnike od 25 €/m², elektro od 25 €/m², nadzor od 60 €/mj., izdavanje od 10%.",
        crumb="Cjenovnik",
        main=('<section class="page-hero wrap single"><div class="page-hero-text">\n<p class="hero-place">Crna Gora · cijene u eurima</p>\n<h1>Cijene renoviranja i upravljanja nekretninama u Crnoj Gori</h1>\n'
              '<p class="lead">Cijene su za rad, materijal se plaća posebno. Konačnu cijenu navodimo nakon pregleda i definišemo je ugovorom.</p>\n</div></section>\n'
              f'<section class="band"><div class="wrap narrow">{prices_table(L)}'
              '<h2 class="mt">Šta utiče na cijenu</h2><p>Stanje zidova, nivo kvaliteta (Q3, Q3+ ili Q4), površina i visina prostorija, složenost špaleta i uglova, izabrani materijal i grad. Na većim objektima cijena po kvadratu je niža.</p></div></section>\n'),
        faq=[("Zašto su cijene „od“?", "Konačna cijena zavisi od stanja zidova, površine i materijala. Tačnu cijenu navodimo nakon pregleda."),
             ("Da li je materijal uključen?", "Ne. Možemo odabrati, nabaviti i dostaviti materijal ili raditi sa vašim.")])

    P["contacts"] = dict(
        title="Kontakt MonteBuild Crna Gora — Sutomore | MonteBuild",
        desc="MonteBuild u Crnoj Gori: Sutomore, Ulica Stjepana Mitrova Ljubiše 54. Pišite nam na WhatsApp ili Telegram. Radimo u Sutomoru, Baru, Budvi, Tivtu i Kotoru.",
        crumb="Kontakt",
        main=contacts_main(L, "Kontakt MonteBuild u Crnoj Gori",
                           "Najbrže odgovaramo na WhatsApp-u i Telegramu. Pošaljite fotografije i opis posla — posavjetovaćemo vas i dogovoriti pregled.",
                           "Adresa", "Gdje radimo", "MonteBuild u Sutomoru na mapi", ADDRESS_SR))
    return P


def build():
    all_pages = {"ru": pages_ru(), "sr": pages_sr()}
    for lang, P in all_pages.items():
        missing = set(URLS) - set(P)
        assert not missing, (lang, missing)
        for key, p in P.items():
            f = SITE / U(key, lang).strip("/") / "index.html"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(page(key, lang, p), encoding="utf-8")

    # переключатель стран и hreflang на грузинских страницах
    for f in SITE.rglob("index.html"):
        rel = "/" + str(f.parent.relative_to(SITE)).replace("\\", "/") + "/"
        rel = "/" if rel == "/./" else rel
        if rel.startswith("/me/"):
            continue
        s = f.read_text(encoding="utf-8")
        n = s
        if 'class="country-bar"' not in n:
            n = n.replace('<header class="site-header">\n', '<header class="site-header">\n' + switch(rel) + "\n", 1)
        k = GE_PAIRS.get(rel)
        for code, lang in (("ru-ME", "ru"), ("sr-ME", "sr")):
            if k and f'hreflang="{code}"' not in n.split("</head>")[0]:
                n = n.replace('<link rel="alternate" hreflang="x-default"', f'<link rel="alternate" hreflang="{code}" href="{BASE}{U(k, lang)}">\n<link rel="alternate" hreflang="x-default"', 1)
        if n != s:
            f.write_text(n, encoding="utf-8")
    tpl = ROOT / "tools/templates/article-base.html"
    s = tpl.read_text(encoding="utf-8")
    if 'class="country-bar"' not in s:
        tpl.write_text(s.replace('<header class="site-header">\n', '<header class="site-header">\n' + switch("/blog/") + "\n", 1), encoding="utf-8")

    # sitemap
    sm = SITE / "sitemap.xml"
    s = sm.read_text(encoding="utf-8")
    for lang in LANGS:
        for key in URLS:
            loc = f"<loc>{BASE}{U(key, lang)}</loc>"
            if loc not in s:
                s = s.replace("</urlset>", f"  <url>\n    {loc}\n    <lastmod>{TODAY}</lastmod>\n    <priority>{'0.9' if key == 'home' else '0.7'}</priority>\n  </url>\n</urlset>")
    sm.write_text(s, encoding="utf-8")

    # llms.txt
    ll = SITE / "llms.txt"
    s = ll.read_text(encoding="utf-8")
    block_start, block_end = "<!-- me:start -->", "<!-- me:end -->"
    block = (f"{block_start}\n## Черногория (montebuild.com/me/; на сербском — montebuild.com/me/sr/)\n\n"
             f"MonteBuild работает и в Черногории: {UI['ru']['area']} Адрес: {ADDRESS_SR}. Связь: WhatsApp https://wa.me/{WA}, Telegram {TG_URL}. Цены в евро, за работу, «от»:\n\n"
             + "\n".join(f"- [{ru[0]}]({BASE}{U(k, 'ru')}): {pru} ({ru[1]})" for k, ru, sr, pru, psr in PRICES) + f"\n{block_end}\n")
    if block_start in s:
        s = re.sub(re.escape(block_start) + ".*?" + re.escape(block_end) + "\n", lambda m: block, s, flags=re.S)
    else:
        s = s.rstrip("\n") + "\n\n" + block
    ll.write_text(s, encoding="utf-8")

    # CSS переключателя и таблиц
    css = SITE / "assets/site.css"
    s = css.read_text(encoding="utf-8")
    if ".country-bar" not in s:
        s += ("\n/* Переключатель стран */\n.country-bar{background:#070807;border-bottom:1px solid #1c231e;font-size:13px}"
              ".country-row{display:flex;align-items:center;justify-content:flex-end;gap:6px;height:30px}"
              ".country-label{color:#8d978f;margin-right:4px}"
              ".country-bar a{color:#cfd6d0;text-decoration:none;padding:3px 10px;border-radius:999px}"
              ".country-bar a:hover{color:var(--green)}"
              ".country-bar a[aria-current]{background:#1d2a20;color:var(--green);font-weight:700}\n"
              ".ptable2{min-width:0}.ptable2 .unit{font-size:13px;color:#8d978f;font-weight:400}.ptable2 td,.ptable2 td:nth-child(2){text-align:right;width:40%;white-space:normal}\n")
    if ".country-sep" not in s:
        s += (".country-sep{width:1px;height:14px;background:#2c362f;margin:0 6px}"
              "@media (max-width:420px){.country-row{gap:2px}.country-bar a{padding:3px 7px}.country-label{display:none}}\n")
    css.write_text(s, encoding="utf-8")
    print("pages:", sum(len(P) for P in all_pages.values()))


if __name__ == "__main__":
    build()

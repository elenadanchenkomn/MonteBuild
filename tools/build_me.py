#!/usr/bin/env python3
"""Собирает черногорский раздел сайта: site/me/ (цены в евро, контакты Олега).

Запуск: python3 tools/build_me.py
Правка цен и контактов — в константах ниже, затем перезапуск и push в main.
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
ME = SITE / "me"
BASE = "https://montebuild.com"
TODAY = "2026-12-14"

# ---------- контакты Черногории ----------
WA = "995595019615"         # WhatsApp Олега, только цифры с кодом страны (тот же, что в Грузии)
TG = "+995595019615"        # Telegram Олега: ник без @ или номер с +
ADDRESS = "Ulica Stjepana Mitrova Ljubiše 54, Sutomore 85355, Crna Gora"
ADDRESS_RU = "ул. Стьепана Митрова Любише, 54, Сутоморе 85355, Черногория"
AREA = "Побережье Черногории: Сутоморе, Бар, Будва, Тиват, Котор. Подгорица — по договорённости."
CITIES = ["Sutomore", "Bar", "Budva", "Tivat", "Kotor"]

esc = lambda s: html.escape(s, quote=True)
WA_TEXT = quote("Здравствуйте! Пишу с сайта MonteBuild (Черногория).")
WA_URL = f"https://wa.me/{WA}?text={WA_TEXT}"
TG_URL = f"https://t.me/{TG}"
TG_LABEL = "Telegram" if TG.startswith("+") else f"Telegram @{TG}"

# ---------- цены (за работу, «от», евро) ----------
PRICES = [
    ("Покраска стен по готовому основанию (2 слоя)", "м²", "от 4 €", "/me/malyarnye-raboty/"),
    ("Подготовка и покраска стен, уровень Q3", "м² стены", "от 12 €", "/me/malyarnye-raboty/"),
    ("Уровень Q3+ (Q3 со стеклохолстом)", "м² стены", "от 20 €", "/me/malyarnye-raboty/"),
    ("Уровень Q4 (под косой свет и глянец)", "м² стены", "от 28 €", "/me/malyarnye-raboty/"),
    ("Покраска потолка (2 слоя)", "м²", "от 4 €", "/me/malyarnye-raboty/"),
    ("Венецианская и декоративная штукатурка", "м²", "от 25 €", "/me/shtukaturka/"),
    ("Удаление плесени с обработкой и восстановлением отделки", "м²", "от 15 €", "/me/udalenie-pleseni/"),
    ("Установка розетки или выключателя", "шт", "от 10 €", "/me/elektroprovodka/"),
    ("Электропроводка в квартире под ключ", "м² квартиры", "от 25 €", "/me/elektroprovodka/"),
    ("Управление ремонтом под ключ", "смета ремонта", "15%", "/me/upravlenie-remontom/"),
    ("Присмотр за квартирой: 1 / 2 / 4 визита", "месяц", "60 / 100 / 180 €", "/me/prismotr-za-kvartiroj/"),
    ("Управление долгосрочной арендой", "ежемесячная аренда", "10%", "/me/upravlenie-arendoj/"),
    ("Поиск жильца для долгосрочной аренды", "разово", "50% первого месяца", "/me/upravlenie-arendoj/"),
    ("Управление посуточной арендой: базовый / полный", "доход от аренды", "15% / 25%", "/me/upravlenie-arendoj/"),
]

MENU = [("/me/malyarnye-raboty/", "Малярные работы"), ("/me/upravlenie-remontom/", "Управление ремонтом"),
        ("/me/upravlenie-arendoj/", "Управление арендой"), ("/me/elektroprovodka/", "Электрика"),
        ("/me/ceny/", "Цены"), ("/me/kontakty/", "Контакты")]

SERVICES = [
    ("/me/malyarnye-raboty/", "Малярные работы Q3–Q4", "Шпатлёвка, шлифовка и покраска стен и потолков с проверкой в косом свете. От 12 €/м²."),
    ("/me/shtukaturka/", "Венецианская и декоративная штукатурка", "Мрамор, шёлк, бетон, травертин. От 25 €/м²."),
    ("/me/elektroprovodka/", "Электропроводка", "Разводка, замена проводки, щит, розетки и свет. От 25 €/м²."),
    ("/me/udalenie-pleseni/", "Удаление плесени", "Ищем причину сырости, снимаем поражённые слои, восстанавливаем отделку. От 15 €/м²."),
    ("/me/upravlenie-remontom/", "Управление ремонтом под ключ", "Подрядчики, материалы, контроль и фотоотчёты по этапам. 15% от сметы."),
    ("/me/prismotr-za-kvartiroj/", "Присмотр за квартирой", "1–4 осмотра в месяц с фото- и видеоотчётом. От 60 €/мес."),
    ("/me/upravlenie-arendoj/", "Управление арендой", "Долгосрочная и посуточная аренда вашей квартиры. От 10% от аренды."),
]

# грузинская страница ↔ черногорская
PAIRS = {"/": "/me/", "/malyarnye-raboty/": "/me/malyarnye-raboty/",
         "/venecianskaya-shtukaturka/": "/me/shtukaturka/", "/dekorativnaya-shtukaturka/": "/me/shtukaturka/",
         "/elektroprovodka/": "/me/elektroprovodka/", "/udalenie-pleseni/": "/me/udalenie-pleseni/",
         "/upravlenie-remontom/": "/me/upravlenie-remontom/", "/prismotr-za-kvartiroj/": "/me/prismotr-za-kvartiroj/",
         "/ceny/": "/me/ceny/", "/kontakty/": "/me/kontakty/"}
ME_TO_GE = {}
for ge, me in PAIRS.items():
    ME_TO_GE.setdefault(me, ge)

WA_SVG = ('<svg viewBox="0 0 24 24" width="28" height="28" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18.2a8.2 8.2 0 0 1-4.2-1.1l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.8 11.8 0 0 0 4.5 4c1.7.7 2.3.8 3.2.6a2.7 2.7 0 0 0 1.8-1.2 2.2 2.2 0 0 0 .1-1.3c0-.1-.2-.2-.4-.3Z"/></svg>')

FORM_OPTIONS = ["Малярные работы", "Венецианская / декоративная штукатурка", "Электропроводка", "Удаление плесени",
                "Управление ремонтом", "Присмотр за квартирой", "Управление арендой", "Другое"]


def switch(current):
    ge_href = ME_TO_GE.get(current, "/") if current.startswith("/me/") else current
    me_href = current if current.startswith("/me/") else PAIRS.get(current, "/me/")
    on_me = current.startswith("/me/")
    a = lambda href, txt, on: f'<a href="{href}" hreflang="{"ru-ME" if "Черног" in txt else "ru"}"{" aria-current=\"true\"" if on else ""}>{txt}</a>'
    return ('<div class="country-bar"><div class="wrap country-row"><span class="country-label">Страна:</span>'
            + a(ge_href, "Грузия", not on_me) + a(me_href, "Черногория", on_me) + "</div></div>")


def business_ld():
    return {
        "@type": "HomeAndConstructionBusiness", "@id": f"{BASE}/me/#business", "name": "MonteBuild Montenegro",
        "url": f"{BASE}/me/", "logo": f"{BASE}/assets/logo.png", "image": [f"{BASE}/assets/og-image.jpg"],
        "description": "Малярные работы, декоративная штукатурка, электропроводка, удаление плесени, управление ремонтом, присмотр за квартирой и управление арендой на побережье Черногории. Цены в евро, работа по договору.",
        "address": {"@type": "PostalAddress", "streetAddress": "Ulica Stjepana Mitrova Ljubiše 54", "addressLocality": "Sutomore",
                    "postalCode": "85355", "addressCountry": "ME"},
        "areaServed": [{"@type": "City", "name": c} for c in CITIES] + [{"@type": "Country", "name": "Montenegro"}],
        "currenciesAccepted": "EUR", "knowsLanguage": ["ru", "en"], "parentOrganization": {"@id": f"{BASE}/#business"},
        "sameAs": ["https://instagram.com/monte_build_", TG_URL],
    }


def page(url, title, desc, crumb, main, extra_ld=None, faq=None, option=None):
    full = BASE + url
    ge = ME_TO_GE.get(url)
    alt = (f'<link rel="alternate" hreflang="ru-ME" href="{full}">\n'
           + (f'<link rel="alternate" hreflang="ru" href="{BASE}{ge}">\n<link rel="alternate" hreflang="x-default" href="{BASE}{ge}">\n' if ge else ""))
    graph = [business_ld()]
    crumbs = [{"@type": "ListItem", "position": 1, "name": "Черногория", "item": f"{BASE}/me/"}]
    if url != "/me/":
        crumbs.append({"@type": "ListItem", "position": 2, "name": crumb, "item": full})
    graph.append({"@type": "BreadcrumbList", "itemListElement": crumbs})
    if faq:
        graph.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    if extra_ld:
        graph.append(extra_ld)
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    menu = "".join(f'<li><a href="{h}"{" aria-current=\"page\"" if h == url else ""}>{t}</a></li>' for h, t in MENU)
    crumbs_html = "" if url == "/me/" else f'<nav class="crumbs wrap" aria-label="Навигационная цепочка"><a href="/me/">Черногория</a> <span aria-hidden="true">/</span> <span>{crumb}</span></nav>\n'
    opts = "".join(f"<option{' selected' if o == option else ''}>{o}</option>" for o in FORM_OPTIONS)
    faq_html = ""
    if faq:
        faq_html = ('<section class="band"><div class="wrap narrow"><h2>Частые вопросы</h2><div class="faq">'
                    + "".join(f"<details><summary><h3>{esc(q)}</h3></summary><p>{esc(a)}</p></details>" for q, a in faq)
                    + "</div></div></section>\n")
    others = "".join(f'<a class="svc" href="{h}"><h3>{t}</h3><p>{d}</p></a>' for h, t, d in SERVICES if h != url)
    others_html = "" if url in ("/me/", "/me/ceny/", "/me/kontakty/") else f'<section class="band band-soft"><div class="wrap"><h2>Другие услуги в Черногории</h2><div class="svc-grid">{others}</div></div></section>\n'
    return f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{full}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
{alt}<meta property="og:type" content="website">
<meta property="og:site_name" content="MonteBuild">
<meta property="og:locale" content="ru_RU">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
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
<a class="skip" href="#main">Перейти к содержанию</a>
<header class="site-header">
{switch(url)}
<div class="wrap header-row">
<a class="logo" href="/me/"><img src="/assets/logo-240.webp" alt="MonteBuild Черногория — главная" width="52" height="44"></a>
<nav aria-label="Основное меню"><details class="menu"><summary aria-label="Открыть меню">Меню</summary><ul>{menu}</ul></details><ul class="menu-inline">{menu}</ul></nav>
<a class="btn btn-green header-cta" href="{WA_URL}">WhatsApp</a>
</div>
</header>
<main id="main">
{crumbs_html}{main}{faq_html}{others_html}<section class="band band-dark" id="zayavka">
<div class="wrap form-grid">
<div>
<h2>Напишите нам</h2>
<p>Опишите задачу и пришлите фото — ответим в WhatsApp или Telegram, договоримся об осмотре и пришлём смету в евро.</p>
<p class="form-alt"><a href="{WA_URL}">WhatsApp</a> · <a href="{TG_URL}" rel="noopener">{TG_LABEL}</a></p>
</div>
<form class="lead-form" data-wa="{WA}">
<label>Ваше имя<input name="name" autocomplete="name" required></label>
<label>Телефон, WhatsApp или Telegram<input name="phone" autocomplete="tel" required></label>
<label>Что нужно сделать<select name="service"><option value="">Выберите услугу</option>{opts}</select></label>
<label>Город, площадь, сроки — по желанию<textarea name="msg" rows="3"></textarea></label>
<button class="btn btn-green" type="submit">Отправить в WhatsApp</button>
<noscript><p><a href="{WA_URL}">Написать в WhatsApp</a></p></noscript>
</form>
</div>
</section>
</main>
<footer class="site-footer">
<div class="wrap footer-grid">
<div><p class="footer-brand">MonteBuild · Черногория</p><p>Отделочные работы, управление ремонтом и арендой на побережье Черногории. Работаем по договору, цены в евро.</p>
<p>{ADDRESS_RU}</p><p>{AREA}</p>
<p><a href="{WA_URL}">WhatsApp</a> · <a href="{TG_URL}" rel="noopener">{TG_LABEL}</a><br><a href="https://instagram.com/monte_build_" rel="noopener">Instagram @monte_build_</a></p></div>
<div><p class="footer-h">Услуги в Черногории</p><ul>{"".join(f'<li><a href="{h}">{t}</a></li>' for h, t, _ in SERVICES)}</ul></div>
<div><p class="footer-h">Компания</p><ul><li><a href="/me/ceny/">Цены в евро</a></li><li><a href="/me/kontakty/">Контакты</a></li><li><a href="/portfolio/">Портфолио</a></li><li><a href="/blog/">Блог</a></li><li><a href="/">MonteBuild в Грузии</a></li></ul></div>
</div>
<div class="wrap footer-bottom">© 2019–2026 MonteBuild · <a href="/privacy/">Политика конфиденциальности</a></div>
</footer>
<a class="wa-float" href="{WA_URL}" aria-label="Написать в WhatsApp">{WA_SVG}</a>
<script src="/assets/site.js" defer></script>
</body>
</html>
"""


def hero(h1, lead, img, alt, cta="Получить смету", w=960, h=1280):
    return (f'<section class="page-hero wrap">\n<div class="page-hero-text">\n<p class="hero-place">Черногория · цены в евро</p>\n<h1>{h1}</h1>\n<p class="lead">{lead}</p>\n'
            f'<div class="actions"><a class="btn btn-green" href="#zayavka">{cta}</a><a class="btn btn-line" href="/me/ceny/">Все цены</a></div>\n</div>\n'
            f'<figure class="page-hero-img"><img src="/assets/{img}" alt="{esc(alt)}" width="{w}" height="{h}" fetchpriority="high"></figure>\n</section>\n')


def two_col(left_h, left_items, right_h, right_items, price_h=None, price_text=None):
    li = lambda items: "".join(f"<li>{x}</li>" for x in items)
    price = f'<h2 class="mt">{price_h}</h2><p>{price_text}</p>' if price_h else ""
    return (f'<section class="band"><div class="wrap two-col">\n<div><h2>{left_h}</h2><ul class="checks">{li(left_items)}</ul></div>\n'
            f'<div><h2>{right_h}</h2><ul class="checks">{li(right_items)}</ul>{price}</div>\n</div></section>\n')


def text_band(h, paras, soft=True):
    return (f'<section class="band{" band-soft" if soft else ""}"><div class="wrap narrow"><h2>{h}</h2>'
            + "".join(f"<p>{p}</p>" for p in paras) + "</div></section>\n")


def steps(h, items):
    return (f'<section class="band"><div class="wrap"><h2>{h}</h2><ol class="steps">'
            + "".join(f"<li><h3>{t}</h3><p>{d}</p></li>" for t, d in items) + "</ol></div></section>\n")


def table2(rows, head=("Работа", "Цена работы")):
    """Две колонки: название + мелкая подпись, цена — не уезжает за экран на телефоне."""
    body = "".join(f"<tr><th scope='row'>{a}<br><span class=\"unit\">{b}</span></th><td>{c}</td></tr>" for a, b, c in rows)
    return (f'<div class="table-scroll"><table class="ptable ptable2"><thead><tr>' + "".join(f'<th scope="col">{x}</th>' for x in head)
            + f"</tr></thead><tbody>{body}</tbody></table></div>")


def table(rows, head=("Работа", "Единица", "Цена работы")):
    body = "".join(f"<tr><th scope='row'>{a}</th><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return (f'<div class="table-scroll"><table class="ptable"><thead><tr>' + "".join(f'<th scope="col">{x}</th>' for x in head)
            + f"</tr></thead><tbody>{body}</tbody></table></div>")


def service_ld(url, name, desc, stype, offers=None):
    d = {"@type": "Service", "name": name, "url": BASE + url, "description": desc, "serviceType": stype,
         "provider": {"@id": f"{BASE}/me/#business"}, "areaServed": [{"@type": "City", "name": c} for c in CITIES]}
    if offers:
        d["offers"] = offers
    return d


def offer(price, unit, name=None):
    o = {"@type": "Offer", "priceCurrency": "EUR", "priceSpecification": {"@type": "UnitPriceSpecification", "minPrice": str(price), "priceCurrency": "EUR", "unitText": unit}}
    if name:
        o["name"] = name
    return o


STD_STEPS = [("Заявка", "Пишете в WhatsApp или Telegram, присылаете фото и описание задачи."),
             ("Осмотр и смета", "Приезжаем на объект, снимаем размеры и присылаем смету в евро."),
             ("Договор", "Фиксируем цену, сроки и уровень качества в договоре — можно дистанционно."),
             ("Работы", "Выполняем работы и присылаем фото- и видеоотчёты по ходу."),
             ("Сдача", "Принимаем работу вместе с вами или по видео, подписываем акт.")]

PAGES = {}

# ---------- главная ----------
home_main = f"""<section class="hero">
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
<div class="svc-grid">{"".join(f'<a class="svc" href="{h}"><h3>{t}</h3><p>{d}</p></a>' for h, t, d in SERVICES)}</div>
</div></section>
<section class="band band-soft"><div class="wrap two-col">
<div><h2>Для владельцев, которые живут не в Черногории</h2>
<p>Многие квартиры на побережье пустуют большую часть года. Мы закрываем весь цикл: ремонт под контролем с фотоотчётами, регулярный присмотр за квартирой и сдача в аренду с ежемесячным отчётом. Решения согласуем с вами онлайн.</p>
<p><a class="link" href="/me/upravlenie-arendoj/">Управление арендой</a> · <a class="link" href="/me/prismotr-za-kvartiroj/">Присмотр за квартирой</a></p></div>
<div><h2>Сырость у моря — наш профиль</h2>
<p>Квартиры у Адриатики зимой страдают от конденсата и плесени, особенно закрытые и без отопления. В Батуми, самом влажном городе Грузии, мы много лет работаем с той же проблемой: ищем причину, а не закрашиваем пятно.</p>
<p><a class="link" href="/me/udalenie-pleseni/">Удаление плесени</a></p></div>
</div></section>
{steps("Как мы работаем", STD_STEPS)}"""
PAGES["/me/"] = dict(title="Ремонт и управление недвижимостью в Черногории — цены в евро | MonteBuild",
                     desc="MonteBuild в Черногории: покраска Q3 от 12 €/м², декоративная штукатурка, электрика, удаление плесени, управление ремонтом и арендой. Будва, Бар, Тиват, Котор.",
                     crumb="Черногория", main=home_main,
                     faq=[("В каких городах вы работаете?", "На побережье Черногории: Сутоморе, Бар, Будва, Тиват, Котор. Подгорица — по договорённости."),
                          ("Цены указаны с материалами?", "Нет, цены указаны за работу. Материалы оплачиваются отдельно — можем подобрать и закупить их сами."),
                          ("Можно ли сделать ремонт, если я не в Черногории?", "Да. Смету и договор согласуем онлайн, по ходу работ присылаем фото- и видеоотчёты.")])

# ---------- малярные работы ----------
PAGES["/me/malyarnye-raboty/"] = dict(
    title="Малярные работы в Черногории — покраска стен от 12 €/м² | MonteBuild",
    desc="Подготовка и покраска стен в Черногории: уровни Q3 от 12 €/м², Q3+ от 20 €/м², Q4 от 28 €/м². Будва, Бар, Тиват, Котор, Сутоморе. Работа по договору.",
    crumb="Малярные работы", option="Малярные работы",
    main=hero("Малярные работы в Черногории: Q3, Q3+ и Q4",
              "Шпатлюем, шлифуем и красим стены и потолки так, чтобы поверхность выдерживала проверку боковым светом. Уровень качества фиксируем в договоре. Цены за работу: Q3 — от 12 €/м², Q4 — от 28 €/м².",
              "work-03-crop.webp", "Стена после покраски уровня Q4 под прожектором в косом свете — проверка качества поверхности", "Получить смету")
    + two_col("Что входит в работу", ["Защита пола, окон и мебели плёнкой", "Грунтовка и шпатлёвка в нужное число слоёв", "Шлифовка и контроль лампой бокового света", "Стеклохолст против трещин для уровня Q3+", "Покраска в 2 слоя и уборка"],
              "Какой уровень выбрать", ["Покраска по готовому основанию — от 4 €/м²: освежить стены перед арендой", "Q3 — от 12 €/м²: гладкие стены для жилого ремонта", "Q3+ — от 20 €/м²: Q3 со стеклохолстом для новостроек", "Q4 — от 28 €/м²: под глянцевую краску и подсветку"],
              "Сколько стоит", "Цены указаны за работу без материалов. Точную стоимость считаем после осмотра стен и фиксируем в договоре.")
    + text_band("Почему мы проверяем стены в косом свете", ["При обычном освещении стена может казаться ровной, а вечером под бра проявятся волны и следы шпателя. Поэтому мы принимаем каждую стену лампой бокового света, прежде чем красить.", "В новостройках на побережье дом даёт усадку первые годы — для них советуем уровень Q3+ со стеклохолстом, он заметно снижает риск волосяных трещин."])
    + steps("Как проходят работы", STD_STEPS),
    faq=[("Почему у вас дороже, чем у частного маляра?", "Мы работаем по уровням качества с проверкой в косом свете и фиксируем результат в договоре. Простая покраска по готовым стенам стоит от 4 €/м²."),
         ("Входит ли краска в цену?", "Нет, цены за работу. Можем подобрать и купить материалы или работать с вашими."),
         ("Сколько длится покраска квартиры?", "Зависит от площади и уровня: срок называем в смете после осмотра.")],
    ld=service_ld("/me/malyarnye-raboty/", "Малярные работы Q3–Q4 в Черногории", "Подготовка и покраска стен уровней Q3, Q3+ и Q4.", "House painting",
                  [offer(12, "м²", "Q3"), offer(20, "м²", "Q3+"), offer(28, "м²", "Q4"), offer(4, "м²", "Покраска по готовому основанию")]))

# ---------- штукатурка ----------
PAGES["/me/shtukaturka/"] = dict(
    title="Венецианская и декоративная штукатурка в Черногории от 25 €/м² | MonteBuild",
    desc="Венецианская штукатурка, шёлк, бетон, травертин в Черногории — от 25 €/м² за работу. Подготовка основания, нанесение, полировка и воск. Будва, Бар, Тиват.",
    crumb="Декоративная штукатурка", option="Венецианская / декоративная штукатурка",
    main=hero("Венецианская и декоративная штукатурка в Черногории",
              "Наносим венецианскую штукатурку под мрамор с ручной полировкой и декоративные покрытия: шёлк, бетон, травертин. Готовим основание по уровню Q3 и выше, чтобы покрытие легло без волн. От 25 €/м² за работу.",
              "work-06.webp", "Коридор с декоративной штукатуркой с шёлковым эффектом и скрытыми дверями — работа MonteBuild", "Обсудить проект", 828, 944)
    + two_col("Что делаем", ["Венецианская штукатурка под мрамор, полировка и воск", "Шёлк, бетон, травертин, микроцемент", "Выкраски на объекте до начала работ", "Подготовка основания под декоративное покрытие"],
              "Где уместно", ["Гостиные, коридоры и спальни", "Апартаменты под аренду премиум-класса", "Рестораны, отели, шоурумы", "Акцентные стены и ниши"],
              "Сколько стоит", "От 25 €/м² за работу. Цена зависит от техники, количества слоёв и состояния стен — называем её после осмотра и выкраски.")
    + steps("Как проходят работы", STD_STEPS),
    faq=[("Подходит ли венецианская штукатурка для влажного климата?", "Да, если основание сухое и правильно подготовлено. Перед нанесением мы проверяем влажность стены."),
         ("Можно ли посмотреть образцы?", "Да, делаем выкраски на вашей стене или на образце до начала работ.")],
    ld=service_ld("/me/shtukaturka/", "Венецианская и декоративная штукатурка в Черногории", "Венецианская штукатурка и декоративные покрытия.", "Decorative plastering", [offer(25, "м²")]))

# ---------- электрика ----------
PAGES["/me/elektroprovodka/"] = dict(
    title="Электропроводка в квартире в Черногории — от 25 €/м² | MonteBuild",
    desc="Электромонтаж в Черногории: проводка под ключ от 25 €/м², розетка или выключатель от 10 €, сборка щита, освещение. Будва, Бар, Тиват, Котор, Сутоморе.",
    crumb="Электропроводка", option="Электропроводка",
    main=hero("Электропроводка и электромонтаж в Черногории",
              "Делаем разводку в новостройках, меняем старую проводку, собираем щиты, ставим розетки и свет. Скрытую проводку снимаем на фото и видео до закрытия стен. Проводка под ключ — от 25 €/м² квартиры.",
              "work-04.webp", "Собранный электрощит с модульными автоматами и реле напряжения после монтажа электропроводки", "Получить смету")
    + two_col("Что делаем", ["Проект расстановки розеток и света", "Штробление, прокладка кабеля, распаечные коробки", "Сборка щита с автоматами, УЗО и реле напряжения", "Установка розеток, выключателей, светильников", "Фото и схема скрытой проводки для вас"],
              "Цены за работу", ["Электропроводка под ключ — от 25 €/м² квартиры", "Розетка или выключатель — от 10 €", "Сборка щита — по замеру", "Монтаж освещения — по замеру"]),
    faq=[("Зачем схема и фото проводки?", "Чтобы через годы вы знали, где идёт кабель, и не попали в него при сверлении."),
         ("Работаете в квартирах без мебели и в пустых новостройках?", "Да, это основная часть наших объектов.")],
    ld=service_ld("/me/elektroprovodka/", "Электропроводка в Черногории", "Электромонтажные работы в квартирах.", "Electrical installation", [offer(25, "м²", "Проводка под ключ"), offer(10, "шт", "Розетка/выключатель")]))

# ---------- плесень ----------
PAGES["/me/udalenie-pleseni/"] = dict(
    title="Удаление плесени в квартире в Черногории — от 15 €/м² | MonteBuild",
    desc="Удаление плесени и грибка в квартирах на побережье Черногории от 15 €/м²: поиск причины сырости, снятие поражённых слоёв, антисептик, восстановление отделки.",
    crumb="Удаление плесени", option="Удаление плесени",
    main=hero("Удаление плесени в квартирах на побережье Черногории",
              "Зимой в квартирах у моря часто появляются пятна плесени: в углах, у окон, за мебелью. Мы находим причину, снимаем поражённые слои до здорового основания, обрабатываем антисептиком и восстанавливаем отделку. От 15 €/м².",
              "work-05.webp", "Окрашенная белая стена в квартире новостройки с панорамными окнами на море", "Прислать фото")
    + two_col("Что входит в работу", ["Осмотр и поиск причины: конденсат, протечка, холодный угол, вентиляция", "Замер влажности стены", "Снятие поражённой краски и шпатлёвки", "Антисептическая обработка и противогрибковый грунт", "Восстановление шпатлёвки и покраска влагостойкой краской", "Советы, как не допустить повторного появления"],
              "Кому подходит", ["Квартирам, которые стоят закрытыми зимой", "Угловым квартирам и первым этажам", "Ванным без нормальной вытяжки", "Квартирам после протечки от соседей"],
              "Сколько стоит", "От 15 €/м² за работу. Точную цену называем после осмотра — она зависит от глубины поражения.")
    + text_band("Почему плесень возвращается", ["Если просто закрасить пятно, споры остаются в материале стены, а влага никуда не уходит. Поэтому мы всегда говорим, что изменить: проветривание, вытяжку, утепление угла или ремонт протечки.", "Для закрытых на зиму квартир советуем регулярный <a class=\"link\" href=\"/me/prismotr-za-kvartiroj/\">присмотр с проветриванием</a>."]),
    faq=[("Можно ли просто закрасить плесень?", "Нет: краска скрывает пятно на время, споры остаются в стене. Нужно снять поражённые слои и обработать основание."),
         ("Опасна ли плесень?", "Споры плесени могут вызывать аллергию. При симптомах обратитесь к врачу, а обработку стены лучше не откладывать.")],
    ld=service_ld("/me/udalenie-pleseni/", "Удаление плесени в Черногории", "Удаление плесени и восстановление отделки.", "Mold removal", [offer(15, "м²")]))

# ---------- управление ремонтом ----------
PAGES["/me/upravlenie-remontom/"] = dict(
    title="Управление ремонтом в Черногории под ключ — 15% от сметы | MonteBuild",
    desc="Управление ремонтом квартиры в Черногории за 15% от сметы: подбор подрядчиков, закупка материалов, приёмка этапов, фото- и видеоотчёты. Ремонт без вашего участия.",
    crumb="Управление ремонтом", option="Управление ремонтом",
    main=hero("Управление ремонтом под ключ в Черногории",
              "Берём ремонт на себя целиком: смета, подбор и проверка подрядчиков, закупка материалов, приёмка каждого этапа, фото- и видеоотчёты. Вы согласуете решения онлайн и платите подрядчикам только за принятые работы. Стоимость — 15% от сметы.",
              "blog/kak-prinyat-remont-udalenno-1.webp", "Коридор квартиры после ремонта: ровные светлые стены, входная дверь и ламинат — объект готов к приёмке", "Обсудить ремонт")
    + two_col("Что входит", ["Осмотр, план работ и смета", "Поиск и проверка подрядчиков, переговоры по ценам", "Подбор, закупка и доставка материалов, все чеки — вам", "Контроль сроков и качества, приёмка каждого этапа", "Фото- и видеоотчёт по этапам, отдельно — скрытые работы", "Финальная приёмка, уборка, передача ключей"],
              "Кому подходит", ["Владельцам, которые живут за пределами Черногории", "Покупателям новостроек без отделки", "Инвесторам, которые готовят квартиру под аренду", "Тем, у кого нет времени ездить на объект"],
              "Сколько стоит", "<strong>15% от сметы ремонта.</strong> Смету согласуем с вами до начала работ, процент фиксируем в договоре.")
    + steps("Как проходит работа", STD_STEPS),
    faq=[("Сколько стоит управление ремонтом?", "15% от сметы ремонта. Смету составляем и согласуем до начала работ."),
         ("Можно ли сделать ремонт, если я живу в другой стране?", "Да. Договор и смета согласуются онлайн, по каждому этапу вы получаете отчёт, оплата подрядчикам — после приёмки."),
         ("После ремонта можете сдать квартиру?", "Да, переходим к управлению арендой — долгосрочной или посуточной.")],
    ld=service_ld("/me/upravlenie-remontom/", "Управление ремонтом в Черногории", "Организация и контроль ремонта под ключ.", "Renovation project management",
                  {"@type": "Offer", "description": "15% от сметы ремонта", "priceCurrency": "EUR"}))

# ---------- присмотр ----------
PAGES["/me/prismotr-za-kvartiroj/"] = dict(
    title="Присмотр за квартирой в Черногории — от 60 € в месяц | MonteBuild",
    desc="Присмотр за квартирой в Черногории от 60 € в месяц: 1–4 визита, проверка на протечки, сырость и плесень, проветривание, фото- и видеоотчёт в WhatsApp или Telegram.",
    crumb="Присмотр за квартирой", option="Присмотр за квартирой",
    main=hero("Присмотр за квартирой в Черногории, пока вас нет",
              "Регулярно приезжаем в вашу квартиру, проверяем её и присылаем фото- и видеоотчёт. Закрытая на зиму квартира у моря быстро набирает сырость: мы проветриваем, ищем протечки и плесень и сообщаем о проблеме сразу. От 60 € в месяц.",
              "work-05.webp", "Квартира в новостройке с панорамными окнами на море", "Подключить присмотр")
    + two_col("Что делаем при каждом визите", ["Осматриваем комнаты, балкон, окна и входную дверь", "Проверяем на протечки, сырость, конденсат и плесень", "Проверяем щит, свет, сантехнику и бойлер", "Проветриваем квартиру", "Забираем почту и счета", "Присылаем фото- и видеоотчёт в WhatsApp или Telegram"],
              "Кому подходит", ["Владельцам, которые приезжают только летом", "Инвесторам между арендаторами", "Тем, у кого идёт или закончился ремонт", "Тем, кто хочет вовремя узнать о протечке от соседей"])
    + f'<section class="band band-soft"><div class="wrap narrow"><h2>Цены на присмотр</h2>{table([("Базовый", "1 раз в месяц", "60 €/мес"), ("Стандарт", "2 раза в месяц", "100 €/мес"), ("Плюс", "4 раза в месяц", "180 €/мес")], ("Пакет", "Визиты", "Цена"))}<p>Ремонт, материалы, уборка и срочный выезд оплачиваются отдельно после согласования.</p></div></section>\n',
    faq=[("Сколько стоит присмотр?", "60 € в месяц за 1 визит, 100 € — за 2 визита, 180 € — за 4 визита в месяц."),
         ("Где хранятся ключи?", "Комплект ключей передаётся нам по договору — без них регулярные визиты невозможны."),
         ("Можно ли совместить с арендой?", "Да, если квартира сдаётся через нас, осмотры входят в управление арендой.")],
    ld=service_ld("/me/prismotr-za-kvartiroj/", "Присмотр за квартирой в Черногории", "Регулярный осмотр квартиры с фото- и видеоотчётом.", "Property monitoring",
                  [offer(60, "месяц", "1 визит"), offer(100, "месяц", "2 визита"), offer(180, "месяц", "4 визита")]))

# ---------- управление арендой ----------
PAGES["/me/upravlenie-arendoj/"] = dict(
    title="Управление арендой квартиры в Черногории — от 10% | MonteBuild",
    desc="Сдадим вашу квартиру в Черногории: долгосрочная аренда — 10% от платы, посуточная — 15% или 25% от дохода. Поиск жильцов, заселение, уборка, ремонт, отчёты.",
    crumb="Управление арендой", option="Управление арендой",
    main=hero("Управление арендой квартиры в Черногории",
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
    ld=service_ld("/me/upravlenie-arendoj/", "Управление арендой квартиры в Черногории", "Управление долгосрочной и посуточной арендой.", "Property management",
                  [{"@type": "Offer", "name": "Долгосрочная аренда", "description": "10% от ежемесячной аренды", "priceCurrency": "EUR"},
                   {"@type": "Offer", "name": "Посуточная, базовый", "description": "15% от дохода", "priceCurrency": "EUR"},
                   {"@type": "Offer", "name": "Посуточная, полный", "description": "25% от дохода", "priceCurrency": "EUR"}]))

# ---------- цены ----------
PAGES["/me/ceny/"] = dict(
    title="Цены на ремонт и управление недвижимостью в Черногории, € | MonteBuild",
    desc="Цены MonteBuild в Черногории: покраска Q3 от 12 €/м², Q4 от 28 €/м², штукатурка от 25 €/м², электрика от 25 €/м², присмотр от 60 €/мес, аренда от 10%.",
    crumb="Цены",
    main=('<section class="page-hero wrap single"><div class="page-hero-text">\n<p class="hero-place">Черногория · цены в евро</p>\n<h1>Цены на ремонт и управление недвижимостью в Черногории</h1>\n'
          '<p class="lead">Цены указаны за работу, материалы оплачиваются отдельно. Окончательную стоимость называем после осмотра и фиксируем в договоре.</p>\n</div></section>\n'
          f'<section class="band"><div class="wrap narrow">{table2([(f"<a href=\"{u}\">{n}</a>", "за " + e, p) for n, e, p, u in PRICES])}'
          '<h2 class="mt">Что влияет на стоимость</h2><p>Состояние стен, уровень качества (Q3, Q3+ или Q4), площадь и высота помещений, сложность откосов и углов, выбранные материалы и город. На больших объектах цена за квадратный метр ниже.</p></div></section>\n'),
    faq=[("Почему цены «от»?", "Итог зависит от состояния стен, площади и материалов. Точную цену называем после осмотра."),
         ("Входят ли материалы?", "Нет. Можем подобрать, закупить и доставить материалы или работать с вашими.")])

# ---------- контакты ----------
PAGES["/me/kontakty/"] = dict(
    title="Контакты MonteBuild в Черногории — Сутоморе | MonteBuild",
    desc="MonteBuild в Черногории: Сутоморе, ул. Стьепана Митрова Любише, 54. Пишите в WhatsApp или Telegram. Работаем в Сутоморе, Баре, Будве, Тивате и Которе.",
    crumb="Контакты",
    main=('<section class="page-hero wrap single"><div class="page-hero-text">\n<h1>Контакты MonteBuild в Черногории</h1>\n'
          '<p class="lead">Быстрее всего отвечаем в WhatsApp и Telegram. Пришлите фото и описание задачи — подскажем, что делать, и договоримся об осмотре.</p>\n</div></section>\n'
          f'<section class="band"><div class="wrap two-col">\n<dl class="contacts">\n<dt>WhatsApp</dt><dd><a href="{WA_URL}">написать в WhatsApp</a></dd>\n'
          f'<dt>Telegram</dt><dd><a href="{TG_URL}" rel="noopener">{"написать в Telegram" if TG.startswith("+") else "@" + TG}</a></dd>\n<dt>Instagram</dt><dd><a href="https://instagram.com/monte_build_" rel="noopener">@monte_build_</a></dd>\n'
          f'<dt>Адрес</dt><dd>{ADDRESS_RU}<br><span lang="sr-Latn">{ADDRESS}</span></dd>\n<dt>Где работаем</dt><dd>{AREA}</dd>\n</dl>\n'
          f'<div><iframe class="map" title="MonteBuild в Сутоморе на карте" src="https://www.google.com/maps?q={quote("Stjepana Mitrova Ljubiše 54, Sutomore, Montenegro")}&output=embed" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe></div>\n</div></section>\n'))


def build():
    for url, p in PAGES.items():
        ld = p.get("ld")
        out = page(url, p["title"], p["desc"], p["crumb"], p["main"], extra_ld=ld, faq=p.get("faq"), option=p.get("option"))
        f = SITE / url.strip("/") / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(out, encoding="utf-8")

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
        me = PAIRS.get(rel)
        if me and 'hreflang="ru-ME"' not in n.split("</head>")[0]:
            n = n.replace('<link rel="alternate" hreflang="x-default"', f'<link rel="alternate" hreflang="ru-ME" href="{BASE}{me}">\n<link rel="alternate" hreflang="x-default"', 1)
        if n != s:
            f.write_text(n, encoding="utf-8")
    tpl = ROOT / "tools/templates/article-base.html"
    s = tpl.read_text(encoding="utf-8")
    if 'class="country-bar"' not in s:
        tpl.write_text(s.replace('<header class="site-header">\n', '<header class="site-header">\n' + switch("/blog/") + "\n", 1), encoding="utf-8")

    # sitemap
    sm = SITE / "sitemap.xml"
    s = sm.read_text(encoding="utf-8")
    for url in PAGES:
        loc = f"<loc>{BASE}{url}</loc>"
        if loc not in s:
            s = s.replace("</urlset>", f"  <url>\n    {loc}\n    <lastmod>{TODAY}</lastmod>\n    <priority>{'0.9' if url == '/me/' else '0.7'}</priority>\n  </url>\n</urlset>")
    sm.write_text(s, encoding="utf-8")

    # llms.txt
    ll = SITE / "llms.txt"
    s = ll.read_text(encoding="utf-8")
    block_start, block_end = "<!-- me:start -->", "<!-- me:end -->"
    block = (f"{block_start}\n## Черногория (montebuild.com/me/)\n\n"
             f"MonteBuild работает и в Черногории: {AREA} Адрес: {ADDRESS}. Связь: WhatsApp {WA_URL.split('?')[0]}, Telegram {TG_URL}. Цены в евро, за работу, «от»:\n\n"
             + "\n".join(f"- [{n}]({BASE}{u}): {p} ({e})" for n, e, p, u in PRICES) + f"\n{block_end}\n")
    if block_start in s:
        s = re.sub(re.escape(block_start) + ".*?" + re.escape(block_end) + "\n", block, s, flags=re.S)
    else:
        s = s.rstrip("\n") + "\n\n" + block
    ll.write_text(s, encoding="utf-8")

    # CSS переключателя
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
        css.write_text(s, encoding="utf-8")
    print("pages:", len(PAGES))


if __name__ == "__main__":
    build()

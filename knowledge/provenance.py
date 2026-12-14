"""Curated roles of the cited sites. A role is not a statement of legal force or availability."""
from urllib.parse import urlsplit

GROUPS = [
    ("Правовой портал Беларуси",
     "При сборке карточки pravo.by были недоступны. Открой акт заново, проверь дату публикации и порядок вступления в силу.",
     "pravo.by"),
    ("Фонд и сервисы ТНПА Беларуси",
     "Найди карточку документа, изменения и действующую редакцию. Ссылка на каталог сама по себе не подтверждает пункт.",
     "tnpa.by stn.by xn--h1abobedddj0a.xn--90ais"),
    ("Росстандарт и ФЦС",
     "Сопоставь статус, область действия, поправки и текст. Исходная публикация может не включать последующие изменения.",
     "protect.gost.ru api.faufcc.ru"),
    ("Городская или ведомственная публикация РФ",
     "Проверь территорию, дату и назначение документа. План из каталога города не подтверждает конкретную квартиру.",
     "www.mos.ru moscow.mchs.gov.ru"),
    ("Справочная правовая публикация",
     "Полезна для поиска акта и редакции. Для правового вывода перейди к официальному опубликованию и проверь изменения.",
     "bielarus.fyi base.garant.ru prg.kz sudact.ru www.consultant.ru"),
    ("Копия или выдержка из технического документа",
     "Служит для навигации по пунктам. Сверь с актуальным изданием и всеми поправками. Иногда требуется доступ к полному тексту.",
     "baxi.ru ecosp.by gazoprovod.by gomel.beltiz.by gostassistent.ru helpeng.ru internet-law.ru meganorm.ru "
     "mirdomov.by mooml.com msai.ru nav.tn.ru pubdoc.ru rags.ru rosgosts.ru ru.scribd.com samelectric.ru "
     "stroystandart.info tzso.ru xn--c1ad2agd.xn--p1ai"),
    ("Публикация или отраслевой комментарий",
     "Используй как указатель на событие, адрес или документ. Проверь первоисточник перед применением.",
     "blisch.by citydog.io markevich.by ok-project.by t.me www.t.me virtualbrest.ru tehne.com"),
    ("Фотоархив зданий",
     "Проверяй фасад, адрес и этажность. Фотография не даёт размеров или надёжной схемы несущих конструкций.",
     "domophoto.ru www.photobuildings.com"),
    ("Каталог планировок и примеры работ",
     "Используй для сравнения вариантов. Разделяй пример, план до работ и результат переделки. Нужен обмер квартиры.",
     "avangard-n.by design-homes.ru kramba.by pereplanirovki.by vysotsky.estate www.rvtv.ru www.zdanija.ru"),
    ("Републикация каталога или презентации",
     "Проверь подпись и номер листа, серию и секцию. Уточни, какой план изображает исходное состояние.",
     "made-in-ural.ru mostpr.ru"),
    ("Исследование или библиотечная запись",
     "Проверь автора, год, рисунок и точное обозначение проекта. Описание издания не заменяет его содержание.",
     "donnasa.ru dspace.tltsu.ru rusneb.ru zh-szf.ru"),
    ("Издатель книги",
     "Устанавливает издание и тему. Для числа или рисунка нужна просмотренная страница именно этого издания.",
     "www.mheducation.com www.penguinrandomhouse.com www.routledge.com www.wiley.com"),
    ("Международный стандарт",
     "Уточни редакцию, метод измерения и национальное применение. Каталожная карточка не раскрывает весь текст.",
     "www.iso.org"),
    ("Зарубежное ведомство или профессиональная организация",
     "Применяй как ориентир или методику с указанием страны и единиц. Не присваивай статус местной нормы.",
     "media.nkba.org www.access-board.gov www.gov.uk www.osha.gov www.riba.org www.ukbimframework.org"),
    ("Музей, дом, фонд или культурное учреждение",
     "Изучи конкретный объект, датировку, конструкцию и авторство. Отделяй историческое свидетельство от современной трактовки.",
     "bauhaus-dessau.de designmuseum.org eamesfoundation.org garagemca.org japanesegarden.org juddfoundation.org "
     "legacyweb.philamuseum.org miesbcn.com sammlung-digital.museumangewandtekunst.de www.alvaraalto.fi www.diaart.org "
     "www.getty.edu www.metmuseum.org www.moma.org www.nationaltrust.org.uk www.rietveldschroderhuis.nl www.vam.ac.uk www.villa-savoye.fr"),
    ("Портфолио автора или студии",
     "Используй как документ конкретного интерьера. Не переноси вывод на всё направление без сопоставления.",
     "johnpawson.com www.johnpawson.com normcph.com vincentvanduysen.com www.studioilse.com"),
    ("Производитель или поставщик",
     "Проверь точную модель, рынок и редакцию паспорта. Фирменное решение не универсально для других изделий.",
     "dm.henkel-dam.com publications.blum.com www.aarniooriginals.com www.artek.fi www.hermanmiller.com www.ikea.com "
     "www.louispoulsen.com www.vitra.com"),
    ("Документация программы",
     "Описывает вычислительную операцию. Проверь единицы, точность и ограничения модели.",
     "shapely.readthedocs.io"),
]

SITES = {}
for group, note, hosts in GROUPS:
    for hostname in hosts.split():
        if hostname in SITES:
            raise ValueError(f"Дублируется домен {hostname}")
        SITES[hostname] = (group, note)


def describe(url):
    host = urlsplit(url).hostname
    if host not in SITES:
        raise ValueError(f"Опиши назначение источника {host} в provenance.py")
    role, limit = SITES[host]
    return dict(url=url, host=host, role=role, limit=limit)

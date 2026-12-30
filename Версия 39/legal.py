"""Public plain-text documents and release checks. No request or database access in the CLI."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re

REVISION = '34.1'
ROOT = Path(__file__).resolve().parent
TITLES = {
    'terms': 'Правила сервиса',
    'privacy': 'Политика обработки персональных данных',
    'profile': 'Видимость профиля',
    'presence': 'Показ имени на встрече',
    'recommendations': 'Правила рекомендательных технологий',
    'sale': 'Билеты, оплата и возвраты',
    'organizers': 'Организаторы, подписка и безопасность',
}
EMAIL = re.compile(r'[^@\s<>"\']+@[^@\s<>"\']+\.[^@\s<>"\']+')
PROFILE_FIELDS = {'name': 1, 'handle': 2, 'bio': 4, 'photo': 8}

SCHEMA = """
CREATE TABLE IF NOT EXISTS public_choices(
 id INTEGER PRIMARY KEY AUTOINCREMENT, user INTEGER NOT NULL REFERENCES users(id),
 revision TEXT NOT NULL, stamp INTEGER NOT NULL, mask INTEGER NOT NULL CHECK(mask BETWEEN 0 AND 15));
CREATE INDEX IF NOT EXISTS choices_by_user ON public_choices(user,id DESC);

CREATE TABLE IF NOT EXISTS legal_versions(
 revision TEXT PRIMARY KEY, published INTEGER NOT NULL, content TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS seller_details(
 user INTEGER PRIMARY KEY REFERENCES users(id), address TEXT NOT NULL, contact TEXT NOT NULL,
 hours TEXT NOT NULL, revision TEXT NOT NULL, stamp INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS sale_disclosures(
 sale TEXT PRIMARY KEY REFERENCES orders(id), revision TEXT NOT NULL, seller TEXT NOT NULL);
"""


def drafts(offline=False):
    storage = ('Это отдельный HTML для демонстрации. Профиль, пробные покупки, сообщения и код подтверждения '
               'остаются в хранилище браузера. Здесь нет серверной базы, реальной почты или списаний. '
               'Используйте вымышленные сведения. Удалите данные страницы через настройки браузера.' if offline else
               'Сервер использует зашифрованную базу SQLCipher. Серверное приложение имеет доступ к данным, '
               'сквозного шифрования чатов нет. Cookie сеанса действует до 14 дней с момента входа. '
               'Вы можете завершить другие сеансы в разделе «Безопасность».')
    return {
        'terms': '''Сервис для совершеннолетних. Указывайте правдивые сведения о возрасте. Перед оформлением билета проверьте дату, место, стоимость и возрастное ограничение. На площадке могут попросить документ.
Не передавайте пароли, коды доступа и изображения билетов. Для передачи билета используйте функцию в аккаунте. Нельзя публиковать чужие контакты без основания, нарушать права на фото, музыку и тексты, выдавать себя за другого, угрожать, обманывать и предлагать запрещённые товары или услуги.
Сообщить о нарушении можно через кнопку «Пожаловаться» в событии или поддержку в кабинете. Обжалование также доступно в поддержке. При угрозе жизни или здоровью звоните 112.''',
        'privacy': f'''Для регистрации и исполнения договора используются почта, хеш пароля, имя или псевдоним, подтверждение возраста, сведения о сеансах, заявках, билетах и платежах. Для защиты от злоупотреблений используются технические сведения о входах, включая адрес сети. Для отправки кодов используется подключённая почтовая служба. При оплате через ЮKassa данные карты вводятся у платёжного провайдера. Для чека может передаваться адрес почты.
Имя, тариф и время отметки в списке гостей видит создатель события. После получения билета вы получаете доступ к чату события. Участники беседы видят отправленные сообщения и имена авторов. Встречи по интересам, поиск компании и дополнительные сведения профиля включаются по вашему выбору. Модераторы проверяют публикации и обращения. Контактные данные, подтверждающие документы и сведения банковских карт нельзя размещать в открытых полях.
Камера и фото для входа обрабатываются на устройстве. Сервер проверяет код, событие и право прохода. Внешний сканер получает статус, при необходимости тариф и время отметки. Ключ действует до 12 часов. С окончанием срока доступ прекращается. Просроченные ключи и связанные квитанции повторных запросов очищаются при обращении к сервису. Сама отметка хранится с билетом.
Карта запрашивает разрешение устройства. Сайт рассчитывает расстояния локально и не передаёт серверу координаты зрителя. Определение позиции самой системой или браузером регулируется их настройками. При отказе выберите город. Отдельное включение улиц позволяет OpenStreetMap получить IP и область карты. Функция отключена для закрытых точек. Координаты площадки, которые организатор отправляет с заявкой, хранятся на сервере.
{storage} На устройстве могут сохраняться черновики, настройки и выбор оформления. Очищайте данные на чужом устройстве.
Исправить данные можно в профиле. Удаление серверной учётной записи доступно в разделе «Безопасность» после завершения активных обязательств. Оно не стирает все записи об операциях, подтверждениях и исполнении обязательств. Направьте оператору запрос о доступе, целях, получателях, сроках, исправлении, прекращении обработки или удалении. Не присылайте пароль или QR. Вы вправе обратиться в Роскомнадзор или суд.''',
        'profile': '''При регистрации дополнительные сведения профиля скрыты. Вместо имени организатора со скрытым профилем посетители видят его номер. В разделе «Данные и правила» можно по отдельности разрешить публикацию имени или псевдонима, ника, описания и проверенной фотографии в открытой афише. Имя также может появиться с опубликованным отзывом. Эти сведения видны неопределённому кругу посетителей для представления автора и организатора. Выбор распространяется на последующие изменения этих полей до отзыва, удаления аккаунта или смены редакции. В любой момент снимите отдельные отметки или выберите «Скрыть всё».\nПоиск компании включается отдельно. Другим участникам поиска видны имя, ник, город, интересы, описание и проверенная фотография. Чтобы покинуть его, откройте «Друзья и компания» и подтвердите выход. Связи, личная переписка и приглашения будут удалены.
Не указывайте домашний адрес, документы, телефон и данные третьих лиц в описании. Сведения продавца, обязательные для оформления покупки, показываются отдельно от личного профиля.''',
        'presence': '''Только после прохода по билету вы можете отдельно разрешить показ имени и статуса «На месте» другим прошедшим по билету гостям того же события. Точные координаты и маршрут другим людям не отправляются. Отметка означает добровольное сообщение гостя и не подтверждает, что он всё ещё на площадке.
Показ ограничен 90 минутами и закрытием входа. Отказ не влияет на билет, вход, карту или чат. Отозвать разрешение можно в разделе «Кто на месте» и в «Данные и правила». После отзыва обновление уже открытых списков у остальных гостей может занять несколько секунд.''',
        'recommendations': '''На сайте применяются рекомендательные технологии. Общая афиша работает без подбора по личным интересам. На верхней витрине учитываются доступность карточки для витрины и число оформленных мест. В тестовой афише могут быть демонстрационные приоритеты.
Персональный подбор включается отдельно на устройстве в «Данные и правила». Для раздела «Для меня» браузер использует слова из указанных интересов и жанров, список избранного, записи на мероприятия и подписки на организаторов. На другие площадки эти данные для расчёта не отправляются.
В подборку попадают доступные события с местами, кроме собственных и уже выбранных. Подписка на организатора даёт 5 баллов, совпадение формата с избранным или билетом даёт 2, близкий формат даёт 1 вместо 2. Совпадения слов дают по 2 балла, суммарно до 4. Приоритет у большего результата, затем у более раннего начала. Если совпадений нет, показываются доступные встречи. Подбор не меняет цены и условия входа.
Выключить подбор можно там же. Для просмотра без персонального ранжирования выберите «Все события». Обращения по рекомендациям принимает оператор по адресу, указанному вверху страницы.''',
        'sale': '''Перед оплатой проверьте сведения о продавце и организаторе, дату и часовой пояс, формат, адрес или порядок его раскрытия, возраст, стоимость и тариф. Один билет рассчитан на одного гостя. Показывайте только актуальный QR из кабинета. Скриншот можно скопировать. При передаче билета прежний код теряет силу. Проход возможен после подтверждения сервером.
Демонстрационные операции проходят без списания. При реальной покупке дождитесь подтверждения оплаты и проверьте «Мои билеты». При задержке используйте проверку платежа и поддержку. Не платите за тот же заказ повторно. Статус платежа и QR для входа не заменяют кассовый чек.
Для возврата откройте билет и нажмите «Запросить возврат». На время проверки QR блокируется. При отмене, переносе, утрате доступа к кнопке или споре обратитесь также к продавцу и в поддержку с номером заказа. Обращение по подписке можно направить теми же способами. Не присылайте реквизиты карты. Сроки и сумма зависят от вида услуги и законного основания. Обязательные права потребителя сохраняются.''',
        'organizers': '''Подписка даёт возможность подавать события на модерацию в течение 30 дней. Продление по новой покупке, автоматического списания нет. Цена и комиссия показаны перед оформлением. Подписка не гарантирует публикации и продаж. Для платных событий требуется проверка организатора. Выплаты по заявкам проходят отдельную проверку.
Организатор проверяет права на площадку и контент, вместимость, безопасность, правила шума и возрастной допуск. Не указывайте закрытый адрес в тексте или на афише. Для контроля входа назначайте только уполномоченных лиц, отключайте ключи после смены. Списки гостей и QR нельзя использовать для рекламы и передавать посторонним.''',
    }


def pack(operator='', contact='', public='', directory='', approval='', offline=False):
    """Fingerprint identifies exactly the copy seen by the user, including operator and origin."""
    approved=False
    data=drafts(offline)
    revision=REVISION
    if directory:
        folder=Path(directory).expanduser().resolve()
        if folder.is_relative_to(ROOT.parent):
            raise ValueError('Храните TUSA_LEGAL_DIR за пределами репозитория')
        if not operator or not EMAIL.fullmatch(contact):
            raise ValueError('Для документов нужны TUSA_OPERATOR и TUSA_PRIVACY_EMAIL')
        for slug in TITLES:
            path=folder/(slug+'.txt')
            if not path.is_file() or path.is_symlink() or not 1<=path.stat().st_size<=100000:
                raise ValueError('Проверьте документ '+slug+'.txt')
            data[slug]=path.read_text(encoding='utf-8').strip()
            if not data[slug] or '\x00' in data[slug]:
                raise ValueError('Пустой или некорректный документ '+slug+'.txt')
        content=json.dumps([REVISION,TITLES,data,operator,contact,public],ensure_ascii=False,sort_keys=True)
        revision=REVISION+'-'+hashlib.sha256(content.encode('utf-8')).hexdigest()[:24]
        approved=approval==revision and data!=drafts()
    return dict(revision=revision,approved=approved,operator=operator,contact=contact,origin=public,
                items=[dict(id=k,title=t,body=data[k]) for k,t in TITLES.items()])


def from_env(env, public, operator):
    if not public:
        return pack(operator=operator)
    return pack(operator=operator, contact=env.get('TUSA_PRIVACY_EMAIL','').strip(),public=public,
                directory=env.get('TUSA_LEGAL_DIR','').strip(),approval=env.get('TUSA_LEGAL_APPROVED','').strip())


def install(app, documents):
    from flask import abort, render_template_string

    @app.get('/legal/text.json')
    def legal_text():
        return documents

    @app.get('/legal',defaults={'slug':None})
    @app.get('/legal/<slug>')
    def legal_page(slug):
        items=[item for item in documents['items'] if not slug or slug==item['id']]
        if not items:
            abort(404)
        return render_template_string(PAGE,docs=documents,items=items,single=bool(slug))


PAGE='''<!doctype html><html lang="ru"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ items[0].title if single else 'Документы' }} · TUSA VIP</title>
<style>
*{box-sizing:border-box}body{max-width:820px;margin:auto;padding:32px 22px 10vh;background:#0d0c12;color:#eeeaf6;font:17px/1.65 system-ui,sans-serif;overflow-wrap:anywhere}
header{display:flex;align-items:center;justify-content:space-between;gap:12px}
a{color:#d7c1ff;text-underline-offset:4px}header b{font-style:italic;letter-spacing:-.08em;font-size:26px;color:#c0ff52}
h1,h2{line-height:1.15;letter-spacing:-.04em}h1{font-size:clamp(28px,6vw,46px)}
small{color:#c9c4d5}nav{display:grid;gap:8px}article{padding:18px 0;border-top:1px solid #ffffff21;margin:22px 0;white-space:pre-line}
aside{padding:16px;border:1px solid #756492;border-radius:16px;margin:12px 0 24px}strong{color:#d7c1ff}
@media print{body{background:white;color:black;font-size:11pt}nav,header{display:none}a,small,strong{color:black}h2{break-after:avoid}}
</style></head>
<body><header><b>TUSA VIP</b><a href="/">Афиша</a>{% if single %}<a href="/legal">Все документы</a>{% endif %}</header>
<h1>{{ items[0].title if single else 'Данные и правила' }}</h1>
<small>Редакция {{ docs.revision }} · 18+</small>
<aside>{% if not docs.approved %}<strong>Проект для тестирования. Коммерческие условия не утверждены.</strong><br>{% endif %}
{{ docs.operator or 'Реквизиты оператора не указаны' }}<br>{{ docs.contact or 'Контакт для обращений пока не указан' }}</aside>
{% if not single %}<nav>{% for item in items %}<a href="/legal/{{item.id}}">{{item.title}}</a>{% endfor %}</nav>{% endif %}
{% for item in items %}<article>{% if not single %}<h2>{{item.title}}</h2>{% endif %}{{item.body}}</article>{% endfor %}
<a href="/">Вернуться к афише</a></body></html>'''


def check(env):
    public=env.get('PUBLIC_URL','').rstrip('/')
    operator=env.get('TUSA_OPERATOR','').strip()
    docs=from_env(env,public,operator)
    issues=[]
    if not public.startswith('https://'):issues.append('Настройте PUBLIC_URL с HTTPS и обратным прокси.')
    if not operator:issues.append('Укажите полные реквизиты в TUSA_OPERATOR.')
    if not EMAIL.fullmatch(docs['contact']):issues.append('Укажите контактный адрес TUSA_PRIVACY_EMAIL.')
    if not docs['approved']:issues.append('Нужен проверенный комплект TUSA_LEGAL_DIR и соответствующая редакция TUSA_LEGAL_APPROVED.')
    if not all(env.get(k) for k in ('SMTP_HOST','SMTP_USER','SMTP_PASSWORD','SMTP_FROM')):
        issues.append('Настройте SMTP по TLS и проверьте доставку.')
    if env.get('TUSA_DEMO','1')!='0' or env.get('YOOKASSA_TEST')=='1':
        issues.append('Рабочую базу отделите от демонстрации и тестового магазина.')
    if env.get('TUSA_RECEIPTS')!='1' or env.get('TUSA_VAT_CODE') not in map(str,range(1,13)):
        issues.append('Согласуйте схему фискализации и код НДС для встроенной интеграции.')
    if not env.get('YOOKASSA_SHOP_ID') or not env.get('YOOKASSA_SECRET_KEY'):
        issues.append('Не заданы реквизиты магазина. Не публикуйте секреты.')
    return docs,issues


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Локальная сверка конфигурации. Не является юридическим заключением.')
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--templates',metavar='НОВЫЙ_КАТАЛОГ',help='Создать проекты в новом каталоге вне репозитория')
    group.add_argument('--check',action='store_true',help='Сверить конфигурацию без платежей, писем и запуска приложения')
    args=parser.parse_args()
    try:
        if args.templates:
            folder=Path(args.templates).expanduser().resolve()
            if folder.is_relative_to(ROOT.parent):
                parser.error('Выберите каталог вне репозитория')
            folder.mkdir(mode=0o700,parents=True,exist_ok=False)
            for name,text in drafts().items():
                (folder/(name+'.txt')).write_text(text+'\n',encoding='utf-8')
            print('Проекты для доработки созданы. Не публикуйте их как утверждённые.')
        else:
            docs,issues=check(os.environ)
            print('Редакция',docs['revision'])
            for item in issues:print('•',item)
            print('Это проверка параметров, а не содержания документов и фактического соблюдения закона.')
            raise SystemExit(1 if issues else 0)
    except (OSError,ValueError) as exc:
        parser.error(str(exc))

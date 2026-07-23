# -*- coding: utf-8 -*-
"""Локализация игры на 8 языков + арабский RTL-шейпинг."""

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    _HAS_AR = True
except Exception:
    _HAS_AR = False

LANGS = ["ru", "en", "uk", "be", "kk", "es", "lt", "zh", "ar"]
LANG_NAMES = {
    "ru": "Русский", "en": "English", "uk": "Українська", "be": "Беларуская", "kk": "Қазақша",
    "es": "Español", "lt": "Lietuvių", "zh": "中文", "ar": "العربية",
}

UI = {
    "new_game":   {"ru": "Начать игру", "uk": "Почати гру", "be": "Пачаць гульню", "kk": "Ойынды бастау",
                   "es": "Nueva partida", "lt": "Pradėti žaidimą", "zh": "开始游戏", "ar": "بدء اللعبة"},
    "continue":   {"ru": "Продолжить", "uk": "Продовжити", "be": "Працягнуць", "kk": "Жалғастыру",
                   "es": "Continuar", "lt": "Tęsti", "zh": "继续", "ar": "متابعة"},
    "exit":       {"ru": "Выход", "uk": "Вихід", "be": "Выхад", "kk": "Шығу",
                   "es": "Salir", "lt": "Išeiti", "zh": "退出", "ar": "خروج"},
    "settings":   {"ru": "Настройки", "uk": "Налаштування", "be": "Налады", "kk": "Баптаулар",
                   "es": "Ajustes", "lt": "Nustatymai", "zh": "设置", "ar": "الإعدادات"},
    "back":       {"ru": "Назад", "uk": "Назад", "be": "Назад", "kk": "Артқа",
                   "es": "Atrás", "lt": "Atgal", "zh": "返回", "ar": "رجوع"},
    "master":     {"ru": "Общий звук", "uk": "Загальний звук", "be": "Агульны гук", "kk": "Жалпы дыбыс",
                   "es": "Volumen general", "lt": "Bendras garsas", "zh": "总音量", "ar": "الصوت العام"},
    "music":      {"ru": "Музыка", "uk": "Музика", "be": "Музыка", "kk": "Музыка",
                   "es": "Música", "lt": "Muzika", "zh": "音乐", "ar": "الموسيقى"},
    "language":   {"ru": "Язык", "uk": "Мова", "be": "Мова", "kk": "Тіл",
                   "es": "Idioma", "lt": "Kalba", "zh": "语言", "ar": "اللغة"},
    "night":      {"ru": "Ночь", "uk": "Ніч", "be": "Ноч", "kk": "Түн",
                   "es": "Noche", "lt": "Naktis", "zh": "夜", "ar": "ليلة"},
    "energy":     {"ru": "Энергия", "uk": "Енергія", "be": "Энергія", "kk": "Қуат",
                   "es": "Energía", "lt": "Energija", "zh": "电量", "ar": "الطاقة"},
    "usage":      {"ru": "Расход", "uk": "Витрата", "be": "Расход", "kk": "Шығын",
                   "es": "Consumo", "lt": "Sąnaudos", "zh": "消耗", "ar": "الاستهلاك"},
    "cameras":    {"ru": "Камеры наблюдения", "uk": "Камери спостереження", "be": "Камеры назірання",
                   "kk": "Бақылау камералары", "es": "Cámaras de vigilancia", "lt": "Stebėjimo kameros",
                   "zh": "监控摄像头", "ar": "كاميرات المراقبة"},
    "no_camera":  {"ru": "нет камеры", "uk": "немає камери", "be": "няма камеры", "kk": "камера жоқ",
                   "es": "sin cámara", "lt": "nėra kameros", "zh": "无摄像头", "ar": "لا كاميرا"},
    "you":        {"ru": "Вы", "uk": "Ви", "be": "Вы", "kk": "Сіз",
                   "es": "TÚ", "lt": "TU", "zh": "你", "ar": "أنت"},
    "flashlight": {"ru": "Фонарь", "uk": "Ліхтар", "be": "Ліхтар", "kk": "Шам",
                   "es": "Linterna", "lt": "Žibintuvėlis", "zh": "手电", "ar": "مصباح"},
    "close":      {"ru": "Закрыть", "uk": "Закрити", "be": "Закрыць", "kk": "Жабу",
                   "es": "Cerrar", "lt": "Uždaryti", "zh": "关闭", "ar": "إغلاق"},
    "incoming_call": {"ru": "ВХОДЯЩИЙ ЗВОНОК", "uk": "ВХІДНИЙ ДЗВІНОК", "be": "УВАХОДНЫ ЗВАНОК",
                      "kk": "КІРІС ҚОҢЫРАУ", "es": "LLAMADA ENTRANTE", "lt": "GAUNAMAS SKAMBUTIS",
                      "zh": "来电", "ar": "مكالمة واردة"},
    "answer":     {"ru": "ОТВЕТИТЬ", "uk": "ВІДПОВІСТИ", "be": "АДКАЗАЦЬ", "kk": "ЖАУАП БЕРУ",
                   "es": "RESPONDER", "lt": "ATSILIEPTI", "zh": "接听", "ar": "رد"},
    "dont_answer": {"ru": "НЕ ОТВЕЧАТЬ", "uk": "НЕ ВІДПОВІДАТИ", "be": "НЕ АДКАЗВАЦЬ", "kk": "ЖАУАП БЕРМЕУ",
                    "es": "NO RESPONDER", "lt": "NEATSILIEPTI", "zh": "不接听", "ar": "عدم الرد"},
    "phone_speaking": {"ru": "Телефон говорит...", "uk": "Телефон говорить...", "be": "Тэлефон гаворыць...",
                       "kk": "Телефон сөйлеп тұр...", "es": "Hablando por teléfono...", "lt": "Kalba telefonu...",
                       "zh": "电话讲话中...", "ar": "المتصل يتحدث..."},
    "retry":      {"ru": "Повторить ночь", "uk": "Повторити ніч", "be": "Паўтарыць ноч", "kk": "Түнді қайталау",
                   "es": "Repetir la noche", "lt": "Kartoti naktį", "zh": "重玩本夜", "ar": "إعادة الليلة"},
    "to_menu":    {"ru": "В меню", "uk": "До меню", "be": "У меню", "kk": "Мәзірге",
                   "es": "Al menú", "lt": "Į meniu", "zh": "返回菜单", "ar": "إلى القائمة"},
    "victory_title": {"ru": "Ты прошёл все 5 ночей!", "uk": "Ти пройшов усі 5 ночей!",
                      "be": "Ты прайшоў усе 5 начэй!", "kk": "Сен 5 түннің бәрінен өттің!",
                      "es": "¡Superaste las 5 noches!", "lt": "Įveikei visas 5 naktis!",
                      "zh": "你通过了全部5夜！", "ar": "لقد أكملت جميع الليالي الخمس!"},
    "victory_sub": {"ru": "Поздравляю, настоящий ночной сторож!", "uk": "Вітаю, справжній нічний охоронець!",
                    "be": "Віншую, сапраўдны начны вартаўнік!", "kk": "Құттықтаймын, нағыз түнгі күзетші!",
                    "es": "¡Felicidades, un verdadero guardia nocturno!", "lt": "Sveikinu, tikras naktinis sargas!",
                    "zh": "恭喜，真正的夜班保安！", "ar": "تهانينا، حارس ليلي حقيقي!"},
}

ROOMS = {
    "Сцена":        {"ru": "Сцена", "uk": "Сцена", "be": "Сцэна", "kk": "Сахна",
                     "es": "Escenario", "lt": "Scena", "zh": "舞台", "ar": "المسرح"},
    "Гримёрка":     {"ru": "Гримёрка", "uk": "Гримерка", "be": "Грымёрка", "kk": "Киім бөлмесі",
                     "es": "Camerino", "lt": "Grimo kambarys", "zh": "化妆间", "ar": "غرفة الملابس"},
    "Кухня":        {"ru": "Кухня", "uk": "Кухня", "be": "Кухня", "kk": "Ас үй",
                     "es": "Cocina", "lt": "Virtuvė", "zh": "厨房", "ar": "المطبخ"},
    "Склад":        {"ru": "Склад", "uk": "Склад", "be": "Склад", "kk": "Қойма",
                     "es": "Almacén", "lt": "Sandėlis", "zh": "仓库", "ar": "المخزن"},
    "Столовая":     {"ru": "Столовая", "uk": "Їдальня", "be": "Сталовая", "kk": "Асхана",
                     "es": "Comedor", "lt": "Valgykla", "zh": "餐厅", "ar": "قاعة الطعام"},
    "Туалеты":      {"ru": "Туалеты", "uk": "Туалети", "be": "Туалеты", "kk": "Дәретхана",
                     "es": "Baños", "lt": "Tualetai", "zh": "洗手间", "ar": "دورات المياه"},
    "Кладовая":     {"ru": "Кладовая", "uk": "Комора", "be": "Кладоўка", "kk": "Қойма бөлмесі",
                     "es": "Despensa", "lt": "Sandėliukas", "zh": "储藏室", "ar": "المؤن"},
    "Зал":          {"ru": "Зал", "uk": "Зал", "be": "Зала", "kk": "Зал",
                     "es": "Sala", "lt": "Salė", "zh": "大厅", "ar": "القاعة"},
    "Зап. коридор": {"ru": "Зап. коридор", "uk": "Зах. коридор", "be": "Зах. калідор", "kk": "Батыс дәліз",
                     "es": "Pasillo oeste", "lt": "Vak. koridorius", "zh": "西走廊", "ar": "الممر الغربي"},
    "Вост. коридор": {"ru": "Вост. коридор", "uk": "Сх. коридор", "be": "Усх. калідор", "kk": "Шығыс дәліз",
                      "es": "Pasillo este", "lt": "Ryt. koridorius", "zh": "东走廊", "ar": "الممر الشرقي"},
    "Вентиляция":   {"ru": "Вентиляция", "uk": "Вентиляція", "be": "Вентыляцыя", "kk": "Желдеткіш",
                     "es": "Ventilación", "lt": "Ventiliacija", "zh": "通风口", "ar": "فتحة التهوية"},
}


# --- Английский: дописываем в общие словари ---
_EN_UI = {
    "new_game": "New Game", "continue": "Continue", "exit": "Exit", "settings": "Settings",
    "back": "Back", "master": "Master Volume", "music": "Music", "language": "Language",
    "night": "Night", "energy": "Energy", "usage": "Usage", "cameras": "Surveillance Cameras",
    "no_camera": "no camera", "you": "YOU", "flashlight": "Flashlight", "close": "Close",
    "incoming_call": "INCOMING CALL", "answer": "ANSWER", "dont_answer": "DON'T ANSWER",
    "phone_speaking": "Phone speaking...", "retry": "Retry Night", "to_menu": "To Menu",
    "victory_title": "You survived all 5 nights!", "victory_sub": "Congratulations, a true night guard!",
}
_EN_ROOMS = {
    "Сцена": "Stage", "Гримёрка": "Dressing Room", "Кухня": "Kitchen", "Склад": "Storage",
    "Столовая": "Dining Hall", "Туалеты": "Restrooms", "Кладовая": "Pantry", "Зал": "Hall",
    "Зап. коридор": "West Corridor", "Вост. коридор": "East Corridor", "Вентиляция": "Vent",
}
for _k, _v in _EN_UI.items():
    UI.setdefault(_k, {})["en"] = _v
for _k, _v in _EN_ROOMS.items():
    ROOMS.setdefault(_k, {})["en"] = _v

# --- Строки зарплатного чека (костцена после 5-й ночи) ---
UI.update({
    "paycheck": {"ru": "ЗАРПЛАТНЫЙ ЧЕК", "en": "PAYCHECK", "uk": "ЗАРПЛАТНИЙ ЧЕК", "be": "ЗАРПЛАТНЫ ЧЭК",
                 "kk": "ЖАЛАҚЫ ЧЕГІ", "es": "CHEQUE DE PAGO", "lt": "ATLYGINIMO ČEKIS",
                 "zh": "工资支票", "ar": "شيك الراتب"},
    "pay_to": {"ru": "Выплатить", "en": "Pay to", "uk": "Виплатити", "be": "Выплаціць", "kk": "Төлеу",
               "es": "Pagar a", "lt": "Mokėti", "zh": "支付给", "ar": "يُدفع لـ"},
    "night_guard": {"ru": "Ночной сторож", "en": "Night Guard", "uk": "Нічний охоронець",
                    "be": "Начны вартаўнік", "kk": "Түнгі күзетші", "es": "Guardia nocturno",
                    "lt": "Naktinis sargas", "zh": "夜班保安", "ar": "الحارس الليلي"},
    "for_nights": {"ru": "За 5 отработанных ночей", "en": "For 5 nights worked",
                   "uk": "За 5 відпрацьованих ночей", "be": "За 5 адпрацаваных начэй",
                   "kk": "Жұмыс істелген 5 түн үшін", "es": "Por 5 noches trabajadas",
                   "lt": "Už 5 išdirbtas naktis", "zh": "值满5个夜班", "ar": "مقابل 5 ليالٍ من العمل"},
    "signature": {"ru": "Подпись", "en": "Signature", "uk": "Підпис", "be": "Подпіс", "kk": "Қолы",
                  "es": "Firma", "lt": "Parašas", "zh": "签名", "ar": "التوقيع"},
    "date": {"ru": "Дата", "en": "Date", "uk": "Дата", "be": "Дата", "kk": "Күні",
             "es": "Fecha", "lt": "Data", "zh": "日期", "ar": "التاريخ"},
    "thanks_service": {"ru": "Спасибо за службу!", "en": "Thank you for your service!",
                       "uk": "Дякуємо за службу!", "be": "Дзякуй за службу!",
                       "kk": "Қызметіңіз үшін рахмет!", "es": "¡Gracias por tu servicio!",
                       "lt": "Ačiū už tarnybą!", "zh": "感谢你的付出！", "ar": "شكراً على خدمتك!"},
})


def shape(text, lang):
    """Для арабского — переформовать и развернуть (RTL). Иначе вернуть как есть."""
    if lang == "ar" and _HAS_AR and text:
        try:
            return get_display(arabic_reshaper.reshape(text))
        except Exception:
            return text
    return text


def t(key, lang):
    d = UI.get(key, {})
    return d.get(lang) or d.get("ru") or key


def room(ru_name, lang):
    return ROOMS.get(ru_name, {}).get(lang, ru_name)

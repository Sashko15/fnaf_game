# -*- coding: utf-8 -*-
"""
НОЧНОЙ СТОРОЖ — 2D-игра в стиле FNAF (Five Nights at Freddy's).

Идея игры:
  - Ты — ночной охранник в офисе. Офис ШИРЕ экрана: ты осматриваешь его,
    поворачивая обзор влево/вправо (двигай мышь к краю экрана).
  - Слева и справа — двери. Рядом с каждой дверью окошко.
  - Свети фонариком (свет у двери) в окошко: если там аниматроник — закрывай дверь!
  - Двери, свет и камеры тратят энергию. Энергия кончится — ты беззащитен.
  - Задача: продержаться до 6 утра. И так 5 ночей, каждая — сложнее.

Управление в игре:
  Мышь к ЛЕВОМУ/ПРАВОМУ краю экрана  — повернуть обзор (или стрелки ←/→)
  A / D          — закрыть/открыть ЛЕВУЮ / ПРАВУЮ дверь
  Q / E          — свет (фонарик) у ЛЕВОЙ / ПРАВОЙ двери
  ПРОБЕЛ         — планшет с камерами (стрелки ←/→ там переключают камеры)
  ESC            — вернуться в меню
  Мышкой можно кликать по кнопкам у дверей и по монитору на столе.

Запуск:  python3 game.py
"""

import os
import sys
import json
import math
import random
import pygame
import sprites   # наши нарисованные персонажи (файл sprites.py рядом)
import lang       # локализация на 8 языков (файл lang.py рядом)


# Чёткое (nearest) масштабирование полного экрана — без «мыла» при растягивании
os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "0")


def resource_dir():
    """Папка с ресурсами (звуки и т.п.). Внутри собранного .app — временная папка PyInstaller."""
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def save_path():
    """Куда писать save.json. В собранном приложении — в домашнюю папку (пакет только для чтения)."""
    if getattr(sys, "frozen", False):
        d = os.path.expanduser("~/Library/Application Support/FiveNightsWithBeasts")
        try:
            os.makedirs(d, exist_ok=True)
        except Exception:
            d = os.path.expanduser("~")
        return os.path.join(d, "save.json")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "save.json")

# ---------------------------------------------------------------------------
# НАСТРОЙКИ ИГРЫ
# ---------------------------------------------------------------------------
WIDTH, HEIGHT = 1280, 720          # размер окна (видимая область)
RATE_HZ = 22050                    # частота звуков
WORLD_WIDTH = 1680                 # ширина всего офиса (уже, чем было — комната компактнее)
DESK_TOP = HEIGHT - 170            # где начинается стол
FPS = 60
PAN_SPEED = 1200                   # скорость поворота обзора (пикселей в секунду) — быстрее
PAN_EDGE = 120                     # у края экрана начинается поворот (шире зона)

SECONDS_PER_HOUR = 60              # 1 игровой час = 60 секунд (вся ночь = 6 минут)
START_HOUR = 0
WIN_HOUR = 6

POWER_DRAIN_BASE = 0.1            # холостой саморазряд: 1% каждые 10 секунд
POWER_DRAIN_PER_DEVICE = 0.095   # каждое включённое устройство добавляет сверху

SAVE_FILE = save_path()

NIGHTS = {
    1: {"elephant": 2, "tiger": 3, "hippo": 0, "interval": 6.5},
    2: {"elephant": 3, "tiger": 4, "hippo": 1, "interval": 6.0},
    3: {"elephant": 4, "tiger": 5, "hippo": 2, "interval": 5.5},
    4: {"elephant": 5, "tiger": 6, "hippo": 2, "interval": 5.2},
    5: {"elephant": 6, "tiger": 7, "hippo": 3, "interval": 4.8},
}
MAX_NIGHT = 5

# Цвета (офис тёмный — освещают лампочка и кнопки)
BLACK      = (10, 10, 14)
CEIL       = (7, 7, 11)
WALL       = (16, 15, 22)
WHITE      = (235, 235, 240)
GRAY       = (70, 70, 80)
LIGHT_GRAY = (150, 150, 160)
RED        = (200, 60, 60)
GREEN      = (70, 200, 110)
YELLOW     = (235, 200, 80)
BLUE       = (80, 150, 230)
BROWN      = (122, 86, 54)
DESK_COL   = (38, 29, 22)
FLOOR_COL  = (58, 56, 55)          # тёмная светлая плитка
FLOOR_COL2 = (32, 30, 45)          # тёмная сине-фиолетовая плитка
FLOOR_LINE = (44, 42, 52)          # шов между плитками
METAL      = (120, 120, 132)

# --- ГЕОМЕТРИЯ ОФИСА (в координатах МИРА, 0..WORLD_WIDTH) --------------------
# Двери прижаты к самым краям офиса и большие — это боковые двери с коридорами.
DOOR_H = DESK_TOP - 130
LEFT_OPENING  = pygame.Rect(40, 130, 190, DOOR_H)                    # проём левой двери (у левого края)
RIGHT_OPENING = pygame.Rect(WORLD_WIDTH - 230, 130, 190, DOOR_H)     # проём правой двери (у правого края)
LEFT_WINDOW   = pygame.Rect(250, 250, 108, 200)                      # окошко правее левой двери
RIGHT_WINDOW  = pygame.Rect(WORLD_WIDTH - 358, 250, 108, 200)        # окошко левее правой двери

# Кнопки дверь/свет (координаты мира), на стене между дверью и центром
BTN_LEFT_DOOR   = pygame.Rect(413, 300, 42, 60)
BTN_LEFT_LIGHT  = pygame.Rect(413, 372, 42, 60)
BTN_RIGHT_DOOR  = pygame.Rect(WORLD_WIDTH - 455, 300, 42, 60)
BTN_RIGHT_LIGHT = pygame.Rect(WORLD_WIDTH - 455, 372, 42, 60)

# Стол — компактный, только по центру офиса (координаты мира)
DESK_X_LEFT  = 530
DESK_X_RIGHT = 1150
DESK_SURF_Y  = DESK_TOP - 96        # высота столешницы (где стоят предметы)

# Предметы на столе (координаты мира)
FAN_WX   = 610
PHONE_WX = 970
MUG_WX   = 1100
TV_RECT  = pygame.Rect(820 - 115, DESK_SURF_Y - 150, 230, 150)

# Лампочка на потолке светит над центром офиса
BULB_WX = 840

# Вентиляция в центре офиса (координаты мира) + её кнопки (сбоку справа, стопкой)
VENT_RECT      = pygame.Rect(765, 168, 150, 84)
VENT_BTN_SEAL  = pygame.Rect(953, 170, 39, 40)
VENT_BTN_LIGHT = pygame.Rect(953, 216, 39, 40)

# Постеры на стене: (x_мира, тип)
POSTERS = []          # постеры на стене убраны

# Мусор на полу: (x_мира, y_низа, тип). Два стаканчика справа от стола.
FLOOR_TRASH = []          # стаканчики на полу убраны

# Имена аниматроников по типу спрайта
ANIMAL_NAMES = {"elephant": "Слон", "tiger": "Тигр", "hippo": "Бегемот"}

# Позиции глаз в спрайте (240x400) — для красного свечения в меню
MENU_EYES = {
    "elephant": ((98, 68), (142, 68)),
    "tiger":    ((98, 66), (142, 66)),
    "hippo":    ((94, 50), (146, 50)),
}

# --- ПЛАН ЗДАНИЯ (как в FNAF: комнаты-прямоугольники + коридоры) -------------
CAM_MAP_RECT = pygame.Rect(40, 96, 800, 600)   # область плана в планшете
CAM_FEED_RECT = pygame.Rect(870, 150, 370, 350)   # окошко камеры справа
TAB_FLASH_BTN = pygame.Rect(870, 512, 178, 44)    # кнопка фонаря
TAB_CLOSE_BTN = pygame.Rect(1062, 512, 178, 44)   # кнопка закрыть

# Камеры = комнаты. rect — (x, y, w, h) внутри плана. num — номер (CAM 0N).
# Планировка повторяет рисунок игрока: большие комнаты в центре, узкая сцена
# посередине, маленькие комнаты по краям, два коридора вниз к офису.
CAMERAS = [
    {"num": 1,  "name": "Сцена",         "rect": (360, 90, 110, 160)},
    {"num": 2,  "name": "Гримёрка",      "rect": (170, 20, 110, 62)},
    {"num": 3,  "name": "Кухня",         "rect": (520, 100, 200, 110)},
    {"num": 4,  "name": "Склад",         "rect": (30, 105, 90, 120)},
    {"num": 5,  "name": "Столовая",      "rect": (150, 100, 175, 95)},
    {"num": 6,  "name": "Туалеты",       "rect": (170, 230, 130, 80)},
    {"num": 7,  "name": "Кладовая",      "rect": (560, 235, 130, 85)},
    {"num": 8,  "name": "Зал",           "rect": (300, 330, 230, 54)},
    {"num": 9,  "name": "Зап. коридор",  "rect": (200, 392, 70, 175)},
    {"num": 10, "name": "Вост. коридор", "rect": (540, 392, 70, 175)},
    {"num": 11, "name": "Вентиляция",    "rect": (368, 410, 94, 72)},
]
OFFICE_RECT = (350, 500, 130, 86)   # офис "ВЫ" внизу по центру

# Позы аниматроников в каждой комнате: как выглядят и в каких УГЛАХ стоят на камере.
#   hf — высота фигуры (доля), rot — наклон (°), flip — лицом в сторону,
#   crawl — лежит/ползёт (поворот на 90°),
#   spots — список точек (xf, yf) в долях фида: разные углы/места комнаты.
#           Каждый аниматроник встаёт в свой угол (по типу), занятый угол пропускается.
ROOM_POSES = {
    "Сцена":        {"hf": 0.60, "rot": 0,  "flip": False,
                     "spots": [(0.28, 0.90), (0.52, 0.86), (0.74, 0.90)]},
    "Гримёрка":     {"hf": 0.50, "rot": -9, "flip": True,
                     "spots": [(0.24, 0.95), (0.76, 0.92)]},
    "Кухня":        {"hf": 0.56, "rot": 4,  "flip": True,
                     "spots": [(0.22, 0.93), (0.78, 0.90)]},
    "Столовая":     {"hf": 0.54, "rot": 0,  "flip": False,
                     "spots": [(0.18, 0.96), (0.50, 0.90), (0.82, 0.96)]},
    "Склад":        {"hf": 0.42, "rot": 12, "flip": False,
                     "spots": [(0.22, 0.90), (0.74, 0.86)]},
    "Туалеты":      {"hf": 0.52, "rot": 0,  "flip": False,
                     "spots": [(0.20, 0.93), (0.50, 0.90), (0.80, 0.93)]},
    "Кладовая":     {"hf": 0.50, "rot": 7,  "flip": True,
                     "spots": [(0.24, 0.94), (0.74, 0.90)]},
    "Зал":          {"hf": 0.36, "rot": 0,  "flip": False,
                     "spots": [(0.30, 0.72), (0.68, 0.70)]},
    "Зап. коридор": {"hf": 0.64, "rot": 5,  "flip": False,
                     "spots": [(0.44, 0.97), (0.58, 0.94)]},
    "Вост. коридор":{"hf": 0.64, "rot": -5, "flip": True,
                     "spots": [(0.56, 0.97), (0.42, 0.94)]},
    "Вентиляция":   {"headshot": True, "hf": 0.40, "rot": 0, "flip": False,
                     "spots": [(0.50, 0.60)]},
}
DEFAULT_POSE = {"hf": 0.55, "rot": 0, "flip": False, "spots": [(0.5, 0.92)]}

# Комнаты БЕЗ камер (слепые зоны) — аниматроники там ходят, но их не видно
EXTRA_ROOMS = [
    {"name": "Склад Л", "rect": (40, 235, 100, 88)},    # слева от Туалетов
    {"name": "Вент. П", "rect": (600, 15, 130, 62)},    # над Кухней
    {"name": "Склад П", "rect": (640, 428, 110, 112)},  # справа от Вост. коридора
]

# Коридоры между комнатами (комнаты выровнены — коридоры прямые)
MAP_EDGES = [
    ("Сцена", "Зал"), ("Зал", "Зап. коридор"),          # + добавленный коридор от Зала влево
    ("Сцена", "Столовая"), ("Сцена", "Кухня"),
    ("Столовая", "Гримёрка"), ("Склад", "Столовая"), ("Столовая", "Туалеты"),
    ("Туалеты", "Зап. коридор"), ("Зап. коридор", "ВЫ"),
    ("Кухня", "Кладовая"), ("Кладовая", "Вост. коридор"), ("Вост. коридор", "ВЫ"),
    # вентиляционный коридор в центре — к офису
    ("Зал", "Вентиляция"), ("Вентиляция", "ВЫ"),
    # коридоры к слепым комнатам
    ("Склад Л", "Туалеты"), ("Вент. П", "Кухня"), ("Склад П", "Вост. коридор"),
]

# Маршруты аниматроников: от сцены к твоей двери (последняя точка — дверь).
# Проходят через слепые комнаты (Склад Л, Вент. П, Склад П) — там их не видно на камерах.
PATH_LEFT  = ["Сцена", "Столовая", "Туалеты", "Склад Л", "Туалеты", "Зап. коридор", "L_DOOR"]
PATH_RIGHT = ["Сцена", "Кухня", "Вент. П", "Кухня", "Кладовая", "Вост. коридор", "Склад П",
              "Вост. коридор", "R_DOOR"]
# Бегемот ползёт по вентиляции в центр (последняя точка — VENT = вент в офисе)
PATH_VENT  = ["Сцена", "Зал", "Вентиляция", "VENT"]


class Button:
    """Кнопка для меню и финальных экранов."""

    def __init__(self, rect, text, action):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.action = action

    def draw(self, surf, font, mouse_pos):
        hover = self.rect.collidepoint(mouse_pos)
        bg = (58, 58, 88) if hover else (38, 38, 52)
        border = YELLOW if hover else GRAY
        pygame.draw.rect(surf, bg, self.rect, border_radius=12)
        pygame.draw.rect(surf, border, self.rect, 3, border_radius=12)
        ts = font.render(self.text, True, WHITE)
        surf.blit(ts, ts.get_rect(center=self.rect.center))

    def clicked(self, pos):
        return self.rect.collidepoint(pos)


class Animatronic:
    def __init__(self, name, kind, color, path, difficulty, side):
        self.name = name
        self.kind = kind
        self.color = color
        self.path = path
        self.pos = 0
        self.difficulty = difficulty
        self.side = side
        self.move_timer = 0.0
        self.move_interval = 5.0
        self.at_door_timer = 0.0
        self.linger_timer = 0.0        # сколько уже стоит у закрытой двери
        self.linger_target = None      # сколько простоит (5–12 сек), потом уйдёт
        self.knocked = False           # стукнул ли уже в этот заход
        self.knock_now = False         # сигнал «стукнуть» (Game проигрывает звук)
        self.attack_window = None      # сколько ждёт у открытой двери до нападения

    @property
    def room(self):
        return self.path[self.pos]

    @property
    def at_door(self):
        return self.pos == len(self.path) - 1

    def _retreat(self):
        """Отойти вглубь пиццерии и снова бродить (вернётся через ~0.5–1 мин)."""
        self.pos = max(0, self.pos - random.randint(3, 6))     # отход на несколько комнат
        self.linger_timer = 0.0
        self.linger_target = None
        self.knocked = False
        self.at_door_timer = 0.0
        self.attack_window = None
        self.move_timer = -random.uniform(6.0, 14.0)           # доп. пауза перед новым походом

    def update(self, dt, blocked):
        self.knock_now = False
        if self.at_door:
            if blocked:
                # Дверь/вент закрыт — стоит немного, СТУЧИТ на половине, затем УХОДИТ бродить
                if self.linger_target is None:
                    self.linger_target = random.uniform(3.0, 6.0)
                self.at_door_timer = 0.0
                self.attack_window = None
                self.linger_timer += dt
                if not self.knocked and self.linger_timer >= self.linger_target * 0.5:
                    self.knock_now = True
                    self.knocked = True
                if self.linger_timer >= self.linger_target:
                    self._retreat()
                return False
            # Дверь открыта — окно на атаку; если не закрыть вовремя → нападение
            self.linger_timer = 0.0
            self.linger_target = None
            self.knocked = False
            if self.attack_window is None:
                self.attack_window = random.uniform(4.0, 7.0)
            self.at_door_timer += dt
            return self.at_door_timer >= self.attack_window

        self.knocked = False
        self.attack_window = None
        self.move_timer += dt
        if self.move_timer >= self.move_interval:
            self.move_timer = 0.0
            if random.randint(1, 20) <= self.difficulty:
                self.pos += 1
        return False


class Game:
    def __init__(self):
        pygame.init()
        self.master_vol = 0.8
        self.music_vol = 0.9
        self._init_audio()
        # Рисуем всё на холст 1280x720; окно/полный экран показывают его (F11)
        self.window = pygame.display.set_mode((WIDTH, HEIGHT))
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self.screen = self.canvas          # все draw-вызовы идут на холст
        self.fullscreen = False
        pygame.display.set_caption("Five Nights with Beasts")
        self.clock = pygame.time.Clock()
        self.font_big   = self._uni_font(60, True)
        self.font_mid   = self._uni_font(30, True)
        self.font_small = self._uni_font(21, False)
        self.font_tiny  = self._uni_font(15, True)
        self.font_title = self._uni_font(58, True)
        self.font_menu  = self._uni_font(36, True)
        try:
            import numpy as _np
            self._np = _np
        except Exception:
            self._np = None
        self.menu_timer = 0.0
        self._menu_music_on = False
        self.cam_glitch_timer = 0.0
        self.hour_glitch_timer = 0.0

        self.sprites = sprites.build_all()
        self.glow = self._make_glow(430)   # свет лампочки (строим один раз)
        self.glow_red = self._make_button_glow(RED)       # свечение красной кнопки
        self.glow_yellow = self._make_button_glow(YELLOW)  # свечение жёлтой кнопки
        self.fan_blades = self._build_fan_blades()         # лопасти рисуем один раз, потом вращаем

        self.running = True
        self.state = "menu"
        self.animatronics = []
        save = self._read_save()
        self.saved_night = max(1, min(MAX_NIGHT, int(save.get("night", 1))))
        self.master_vol = float(save.get("master_vol", 0.8))
        self.music_vol = float(save.get("music_vol", 0.9))
        self.lang = save.get("lang", "ru")
        if self.lang not in lang.LANGS:
            self.lang = "ru"
        self.apply_volume()
        self.current_night = self.saved_night

        # Настройки (Settings): кнопки в правом нижнем углу меню + экран настроек
        self.settings_rect     = pygame.Rect(WIDTH - 236, HEIGHT - 52, 220, 42)
        self.set_master_minus  = pygame.Rect(690, 244, 54, 54)
        self.set_master_plus   = pygame.Rect(866, 244, 54, 54)
        self.set_music_minus   = pygame.Rect(690, 320, 54, 54)
        self.set_music_plus    = pygame.Rect(866, 320, 54, 54)
        self.set_lang_btn      = pygame.Rect(690, 406, 230, 52)  # кнопка «Язык» — открывает список
        self.lang_picker_open  = False                           # открыт ли список языков
        self.set_back          = pygame.Rect(WIDTH // 2 - 110, 500, 220, 56)

        # Кнопки телефонного звонка (Phone Guy) — сверху экрана
        self.answer_rect = pygame.Rect(WIDTH // 2 - 230, 44, 210, 50)
        self.ignore_rect = pygame.Rect(WIDTH // 2 + 20,  44, 210, 50)
        self.phone_ring_on = False
        self.phone_ring_timer = 0.0
        self.phone_call_pending = False
        self.phone_talk_until = 0

        self.view_x = (WORLD_WIDTH - WIDTH) / 2   # смещение обзора (0..WORLD_WIDTH-WIDTH)
        self.left_door_anim = 0.0
        self.right_door_anim = 0.0
        self.fan_angle = 0.0

        cx = WIDTH // 2 - 190
        self.buttons = {
            "menu": [   # слева, текстом (рисуются в стиле FNAF)
                Button((88, 378, 540, 54), "Начать игру", "new_game"),
                Button((88, 440, 540, 54), "Продолжить",  "continue"),
                Button((88, 502, 540, 54), "Выход",       "exit"),
            ],
            "lose": [   # по центру под GAME OVER, текстом со стрелками «>>»
                Button((WIDTH // 2 - 220, 330, 440, 56), "Повторить ночь", "retry"),
                Button((WIDTH // 2 - 220, 402, 440, 56), "В меню",         "menu"),
            ],
            "won_night": [],   # экран 6:00 AM без кнопок (авто-переход в меню)
            "victory": [
                Button((WIDTH // 2 - 150, HEIGHT - 150, 300, 60), "В меню", "menu"),
            ],
        }

    # -- СОХРАНЕНИЕ ----------------------------------------------------------

    # -- ЗВУК ----------------------------------------------------------------

    _UNI_PATHS = ["/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
                  "/Library/Fonts/Arial Unicode.ttf"]

    def _uni_font(self, size, bold=False):
        """Шрифт с поддержкой всех 8 языков (латиница, кириллица, CJK, арабский)."""
        for p in self._UNI_PATHS:
            if os.path.exists(p):
                f = pygame.font.Font(p, size)
                f.set_bold(bold)
                return f
        return pygame.font.SysFont("arialunicodems,arial", size, bold=bold)

    def L(self, key):
        """Локализованная строка UI по ключу (с арабским шейпингом)."""
        return lang.shape(lang.t(key, self.lang), self.lang)

    def Lr(self, ru_name):
        """Локализованное имя комнаты."""
        return lang.shape(lang.room(ru_name, self.lang), self.lang)

    def _init_audio(self):
        """Загрузить звуки из папки sounds/. Если аудио недоступно — играем без звука."""
        self.sounds = {}
        self.base_vols = {"fan": 0.55, "ambient": 0.6, "scream": 1.0, "door": 0.8, "vent": 0.8,
                          "click": 0.55, "camera": 0.6, "bell": 0.8, "power": 0.8,
                          "poweroff_music": 0.7, "clock": 0.8, "menu_music": 0.6,
                          "phone_ring": 0.6, "phone_call": 1.0, "knock": 1.0, "sting": 0.95,
                          "button": 0.7, "door_slam": 1.0, "laugh": 0.75}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=RATE_HZ, size=-16, channels=1, buffer=512)
            pygame.mixer.set_num_channels(16)
            snddir = os.path.join(resource_dir(), "sounds")
            for name in self.base_vols:
                try:
                    self.sounds[name] = pygame.mixer.Sound(os.path.join(snddir, name + ".wav"))
                except Exception:
                    self.sounds[name] = None
        except Exception:
            self.sounds = {}
        self.apply_volume()

    def apply_volume(self):
        """Применить мастер-громкость и громкость музыки к каждому звуку."""
        music = ("fan", "ambient", "poweroff_music", "menu_music")
        for name, base in self.base_vols.items():
            snd = self.sounds.get(name)
            if snd:
                v = base * self.master_vol * (self.music_vol if name in music else 1.0)
                snd.set_volume(max(0.0, min(1.0, v)))

    def play(self, name):
        snd = self.sounds.get(name)
        if snd:
            snd.play()

    def play_loop(self, name):
        snd = self.sounds.get(name)
        if snd:
            snd.play(loops=-1)

    def stop_phone(self):
        for name in ("phone_ring", "phone_call"):
            snd = self.sounds.get(name)
            if snd:
                snd.stop()
        self.phone_ring_on = False

    def phone_answer(self):
        """Взять трубку — Phone Guy начинает говорить."""
        self.phone_ring_on = False
        snd = self.sounds.get("phone_ring")
        if snd:
            snd.stop()
        self.play("click")
        self.play("phone_call")
        call = self.sounds.get("phone_call")
        length = call.get_length() if call else 17.0
        self.phone_talk_until = pygame.time.get_ticks() + int(length * 1000)

    def phone_ignore(self):
        """Не брать трубку — звонок прекращается."""
        self.stop_phone()
        self.play("click")

    def play_loops(self):
        """Запустить фоновые петли (вентилятор + эмбиент)."""
        for name in ("fan", "ambient"):
            snd = self.sounds.get(name)
            if snd:
                snd.play(loops=-1)

    def stop_loops(self):
        for name in ("fan", "ambient", "poweroff_music", "phone_ring", "phone_call"):
            snd = self.sounds.get(name)
            if snd:
                snd.stop()
        self.phone_ring_on = False

    def update_menu_music(self):
        """Музыка меню играет в меню, настройках и на экране проигрыша."""
        snd = self.sounds.get("menu_music")
        if not snd:
            return
        want = self.state in ("menu", "settings", "lose")
        if want and not self._menu_music_on:
            snd.play(loops=-1); self._menu_music_on = True
        elif not want and self._menu_music_on:
            snd.stop(); self._menu_music_on = False

    def _read_save(self):
        try:
            with open(SAVE_FILE, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def load_progress(self):
        return max(1, min(MAX_NIGHT, int(self._read_save().get("night", 1))))

    def save_progress(self):
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump({"night": self.saved_night,
                           "master_vol": round(self.master_vol, 2),
                           "music_vol": round(self.music_vol, 2),
                           "lang": self.lang}, f)
        except Exception:
            pass

    # -- ЗАПУСК НОЧИ ---------------------------------------------------------

    def start_night(self, n):
        self.current_night = n
        cfg = NIGHTS[n]
        self.power = 100.0
        self.time_accum = 0.0
        self.hour = START_HOUR
        self.left_door_closed = False
        self.right_door_closed = False
        self.left_light = False
        self.right_light = False
        self.vent_sealed = False     # запечатана ли вентиляция
        self.vent_light = False      # фонарик в вентиляции
        self.camera_up = False
        self.cam_flash = False       # фонарь камеры (без него в комнатах темно)
        self.current_cam = 0
        self.cam_anim = 0.0          # 0 — планшет опущен, 1 — поднят
        self.left_door_anim = 0.0
        self.right_door_anim = 0.0
        self.vent_anim = 0.0         # 0 — вент открыт, 1 — решётка опущена
        self._left_slam = self._right_slam = self._vent_slam = False   # уже проигран ли удар о пол
        self.laugh_timer = 0.0                          # до следующего жуткого смеха
        self.laugh_next = random.uniform(70.0, 150.0)   # ~раз в 2 минуты
        self.view_x = (WORLD_WIDTH - WIDTH) / 2
        self.state = "play"
        self.lose_reason = ""
        self.catcher = None
        self.jumpscare_timer = 0.0
        self.jumpscare_sprite = None
        self.won_timer = 0.0
        self.poweroff_timer = 0.0
        self._poweroff_music_started = False
        self.animatronics = [
            Animatronic("Слон",    "elephant", (156, 156, 168), PATH_LEFT,  cfg["elephant"], "left"),
            Animatronic("Тигр",    "tiger",    (236, 150, 52),  PATH_RIGHT, cfg["tiger"],    "right"),
            Animatronic("Бегемот", "hippo",    (150, 122, 168), PATH_VENT,  cfg["hippo"],    "vent"),
        ]
        for a in self.animatronics:
            a.move_interval = cfg["interval"]
        # Телефонный звонок Phone Guy — только в начале первой ночи
        self.phone_ring_on = False
        self.phone_ring_timer = 0.0
        self.phone_call_pending = (n == 1)
        self.phone_talk_until = 0
        self.stop_loops()
        self.state = "nightintro"     # сначала заставка ночи, потом игра
        self.intro_timer = 0.0
        self.play("clock")            # бой часов на «12 AM»

    # -- ДЕЙСТВИЯ ------------------------------------------------------------

    def do_action(self, action):
        if action == "new_game":
            self.saved_night = 1
            self.save_progress()
            self.start_night(1)
        elif action == "continue":
            self.start_night(self.saved_night)
        elif action == "exit":
            self.running = False
        elif action == "retry":
            self.start_night(self.current_night)
        elif action == "next":
            self.start_night(self.saved_night)
        elif action == "menu":
            self.state = "menu"
            self.stop_loops()

    def button_at(self, pos):
        for b in self.buttons.get(self.state, []):
            if b.clicked(pos):
                return b.action
        return None

    def _srect(self, world_rect):
        """Перевести прямоугольник из мира в координаты экрана (с учётом обзора)."""
        return world_rect.move(-int(self.view_x), 0)

    def _light_reveals(self, side):
        """Виден ли аниматроник при свете: он у двери/вентиляции И проём ОТКРЫТ.
        Если дверь/вент закрыты — стингер не играет (просто проверяешь)."""
        closed = {"left": self.left_door_closed, "right": self.right_door_closed,
                  "vent": self.vent_sealed}.get(side, False)
        if closed:
            return False
        return any(a.side == side and a.at_door for a in self.animatronics)

    def office_click(self, pos):
        """Клик мышкой по кнопкам в офисе (кнопки едут вместе с обзором)."""
        if self._srect(BTN_LEFT_DOOR).collidepoint(pos):
            self.left_door_closed = not self.left_door_closed
            self.play("button")
        elif self._srect(BTN_LEFT_LIGHT).collidepoint(pos):
            self.left_light = not self.left_light
            self.play("click")
            if self.left_light and self._light_reveals("left"):
                self.play("sting")
        elif self._srect(BTN_RIGHT_DOOR).collidepoint(pos):
            self.right_door_closed = not self.right_door_closed
            self.play("button")
        elif self._srect(BTN_RIGHT_LIGHT).collidepoint(pos):
            self.right_light = not self.right_light
            self.play("click")
            if self.right_light and self._light_reveals("right"):
                self.play("sting")
        elif self._srect(VENT_BTN_SEAL).collidepoint(pos):
            self.vent_sealed = not self.vent_sealed
            self.play("button")
        elif self._srect(VENT_BTN_LIGHT).collidepoint(pos):
            self.vent_light = not self.vent_light
            self.play("click")
            if self.vent_light and self._light_reveals("vent"):
                self.play("sting")
        elif self._srect(TV_RECT).collidepoint(pos):
            self.camera_up = not self.camera_up
            self.play("camera")

    def office_click_dead(self, pos):
        """При отключении питания: кнопки только щёлкают, но не работают."""
        for r in (BTN_LEFT_DOOR, BTN_LEFT_LIGHT, BTN_RIGHT_DOOR, BTN_RIGHT_LIGHT,
                  VENT_BTN_SEAL, VENT_BTN_LIGHT, TV_RECT):
            if self._srect(r).collidepoint(pos):
                self.play("click")
                return

    # -- ВСПОМОГАТЕЛЬНОЕ -----------------------------------------------------

    def display_hour(self):
        h = self.hour % 12
        return f"{12 if h == 0 else h} AM"

    def active_devices(self):
        return sum([self.left_door_closed, self.right_door_closed,
                    self.left_light, self.right_light, self.camera_up,
                    self.vent_sealed, self.vent_light, self.cam_flash])

    def sprite_kind(self, kind, height):
        base = self.sprites[kind]
        w, h = base.get_size()
        return pygame.transform.smoothscale(base, (int(w * height / h), height))

    def sprite_for(self, a, height):
        return self.sprite_kind(a.kind, height)

    @staticmethod
    def _approach(cur, target, step):
        if cur < target:
            return min(target, cur + step)
        if cur > target:
            return max(target, cur - step)
        return cur

    # -- ПОВОРОТ ОБЗОРА ------------------------------------------------------

    def pan(self, dt, mx):
        if self.state not in ("play", "poweroff") or self.camera_up or self.cam_anim > 0.05:
            return
        move = 0.0
        speed = PAN_SPEED * dt
        if mx < PAN_EDGE:
            move -= speed * (PAN_EDGE - mx) / PAN_EDGE
        elif mx > WIDTH - PAN_EDGE:
            move += speed * (mx - (WIDTH - PAN_EDGE)) / PAN_EDGE
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]:
            move -= speed
        if keys[pygame.K_RIGHT]:
            move += speed
        self.view_x = max(0.0, min(WORLD_WIDTH - WIDTH, self.view_x + move))

    # -- ОБНОВЛЕНИЕ ЛОГИКИ ---------------------------------------------------

    def update(self, dt):
        if self.cam_glitch_timer > 0:                 # «лаг камеры» после перемещения
            self.cam_glitch_timer = max(0.0, self.cam_glitch_timer - dt)
        if self.hour_glitch_timer > 0:                # «лаг» индикатора времени при смене часа
            self.hour_glitch_timer = max(0.0, self.hour_glitch_timer - dt)
        if self.state == "jumpscare":
            self.jumpscare_timer += dt
            if self.jumpscare_timer >= 2.0:          # 2 сек скримера → Game Over
                self.state = "lose"
            return
        if self.state == "nightintro":
            self.intro_timer += dt
            if self.intro_timer >= 2.6:              # заставка «Night N» → игра
                self.state = "play"
                self.play_loops()                    # гул вентилятора + эмбиент
                if self.phone_call_pending:          # первая ночь — звонит телефон
                    self.phone_call_pending = False
                    self.phone_ring_on = True
                    self.phone_ring_timer = 0.0
                    self.play_loop("phone_ring")
            return
        if self.state == "won_night":
            self.won_timer += dt
            if self.won_timer >= 4.5:                # показали 6 AM → в меню
                self.state = "menu"
            return
        if self.state == "poweroff":
            # Двери и вентиляция плавно открываются (питания нет — держать нечем)
            step = dt / 0.22
            self.left_door_anim = self._approach(self.left_door_anim, 0.0, step)
            self.right_door_anim = self._approach(self.right_door_anim, 0.0, step)
            self.vent_anim = self._approach(self.vent_anim, 0.0, step)
            self.poweroff_timer += dt
            if not self._poweroff_music_started and self.poweroff_timer >= 10.0:
                self._poweroff_music_started = True   # через 10 сек — жуткая музыка + глаза
                m = self.sounds.get("poweroff_music")
                if m:
                    m.play(loops=-1)
            if self.poweroff_timer >= 20.0:           # ещё через 10 сек — скример Тигра (красные глаза)
                m = self.sounds.get("poweroff_music")
                if m:
                    m.stop()
                tiger = next((a for a in self.animatronics if a.kind == "tiger"), self.animatronics[0])
                self.catcher = tiger
                self.jumpscare_sprite = self.sprite_kind("tiger_red", int(HEIGHT * 2.4))
                self.jumpscare_timer = 0.0
                self.state = "jumpscare"
                self.lose_reason = "Электричество кончилось!"
                self.play("scream")
            return
        if self.state != "play":
            return

        if self.phone_ring_on:                       # звонок сам смолкает, если не берут
            self.phone_ring_timer += dt
            if self.phone_ring_timer >= 30.0:
                self.stop_phone()

        self.laugh_timer += dt                       # жуткий смех в случайный момент (~раз в 2 мин)
        if self.laugh_timer >= self.laugh_next:
            self.laugh_timer = 0.0
            self.laugh_next = random.uniform(70.0, 150.0)
            self.play("laugh")

        step = dt / 0.22
        self.left_door_anim  = self._approach(self.left_door_anim,
                                              1.0 if self.left_door_closed else 0.0, step)
        self.right_door_anim = self._approach(self.right_door_anim,
                                              1.0 if self.right_door_closed else 0.0, step)
        self.cam_anim = self._approach(self.cam_anim,
                                       1.0 if self.camera_up else 0.0, dt / 0.25)
        self.vent_anim = self._approach(self.vent_anim,
                                        1.0 if self.vent_sealed else 0.0, step)

        # Мощный удар — РОВНО когда дверь/решётка коснулась пола (анимация дошла до конца)
        if self.left_door_closed and self.left_door_anim >= 0.98:
            if not self._left_slam:
                self.play("door_slam"); self._left_slam = True
        elif not self.left_door_closed:
            self._left_slam = False
        if self.right_door_closed and self.right_door_anim >= 0.98:
            if not self._right_slam:
                self.play("door_slam"); self._right_slam = True
        elif not self.right_door_closed:
            self._right_slam = False
        if self.vent_sealed and self.vent_anim >= 0.98:
            if not self._vent_slam:
                self.play("door_slam"); self._vent_slam = True
        elif not self.vent_sealed:
            self._vent_slam = False

        if not self.camera_up:
            self.cam_flash = False       # планшет закрыт — фонарь гаснет
        self.fan_angle += dt * 7.0

        drain = POWER_DRAIN_BASE + POWER_DRAIN_PER_DEVICE * self.active_devices()
        self.power -= drain * dt
        if self.power <= 0:
            self.power = 0
            # Всё отключается: двери открываются, свет/камеры/вент гаснут
            self.left_door_closed = self.right_door_closed = False
            self.left_light = self.right_light = self.camera_up = self.cam_flash = False
            self.vent_sealed = self.vent_light = False
            self.state = "poweroff"
            self.poweroff_timer = 0.0
            self._poweroff_music_started = False
            self.stop_loops()
            self.play("power")
            return

        self.time_accum += dt
        if self.time_accum >= SECONDS_PER_HOUR:
            self.time_accum = 0.0
            self.hour += 1
            self.hour_glitch_timer = 1.0          # индикатор времени «лагает» при смене часа
            if self.hour >= WIN_HOUR:
                if self.current_night >= MAX_NIGHT:
                    self.state = "victory"
                    self.saved_night = MAX_NIGHT       # после 5-й ночи «Продолжить» = Ночь 5
                else:
                    self.state = "won_night"
                    self.saved_night = self.current_night + 1
                    self.won_timer = 0.0
                self.save_progress()
                self.stop_loops()
                self.play("bell")          # звонок в 6 утра
                return

        prev_rooms = [a.room for a in self.animatronics]     # для детекта перемещения
        for a in self.animatronics:
            if a.side == "left":
                blocked = self.left_door_closed
            elif a.side == "right":
                blocked = self.right_door_closed
            else:                                    # vent
                blocked = self.vent_sealed
            caught = a.update(dt, blocked)
            if a.knock_now:                    # стучит в закрытую дверь (металл о металл)
                self.play("knock")
            if caught:
                self.state = "jumpscare"
                self.catcher = a
                self.jumpscare_timer = 0.0
                self.jumpscare_sprite = self.sprite_kind(a.kind, int(HEIGHT * 2.4))
                self.lose_reason = f"{a.name} добрался(лась) до тебя!"
                self.stop_loops()
                self.play("scream")            # СТРАШНЫЙ крик
                return

        # Если смотрю камеру и аниматроник вошёл/вышел из ТЕКУЩЕЙ комнаты — «лаг камеры» на 2 сек
        if self.camera_up and self.cam_anim > 0.6:
            viewed = CAMERAS[self.current_cam % len(CAMERAS)]["name"]
            for a, pr in zip(self.animatronics, prev_rooms):
                if a.room != pr and (pr == viewed or a.room == viewed):
                    self.cam_glitch_timer = 2.0
                    self.play("camera")        # звук помех/переключения камеры
                    break

    # -- ОТРИСОВКА ОФИСА -----------------------------------------------------

    def _draw_wall_details(self, vx):
        """Старая мрачная детализированная стена: панель, пятна, трещины, плесень, потёки."""
        sc = self.screen
        top, bot = 110, DESK_TOP
        h = bot - top
        STAIN, STAIN_D = (13, 12, 17), (9, 8, 12)
        MOLD = (15, 20, 15)
        CRACK = (7, 6, 10)
        DARK = (10, 9, 14)
        # тень у потолка
        pygame.draw.rect(sc, (8, 7, 11), (0, top, WIDTH, 34))
        # нижняя панель-вайнскот (темнее) + молдинг
        rail_y = top + int(h * 0.60)
        pygame.draw.rect(sc, (12, 11, 16), (0, rail_y, WIDTH, bot - rail_y))
        pygame.draw.line(sc, (34, 32, 42), (0, rail_y), (WIDTH, rail_y), 2)          # планка молдинга
        pygame.draw.line(sc, (5, 5, 8), (0, rail_y + 3), (WIDTH, rail_y + 3), 1)
        # процедурные детали по мировым координатам (панорамируются со стеной)
        strip = 150
        start = (int(vx) // strip) * strip
        for wx in range(start - strip, start + WIDTH + strip, strip):
            sx = wx - vx
            s = self._hash01(wx)
            if s > 0.30:                                                             # вертикальный потёк
                gx = sx + int(self._hash01(wx * 1.3) * strip)
                gy0 = top + int(self._hash01(wx * 0.7) * h * 0.4)
                gh = int(30 + self._hash01(wx * 2.1) * h * 0.5)
                pygame.draw.line(sc, STAIN, (gx, gy0), (gx + int((s - 0.5) * 8), min(bot, gy0 + gh)), 3)
            if s > 0.60:                                                             # водяное пятно с ободком
                ex = sx + int(self._hash01(wx * 3.1) * strip)
                ey = top + int(self._hash01(wx * 1.7) * h * 0.42)
                ew = 34 + int(self._hash01(wx * 0.5) * 54)
                pygame.draw.ellipse(sc, STAIN_D, (ex, ey, ew, int(ew * 0.6)))
                pygame.draw.ellipse(sc, STAIN, (ex + 3, ey + 2, ew - 6, int(ew * 0.6) - 4), 2)
            if 0.18 < s < 0.40:                                                      # трещина
                cx = sx + int(self._hash01(wx * 2.7) * strip)
                cy = top + int(self._hash01(wx * 1.1) * h * 0.3)
                pts = [(cx, cy)]
                for i in range(4):
                    cx += int((self._hash01(wx + i * 3) - 0.5) * 18)
                    cy += int(18 + self._hash01(wx * (i + 1)) * 22)
                    pts.append((cx, min(bot, cy)))
                pygame.draw.lines(sc, CRACK, False, pts, 1)
            if s < 0.22:                                                            # плесень/отслоившаяся краска
                px = sx + int(self._hash01(wx * 1.9) * strip)
                py = top + int(self._hash01(wx * 2.3) * h * 0.7)
                pw = 22 + int(self._hash01(wx) * 30)
                pygame.draw.ellipse(sc, MOLD, (px, py, pw, int(pw * 0.7)))
                pygame.draw.ellipse(sc, DARK, (px + 4, py + 3, pw - 8, int(pw * 0.7) - 6))
        # виньетка по краям и снизу — мрак
        vg = pygame.Surface((WIDTH, h), pygame.SRCALPHA)
        for i in range(70):
            a = int(90 * (1 - i / 70))
            pygame.draw.line(vg, (0, 0, 0, a), (i, 0), (i, h))               # левый край
            pygame.draw.line(vg, (0, 0, 0, a), (WIDTH - 1 - i, 0), (WIDTH - 1 - i, h))  # правый край
        sc.blit(vg, (0, top))

    def draw_office(self, mx):
        vx = int(self.view_x)
        self.screen.fill(BLACK)
        pygame.draw.rect(self.screen, CEIL, (0, 0, WIDTH, 110))
        pygame.draw.rect(self.screen, WALL, (0, 110, WIDTH, DESK_TOP - 110))
        self._draw_wall_details(vx)
        pygame.draw.rect(self.screen, (12, 11, 16), (0, DESK_TOP - 14, WIDTH, 14))

        self._draw_posters(vx)
        self._draw_vent(vx)
        self._draw_door("left", vx)
        self._draw_door("right", vx)
        self._draw_desk(vx)
        self._draw_office_buttons(vx)

        # Тусклый свет лампочки над центром офиса (накладываем поверх)
        gx = BULB_WX - vx
        self.screen.blit(self.glow, self.glow.get_rect(center=(gx, 330)),
                         special_flags=pygame.BLEND_RGB_ADD)
        self._draw_bulb(gx, 118)

    def _draw_vent(self, vx):
        """Вентиляция в центре офиса: фонарик проверяет, seal запечатывает."""
        v = VENT_RECT.move(-vx, 0)
        if v.right < -40 or v.left > WIDTH + 40:
            return
        STEEL, STEEL_D, STEEL_L = (70, 68, 74), (40, 38, 44), (112, 112, 122)
        RUST, RUST_D = (118, 64, 34), (74, 40, 20)
        # --- старая ржавая металлическая рама с фаской и винтами ---
        frame = v.inflate(20, 20)
        pygame.draw.rect(self.screen, STEEL_D, frame, border_radius=4)
        pygame.draw.rect(self.screen, STEEL, frame.inflate(-6, -6), border_radius=3)
        pygame.draw.rect(self.screen, STEEL_L, (frame.x + 3, frame.y + 3, frame.width - 6, 2))
        pygame.draw.rect(self.screen, STEEL_D, frame, 2, border_radius=4)
        for sx, sy in ((frame.left + 11, frame.top + 11), (frame.right - 11, frame.top + 11),
                       (frame.left + 11, frame.bottom - 11), (frame.right - 11, frame.bottom - 11)):
            pygame.draw.circle(self.screen, (150, 150, 160), (sx, sy), 4)
            pygame.draw.circle(self.screen, (24, 24, 28), (sx, sy), 4, 1)
            pygame.draw.line(self.screen, (24, 24, 28), (sx - 3, sy), (sx + 3, sy), 1)     # шлиц
            pygame.draw.circle(self.screen, RUST_D, (sx + 3, sy + 3), 2)
        for k in range(3):                                                                # ржавые потёки на раме
            rx = frame.left + 16 + int(self._hash01((frame.x + int(vx)) * 0.5 + k * 29) * (frame.width - 32))
            pygame.draw.line(self.screen, RUST if k % 2 else RUST_D,
                             (rx, frame.top + 6), (rx, frame.top + 12 + int(self._hash01(k * 7) * 14)), 2)
        # паутина в углу рамы
        for k in range(3):
            pygame.draw.line(self.screen, (120, 118, 108),
                             (frame.left + 4, frame.top + 4), (frame.left + 4 + k * 8, frame.top + 16), 1)
        # --- Нутро: при свете — детальный воздуховод, без света — просто чёрный проём ---
        sc = self.screen
        if not self.vent_light:
            pygame.draw.rect(sc, (0, 0, 0), v)
        else:
            duct, duct_d, duct_l, rib = (86, 84, 66), (54, 52, 40), (120, 118, 96), (44, 42, 32)
            far = v.inflate(-int(v.width * 0.5), -int(v.height * 0.5))   # шахта уходит вглубь (центр)
            nTL, nTR, nBL, nBR = v.topleft, v.topright, v.bottomleft, v.bottomright
            fTL, fTR, fBL, fBR = far.topleft, far.topright, far.bottomleft, far.bottomright

            def Lp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            pygame.draw.polygon(sc, duct,   [nTL, nTR, fTR, fTL])        # верхняя стенка
            pygame.draw.polygon(sc, duct_d, [nBL, nBR, fBR, fBL])       # нижняя стенка
            pygame.draw.polygon(sc, duct,   [nTL, nBL, fBL, fTL])       # левая стенка
            pygame.draw.polygon(sc, duct,   [nTR, nBR, fBR, fTR])       # правая стенка
            oldc = sc.get_clip(); sc.set_clip(v)
            for t in (0.24, 0.46, 0.66, 0.82):                          # рёбра-кольца сегментов
                pygame.draw.polygon(sc, rib, [Lp(nTL, fTL, t), Lp(nTR, fTR, t),
                                              Lp(nBR, fBR, t), Lp(nBL, fBL, t)], 2)
            for t in (0.24, 0.46, 0.66):                                # заклёпки на рёбрах
                pm = Lp(nTL, fTL, t)
                pygame.draw.circle(sc, duct_l, (int(pm[0] + 5), int(pm[1] + 1)), 1)
            for k in range(4):                                          # грязь/ржавые точки
                gx = v.left + 4 + int(self._hash01((v.x + int(vx)) * 0.6 + k * 23) * (v.width - 8))
                gy = v.top + 4 + int(self._hash01(k * 15 + 3) * (v.height - 8))
                pygame.draw.circle(sc, duct_d, (gx, gy), 2)
            pygame.draw.rect(sc, (4, 4, 7), far)                       # тёмный дальний конец
            pygame.draw.rect(sc, rib, far, 1)
            sc.set_clip(oldc)

        # При фонарике виден только КУСОЧЕК головы (как в окне двери)
        occupied = self.vent_light and any(a.side == "vent" and a.at_door for a in self.animatronics)
        if occupied:
            a = next(a for a in self.animatronics if a.side == "vent" and a.at_door)
            oldclip = self.screen.get_clip()
            self.screen.set_clip(v)
            big = self.sprite_kind(a.kind, int(v.width * 2.6))
            rect = big.get_rect()
            rect.centerx = v.centerx
            rect.top = (v.bottom - 4) - int(0.185 * big.get_height())   # центр головы у низа проёма
            self.screen.blit(big, rect)
            self.screen.set_clip(oldclip)

        # Опускающаяся ЖАЛЮЗИЙНАЯ решётка — просвечивает между планками,
        # поэтому при свете видно, стоит ли ещё кто-то за ней → когда можно открывать
        covered = int(self.vent_anim * v.height)
        if covered > 0:
            oldclip = self.screen.get_clip()
            self.screen.set_clip(pygame.Rect(v.left, v.top, v.width, covered))
            for xx in range(v.left + 12, v.right, 26):                                  # опорные стойки
                pygame.draw.line(self.screen, STEEL_D, (xx, v.top), (xx, v.top + covered), 3)
                pygame.draw.line(self.screen, STEEL_L, (xx - 1, v.top), (xx - 1, v.top + covered), 1)
            for yy in range(v.top + 3, v.top + covered, 12):                            # планки-жалюзи с просветом
                pygame.draw.rect(self.screen, STEEL, (v.left, yy, v.width, 6))
                pygame.draw.line(self.screen, STEEL_L, (v.left, yy), (v.right, yy), 1)
                pygame.draw.line(self.screen, STEEL_D, (v.left, yy + 5), (v.right, yy + 5), 2)
            for k in range(5):                                                          # ржавчина/грязь на планках
                rx = v.left + 6 + int(self._hash01((v.x + int(vx)) * 0.4 + k * 37) * (v.width - 12))
                ry = v.top + int(self._hash01(k * 13 + 2) * max(1, covered - 6))
                pygame.draw.circle(self.screen, RUST_D, (rx, ry), 2)
            for rx in (v.left + 3, v.right - 3):                                        # боковые кромки решётки
                pygame.draw.line(self.screen, STEEL_D, (rx, v.top), (rx, v.top + covered), 3)
            self.screen.set_clip(oldclip)
            pygame.draw.rect(self.screen, STEEL_D, (v.x, v.top + covered - 7, v.width, 7))  # нижняя кромка
            pygame.draw.rect(self.screen, STEEL_L, (v.x, v.top + covered - 7, v.width, 1))

    def _draw_pan_arrows(self, mx):
        """Стрелки-подсказки у краёв экрана: куда можно повернуться."""
        if self.view_x > 2:
            hot = mx < PAN_EDGE
            col = YELLOW if hot else (90, 90, 100)
            pygame.draw.polygon(self.screen, col, [(30, HEIGHT // 2),
                                                   (62, HEIGHT // 2 - 26),
                                                   (62, HEIGHT // 2 + 26)])
        if self.view_x < WORLD_WIDTH - WIDTH - 2:
            hot = mx > WIDTH - PAN_EDGE
            col = YELLOW if hot else (90, 90, 100)
            pygame.draw.polygon(self.screen, col, [(WIDTH - 30, HEIGHT // 2),
                                                   (WIDTH - 62, HEIGHT // 2 - 26),
                                                   (WIDTH - 62, HEIGHT // 2 + 26)])

    def _draw_posters(self, vx):
        for wx, kind in POSTERS:
            x = wx - vx
            if x < -140 or x > WIDTH + 20:      # не рисуем то, что за экраном
                continue
            self._draw_poster(x, 150, kind)

    def _draw_poster(self, x, y, kind):
        w, h = 120, 150
        pygame.draw.rect(self.screen, (30, 28, 36), (x - 5, y - 5, w + 10, h + 10))
        bg = {"elephant": (56, 60, 70), "tiger": (92, 66, 34), "hippo": (66, 54, 76),
              "party": (96, 46, 66), "star": (40, 62, 84)}.get(kind, (50, 50, 60))
        pygame.draw.rect(self.screen, bg, (x, y, w, h))
        cx = x + w // 2
        if kind in ANIMAL_NAMES:
            spr = self.sprite_kind(kind, h - 46)
            self.screen.blit(spr, spr.get_rect(center=(cx, y + h // 2 - 12)))
            self._text(self.font_tiny, ANIMAL_NAMES[kind], WHITE, cx, y + h - 16, center=True)
        elif kind == "party":
            for i, col in enumerate([RED, YELLOW, GREEN]):
                pygame.draw.circle(self.screen, col, (int(x + 28 + i * 32), y + 46), 16)
            self._text(self.font_tiny, "PARTY!", WHITE, cx, y + h - 30, center=True)
        elif kind == "star":
            self._draw_star(cx, y + 64, 34, YELLOW)
            self._text(self.font_tiny, "ЗВЕЗДА", WHITE, cx, y + h - 24, center=True)

    def _draw_star(self, cx, cy, r, color):
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            rad = r if i % 2 == 0 else r * 0.45
            pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
        pygame.draw.polygon(self.screen, color, pts)

    def _draw_hall(self, o, side, lit):
        """Детальный жуткий коридор в перспективе (виден, когда светишь фонарём)."""
        sc = self.screen
        fw, fh = int(o.width * 0.42), int(o.height * 0.5)
        bias = 0.30 if side == "left" else 0.70
        far = pygame.Rect(0, 0, fw, fh)
        far.center = (o.left + int(o.width * bias), o.centery - 6)

        ceil  = (58, 54, 44) if lit else (22, 22, 28)
        floor = (46, 40, 32) if lit else (16, 16, 22)
        wall  = (52, 50, 40) if lit else (20, 20, 26)
        wall2 = (44, 42, 34) if lit else (17, 17, 22)
        dark  = (26, 24, 18) if lit else (10, 10, 14)
        line  = (30, 28, 20) if lit else (12, 12, 16)
        grime = (22, 20, 14) if lit else (9, 9, 12)

        nTL, nTR, nBL, nBR = o.topleft, o.topright, o.bottomleft, o.bottomright
        fTL, fTR, fBL, fBR = far.topleft, far.topright, far.bottomleft, far.bottomright

        def L(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

        # плоскости коридора
        pygame.draw.polygon(sc, ceil,  [nTL, nTR, fTR, fTL])
        pygame.draw.polygon(sc, floor, [nBL, nBR, fBR, fBL])
        pygame.draw.polygon(sc, wall,  [nTL, nBL, fBL, fTL])          # ближняя (внутренняя) стена
        pygame.draw.polygon(sc, wall2, [nTR, nBR, fBR, fTR])          # дальняя (внешняя) стена

        oldclip = sc.get_clip()
        sc.set_clip(o)
        # --- ПОЛ: уходящие плитки + пятна/лужа ---
        for t in (0.22, 0.4, 0.56, 0.7, 0.82):
            pygame.draw.line(sc, line, L(nBL, fBL, t), L(nBR, fBR, t), 1)
        for xf in (0.33, 0.66):
            pygame.draw.line(sc, line, L(nBL, nBR, xf), L(fBL, fBR, xf), 1)
        pygame.draw.polygon(sc, grime, [L(nBL, fBL, 0.45), L(nBL, fBL, 0.62),
                                        L(L(nBL, nBR, 0.5), L(fBL, fBR, 0.5), 0.55)])   # тёмная лужа
        # --- ПОТОЛОК: балки ---
        for xf in (0.35, 0.65):
            pygame.draw.line(sc, line, L(nTL, nTR, xf), L(fTL, fTR, xf), 2)
        # --- СТЕНЫ: труба + панельные швы + грязь ---
        for (a1, a2, b1, b2) in ((nTL, nBL, fTL, fBL), (nTR, nBR, fTR, fBR)):   # обе стены
            pygame.draw.line(sc, dark, L(a1, a2, 0.34), L(b1, b2, 0.34), 2)      # горизонтальная труба
            for t in (0.3, 0.52, 0.7):                                          # вертикальные швы панелей
                pygame.draw.line(sc, line, L(a1, b1, t), L(a2, b2, t), 1)
            for k in range(3):                                                  # грязные пятна
                p = L(L(a1, a2, 0.3 + k * 0.2), L(b1, b2, 0.3 + k * 0.2), 0.25 + 0.2 * k)
                pygame.draw.circle(sc, grime, (int(p[0]), int(p[1])), 3)
        # --- ДАЛЬНИЙ ПРОЁМ: тёмная дверь в конце + иногда глаза ---
        pygame.draw.rect(sc, dark, far)
        inner = far.inflate(-far.width // 3, -far.height // 4)
        pygame.draw.rect(sc, (6, 6, 8), inner)                                  # тёмный дверной проём
        pygame.draw.rect(sc, line, inner, 1)
        # паутина в верхних углах проёма
        for cxw, dirn in ((o.left + 2, 1), (o.right - 2, -1)):
            for j in range(3):
                pygame.draw.line(sc, (70, 74, 60), (cxw, o.top + 2),
                                 (cxw + dirn * (7 + j * 7), o.top + 12 + j * 8), 1)
        sc.set_clip(oldclip)

    def _draw_door(self, side, vx):
        if side == "left":
            opening, window = LEFT_OPENING, LEFT_WINDOW
            light, anim, closed = self.left_light, self.left_door_anim, self.left_door_closed
        else:
            opening, window = RIGHT_OPENING, RIGHT_WINDOW
            light, anim, closed = self.right_light, self.right_door_anim, self.right_door_closed

        o = opening.move(-vx, 0)
        # Быстрый выход, если этот участок стены далеко за экраном
        if o.right < -40 or o.left > WIDTH + 200:
            return

        # Массивная рама проёма (тёмная, чуть заметна)
        pygame.draw.rect(self.screen, (26, 24, 30), o.inflate(30, 22), border_radius=6)
        # Проход: чёрный, пока не светишь; коридор виден только при включённом свете
        if light:
            self._draw_hall(o, side, True)
        else:
            pygame.draw.rect(self.screen, (0, 0, 0), o)

        # Аниматроник стоит в проёме — виден при включённом свете
        occupied = light and any(a.side == side and a.at_door for a in self.animatronics)
        if occupied:
            a = next(a for a in self.animatronics if a.side == side and a.at_door)
            spr = self.sprite_for(a, height=o.height - 24)
            self.screen.blit(spr, spr.get_rect(midbottom=(o.centerx, o.bottom - 4)))

        # Опускающаяся однотонная тёмная дверь — старая и жуткая (без полос)
        covered = int(anim * o.height)
        if covered > 0:
            GUN, GUN_D2, GUN_L = (28, 30, 34), (7, 7, 9), (46, 49, 55)
            GRIME, GRIME2 = (20, 21, 24), (14, 15, 18)
            RUST, RUST_D = (74, 42, 22), (48, 28, 14)
            wb = o.x + int(vx)                                    # мировая привязка (стабильно при повороте)
            door = pygame.Rect(o.x, o.y, o.width, covered)
            pygame.draw.rect(self.screen, GUN, door)             # однотонное полотно
            oldclip = self.screen.get_clip()
            self.screen.set_clip(door)
            # грязные тёмные кляксы (пятна, не полосы)
            for k in range(8):
                bx = o.x + 10 + int(self._hash01(wb * 0.31 + k * 13) * (o.width - 20))
                by = o.y + 8 + int(self._hash01(wb * 0.17 + k * 29) * max(1, covered - 16))
                rw = 6 + int(self._hash01(k * 7 + 1) * 14); rh = 4 + int(self._hash01(k * 5 + 2) * 9)
                pygame.draw.ellipse(self.screen, GRIME if k % 2 else GRIME2, (bx, by, rw, rh))
            # ржаво-бурые пятна
            for k in range(5):
                bx = o.x + 12 + int(self._hash01(wb * 0.23 + k * 41) * (o.width - 24))
                by = o.y + 10 + int(self._hash01(wb * 0.13 + k * 19) * max(1, covered - 18))
                rw = 8 + int(self._hash01(k * 3 + 4) * 12)
                pygame.draw.ellipse(self.screen, RUST_D, (bx, by, rw, int(rw * 0.7)))
                pygame.draw.ellipse(self.screen, RUST, (bx + 2, by + 1, max(3, rw - 5), max(2, int(rw * 0.7) - 4)))
            # царапины когтями (борозды)
            for gx0 in (o.x + int(o.width * 0.3), o.x + int(o.width * 0.66)):
                gy0 = o.y + 18 + int(self._hash01(gx0) * max(1, covered - 96))
                for i in range(3):
                    ox = gx0 + i * 7
                    pygame.draw.line(self.screen, (8, 8, 10), (ox + 1, gy0), (ox + 13, gy0 + 72), 2)
                    pygame.draw.line(self.screen, GUN_L, (ox, gy0), (ox + 12, gy0 + 72), 1)
            # вмятины
            for k in range(3):
                dx = o.x + 14 + int(self._hash01(wb * 0.2 + k * 31 + 9) * (o.width - 30))
                dy = o.y + 12 + int(self._hash01(k * 19 + 5) * max(1, covered - 24))
                pygame.draw.arc(self.screen, GRIME2, (dx, dy, 22, 14), 0.2, 2.8, 2)
                pygame.draw.arc(self.screen, GUN_L, (dx, dy + 1, 22, 14), 3.4, 5.6, 1)
            # паутина по верхним углам
            for cxw, dirn in ((o.x + 3, 1), (o.right - 3, -1)):
                for j in range(4):
                    pygame.draw.line(self.screen, (108, 106, 96),
                                     (cxw, o.y + 3), (cxw + dirn * (6 + j * 6), o.y + 11 + j * 7), 1)
            pygame.draw.rect(self.screen, GRIME2, door, 3)       # тёмная виньетка по краю
            self.screen.set_clip(oldclip)
            # нижняя кромка
            pygame.draw.rect(self.screen, GUN_D2, (o.x, o.y + covered - 11, o.width, 11))
            pygame.draw.rect(self.screen, GUN_L, (o.x, o.y + covered - 11, o.width, 1))
            pygame.draw.rect(self.screen, (6, 6, 8), (o.x, o.y + covered - 3, o.width, 3))
            if covered > o.height * 0.5:
                self._draw_caution_tape(o, o.y + int(covered * 0.5))

        # --- ОКОШКО рядом с дверью: старое мутное прозрачное стекло ---
        w = window.move(-vx, 0)
        sc = self.screen
        seed = w.x + int(vx)                          # мировая привязка грязи (стабильно при повороте)
        # рама: старый металл с фаской, винтами и ржавчиной
        fr = w.inflate(18, 18)
        pygame.draw.rect(sc, (24, 24, 28), fr, border_radius=5)
        pygame.draw.rect(sc, (52, 52, 58), fr.inflate(-5, -5), border_radius=4)
        pygame.draw.rect(sc, (72, 72, 78), (fr.x + 3, fr.y + 3, fr.width - 6, 2))     # блик сверху
        pygame.draw.rect(sc, (12, 12, 16), fr, 2, border_radius=5)
        for sx, sy in ((fr.left + 9, fr.top + 9), (fr.right - 9, fr.top + 9),
                       (fr.left + 9, fr.bottom - 9), (fr.right - 9, fr.bottom - 9)):
            pygame.draw.circle(sc, (120, 120, 128), (sx, sy), 3)
            pygame.draw.circle(sc, (18, 18, 22), (sx, sy), 3, 1)
            pygame.draw.circle(sc, (96, 54, 28), (sx + 2, sy + 2), 1)                 # ржавчина
        # базовое стекло (при свете светлее — видно сквозь; без света — мутная темень)
        pygame.draw.rect(sc, (150, 158, 122) if light else (20, 24, 32), w)
        # голова аниматроника ЗА стеклом (видно при свете)
        if occupied:
            oldclip = sc.get_clip(); sc.set_clip(w)
            big = self.sprite_kind(a.kind, int(w.width * 3.2))
            rect = big.get_rect(); rect.centerx = w.centerx
            rect.top = (w.bottom - 8) - int(0.185 * big.get_height())
            sc.blit(big, rect); sc.set_clip(oldclip)
        # грязное старое стекло поверх (полупрозрачно — сквозь него всё равно видно)
        gw, gh = w.width, w.height
        gl = pygame.Surface((gw, gh), pygame.SRCALPHA)
        for cx0, cy0 in ((0, 0), (gw, 0), (0, gh), (gw, gh)):                         # грязь/пыль по углам
            pygame.draw.circle(gl, (38, 42, 36, 90), (cx0, cy0), gw // 2)
        for k in range(4):                                                           # вертикальные разводы/потёки
            sx = int(self._hash01(seed + k * 13) * gw)
            pygame.draw.line(gl, (60, 66, 56, 46), (sx, 3), (sx + int((self._hash01(k) - 0.5) * 8), gh - 3), 3)
        pygame.draw.ellipse(gl, (70, 76, 66, 50), (int(gw * 0.48), int(gh * 0.34),   # смаз/отпечаток руки
                                                   int(gw * 0.34), int(gh * 0.42)))
        pygame.draw.polygon(gl, (225, 232, 236, 26), [(0, int(gh * 0.22)), (int(gw * 0.42), 0),
                                                      (int(gw * 0.64), 0), (0, int(gh * 0.52))])  # блик-отражение
        pygame.draw.lines(gl, (205, 208, 208, 95), False,                            # трещина
                          [(int(gw * 0.2), int(gh * 0.14)), (int(gw * 0.35), int(gh * 0.42)),
                           (int(gw * 0.28), int(gh * 0.6)), (int(gw * 0.46), int(gh * 0.86))], 1)
        sc.blit(gl, w.topleft)
        # переплёт (крестовина) + внутренний кант стекла
        pygame.draw.line(sc, (20, 20, 26), (w.centerx, w.top), (w.centerx, w.bottom), 4)
        pygame.draw.line(sc, (20, 20, 26), (w.left, w.centery), (w.right, w.centery), 4)
        pygame.draw.line(sc, (64, 64, 70), (w.centerx - 2, w.top), (w.centerx - 2, w.bottom), 1)
        pygame.draw.line(sc, (64, 64, 70), (w.left, w.centery - 2), (w.right, w.centery - 2), 1)
        pygame.draw.rect(sc, (12, 12, 16), w, 2)

    def _draw_caution_tape(self, o, cy):
        """Старая выцветшая предупреждающая полоса, покрашенная прямо на металле."""
        band = pygame.Rect(o.x, cy - 20, o.width, 40)
        pygame.draw.rect(self.screen, (176, 146, 34), band)                 # выцветший жёлтый
        old = self.screen.get_clip()
        self.screen.set_clip(band)
        for sx in range(band.left - 50, band.right + 10, 30):               # чёрные диагонали
            pygame.draw.polygon(self.screen, (30, 28, 24),
                                [(sx, band.bottom), (sx + 14, band.bottom),
                                 (sx + 54, band.top), (sx + 40, band.top)])
        for k in range(10):                                                 # сколы краски
            cx = band.left + int(self._hash01(o.left * 0.5 + k * 41) * band.width)
            cyy = band.top + int(self._hash01(k * 23 + 7) * band.height)
            pygame.draw.circle(self.screen, (74, 62, 46), (cx, cyy), 2 + int(self._hash01(k * 5) * 4))
        for k in range(4):                                                  # ржавые потёки
            sx = band.left + int(self._hash01(k * 17 + 1) * band.width)
            pygame.draw.line(self.screen, (112, 60, 30), (sx, band.top), (sx + 6, band.bottom), 2)
        self.screen.set_clip(old)
        pygame.draw.rect(self.screen, (20, 18, 16), band, 2)
        # потёртая надпись DANGER (трафаретом по металлу)
        self._text(self.font_small, "DANGER", (26, 24, 20), band.centerx + 1, band.centery + 1, center=True)
        self._text(self.font_small, "DANGER", (214, 184, 64), band.centerx, band.centery, center=True)

    def _glow_button(self, rect, color, text, active):
        """Светящаяся кнопка: горит всегда, а когда включена — ярче."""
        gl = self.glow_red if color == RED else self.glow_yellow
        pos = gl.get_rect(center=rect.center)
        self.screen.blit(gl, pos, special_flags=pygame.BLEND_RGB_ADD)
        if active:
            self.screen.blit(gl, pos, special_flags=pygame.BLEND_RGB_ADD)  # ярче когда включено
        # Тело кнопки
        body = color if active else tuple(int(c * 0.45) for c in color)
        pygame.draw.rect(self.screen, body, rect, border_radius=10)
        pygame.draw.rect(self.screen, color, rect, 3, border_radius=10)
        tcol = (25, 20, 15) if active else (245, 245, 245)
        self._text(self.font_small, text, tcol, rect.centerx, rect.centery, center=True)

    def _fnaf_button(self, rect, red, label, active):
        """Глянцевая кнопка в стиле FNAF: красная (DOOR/SEAL) или серо-белая (LIGHT/VENT)."""
        base = (196, 40, 36) if red else (198, 200, 206)
        btn_h = max(16, rect.height - 15)
        btn = pygame.Rect(rect.x, rect.y, rect.width, btn_h)
        gl = self.glow_red if red else self.glow_yellow
        if active:                                   # горит, когда включена
            self.screen.blit(gl, gl.get_rect(center=btn.center), special_flags=pygame.BLEND_RGB_ADD)
        if active:
            top_c = tuple(min(255, int(c * 1.1) + 44) for c in base)
            bot_c = tuple(int(c * 0.42) for c in base)
        else:
            top_c = tuple(int(c * 0.5) for c in base)
            bot_c = tuple(int(c * 0.22) for c in base)
        for i in range(btn_h):                       # глянцевый вертикальный градиент
            t = i / max(1, btn_h - 1)
            c = tuple(int(top_c[k] * (1 - t) + bot_c[k] * t) for k in range(3))
            pygame.draw.line(self.screen, c, (btn.left, btn.top + i), (btn.right, btn.top + i))
        sheen = pygame.Surface((btn.width, max(3, btn_h // 3)), pygame.SRCALPHA)
        sheen.fill((255, 255, 255, 45))              # блик-отражение сверху
        self.screen.blit(sheen, (btn.left, btn.top + 2))
        pygame.draw.rect(self.screen, (8, 8, 10), btn, 2)                                  # тёмный кант
        pygame.draw.rect(self.screen, (235, 235, 240) if active else (70, 70, 76), btn, 1)
        self._text(self.font_tiny, label, (150, 162, 116), rect.centerx, rect.bottom - 7, center=True)

    def _draw_office_buttons(self, vx):
        groups = [
            ((BTN_LEFT_DOOR,   self.left_door_closed,  True,  "DOOR"),
             (BTN_LEFT_LIGHT,  self.left_light,        False, "LIGHT")),
            ((BTN_RIGHT_DOOR,  self.right_door_closed, True,  "DOOR"),
             (BTN_RIGHT_LIGHT, self.right_light,       False, "LIGHT")),
            ((VENT_BTN_SEAL,   self.vent_sealed,       True,  "SEAL"),
             (VENT_BTN_LIGHT,  self.vent_light,        False, "VENT")),
        ]
        for top, bot in groups:
            r_top = top[0].move(-vx, 0); r_bot = bot[0].move(-vx, 0)
            if r_top.right < -30 or r_top.left > WIDTH + 30:
                continue
            frame = r_top.union(r_bot).inflate(24, 24)       # тёмная панель-рамка
            pygame.draw.rect(self.screen, (14, 14, 16), frame, border_radius=8)
            pygame.draw.rect(self.screen, (46, 46, 50), frame, 2, border_radius=8)
            pygame.draw.line(self.screen, (70, 70, 76),
                             (frame.left + 2, frame.top + 2), (frame.right - 2, frame.top + 2), 1)
            for wrect, active, red, label in (top, bot):
                self._fnaf_button(wrect.move(-vx, 0), red, label, active)

    @staticmethod
    def _hash01(n):
        """Детерминированный псевдослучай [0,1) по целому (стабилен при повороте)."""
        return (math.sin(n * 12.9898) * 43758.5453) % 1.0

    def _floor_crack(self, x, y, tile, seed):
        px, py = x + tile * 0.15, y + tile * (0.1 + 0.7 * self._hash01(seed + 5))
        pts = [(px, py)]
        for i in range(4):
            px += tile * (0.14 + 0.12 * self._hash01(seed + i * 3))
            py += tile * (self._hash01(seed + i * 7) - 0.5) * 0.4
            pts.append((px, min(y + tile - 2, max(y + 2, py))))
        pygame.draw.lines(self.screen, (12, 10, 10), False, pts, 2)
        pygame.draw.lines(self.screen, (78, 76, 74), False,
                          [(p[0] + 1, p[1] - 1) for p in pts], 1)   # светлый край скола

    def _draw_floor(self, vx):
        """Старый жуткий кафель: износ, грязь, трещины и пятна; едет с обзором."""
        tile = 64
        base_col = int(vx) // tile          # с какой плитки мира начинаем
        offset = int(vx) % tile
        rows = (HEIGHT - DESK_TOP) // tile + 2
        cols = WIDTH // tile + 2
        for row in range(rows):
            depth = 1.0 - 0.16 * (rows - 1 - row) / max(1, rows - 1)   # дальние ряды темнее
            for col in range(-1, cols):
                x = col * tile - offset
                y = DESK_TOP + row * tile
                wcol = base_col + col
                seed = wcol * 131 + row * 17
                r1 = self._hash01(seed)
                light = (wcol + row) % 2
                base = (58, 56, 55) if light else (34, 32, 46)
                dv = int((r1 - 0.5) * 18)                              # износ: вариация яркости
                c = tuple(max(0, min(255, int((ch + dv) * depth))) for ch in base)
                pygame.draw.rect(self.screen, c, (x, y, tile, tile))

                # крапинки-грязь
                grime = tuple(int(ch * 0.55) for ch in c)
                for k in range(3):
                    gx = x + int(self._hash01(seed + k * 11) * (tile - 8)) + 4
                    gy = y + int(self._hash01(seed + k * 13) * (tile - 8)) + 4
                    pygame.draw.circle(self.screen, grime, (gx, gy), 1 + (k == 0))
                # затёртая грязь в одном углу
                corner = [(x, y), (x + tile, y), (x, y + tile), (x + tile, y + tile)][int(r1 * 4) % 4]
                pygame.draw.circle(self.screen, grime, corner, 10)
                pygame.draw.circle(self.screen, tuple(int(ch * 0.75) for ch in c), corner, 6)
                # блик на светлой плитке (керамический глянец)
                if light and r1 > 0.55:
                    pygame.draw.line(self.screen, tuple(min(255, ch + 24) for ch in c),
                                     (x + 8, y + 11), (x + 28, y + 11), 2)
                # трещина
                if 0.70 < r1 < 0.85:
                    self._floor_crack(x, y, tile, seed)
                # скол угла
                elif 0.60 < r1 < 0.64:
                    pygame.draw.polygon(self.screen, grime,
                                        [(x + tile, y), (x + tile - 13, y), (x + tile, y + 13)])
                # тёмное ржаво-бурое пятно (жутко)
                if r1 > 0.9:
                    r2 = self._hash01(seed + 7)
                    sx = x + int(self._hash01(seed + 2) * tile * 0.5) + 6
                    sy = y + int(self._hash01(seed + 4) * tile * 0.5) + 6
                    stain = (50, 24, 18) if r2 > 0.5 else (26, 22, 18)
                    pygame.draw.ellipse(self.screen, stain,
                                        (sx, sy, 16 + int(r2 * 20), 11 + int(r2 * 12)))
                    pygame.draw.ellipse(self.screen, tuple(int(s * 0.7) for s in stain),
                                        (sx + 3, sy + 2, 10 + int(r2 * 12), 7 + int(r2 * 8)))

                # шов-грот с фаской: тёмная линия + тонкий блик сверху/слева
                pygame.draw.rect(self.screen, FLOOR_LINE, (x, y, tile, tile), 2)
                bevel = tuple(min(255, ch + 14) for ch in c)
                pygame.draw.line(self.screen, bevel, (x + 2, y + 2), (x + tile - 2, y + 2), 1)
                pygame.draw.line(self.screen, bevel, (x + 2, y + 2), (x + 2, y + tile - 2), 1)
        # стык стены и пола + грязный плинтус
        pygame.draw.rect(self.screen, (24, 20, 16), (0, DESK_TOP - 2, WIDTH, 5))
        pygame.draw.rect(self.screen, (10, 8, 7), (0, DESK_TOP + 3, WIDTH, 2))

    def _draw_desk(self, vx):
        self._draw_floor(vx)

        # --- Старый потёртый деревянный стол (в координатах мира) ---
        dl = int(DESK_X_LEFT - vx)
        dw = DESK_X_RIGHT - DESK_X_LEFT
        WOOD, WOOD_D, WOOD_L = (44, 32, 22), (28, 20, 13), (66, 48, 33)
        front_top = DESK_SURF_Y + 20
        pygame.draw.rect(self.screen, WOOD, (dl, front_top, dw, HEIGHT - front_top))
        # древесная текстура (стабильна в мировых координатах, панорамируется со столом)
        for wx in range(DESK_X_LEFT, DESK_X_RIGHT, 22):
            sx = int(wx - vx)
            if sx < -4 or sx > WIDTH + 4:
                continue
            shade = WOOD_L if (wx // 22) % 3 == 0 else WOOD_D
            wob = int(3 * math.sin(wx * 0.13))
            pygame.draw.line(self.screen, shade, (sx + wob, front_top + 3), (sx - wob, HEIGHT), 1)
        # тёмные пятна/потёки
        for wx, dy, rw, rh in ((DESK_X_LEFT + 90, 60, 46, 26), (DESK_X_LEFT + 430, 120, 60, 30),
                               (DESK_X_LEFT + 300, 30, 30, 18)):
            sx = int(wx - vx)
            if -60 < sx < WIDTH + 60:
                pygame.draw.ellipse(self.screen, WOOD_D, (sx, front_top + dy, rw, rh))
        # --- Компоновка фасада: тумба-дверца | 2 ящика | ниша-полка + ящик ---
        top = front_top + 14
        boty = HEIGHT - 8
        il = DESK_X_LEFT + 40; ir = DESK_X_RIGHT - 40
        total = ir - il; gap = 10
        w1 = int(total * 0.34); w2 = int(total * 0.30); w3 = total - w1 - w2 - 2 * gap
        KN, KN_D = (150, 132, 96), (60, 48, 30)

        def rec(wx0, wy0, ww, wh):
            r = pygame.Rect(int(wx0 - vx), int(wy0), int(ww), int(wh))
            pygame.draw.rect(self.screen, WOOD_D, r, border_radius=4)
            pygame.draw.rect(self.screen, (78, 58, 40), r, 1, border_radius=4)
            pygame.draw.line(self.screen, (16, 11, 8), (r.left + 2, r.bottom - 2), (r.right - 2, r.bottom - 2), 2)
            return r

        def knob(kx, ky):
            pygame.draw.circle(self.screen, KN, (kx, ky), 6)
            pygame.draw.circle(self.screen, KN_D, (kx, ky), 6, 1)
            pygame.draw.circle(self.screen, (202, 182, 132), (kx - 2, ky - 2), 2)

        # 1) высокая тумба-дверца
        r1 = rec(il, top, w1, boty - top)
        for hy in (r1.top + 20, r1.bottom - 20):                       # петли слева
            pygame.draw.rect(self.screen, (54, 50, 44), (r1.left + 3, hy - 5, 7, 10))
        knob(r1.right - 12, r1.centery)                                # ручка справа
        pygame.draw.circle(self.screen, (10, 8, 6), (r1.right - 12, r1.centery + 15), 3)   # замочная скважина
        pygame.draw.line(self.screen, (10, 8, 6), (r1.right - 12, r1.centery + 15), (r1.right - 12, r1.centery + 20), 2)

        # 2) два ящика в стопке
        x2 = il + w1 + gap
        dh = (boty - top - gap) / 2
        r2a = rec(x2, top, w2, dh); r2b = rec(x2, top + dh + gap, w2, dh)
        knob(r2a.centerx, r2a.centery); knob(r2b.centerx, r2b.centery)

        # 3) открытая ниша-полка + ящик снизу
        x3 = x2 + w2 + gap
        nh = (boty - top) * 0.56
        rniche = pygame.Rect(int(x3 - vx), int(top), int(w3), int(nh))
        pygame.draw.rect(self.screen, (12, 9, 7), rniche)              # тёмная ниша
        pygame.draw.rect(self.screen, (16, 11, 8), rniche, 2)
        shelf_y = rniche.top + int(nh * 0.5)
        pygame.draw.line(self.screen, (52, 40, 26), (rniche.left + 2, shelf_y), (rniche.right - 2, shelf_y), 3)  # полка
        pygame.draw.rect(self.screen, (42, 36, 28), (rniche.left + 10, shelf_y - 18, 12, 18))     # банка
        pygame.draw.rect(self.screen, (34, 30, 24), (rniche.left + 30, shelf_y - 14, 16, 14))     # коробка
        pygame.draw.rect(self.screen, (40, 34, 26), (rniche.right - 24, rniche.bottom - 16, 10, 14))
        r3 = rec(x3, top + nh + gap, w3, boty - (top + nh + gap))      # ящик снизу
        knob(r3.centerx, r3.centery)
        # царапины «когтями»
        cmx = int((DESK_X_LEFT + 250) - vx)
        if -40 < cmx < WIDTH + 40:
            for i in range(4):
                ox = cmx + i * 12
                pygame.draw.line(self.screen, (16, 11, 8), (ox + 1, front_top + 34), (ox + 20, front_top + 150), 3)
                pygame.draw.line(self.screen, (96, 74, 54), (ox, front_top + 34), (ox + 19, front_top + 150), 1)
        # ржавые металлические уголки стойки
        for cxb in (dl, dl + dw - 10):
            pygame.draw.rect(self.screen, (70, 66, 60), (cxb, front_top - 2, 10, 34))
            pygame.draw.circle(self.screen, (110, 62, 34), (cxb + 5, front_top + 8), 2)
            pygame.draw.circle(self.screen, (110, 62, 34), (cxb + 5, front_top + 24), 2)
        # столешница (потёртая кромка)
        pygame.draw.rect(self.screen, DESK_COL, (dl - 10, DESK_SURF_Y, dw + 20, 24), border_radius=5)
        pygame.draw.rect(self.screen, (60, 46, 35), (dl - 10, DESK_SURF_Y, dw + 20, 7), border_radius=5)
        pygame.draw.line(self.screen, (24, 18, 13), (dl - 8, DESK_SURF_Y + 22),
                         (dl + dw + 8, DESK_SURF_Y + 22), 2)
        for wx in range(DESK_X_LEFT + 30, DESK_X_RIGHT, 70):     # грязь/пыль на кромке
            sx = int(wx - vx)
            if -20 < sx < WIDTH + 20:
                pygame.draw.circle(self.screen, (30, 24, 18), (sx, DESK_SURF_Y + 14), 4)

        # Предметы стоят на столешнице (их низ — на уровне DESK_SURF_Y)
        self._draw_fan(FAN_WX - vx, DESK_SURF_Y)
        self._draw_phone(PHONE_WX - vx, DESK_SURF_Y)
        self._draw_desk_tv(vx)
        self._draw_mug(MUG_WX - vx, DESK_SURF_Y)
        self._draw_trash(vx)                       # стаканчики/банки на полу

    def _build_fan_blades(self):
        """Один раз рисуем 5 истёртых грязных лопастей — потом просто вращаем поверхность."""
        BR = 50
        s = pygame.Surface((BR * 2, BR * 2), pygame.SRCALPHA)
        c = BR
        rng = random.Random(11)
        for i in range(5):
            a = i * (2 * math.pi / 5)
            ca, sa = math.cos(a), math.sin(a)
            px, py = -sa, ca                                    # перпендикуляр (наклон лопасти)
            rin, rout, w = 11, BR - 4, 16
            pts = [
                (c + ca * rin - px * w * 0.35, c + sa * rin - py * w * 0.35),
                (c + ca * rin + px * w * 0.45, c + sa * rin + py * w * 0.45),
                (c + ca * rout + px * w * 0.95, c + sa * rout + py * w * 0.95),   # широкий наклонный конец
                (c + ca * rout - px * w * 0.15, c + sa * rout - py * w * 0.15),
            ]
            pygame.draw.polygon(s, (126, 126, 136, 255), pts)   # тусклый металл
            pygame.draw.polygon(s, (52, 52, 60, 255), pts, 2)   # тёмный кант
            # грязь/тень на внутренней половине лопасти
            gpts = [(c + ca * rin, c + sa * rin),
                    (c + ca * rin + px * w * 0.45, c + sa * rin + py * w * 0.45),
                    (c + ca * (rout - 6) + px * w * 0.9, c + sa * (rout - 6) + py * w * 0.9)]
            pygame.draw.polygon(s, (78, 74, 68, 130), gpts)
            # пятна ржавчины на лопасти
            for _ in range(3):
                tt = rng.uniform(0.4, 0.95)
                off = rng.uniform(-0.4, 0.7)
                rx = c + ca * (rin + (rout - rin) * tt) + px * w * off
                ry = c + sa * (rin + (rout - rin) * tt) + py * w * off
                pygame.draw.circle(s, (108, 60, 32, 150), (int(rx), int(ry)), rng.randint(2, 4))
        pygame.draw.circle(s, (74, 70, 66, 255), (c, c), 13)    # ступица
        pygame.draw.circle(s, (40, 38, 36, 255), (c, c), 13, 2)
        return s

    def _draw_fan(self, cx, base):
        if cx < -70 or cx > WIDTH + 70:
            return
        cx = int(cx)
        R = 54
        cy = base - 80 + int(math.sin(self.fan_angle * 0.5) * 1.5)   # лёгкое дрожание старого мотора
        RUST, RUST_D = (118, 64, 36), (84, 42, 22)
        METAL, METAL_D = (84, 84, 94), (42, 42, 50)

        # --- паутина в верхнем углу решётки ---
        web = (150, 148, 138)
        wx, wy = cx - R + 6, cy - R + 8
        for k in range(4):
            pygame.draw.line(self.screen, web, (cx, cy - R), (wx - k * 5, wy + k * 7), 1)
        for k in range(1, 4):
            pygame.draw.line(self.screen, web, (cx - k * 7, cy - R + 2),
                             (wx + 2, wy + k * 9), 1)

        # --- основание и ржавая гнутая стойка ---
        pygame.draw.ellipse(self.screen, METAL_D, (cx - 34, base - 9, 68, 18))
        pygame.draw.ellipse(self.screen, (24, 24, 30), (cx - 34, base - 9, 68, 18), 2)
        pygame.draw.ellipse(self.screen, RUST_D, (cx - 18, base - 4, 22, 7))     # ржавый подтёк на ноге
        pygame.draw.rect(self.screen, METAL, (cx - 7, cy + R - 20, 14, base - (cy + R - 20)))
        pygame.draw.rect(self.screen, METAL_D, (cx - 7, cy + R - 20, 4, base - (cy + R - 20)))
        pygame.draw.line(self.screen, RUST, (cx + 2, cy + R - 10), (cx + 2, base - 6), 2)  # ржавая полоса

        # --- корпус мотора за лопастями ---
        pygame.draw.circle(self.screen, (58, 56, 60), (cx, cy), R - 8)
        pygame.draw.circle(self.screen, (34, 32, 36), (cx, cy), R - 8, 3)
        pygame.draw.arc(self.screen, RUST, (cx - R + 8, cy - R + 8, 2 * (R - 8), 2 * (R - 8)),
                        0.6, 2.2, 3)                                # ржавый потёк по корпусу
        for sa_ in (0.7, 2.4, 4.0, 5.4):                            # болты корпуса
            bx, by = cx + math.cos(sa_) * (R - 16), cy + math.sin(sa_) * (R - 16)
            pygame.draw.circle(self.screen, (150, 146, 140), (int(bx), int(by)), 3)
            pygame.draw.circle(self.screen, (30, 28, 30), (int(bx), int(by)), 3, 1)

        # --- лопасти: смаз движения (призраки) + основные ---
        deg = -math.degrees(self.fan_angle)
        for gd, al in ((10, 55), (-8, 55)):
            ghost = pygame.transform.rotozoom(self.fan_blades, deg + gd, 1.0)
            ghost.fill((255, 255, 255, al), special_flags=pygame.BLEND_RGBA_MULT)  # множим альфу (без чёрного квадрата)
            self.screen.blit(ghost, ghost.get_rect(center=(cx, cy)))
        rot = pygame.transform.rotozoom(self.fan_blades, deg, 1.0)
        self.screen.blit(rot, rot.get_rect(center=(cx, cy)))
        # колпачок ступицы
        pygame.draw.circle(self.screen, (96, 94, 100), (cx, cy), 9)
        pygame.draw.circle(self.screen, (150, 148, 152), (cx - 2, cy - 2), 3)
        pygame.draw.circle(self.screen, (28, 26, 30), (cx, cy), 9, 2)

        # --- защитная решётка спереди: спицы + кольца ---
        for i in range(10):
            a = i * (math.pi / 5)
            if i == 3:                                              # одна гнутая/сломанная спица
                mid = (cx + math.cos(a) * R * 0.55 + 4, cy + math.sin(a) * R * 0.55 + 3)
                pygame.draw.line(self.screen, METAL_D, (cx, cy), mid, 2)
                pygame.draw.line(self.screen, METAL_D, mid,
                                 (cx + math.cos(a + 0.2) * R, cy + math.sin(a + 0.2) * R), 2)
                continue
            pygame.draw.line(self.screen, (66, 66, 74), (cx, cy),
                             (cx + math.cos(a) * R, cy + math.sin(a) * R), 2)
        for rr in (R, int(R * 0.74), int(R * 0.48), int(R * 0.24)):
            pygame.draw.circle(self.screen, (72, 72, 80), (cx, cy), rr, 2)
        pygame.draw.circle(self.screen, (26, 24, 28), (cx, cy), R, 3)         # тёмный обод
        pygame.draw.arc(self.screen, RUST, (cx - R, cy - R, 2 * R, 2 * R), 3.4, 5.0, 3)  # ржавчина на ободе
        pygame.draw.arc(self.screen, RUST_D, (cx - R, cy - R, 2 * R, 2 * R), 1.2, 1.9, 2)

    def _draw_phone(self, x, base):
        if x < -150 or x > WIDTH + 30:
            return
        x = int(x)
        SHELL, SHELL_D, SHELL_L = (96, 90, 80), (58, 54, 47), (120, 114, 102)
        DARK = (26, 24, 22)
        pygame.draw.ellipse(self.screen, (16, 12, 10), (x - 8, base - 7, 140, 13))     # тень
        # --- корпус (основание) ---
        body = pygame.Rect(x, base - 30, 122, 30)
        pygame.draw.rect(self.screen, SHELL, body, border_radius=8)
        pygame.draw.rect(self.screen, SHELL_D, (x, base - 12, 122, 12),
                         border_bottom_left_radius=8, border_bottom_right_radius=8)      # тень низа
        pygame.draw.rect(self.screen, SHELL_L, (x + 3, base - 28, 116, 3), border_radius=2)  # блик сверху
        pygame.draw.rect(self.screen, SHELL_D, body, 2, border_radius=8)
        pygame.draw.ellipse(self.screen, (72, 66, 56), (x + 20, base - 20, 24, 12))     # потёртость
        pygame.draw.line(self.screen, SHELL_D, (x + 70, base - 26), (x + 78, base - 6), 1)  # трещинка
        # клавиатура 3x3
        for r in range(3):
            for c in range(3):
                bx = x + 16 + c * 16; by = base - 24 + r * 7
                pygame.draw.rect(self.screen, (46, 44, 40), (bx, by, 12, 5), border_radius=1)
                pygame.draw.rect(self.screen, (150, 146, 138), (bx, by, 12, 2))
        # мигающий красный индикатор сообщения
        blink = (pygame.time.get_ticks() // 600) % 2 == 0
        pygame.draw.circle(self.screen, (235, 40, 30) if blink else (90, 20, 16), (x + 104, base - 20), 4)
        if blink:
            glow = pygame.Surface((18, 18), pygame.SRCALPHA)
            pygame.draw.circle(glow, (235, 40, 30, 90), (9, 9), 9)
            self.screen.blit(glow, (x + 95, base - 29), special_flags=pygame.BLEND_RGB_ADD)
        # крючки подставки под трубку
        pygame.draw.rect(self.screen, SHELL_D, (x + 12, base - 34, 18, 8), border_radius=2)
        pygame.draw.rect(self.screen, SHELL_D, (x + 92, base - 34, 18, 8), border_radius=2)
        # --- трубка сверху ---
        hy = base - 44
        pygame.draw.ellipse(self.screen, SHELL, (x + 2, hy, 36, 22))                    # ушная часть
        pygame.draw.ellipse(self.screen, SHELL, (x + 84, hy, 36, 22))                   # микрофонная часть
        pygame.draw.polygon(self.screen, SHELL, [(x + 28, hy + 4), (x + 94, hy + 4),
                                                 (x + 92, hy + 15), (x + 30, hy + 15)])  # ручка
        pygame.draw.ellipse(self.screen, SHELL_D, (x + 2, hy, 36, 22), 2)
        pygame.draw.ellipse(self.screen, SHELL_D, (x + 84, hy, 36, 22), 2)
        pygame.draw.line(self.screen, SHELL_L, (x + 30, hy + 5), (x + 92, hy + 5), 2)   # блик на ручке
        pygame.draw.line(self.screen, SHELL_D, (x + 30, hy + 15), (x + 92, hy + 15), 1)
        pygame.draw.arc(self.screen, SHELL_D, (x + 6, hy + 2, 28, 18), 3.4, 6.0, 2)     # грязь на трубке
        # витой провод справа
        for i in range(7):
            pygame.draw.arc(self.screen, DARK, (x + 108, base - 40 + i * 6, 16, 10), 0.4, 3.6, 2)
        pygame.draw.line(self.screen, (120, 118, 108), (x + 2, hy + 2), (x - 6, hy - 6), 1)  # паутинка

    def _draw_desk_tv(self, vx):
        tv = TV_RECT.move(-vx, 0)
        if tv.right < 0 or tv.left > WIDTH:
            return
        pygame.draw.rect(self.screen, (22, 22, 28), tv, border_radius=10)
        pygame.draw.rect(self.screen, (40, 40, 48), (tv.centerx - 34, tv.bottom - 4, 68, 12))
        screen_r = tv.inflate(-22, -26)
        screen_r.move_ip(0, -4)
        pygame.draw.rect(self.screen, (14, 24, 14), screen_r)
        pygame.draw.rect(self.screen, GREEN, screen_r, 2)
        for yy in range(screen_r.top + 4, screen_r.bottom, 6):
            pygame.draw.line(self.screen, (20, 34, 20), (screen_r.left, yy), (screen_r.right, yy), 1)

        # Настольный монитор — просто фоновый экран (без аниматроников).
        # Реально проверять комнаты нужно планшетом (ПРОБЕЛ) с фонарём.
        cam_name = CAMERAS[self.current_cam % len(CAMERAS)]["name"]
        self._text(self.font_tiny, "CAM: " + self.Lr(cam_name), GREEN, screen_r.left + 6, screen_r.top + 4)
        self._text(self.font_tiny, "REC", RED, screen_r.right - 52, screen_r.top + 3)
        pygame.draw.circle(self.screen, RED, (screen_r.right - 10, screen_r.top + 10), 5)

    def _draw_mug(self, x, base):
        if x < -70 or x > WIDTH + 70:
            return
        x = int(x)
        CER, CER_D, CER_L = (208, 208, 216), (150, 150, 162), (240, 240, 246)
        COFFEE, COFFEE_L = (56, 32, 16), (108, 68, 36)
        top_y = base - 50
        # кофейное кольцо/тень под дном
        pygame.draw.ellipse(self.screen, (14, 10, 8), (x - 6, base - 6, 58, 12))
        pygame.draw.ellipse(self.screen, (46, 28, 15), (x - 2, base - 5, 48, 9), 2)
        # --- ручка (кольцо справа), рисуем до корпуса — концы уходят под кружку ---
        pygame.draw.arc(self.screen, CER_D, (x + 30, base - 42, 32, 32), -1.35, 1.35, 9)
        pygame.draw.arc(self.screen, CER,   (x + 30, base - 43, 32, 32), -1.2, 1.2, 6)
        pygame.draw.arc(self.screen, CER_L, (x + 31, base - 44, 32, 32), -0.9, 0.7, 2)
        # --- корпус ---
        body = pygame.Rect(x, top_y, 44, 50)
        pygame.draw.rect(self.screen, CER, body, border_bottom_left_radius=11, border_bottom_right_radius=11)
        pygame.draw.rect(self.screen, CER_D, (x + 31, top_y, 13, 50), border_bottom_right_radius=11)  # тень справа
        pygame.draw.rect(self.screen, CER_L, (x + 5, top_y + 5, 5, 38), border_radius=2)              # блик слева
        pygame.draw.rect(self.screen, (120, 44, 44), (x, top_y + 22, 44, 7))                          # декор-полоса
        pygame.draw.rect(self.screen, (90, 30, 30), (x, top_y + 28, 44, 2))
        # --- ободок + поверхность кофе ---
        pygame.draw.ellipse(self.screen, CER_L, (x - 2, top_y - 7, 48, 15))            # внешний ободок
        pygame.draw.ellipse(self.screen, CER_D, (x - 2, top_y - 7, 48, 15), 2)
        pygame.draw.ellipse(self.screen, COFFEE, (x + 2, top_y - 4, 40, 11))           # кофе
        pygame.draw.ellipse(self.screen, COFFEE_L, (x + 6, top_y - 3, 30, 8), 2)       # крема-кольцо
        pygame.draw.ellipse(self.screen, (156, 116, 74), (x + 22, top_y - 2, 11, 4))   # блик на кофе
        # --- следы возраста: скол на ободке + трещинка ---
        pygame.draw.polygon(self.screen, CER_D, [(x + 35, top_y - 3), (x + 41, top_y - 6), (x + 42, top_y + 1)])
        pygame.draw.line(self.screen, CER_D, (x + 14, top_y + 8), (x + 18, top_y + 34), 1)
        # --- поднимающийся пар (анимированный, полупрозрачный) ---
        tk = pygame.time.get_ticks() * 0.003
        steam = pygame.Surface((56, 48), pygame.SRCALPHA)
        for i, ox in enumerate((16, 28, 40)):
            pts = [(ox + math.sin(tk + k * 0.6 + i * 1.7) * 4, 46 - k * 5) for k in range(9)]
            for k in range(len(pts) - 1):
                a = max(0, int(66 * (1 - k / 9.0)))
                pygame.draw.line(steam, (232, 232, 238, a), pts[k], pts[k + 1], 2)
        self.screen.blit(steam, (x - 6, top_y - 48))

    def _draw_trash(self, vx):
        """Стаканчики от колы и банки на полу (для атмосферы)."""
        for wx, by, kind in FLOOR_TRASH:
            x = wx - vx
            if x < -40 or x > WIDTH + 40:
                continue
            if kind == "cup":
                self._draw_cola_cup(x, by)
            else:
                self._draw_can(x, by)

    def _draw_cola_cup(self, x, base):
        tw, bw, h = 26, 18, 44
        top = base - h
        pygame.draw.polygon(self.screen, (128, 30, 30),
                            [(x - tw // 2, top), (x + tw // 2, top), (x + bw // 2, base), (x - bw // 2, base)])
        pygame.draw.rect(self.screen, (176, 176, 182), (x - tw // 2, top + 16, tw, 9))   # белая полоса
        pygame.draw.rect(self.screen, (30, 30, 36), (x - tw // 2 - 2, top - 6, tw + 4, 8), border_radius=3)  # крышка
        pygame.draw.line(self.screen, (190, 90, 90), (x + 5, top - 6), (x + 11, top - 26), 3)  # трубочка

    def _draw_can(self, x, base):
        w, h = 18, 32
        top = base - h
        pygame.draw.rect(self.screen, (150, 38, 38), (x - w // 2, top, w, h), border_radius=3)
        pygame.draw.rect(self.screen, (168, 168, 174), (x - w // 2, top + 11, w, 6))     # серебристая полоса
        pygame.draw.ellipse(self.screen, (130, 130, 136), (x - w // 2, top - 3, w, 7))   # верх

    def _make_glow(self, radius):
        """Тёплое пятно света от лампочки (освещает тёмный офис). Строим один раз."""
        s = pygame.Surface((radius * 2, radius * 2))
        s.fill((0, 0, 0))
        steps = radius // 2
        for i in range(steps):
            t = i / steps                    # 0 — край, ~1 — центр
            inten = t * t
            col = (int(92 * inten), int(74 * inten), int(32 * inten))   # тёплый, ярче
            pygame.draw.circle(s, col, (radius, radius), radius - i * 2)
        return s

    def _make_button_glow(self, color, radius=80, k=0.8):
        """Радиальное свечение кнопки данного цвета (накладывается сложением — светится ярко)."""
        s = pygame.Surface((radius * 2, radius * 2))
        s.fill((0, 0, 0))
        steps = radius // 2
        for i in range(steps):
            inten = (i / steps) ** 2
            col = (int(color[0] * inten * k), int(color[1] * inten * k), int(color[2] * inten * k))
            pygame.draw.circle(s, col, (radius, radius), radius - i * 2)
        return s

    def _draw_bulb(self, cx, cy):
        """Старая жуткая лампочка на проводе: грязное стекло, спираль, паутина."""
        sc = self.screen
        cx = int(cx)
        # --- провисший старый провод с изгибом ---
        pygame.draw.line(sc, (18, 16, 13), (cx, 0), (cx + 3, cy - 40), 3)
        pygame.draw.line(sc, (18, 16, 13), (cx + 3, cy - 40), (cx, cy - 15), 3)
        pygame.draw.line(sc, (42, 38, 30), (cx, 0), (cx + 3, cy - 40), 1)             # блик на проводе
        # --- цоколь: потускневшая латунь с резьбой и ржавчиной ---
        cap = pygame.Rect(cx - 8, cy - 16, 16, 15)
        pygame.draw.rect(sc, (80, 68, 42), cap)
        pygame.draw.rect(sc, (110, 96, 60), (cap.x, cap.y, cap.width, 2))             # блик сверху
        pygame.draw.rect(sc, (40, 34, 22), cap, 1)
        for ty in range(cy - 13, cy - 2, 3):                                          # витки резьбы
            pygame.draw.line(sc, (38, 32, 20), (cx - 8, ty), (cx + 8, ty), 1)
        pygame.draw.circle(sc, (96, 52, 26), (cx - 6, cy - 4), 2)                     # ржавчина
        # --- стеклянная колба-груша, старая и грязная ---
        by = cy + 8
        pygame.draw.polygon(sc, (120, 104, 62), [(cx - 7, cy - 2), (cx + 7, cy - 2),
                                                 (cx + 11, cy + 6), (cx - 11, cy + 6)])  # горлышко
        pygame.draw.circle(sc, (150, 130, 74), (cx, by), 17)                          # тусклое стекло
        pygame.draw.circle(sc, (112, 94, 52), (cx, by + 6), 14)                       # грязный тёмный низ
        pygame.draw.circle(sc, (92, 80, 44), (cx, by), 17, 1)                         # тёмный контур
        # --- спираль накала на держателях (тёплое свечение) ---
        pygame.draw.line(sc, (120, 100, 50), (cx - 6, cy + 2), (cx - 6, by - 1), 1)   # держатели
        pygame.draw.line(sc, (120, 100, 50), (cx + 6, cy + 2), (cx + 6, by - 1), 1)
        pygame.draw.lines(sc, (255, 220, 130), False,
                          [(cx - 6, by), (cx - 3, by - 6), (cx, by), (cx + 3, by - 6), (cx + 6, by)], 2)
        pygame.draw.circle(sc, (255, 246, 205), (cx, by - 1), 4)                      # яркое ядро
        # --- блик, трещина, пыль на стекле ---
        pygame.draw.circle(sc, (232, 222, 184), (cx - 7, by - 7), 3)                  # глинт-отражение
        pygame.draw.line(sc, (78, 66, 40), (cx + 4, by - 10), (cx + 8, by + 2), 1)    # трещина
        for dx, dy in ((-9, 4), (6, 9), (-3, 12)):
            pygame.draw.circle(sc, (88, 76, 44), (cx + dx, by + dy), 1)               # пылинки
        # --- паутина от цоколя + свисающая нить с «мошкой» ---
        for k in range(3):
            pygame.draw.line(sc, (70, 68, 58), (cx - 8, cy - 14), (cx - 8 - k * 7, cy - 14 + k * 9), 1)
        pygame.draw.line(sc, (58, 56, 48), (cx + 9, cy - 6), (cx + 16, cy + 12), 1)
        pygame.draw.circle(sc, (28, 26, 22), (cx + 16, cy + 13), 2)                   # мошка/мусор

    # -- КАМЕРЫ (планшет) ----------------------------------------------------

    def draw_camera_tablet(self):
        """Планшет камер, который выезжает снизу вверх."""
        tablet = pygame.Surface((WIDTH, HEIGHT))
        tablet.fill((12, 12, 16))
        # Рисуем содержимое камер на планшете (временно подменяем поверхность)
        real = self.screen
        self.screen = tablet
        self._render_camera_content()
        self.screen = real
        # Выезд снизу: смещаем планшет по вертикали в зависимости от cam_anim
        y = int((1 - self.cam_anim) * HEIGHT)
        real.blit(tablet, (0, y))
        # Тонкая «ручка» планшета снизу, чтобы читалось как устройство
        pygame.draw.rect(real, (40, 44, 40), (WIDTH // 2 - 70, y + HEIGHT - 14, 140, 14), border_radius=6)

    def _room_rects(self):
        """Экранные прямоугольники всех комнат (включая офис 'ВЫ')."""
        MR = CAM_MAP_RECT
        rects = {}
        for c in CAMERAS:
            x, y, w, h = c["rect"]
            rects[c["name"]] = pygame.Rect(MR.x + x, MR.y + y, w, h)
        for e in EXTRA_ROOMS:
            x, y, w, h = e["rect"]
            rects[e["name"]] = pygame.Rect(MR.x + x, MR.y + y, w, h)
        x, y, w, h = OFFICE_RECT
        rects["ВЫ"] = pygame.Rect(MR.x + x, MR.y + y, w, h)
        return rects

    def _camera_nodes(self):
        """(индекс, имя, прямоугольник) для каждой камеры — для кликов."""
        rects = self._room_rects()
        return [(i, c["name"], rects[c["name"]]) for i, c in enumerate(CAMERAS)]

    def _corridor(self, a, b):
        """Коридор между комнатами. Если комнаты выровнены — прямой (вертикальный
        или горизонтальный); иначе запасной Г-образный. Рисуется ПОД комнатами."""
        W = 18
        ox = min(a.right, b.right) - max(a.left, b.left)     # горизонтальное перекрытие
        oy = min(a.bottom, b.bottom) - max(a.top, b.top)     # вертикальное перекрытие
        rects = []
        if ox >= W + 6:                                      # одна над другой → вертикальный
            x = (max(a.left, b.left) + min(a.right, b.right)) // 2
            y1, y2 = min(a.bottom, b.bottom), max(a.top, b.top)
            if y2 > y1:
                rects.append(pygame.Rect(x - W // 2, y1 - 2, W, y2 - y1 + 4))
        elif oy >= W + 6:                                    # рядом → горизонтальный
            y = (max(a.top, b.top) + min(a.bottom, b.bottom)) // 2
            x1, x2 = min(a.right, b.right), max(a.left, b.left)
            if x2 > x1:
                rects.append(pygame.Rect(x1 - 2, y - W // 2, x2 - x1 + 4, W))
        else:                                                # не выровнены → Г-образный
            ax, ay = a.center; bx, by = b.center
            hx1, hx2 = sorted((ax, bx))
            rects.append(pygame.Rect(hx1 - W // 2, ay - W // 2, (hx2 - hx1) + W, W))
            vy1, vy2 = sorted((ay, by))
            rects.append(pygame.Rect(bx - W // 2, vy1 - W // 2, W, (vy2 - vy1) + W))
        for r in rects:
            pygame.draw.rect(self.screen, (8, 8, 10), r)
        for r in rects:
            pygame.draw.rect(self.screen, (200, 200, 205), r, 2)

    def _cam_label(self, room, num, col):
        """Ярлычок 'CAM 0N' в углу комнаты."""
        box = pygame.Rect(room.x + 6, room.y + 6, 52, 40)
        pygame.draw.rect(self.screen, (10, 10, 12), box)
        pygame.draw.rect(self.screen, col, box, 2)
        self._text(self.font_tiny, "CAM", col, box.centerx, box.centery - 9, center=True)
        self._text(self.font_tiny, f"{num:02d}", col, box.centerx, box.centery + 9, center=True)

    def _draw_room_scene(self, feed, name):
        """Детальная жуткая обстановка комнаты в окошке камеры (ночное видение)."""
        clip = self.screen.get_clip()
        self.screen.set_clip(feed)
        x0, y0, W, H = feed.left, feed.top, feed.width, feed.height
        sc = self.screen
        WALL, WALL_D = (24, 40, 24), (15, 26, 15)
        FLOOR, FLOOR_D = (18, 30, 18), (11, 20, 11)
        OBJ, OBJ_D = (30, 46, 30), (19, 32, 19)
        HI, DK = (64, 88, 60), (13, 22, 13)
        STAIN, GLOW = (8, 15, 8), (150, 220, 150)
        seed = sum(ord(ch) for ch in name)
        hz = int(H * 0.64)

        def R(x, y, w, h, c): pygame.draw.rect(sc, c, (x0 + int(x), y0 + int(y), int(w), int(h)))
        def RB(x, y, w, h, c, wd=2): pygame.draw.rect(sc, c, (x0 + int(x), y0 + int(y), int(w), int(h)), wd)
        def LN(x1, y1, x2, y2, c, wd=2): pygame.draw.line(sc, c, (x0 + int(x1), y0 + int(y1)), (x0 + int(x2), y0 + int(y2)), wd)
        def CI(x, y, r, c, wd=0): pygame.draw.circle(sc, c, (x0 + int(x), y0 + int(y)), int(r), wd)
        def E(x, y, w, h, c, wd=0): pygame.draw.ellipse(sc, c, (x0 + int(x), y0 + int(y), int(w), int(h)), wd)
        def P(pts, c): pygame.draw.polygon(sc, c, [(x0 + int(px), y0 + int(py)) for px, py in pts])

        def creepy_head(cx, cy, r):                 # силуэт головы аниматроника со светящимися глазами
            CI(cx, cy, r, OBJ_D); CI(cx, cy, r, DK, 2)
            CI(cx - r * 0.55, cy - r * 0.5, r * 0.34, OBJ)   # ухо
            CI(cx + r * 0.55, cy - r * 0.5, r * 0.34, OBJ)
            CI(cx - r * 0.34, cy - r * 0.1, r * 0.17, (4, 8, 4)); CI(cx + r * 0.34, cy - r * 0.1, r * 0.17, (4, 8, 4))
            CI(cx - r * 0.34, cy - r * 0.1, r * 0.09, GLOW); CI(cx + r * 0.34, cy - r * 0.1, r * 0.09, GLOW)  # глаза
            for tx in range(int(-r * 0.5), int(r * 0.5), 6):  # зубы
                P([(cx + tx, cy + r * 0.35), (cx + tx + 5, cy + r * 0.35), (cx + tx + 2, cy + r * 0.6)], HI)

        # --- общий фон: стена, потолок, пол, плинтус, грязь, трещины, паутина ---
        R(0, 0, W, hz, WALL)
        R(0, 0, W, int(H * 0.09), WALL_D)                        # тень у потолка
        R(0, hz, W, H - hz, FLOOR)
        R(0, hz, W, 7, OBJ_D); LN(0, hz, W, hz, HI, 1)          # плинтус
        for k in range(6):                                       # грязные потёки по стене
            sx = int(self._hash01(seed + k * 13) * W)
            ln = int(18 + self._hash01(seed + k * 7) * hz * 0.6)
            LN(sx, 0, sx + int((self._hash01(k) - 0.5) * 10), ln, STAIN, 2)
        for k in range(3):                                       # трещины
            cx = int(self._hash01(seed + k * 29) * W); cy = int(self._hash01(seed + k * 5) * hz * 0.7)
            LN(cx, cy, cx + 13, cy + 20, DK, 1); LN(cx + 13, cy + 20, cx + 7, cy + 38, DK, 1)
        for k in range(5):                                       # пятна на полу
            sx = int(self._hash01(seed + k * 17 + 3) * W); sy = hz + int(self._hash01(seed + k * 11) * (H - hz - 10))
            E(sx, sy, 14 + int(self._hash01(k) * 20), 8 + int(self._hash01(k + 1) * 10), FLOOR_D)
        for cxw, dirn in ((2, 1), (W - 2, -1)):                  # паутина по углам
            for j in range(3):
                LN(cxw, 2, cxw + dirn * (6 + j * 7), 12 + j * 8, (66, 86, 64), 1)

        if name == "Сцена":
            for cx in (0, W - 56):                               # рваный занавес
                R(cx, 0, 56, hz, OBJ_D)
                for fx in range(8, 56, 12):
                    LN(cx + fx, 0, cx + fx, hz, DK, 2)
                for jx in range(0, 56, 10):                      # рваный низ
                    P([(cx + jx, hz), (cx + jx + 5, hz - 12), (cx + jx + 10, hz)], WALL)
            R(50, hz - 16, W - 100, 16, OBJ)                     # помост
            P([(W // 2 - 60, 0), (W // 2 + 60, 0), (W // 2 + 24, hz - 16), (W // 2 - 24, hz - 16)], (30, 50, 30))  # луч прожектора
            LN(W // 2, hz - 16, W // 2, hz - 70, OBJ, 3); CI(W // 2, hz - 74, 7, HI)   # микрофон
            self._draw_star(x0 + 40, y0 + 30, 12, HI)

        elif name == "Гримёрка":
            R(W // 2 - 78, 40, 156, 120, DK)                     # треснувшее зеркало
            RB(W // 2 - 78, 40, 156, 120, HI, 3)
            LN(W // 2 - 40, 40, W // 2 + 10, 160, (40, 56, 40), 1); LN(W // 2 + 10, 60, W // 2 - 20, 160, (40, 56, 40), 1)  # трещины
            for i in range(6):
                CI(W // 2 - 62 + i * 25, 30, 4, HI)              # лампы
            R(W // 2 - 100, 170, 200, 16, OBJ)                   # столик
            creepy_head(W // 2 - 66, 158, 20)                    # запасная голова на столике
            R(W - 46, 44, 12, hz - 44, OBJ_D)                    # вешалка с костюмом
            E(W - 66, 70, 52, 90, OBJ)

        elif name == "Кухня":
            R(20, hz * 0.72, W - 40, 20, HI)                     # столешница
            R(20, hz * 0.72 + 18, W - 40, hz - hz * 0.72 - 18, OBJ)  # тумбы
            for dx in range(40, W - 40, 60):
                LN(dx, hz * 0.72 + 18, dx, hz, DK, 1)            # дверцы
            CI(W // 2 - 46, hz * 0.66, 12, DK); CI(W // 2 + 22, hz * 0.66, 12, DK)   # конфорки
            CI(W // 2 - 46, hz * 0.66, 6, HI); CI(W // 2 + 22, hz * 0.66, 6, HI)
            for px in (60, 96, 132):                             # висящие кастрюли/сковороды
                LN(px, 8, px, 30, OBJ_D, 2); CI(px, 40, 12, OBJ)
            LN(W - 70, 8, W - 70, 54, OBJ_D, 2)                  # крюк
            P([(W - 74, 54), (W - 66, 54), (W - 62, 66), (W - 74, 62)], HI)
            E(W // 2 - 30, hz + 12, 70, 26, STAIN)              # тёмная лужа на полу
            R(40, hz * 0.72 - 16, 30, 6, HI); P([(70, hz * 0.72 - 16), (86, hz * 0.72 - 13), (70, hz * 0.72 - 10)], HI)  # нож

        elif name == "Столовая":
            for c in range(0, W, 40):                            # шахматный пол
                for r in range(hz, H, 40):
                    if ((c // 40) + (r // 40)) % 2 == 0:
                        R(c, r, 40, 40, FLOOR_D)
            LN(10, 26, W - 10, 40, OBJ, 2)                       # провисший баннер с флажками
            for fx in range(20, W - 20, 26):
                P([(fx, 30), (fx + 18, 32), (fx + 9, 48)], OBJ_D)
            for tx in (44, W - 150):                             # столы с колпаками
                R(tx, hz - 30, 100, 12, HI); R(tx + 10, hz - 18, 8, 22, OBJ); R(tx + 82, hz - 18, 8, 22, OBJ)
                P([(tx + 40, hz - 44), (tx + 60, hz - 44), (tx + 50, hz - 30)], OBJ)   # колпак
            P([(W // 2 - 8, hz + 30), (W // 2 + 20, hz + 24), (W // 2 + 14, hz + 44), (W // 2 - 12, hz + 46)], OBJ_D)  # опрокинутый стул

        elif name == "Склад":
            R(34, hz - 84, 92, 92, OBJ); LN(34, hz - 38, 126, hz - 38, DK); LN(80, hz - 84, 80, hz + 8, DK)  # коробки
            R(140, hz - 62, 78, 70, OBJ); LN(140, hz - 27, 218, hz - 27, DK)
            R(96, hz - 150, 66, 66, OBJ)
            P([(228, hz + 8), (238, hz - 96), (300, hz - 90), (306, hz + 8)], OBJ_D)   # фигура под простынёй
            E(244, hz - 96, 54, 26, OBJ); CI(258, hz - 84, 4, GLOW); CI(286, hz - 82, 4, GLOW)  # два глаза под простынёй
            for cx2 in (150, 320):                              # цепи
                for yy in range(6, 40, 8):
                    CI(cx2, yy, 3, OBJ, 1)

        elif name == "Туалеты":
            for gx in range(0, W, 26):                          # плитка на стене
                LN(gx, 0, gx, hz, WALL_D, 1)
            for gy in range(0, hz, 26):
                LN(0, gy, W, gy, WALL_D, 1)
            for i, sx in enumerate((20, 138, 256)):            # кабинки
                R(sx, 40, 100, hz - 40, OBJ)
                RB(sx, 40, 100, hz - 40, DK, 3)
                if i == 1:                                      # средняя приоткрыта
                    R(sx + 62, 44, 34, hz - 48, (4, 8, 4)); LN(sx + 62, 44, sx + 62, hz - 4, HI, 2)
                else:
                    CI(sx + 78, hz * 0.6, 4, HI)               # ручка
            E(120, hz + 16, 90, 30, STAIN)                     # лужа
            for k in range(4):                                  # брызги
                CI(200 + k * 12, hz + 30 + int(self._hash01(k) * 12), 3, STAIN)

        elif name == "Кладовая":
            for sy in (60, 116, 172):                          # стеллажи с предметами
                R(24, sy, W - 48, 9, HI); LN(24, sy + 9, W - 24, sy + 9, DK, 1)
                R(44, sy - 26, 26, 26, OBJ); R(90, sy - 22, 22, 22, OBJ_D); R(W - 96, sy - 28, 32, 28, OBJ)
            E(W - 150, 34, 40, 30, OBJ); CI(W - 138, 48, 3, GLOW); CI(W - 122, 48, 3, GLOW)  # маска с глазами на полке
            P([(60, 168), (74, 168), (70, 214), (56, 210)], OBJ_D)   # запасная «рука» у стеллажа

        elif name in ("Зап. коридор", "Вост. коридор", "Вентиляция"):
            far = pygame.Rect(0, 0, int(W * 0.4), int(H * 0.44)); far.center = (x0 + W // 2, y0 + int(H * 0.44))
            P([(0, 0), (W, 0), (far.right - x0, far.top - y0), (far.left - x0, far.top - y0)], (20, 34, 20))       # потолок
            P([(0, H), (W, H), (far.right - x0, far.bottom - y0), (far.left - x0, far.bottom - y0)], FLOOR_D)       # пол
            P([(0, 0), (0, H), (far.left - x0, far.bottom - y0), (far.left - x0, far.top - y0)], (24, 38, 24))      # стены
            P([(W, 0), (W, H), (far.right - x0, far.bottom - y0), (far.right - x0, far.top - y0)], (24, 38, 24))
            R(far.left - x0, far.top - y0, far.width, far.height, (8, 14, 8))                                      # тёмный конец
            for lz in (0.34, 0.6):                              # мигающая лампа на потолке
                yy = int(hz * 0.2 * lz) + 6
                on = (pygame.time.get_ticks() // 400) % 2 == 0
                LN(W * 0.42, yy, W * 0.58, yy, HI if on else DK, 3)
            if name == "Вентиляция":
                for yy in range(far.top - y0 + 5, far.bottom - y0, 9):
                    LN(far.left - x0, yy, far.right - x0, yy, HI, 2)                                                # решётка
                CI(W // 2 - 10, hz * 0.44, 3, GLOW); CI(W // 2 + 10, hz * 0.44, 3, GLOW)                            # глаза в глубине
            else:
                E(W // 2 - 26, H - 40, 60, 20, STAIN)                                                              # лужа в коридоре

        elif name == "Зал":
            R(W // 2 - 46, hz - 90, 92, 90, DK)                 # дверь на дальней стене
            RB(W // 2 - 46, hz - 90, 92, 90, HI, 2)
            CI(W // 2 + 32, hz - 45, 4, HI)                     # ручка
            R(30, hz - 70, 54, 70, OBJ); R(36, hz - 62, 42, 34, (10, 18, 10)); RB(36, hz - 62, 42, 34, GLOW, 1)   # аркадный автомат
            LN(W - 60, hz, W - 60, hz - 60, OBJ_D, 1); CI(W - 60, hz - 72, 12, OBJ)   # шарик на верёвке
            for c in range(0, W, 40):
                for r in range(hz, H, 40):
                    if ((c // 40) + (r // 40)) % 2 == 0:
                        R(c, r, 40, 40, FLOOR_D)

        self.screen.set_clip(clip)

    def _render_camera_content(self):
        pygame.draw.rect(self.screen, (30, 34, 30), (0, 0, WIDTH, HEIGHT), 14)   # безель
        self._text(self.font_mid, self.L("cameras"), GREEN, WIDTH // 2, 38, center=True)

        cam = CAMERAS[self.current_cam % len(CAMERAS)]
        MR = CAM_MAP_RECT
        rects = self._room_rects()

        # Фон плана — чёрный с полосами «помех»
        pygame.draw.rect(self.screen, (4, 4, 6), MR)
        for yy in range(MR.top, MR.bottom, 4):
            pygame.draw.line(self.screen, (13, 13, 16), (MR.left, yy), (MR.right, yy), 1)

        # Коридоры (под комнатами)
        for a, b in MAP_EDGES:
            self._corridor(rects[a], rects[b])

        # Комнаты БЕЗ камер (слепые зоны) — серая рамка, подпись «нет камеры»
        for e in EXTRA_ROOMS:
            r = rects[e["name"]]
            pygame.draw.rect(self.screen, (10, 10, 12), r)
            pygame.draw.rect(self.screen, (120, 120, 128), r, 2)
            self._text(self.font_tiny, self.L("no_camera"), (120, 120, 128), r.centerx, r.centery, center=True)

        # Комнаты-камеры. Занятость НЕ показываем — где аниматроник, видно только
        # если реально открыть эту камеру (в окошке справа).
        for i, c in enumerate(CAMERAS):
            r = rects[c["name"]]
            selected = (i == self.current_cam % len(CAMERAS))
            col = GREEN if selected else (215, 215, 220)
            pygame.draw.rect(self.screen, (20, 40, 20) if selected else (10, 10, 12), r)
            pygame.draw.rect(self.screen, col, r, 3)
            self._cam_label(r, c["num"], col)

        # Офис "ВЫ" (зелёный блок)
        orc = rects["ВЫ"]
        pygame.draw.rect(self.screen, (150, 200, 44), orc)
        pygame.draw.rect(self.screen, (210, 230, 120), orc, 3)
        self._text(self.font_small, self.L("you"), (20, 26, 8), orc.centerx, orc.centery - 10, center=True)
        pygame.draw.rect(self.screen, (245, 245, 245), (orc.centerx - 9, orc.centery + 8, 18, 18))

        # --- ФИД ВЫБРАННОЙ КАМЕРЫ (справа) ---
        feed = CAM_FEED_RECT
        pygame.draw.rect(self.screen, (8, 14, 8), feed)
        self._draw_room_scene(feed, cam["name"])                 # обстановка комнаты
        for yy in range(feed.top + 4, feed.bottom, 6):           # помехи развёртки
            pygame.draw.line(self.screen, (18, 30, 18), (feed.left, yy), (feed.right, yy), 1)

        # Аниматроники в комнате — каждый в своём УГЛУ, поза зависит от комнаты
        present = [a for a in self.animatronics if a.room == cam["name"]]
        pose = ROOM_POSES.get(cam["name"], DEFAULT_POSE)
        base_h = max(40, int(feed.height * pose["hf"]))
        spots = pose.get("spots", DEFAULT_POSE["spots"])
        slot_of = {"elephant": 0, "tiger": 1, "hippo": 2}
        used = set()
        for a in present:
            if pose.get("headshot"):                             # вентиляция — крупная голова на всю камеру
                big = self.sprite_for(a, height=int(feed.height * 2.6))
                rect = big.get_rect()
                rect.centerx = feed.centerx
                rect.top = feed.centery - int(0.185 * big.get_height())   # центр головы у центра кадра
                oldc = self.screen.get_clip(); self.screen.set_clip(feed)
                self.screen.blit(big, rect); self.screen.set_clip(oldc)
                continue
            idx = slot_of.get(a.kind, 0) % len(spots)            # угол по типу аниматроника
            while idx in used and len(used) < len(spots):        # если занят — берём следующий
                idx = (idx + 1) % len(spots)
            used.add(idx)
            xf, yf = spots[idx]
            spr = self.sprite_for(a, height=base_h)
            if pose.get("flip"):
                spr = pygame.transform.flip(spr, True, False)
            rot = pose.get("rot", 0) + (idx - 1) * 3             # лёгкий разброс наклона по углам
            if pose.get("crawl"):
                rot += 90                                        # лежит/ползёт горизонтально
            if rot:
                spr = pygame.transform.rotozoom(spr, -rot, 1.0)
            cx = feed.left + int(feed.width * xf)
            cy = feed.top + int(feed.height * yf)
            self.screen.blit(spr, spr.get_rect(midbottom=(cx, cy)))

        # Затемнение. Фонарь пробивает круглый луч света в темноте.
        DARK = 240
        dark = pygame.Surface((feed.width, feed.height), pygame.SRCALPHA)
        dark.fill((0, 0, 0, DARK))
        if self.cam_flash:
            cx, cy = feed.width // 2, feed.height // 2
            radius = int(min(feed.width, feed.height) * 0.56)
            for r in range(radius, 0, -3):        # мягкий круг света (в центре светло, к краю темно)
                a = int(DARK * (r / radius))
                pygame.draw.circle(dark, (0, 0, 0, a), (cx, cy), r)
        self.screen.blit(dark, feed.topleft)

        if self.cam_glitch_timer > 0:                           # лаг камеры после перемещения
            self._draw_cam_glitch(feed)

        pygame.draw.rect(self.screen, GREEN, feed, 3)            # рамка поверх
        self._text(self.font_small, f"CAM {cam['num']:02d} — {self.Lr(cam['name'])}", GREEN,
                   feed.centerx, feed.top + 18, center=True)
        self._text(self.font_tiny, "REC", RED, feed.right - 60, feed.top + 8)
        pygame.draw.circle(self.screen, RED, (feed.right - 14, feed.top + 15), 5)

        # Кнопки: фонарь (жёлтый, светится когда включён) и закрыть
        self._glow_button(TAB_FLASH_BTN, YELLOW, self.L("flashlight"), self.cam_flash)
        pygame.draw.rect(self.screen, (60, 40, 40), TAB_CLOSE_BTN, border_radius=8)
        pygame.draw.rect(self.screen, RED, TAB_CLOSE_BTN, 2, border_radius=8)
        self._text(self.font_small, self.L("close"), WHITE, TAB_CLOSE_BTN.centerx, TAB_CLOSE_BTN.centery, center=True)

    def tablet_click(self, pos):
        """Клик по планшету: фонарь, закрыть или выбор камеры на плане."""
        if TAB_FLASH_BTN.collidepoint(pos):
            self.cam_flash = not self.cam_flash
            self.play("click")
            return
        if TAB_CLOSE_BTN.collidepoint(pos):
            self.camera_up = False
            self.play("camera")
            return
        for i, name, r in self._camera_nodes():
            if r.collidepoint(pos):
                self.current_cam = i
                self.play("click")
                return

    # -- HUD И ЭКРАНЫ --------------------------------------------------------

    def draw_hud(self):
        # Время — сверху справа + под ним номер ночи
        self._draw_hour()
        self._text(self.font_small, f"{self.L('night')} {self.current_night}", (180, 180, 188),
                   WIDTH - 90, 62, center=True)
        # Красивый счётчик энергии — в правом нижнем углу
        self._draw_power_meter()

    def _draw_hour(self):
        """Индикатор часа; при смене часа коротко «лагает» — статика, дрожь, скачущие цифры."""
        cx, cy = WIDTH - 90, 34
        if self.hour_glitch_timer <= 0:
            self._text(self.font_mid, self.display_hour(), WHITE, cx, cy, center=True)
            return
        jx, jy = random.randint(-4, 4), random.randint(-3, 3)
        # статика за индикатором
        noise = self._noise_surf(126, 46)
        if noise is not None:
            noise.set_alpha(150)
            self.screen.blit(noise, (cx - 63 + jx, cy - 23 + jy))
        # первую половину лага цифры «перескакивают», потом встают на новый час
        if self.hour_glitch_timer > 0.5:
            txt = f"{random.randint(1, 12)} AM"
        else:
            txt = self.display_hour()
        self._text(self.font_mid, txt, (210, 255, 210), cx + jx, cy + jy, center=True)
        # разрыв строки развёртки
        ty = cy + random.randint(-10, 10)
        pygame.draw.rect(self.screen, (150, 190, 150), (cx - 60, ty, 120, 2))

    def _draw_power_meter(self):
        col = GREEN if self.power > 40 else (YELLOW if self.power > 15 else RED)
        sc = self.screen
        w, h = 250, 92
        x, y = WIDTH - w - 22, HEIGHT - h - 20
        panel = pygame.Rect(x, y, w, h)
        # --- корпус/безель старого экрана с винтиками ---
        bezel = panel.inflate(12, 12)
        pygame.draw.rect(sc, (20, 22, 20), bezel, border_radius=10)
        pygame.draw.rect(sc, (44, 48, 44), (bezel.x + 3, bezel.y + 3, bezel.width - 6, 2))   # блик
        pygame.draw.rect(sc, (7, 8, 7), bezel, 2, border_radius=10)
        for sx, sy in ((bezel.left + 7, bezel.top + 7), (bezel.right - 7, bezel.top + 7),
                       (bezel.left + 7, bezel.bottom - 7), (bezel.right - 7, bezel.bottom - 7)):
            pygame.draw.circle(sc, (74, 78, 74), (sx, sy), 3)
            pygame.draw.circle(sc, (10, 12, 10), (sx, sy), 3, 1)
        # --- экран: тёмное зелёное стекло + скан-линии ---
        pygame.draw.rect(sc, (8, 16, 10), panel)
        for yy in range(panel.top + 2, panel.bottom, 4):
            pygame.draw.line(sc, (14, 30, 16), (panel.left, yy), (panel.right, yy), 1)
        oldc = sc.get_clip(); sc.set_clip(panel)
        # --- контент ---
        self._text(self.font_small, self.L("energy"), (150, 210, 165), x + 14, y + 8)
        pct = self.font_big.render(f"{int(self.power)}%", True, col)
        pct = pygame.transform.smoothscale(pct, (int(pct.get_width() * 0.6), int(pct.get_height() * 0.6)))
        sc.blit(pct, (x + 12, y + 28))
        usage = self.active_devices()
        self._text(self.font_tiny, self.L("usage"), (150, 210, 165), x + w - 104, y + 10)
        for i in range(5):
            c = col if i < usage else (24, 40, 28)
            pygame.draw.rect(sc, c, (x + w - 104 + i * 18, y + 32, 13, 18), border_radius=2)
        bar = pygame.Rect(x + 14, y + h - 16, w - 28, 8)
        pygame.draw.rect(sc, (18, 34, 22), bar, border_radius=3)
        pygame.draw.rect(sc, col, (bar.x, bar.y, int(bar.width * self.power / 100), bar.height), border_radius=3)
        # --- паучьи трещины по стеклу (статичные) ---
        ox, oy = x + int(w * 0.68), y + int(h * 0.42)
        for dx, dy in ((2, -34), (30, -8), (36, 20), (12, 36), (-26, 22), (-34, -6), (-16, -30)):
            pygame.draw.line(sc, (128, 158, 138), (ox, oy), (ox + dx, oy + dy), 1)
            mx2, my2 = ox + dx * 0.6, oy + dy * 0.6
            pygame.draw.line(sc, (74, 96, 80), (int(mx2), int(my2)),
                             (int(mx2 + dy * 0.18), int(my2 - dx * 0.18)), 1)
        pygame.draw.circle(sc, (150, 182, 160), (ox, oy), 2)                       # центр удара
        for cx2, cy2 in ((panel.left + 28, panel.bottom - 14), (panel.right - 44, panel.top + 20)):
            pygame.draw.line(sc, (92, 112, 98), (cx2, cy2), (cx2 + 8, cy2 + 6), 1)  # мелкие сколы
        # --- блик стекла ---
        glare = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.polygon(glare, (180, 220, 190, 20),
                            [(0, int(h * 0.2)), (int(w * 0.4), 0), (int(w * 0.62), 0), (0, int(h * 0.5))])
        sc.blit(glare, panel.topleft)
        sc.set_clip(oldc)
        pygame.draw.rect(sc, (40, 92, 52), panel, 2)                               # зелёная рамка экрана

    def _menu_noise(self, lo=14, hi=80):
        """Кадр серого шума (помехи камеры) на весь экран, или None без numpy."""
        if self._np is None:
            return None
        np = self._np
        noise = np.random.randint(lo, hi, (214, 120), dtype=np.uint8)
        rgb = np.stack([noise, noise, noise], axis=-1)
        surf = pygame.surfarray.make_surface(rgb)
        return pygame.transform.scale(surf, (WIDTH, HEIGHT))

    def _noise_surf(self, w, h, lo=10, hi=130):
        """Кадр серого шума заданного размера (или None без numpy)."""
        if self._np is None:
            return None
        np = self._np
        noise = np.random.randint(lo, hi, (max(1, w // 3), max(1, h // 3)), dtype=np.uint8)
        rgb = np.stack([noise, noise, noise], axis=-1)
        return pygame.transform.scale(pygame.surfarray.make_surface(rgb), (w, h))

    def _draw_cam_glitch(self, feed):
        """Лаг камеры: сплошная статика — комнату полностью не видно (как фон в меню)."""
        old = self.screen.get_clip()
        self.screen.set_clip(feed)
        noise = self._noise_surf(feed.width, feed.height)         # непрозрачная статика на весь фид
        if noise is not None:
            self.screen.blit(noise, feed.topleft)
        else:
            for _ in range(600):
                g = random.randint(20, 130)
                self.screen.fill((g, g, g), (random.randint(feed.left, feed.right),
                                             random.randint(feed.top, feed.bottom), 3, 3))
        # ползущая полоса развёртки поверх статики
        ry = feed.top + int((1 - (self.cam_glitch_timer % 0.5) / 0.5) * feed.height)
        pygame.draw.rect(self.screen, (120, 160, 120), (feed.left, ry, feed.width, 3))
        self.screen.set_clip(old)

    def draw_menu(self, mouse_pos, dt=0.0):
        self.menu_timer += dt
        # Фон — шум камеры
        bg = self._menu_noise(12, 74)
        if bg is not None:
            self.screen.blit(bg, (0, 0))
        else:
            self.screen.fill((16, 16, 18))
            for _ in range(500):
                g = random.randint(20, 70)
                self.screen.fill((g, g, g), (random.randint(0, WIDTH), random.randint(0, HEIGHT), 3, 2))

        # Равномерное затемнение всего фона (одинаково слева и справа)
        panel = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 120))
        self.screen.blit(panel, (0, 0))

        # Три ОГРОМНЫЕ фигуры справа впритык — морды доминируют, тела уходят за нижний
        # край; тёмные, дёрганные, лаганные; глаза мигают красным раз в 5 сек на 0.5 сек
        red_phase = (self.menu_timer % 5.0) < 0.5
        self._draw_menu_anim("elephant", (760, -90),  1400, red_phase)
        self._draw_menu_anim("hippo",    (1240, -70), 1400, red_phase)
        self._draw_menu_anim("tiger",    (1010, -120), 1560, red_phase)

        # Помехи поверх всего (и на тигре) — полупрозрачный шум
        ov = self._menu_noise(8, 64)
        if ov is not None:
            ov.set_alpha(72)
            self.screen.blit(ov, (0, 0))

        # Заголовок (моно-шрифт, слева)
        for i, word in enumerate(("Five", "Nights", "with", "Beasts")):
            self._text(self.font_title, word, (238, 238, 240), 88, 36 + i * 58)

        # Пункты меню слева с «>>» на наведении (локализовано)
        labels = {"new_game": self.L("new_game"),
                  "continue": f"{self.L('continue')} ({self.L('night')} {self.saved_night})",
                  "exit": self.L("exit")}
        for btn in self.buttons["menu"]:
            hover = btn.rect.collidepoint(mouse_pos)
            col = (245, 245, 245) if hover else (165, 165, 170)
            prefix = ">> " if hover else "   "
            self._text(self.font_menu, prefix + labels.get(btn.action, btn.text), col, btn.rect.x, btn.rect.y)

        # Версия слева и Настройки справа внизу (со стрелками «>>» на наведении)
        self._text(self.font_small, "Version 1.0", (140, 140, 145), 20, HEIGHT - 34)
        sh = self.settings_rect.collidepoint(mouse_pos)
        txt = (">> " if sh else "") + self.L("settings")
        surf = self.font_menu.render(txt, True, (245, 245, 245) if sh else (165, 165, 170))
        self.screen.blit(surf, surf.get_rect(bottomright=(WIDTH - 16, HEIGHT - 12)))

    def _draw_menu_anim(self, kind, midtop, h, red_phase):
        """Огромная фигура в меню: морда крупно, тело уходит за нижний край;
        тёмная, дёрганная, лаганная, с миганием глаз."""
        d = self.sprite_kind(kind, h).copy()
        d.fill((70, 70, 76, 255), special_flags=pygame.BLEND_RGB_MULT)    # затемняем
        jx, jy = random.randint(-4, 4), random.randint(-3, 3)             # дёрганье
        if random.random() < 0.06:
            jx += random.randint(-20, 20); jy += random.randint(-10, 10)  # глитч-скачок
        if random.random() > 0.04:                                        # редкое мерцание (лаг)
            rect = d.get_rect(midtop=(midtop[0] + jx, midtop[1] + jy))
            self.screen.blit(d, rect)
            if red_phase:                                                 # красное свечение глаз
                scale = h / 400.0
                gsz = int(h * 0.095)
                ge = pygame.transform.smoothscale(self.glow_red, (gsz, gsz))
                for ex, ey in MENU_EYES.get(kind, ((98, 66), (142, 66))):
                    gx = rect.x + int(ex * scale); gy = rect.y + int(ey * scale)
                    self.screen.blit(ge, ge.get_rect(center=(gx, gy)), special_flags=pygame.BLEND_RGB_ADD)

    def _box_btn(self, rect, label, mouse_pos):
        hover = rect.collidepoint(mouse_pos)
        pygame.draw.rect(self.screen, (58, 58, 72) if hover else (34, 34, 44), rect, border_radius=8)
        pygame.draw.rect(self.screen, (170, 170, 180) if hover else (80, 80, 92), rect, 2, border_radius=8)
        self._text(self.font_mid, label, WHITE, rect.centerx, rect.centery, center=True)

    def draw_settings(self, mouse_pos):
        bg = self._menu_noise(8, 46)
        if bg is not None:
            self.screen.blit(bg, (0, 0))
        else:
            self.screen.fill((12, 12, 15))
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 155))
        self.screen.blit(ov, (0, 0))

        self._text(self.font_title, self.L("settings"), (238, 238, 240), WIDTH // 2, 100, center=True)
        # Общий звук
        self._text(self.font_menu, self.L("master"), (222, 222, 228), 300, 234)
        self._box_btn(self.set_master_minus, "-", mouse_pos)
        self._text(self.font_mid, f"{int(self.master_vol * 100)}%", WHITE, 805, 250, center=True)
        self._box_btn(self.set_master_plus, "+", mouse_pos)
        # Музыка
        self._text(self.font_menu, self.L("music"), (222, 222, 228), 300, 322)
        self._box_btn(self.set_music_minus, "-", mouse_pos)
        self._text(self.font_mid, f"{int(self.music_vol * 100)}%", WHITE, 805, 338, center=True)
        self._box_btn(self.set_music_plus, "+", mouse_pos)
        # Язык — кнопка, открывающая список
        self._text(self.font_menu, self.L("language"), (222, 222, 228), 300, 416)
        r = self.set_lang_btn
        hov = r.collidepoint(mouse_pos) and not self.lang_picker_open
        pygame.draw.rect(self.screen, (58, 58, 66) if hov else (40, 40, 46), r, border_radius=8)
        pygame.draw.rect(self.screen, (150, 150, 160), r, 2, border_radius=8)
        self._text(self.font_small, lang.LANG_NAMES[self.lang] + "  ▾", WHITE, r.centerx, r.centery, center=True)
        # Назад
        self._box_btn(self.set_back, self.L("back"), mouse_pos)
        # Список языков поверх (если открыт)
        if self.lang_picker_open:
            self._draw_lang_picker(mouse_pos)

    def _lang_rows(self):
        """Прямоугольники строк списка языков."""
        x, w, rh = WIDTH // 2 - 160, 320, 46
        y0 = (HEIGHT - len(lang.LANGS) * rh) // 2 + 6
        return [(code, pygame.Rect(x, y0 + i * rh, w, rh - 6)) for i, code in enumerate(lang.LANGS)]

    def _draw_lang_picker(self, mouse_pos):
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 170))
        self.screen.blit(ov, (0, 0))
        rows = self._lang_rows()
        panel = rows[0][1].union(rows[-1][1]).inflate(40, 40)
        pygame.draw.rect(self.screen, (18, 18, 22), panel, border_radius=12)
        pygame.draw.rect(self.screen, (150, 150, 160), panel, 2, border_radius=12)
        self._text(self.font_menu, self.L("language"), (232, 232, 238), panel.centerx, panel.top - 24, center=True)
        for code, rr in rows:
            hov = rr.collidepoint(mouse_pos)
            cur = (code == self.lang)
            if hov or cur:
                pygame.draw.rect(self.screen, (70, 90, 70) if cur else (48, 48, 56), rr, border_radius=6)
            col = (255, 255, 255) if (hov or cur) else (180, 180, 188)
            prefix = "> " if cur else "  "
            self._text(self.font_small, prefix + lang.LANG_NAMES[code], col, rr.centerx, rr.centery, center=True)

    def settings_click(self, pos):
        # Список языков открыт — обрабатываем его первым (модально)
        if self.lang_picker_open:
            for code, rr in self._lang_rows():
                if rr.collidepoint(pos):
                    self.lang = code
                    self.save_progress()
                    self.lang_picker_open = False
                    self.play("click")
                    return
            self.lang_picker_open = False       # клик мимо — закрыть список
            self.play("click")
            return
        if self.set_lang_btn.collidepoint(pos):  # открыть список языков
            self.lang_picker_open = True
            self.play("click")
            return
        if self.set_master_minus.collidepoint(pos):
            self.master_vol = max(0.0, round(self.master_vol - 0.1, 1))
        elif self.set_master_plus.collidepoint(pos):
            self.master_vol = min(1.0, round(self.master_vol + 0.1, 1))
        elif self.set_music_minus.collidepoint(pos):
            self.music_vol = max(0.0, round(self.music_vol - 0.1, 1))
        elif self.set_music_plus.collidepoint(pos):
            self.music_vol = min(1.0, round(self.music_vol + 0.1, 1))
        elif self.set_back.collidepoint(pos):
            self.save_progress()
            self.state = "menu"
            self.play("click")
            return
        else:
            return
        self.apply_volume()
        self.play("click")

    def draw_nightintro(self):
        """Заставка ночи: чёрный экран, «12 AM» и «Night N» лаганно проявляются."""
        self.screen.fill((4, 4, 6))
        p = min(1.0, 0.22 + self.intro_timer * 0.5)   # со временем текст стабильнее
        if random.random() < p:                        # мерцание (лаг-эффект)
            jx = random.randint(-3, 3) if random.random() < 0.35 else 0
            self._text(self.font_title, "12 AM", (232, 232, 236), WIDTH // 2 + jx, HEIGHT // 2 - 46, center=True)
            self._text(self.font_menu, f"{self.L('night')} {self.current_night}", (208, 208, 214),
                       WIDTH // 2 + jx, HEIGHT // 2 + 46, center=True)

    def draw_jumpscare(self):
        """Скример: огромная трясущаяся голова аниматроника + мигающий свет."""
        flash = int(self.jumpscare_timer * 16) % 2 == 0        # мигает ~8 раз/сек
        self.screen.fill((66, 6, 6) if flash else (4, 4, 6))
        if self.jumpscare_sprite is not None:
            spr = self.jumpscare_sprite
            sx = random.randint(-22, 22)                        # тряска головы
            sy = random.randint(-16, 16)
            head_y = int(0.185 * spr.get_height())              # центр головы в спрайте
            rect = spr.get_rect()
            rect.centerx = WIDTH // 2 + sx
            rect.top = HEIGHT // 2 - head_y + sy
            self.screen.blit(spr, rect)
        if flash:                                              # яркая вспышка света
            ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            ov.fill((255, 255, 255, 55))
            self.screen.blit(ov, (0, 0))

    def draw_poweroff(self, mx):
        """Отключение питания: тьма, потом мигающие красные глаза в правом проходе."""
        self.draw_office(mx)
        dark = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dark.fill((0, 0, 0, 238))                               # почти полная темнота
        self.screen.blit(dark, (0, 0))
        # Через 10 сек — два красных глаза мигают в правом проёме
        if self.poweroff_timer >= 10.0 and int(self.poweroff_timer * 4) % 2 == 0:
            o = RIGHT_OPENING.move(-int(self.view_x), 0)
            ey = o.centery
            for dx in (-30, 30):
                cx = o.centerx + dx
                pygame.draw.circle(self.screen, (70, 0, 0), (cx, ey), 16)
                pygame.draw.circle(self.screen, (255, 40, 24), (cx, ey), 12)
                pygame.draw.circle(self.screen, (255, 210, 190), (cx, ey), 4)

    def draw_lose(self, mouse_pos):
        # Фон как в меню: шум камеры + затемнение + помехи поверх (без фигур)
        bg = self._menu_noise(12, 74)
        if bg is not None:
            self.screen.blit(bg, (0, 0))
        else:
            self.screen.fill((16, 16, 18))
        panel = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 140))
        self.screen.blit(panel, (0, 0))
        ov = self._menu_noise(8, 64)
        if ov is not None:
            ov.set_alpha(72)
            self.screen.blit(ov, (0, 0))
        # GAME OVER по центру сверху + кнопки по центру под ним (со стрелками «>>»)
        self._text(self.font_title, "GAME OVER", (232, 70, 60), WIDTH // 2, 140, center=True)
        lbl = {"retry": self.L("retry"), "menu": self.L("to_menu")}
        for btn in self.buttons["lose"]:
            hover = btn.rect.collidepoint(mouse_pos)
            col = (245, 245, 245) if hover else (165, 165, 170)
            prefix = ">> " if hover else ""
            self._text(self.font_menu, prefix + lbl.get(btn.action, btn.text),
                       col, btn.rect.centerx, btn.rect.centery, center=True)

    def draw_won_night(self, mouse_pos):
        # Чистый экран 6:00 AM — без надписей, только часы + тёплое свечение
        self.screen.fill((6, 6, 9))
        self.screen.blit(self.glow, self.glow.get_rect(center=(WIDTH // 2, HEIGHT // 2)),
                         special_flags=pygame.BLEND_RGB_ADD)
        self._text(self.font_big, "6 AM", (240, 228, 185), WIDTH // 2, HEIGHT // 2, center=True)

    def draw_victory(self, mouse_pos):
        # Костцена: зарплатный чек на $150 на чёрном фоне
        self.screen.fill(BLACK)
        self._text(self.font_mid, self.L("victory_title"), GREEN, WIDTH // 2, 60, center=True)

        cw, ch = 700, 300
        chk = pygame.Rect(WIDTH // 2 - cw // 2, 120, cw, ch)
        ink, ink2, rule = (40, 38, 34), (96, 90, 78), (150, 146, 132)
        pygame.draw.rect(self.screen, (16, 16, 16), chk.move(9, 9), border_radius=6)   # тень
        pygame.draw.rect(self.screen, (236, 230, 214), chk, border_radius=6)           # бумага чека
        pygame.draw.rect(self.screen, (196, 208, 196), (chk.x, chk.y, cw, 46))         # цветная шапка
        pygame.draw.rect(self.screen, (120, 116, 104), chk, 2, border_radius=6)
        for yy in range(chk.top + 10, chk.bottom - 6, 13):                             # перфорация слева
            pygame.draw.circle(self.screen, BLACK, (chk.left, yy), 2)
        # шапка: бренд, номер, заголовок
        self._text(self.font_small, "FREDDY BEASTS PIZZERIA", ink, chk.left + 26, chk.top + 12)
        self._text(self.font_tiny, "No. 0005", ink2, chk.right - 120, chk.top + 16)
        self._text(self.font_menu, self.L("paycheck"), (170, 44, 40), chk.centerx, chk.top + 74, center=True)
        pygame.draw.line(self.screen, rule, (chk.left + 24, chk.top + 104), (chk.right - 24, chk.top + 104), 1)
        # Выплатить: Ночной сторож
        self._text(self.font_tiny, self.L("pay_to") + ":", ink2, chk.left + 28, chk.top + 118)
        self._text(self.font_mid, self.L("night_guard"), ink, chk.left + 28, chk.top + 136)
        pygame.draw.line(self.screen, rule, (chk.left + 28, chk.top + 176), (chk.right - 220, chk.top + 176), 1)
        # сумма в рамке
        amt = pygame.Rect(chk.right - 194, chk.top + 118, 168, 62)
        pygame.draw.rect(self.screen, (250, 249, 242), amt)
        pygame.draw.rect(self.screen, (60, 120, 70), amt, 2)
        self._text(self.font_big, "$150", (34, 104, 48), amt.centerx, amt.centery, center=True)
        # памятка
        self._text(self.font_small, self.L("for_nights"), ink2, chk.left + 28, chk.bottom - 84)
        # дата + подпись
        self._text(self.font_tiny, self.L("date") + ": 13.11.1993", ink2, chk.left + 28, chk.bottom - 40)
        self._text(self.font_tiny, self.L("signature") + ":", ink2, chk.right - 250, chk.bottom - 44)
        sx0, sy0 = chk.right - 170, chk.bottom - 26
        pygame.draw.lines(self.screen, (40, 40, 90), False,
                          [(sx0, sy0), (sx0 + 14, sy0 - 16), (sx0 + 26, sy0 + 4),
                           (sx0 + 42, sy0 - 14), (sx0 + 64, sy0 + 6), (sx0 + 96, sy0 - 8)], 2)
        # штамп «PAID»
        stamp = pygame.transform.rotozoom(self.font_big.render("PAID", True, (200, 42, 38)), 16, 1.0)
        stamp.set_alpha(140)
        self.screen.blit(stamp, stamp.get_rect(center=(chk.centerx - 40, chk.bottom - 40)))

        # благодарность + кнопка в меню
        self._text(self.font_small, self.L("thanks_service"), (130, 220, 150), WIDTH // 2, chk.bottom + 44, center=True)
        for btn in self.buttons["victory"]:
            hover = btn.rect.collidepoint(mouse_pos)
            col = (245, 245, 245) if hover else (165, 165, 170)
            self._text(self.font_menu, (">> " if hover else "") + self.L("to_menu"),
                       col, btn.rect.centerx, btn.rect.centery, center=True)

    def _text(self, font, text, color, x, y, center=False):
        surf = font.render(text, True, color)
        rect = surf.get_rect()
        if center:
            rect.center = (x, y)
        else:
            rect.topleft = (x, y)
        self.screen.blit(surf, rect)

    def draw_phone_call_ui(self, mouse_pos):
        """Кнопки ANSWER / DON'T ANSWER во время звонка + подпись при разговоре."""
        now = pygame.time.get_ticks()
        if self.phone_ring_on:
            pulse = 0.5 + 0.5 * math.sin(now * 0.006)
            # плашка «входящий звонок»
            self._text(self.font_mid, "( ( (  " + self.L("incoming_call") + "  ) ) )",
                       (255, 220 + int(30 * pulse), 90), WIDTH // 2, 22, center=True)
            for rect, label, base, hot in (
                    (self.answer_rect, self.L("answer"), (26, 92, 40), (60, 200, 90)),
                    (self.ignore_rect, self.L("dont_answer"), (96, 30, 30), (210, 70, 60))):
                hov = rect.collidepoint(mouse_pos)
                col = hot if hov else base
                glow = int(60 * pulse)
                fill = tuple(min(255, c + glow) for c in col)
                pygame.draw.rect(self.screen, fill, rect, border_radius=10)
                pygame.draw.rect(self.screen, hot, rect, 2, border_radius=10)
                self._text(self.font_small, label, (245, 245, 245),
                           rect.centerx, rect.centery, center=True)
        elif now < self.phone_talk_until:
            pulse = 0.5 + 0.5 * math.sin(now * 0.02)
            self._text(self.font_small, "- " + self.L("phone_speaking") + " -",
                       (120 + int(120 * pulse), 200, 120), WIDTH // 2, 24, center=True)

    # -- УПРАВЛЕНИЕ -----------------------------------------------------------

    def handle_key(self, key):
        if key == pygame.K_a:
            self.left_door_closed = not self.left_door_closed
            self.play("button")
        elif key == pygame.K_d:
            self.right_door_closed = not self.right_door_closed
            self.play("button")
        elif key == pygame.K_q:
            self.left_light = not self.left_light
            self.play("click")
            if self.left_light and self._light_reveals("left"):
                self.play("sting")
        elif key == pygame.K_e:
            self.right_light = not self.right_light
            self.play("click")
            if self.right_light and self._light_reveals("right"):
                self.play("sting")
        elif key == pygame.K_s:
            self.vent_sealed = not self.vent_sealed
            self.play("button")
        elif key == pygame.K_w:
            self.vent_light = not self.vent_light
            self.play("click")
            if self.vent_light and self._light_reveals("vent"):
                self.play("sting")
        elif key == pygame.K_SPACE:
            self.camera_up = not self.camera_up
            self.play("camera")
        elif key == pygame.K_f and self.camera_up:
            self.cam_flash = not self.cam_flash
            self.play("click")
        # Камеры переключаются ТОЛЬКО кликом по камере на плане (стрелки убраны)

    def handle_key_dead(self, key):
        """При отключении питания: клавиши только щёлкают, но не работают."""
        if key in (pygame.K_a, pygame.K_d, pygame.K_q, pygame.K_e,
                   pygame.K_s, pygame.K_w, pygame.K_SPACE, pygame.K_f):
            self.play("click")

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.window = pygame.display.set_mode((WIDTH, HEIGHT))

    def _fs_geom(self):
        """Масштаб и отступы холста внутри окна (сохраняя пропорции)."""
        ww, wh = self.window.get_size()
        scale = min(ww / WIDTH, wh / HEIGHT)
        sw, sh = int(WIDTH * scale), int(HEIGHT * scale)
        return scale, (ww - sw) // 2, (wh - sh) // 2, sw, sh

    def _present(self):
        """Показать холст: 1:1 в окне, чётко (nearest) и с полями на полном экране."""
        if self.fullscreen:
            scale, ox, oy, sw, sh = self._fs_geom()
            self.window.fill((0, 0, 0))
            self.window.blit(pygame.transform.scale(self.canvas, (sw, sh)), (ox, oy))
        else:
            self.window.blit(self.canvas, (0, 0))
        pygame.display.flip()

    def _map_mouse(self, pos):
        """Координаты мыши из окна → в координаты холста 1280x720."""
        if not self.fullscreen:
            return pos
        scale, ox, oy, sw, sh = self._fs_geom()
        return (int((pos[0] - ox) / scale), int((pos[1] - oy) / scale))

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            mouse_pos = self._map_mouse(pygame.mouse.get_pos())

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_F11 or (event.key == pygame.K_f and
                            (event.mod & (pygame.KMOD_META | pygame.KMOD_ALT))):
                        self.toggle_fullscreen()                # F11 или Cmd+F / Alt+F — полный экран
                    elif event.key == pygame.K_ESCAPE:
                        if self.state == "menu":
                            self.running = False
                        else:
                            self.state = "menu"
                            self.stop_loops()
                    elif self.state == "play":
                        self.handle_key(event.key)
                    elif self.state == "poweroff":
                        self.handle_key_dead(event.key)   # только звук, кнопки мертвы
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.state == "play":
                        if self.phone_ring_on and self.answer_rect.collidepoint(mouse_pos):
                            self.phone_answer()
                        elif self.phone_ring_on and self.ignore_rect.collidepoint(mouse_pos):
                            self.phone_ignore()
                        elif self.camera_up:
                            if self.cam_anim > 0.9:          # планшет поднят — кликаем камеры
                                self.tablet_click(mouse_pos)
                        else:
                            self.office_click(mouse_pos)
                    elif self.state == "poweroff":
                        self.office_click_dead(mouse_pos)  # только звук, кнопки мертвы
                    elif self.state == "settings":
                        self.settings_click(mouse_pos)
                    elif self.state == "menu" and self.settings_rect.collidepoint(mouse_pos):
                        self.state = "settings"
                        self.lang_picker_open = False
                    else:
                        action = self.button_at(mouse_pos)
                        if action:
                            self.do_action(action)

            self.pan(dt, mouse_pos[0])
            self.update(dt)
            self.update_menu_music()

            if self.state == "menu":
                self.draw_menu(mouse_pos, dt)
            elif self.state == "settings":
                self.draw_settings(mouse_pos)
            elif self.state == "nightintro":
                self.draw_nightintro()
            elif self.state == "jumpscare":
                self.draw_jumpscare()
            elif self.state == "poweroff":
                self.draw_poweroff(mouse_pos[0])
            elif self.state == "play":
                self.draw_office(mouse_pos[0])
                if self.cam_anim > 0.005:
                    self.draw_camera_tablet()
                self.draw_hud()
                self.draw_phone_call_ui(mouse_pos)
            elif self.state == "lose":
                self.draw_office(mouse_pos[0])
                self.draw_hud()
                self.draw_lose(mouse_pos)
            elif self.state == "won_night":
                self.draw_won_night(mouse_pos)
            elif self.state == "victory":
                self.draw_victory(mouse_pos)

            self._present()

        pygame.quit()


if __name__ == "__main__":
    Game().run()

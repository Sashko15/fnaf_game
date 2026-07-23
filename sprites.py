# -*- coding: utf-8 -*-
"""
Спрайты аниматроников — жуткие роботы в полный рост.

Каждый: голова с чертами животного + металлический торс, руки с локтями и
кистями, ноги с коленями и ступнями, светящиеся глаза, острые зубы.
Аниматроники: Слон, Тигр, Бегемот.
"""

import random
import pygame

try:
    import numpy as np
    HAS_NP = True
except Exception:
    HAS_NP = False

_rng = random.Random(42)


def _canvas(w=240, h=400):
    return pygame.Surface((w, h), pygame.SRCALPHA)


def _rivets(s, points, color=(72, 72, 82)):
    for x, y in points:
        pygame.draw.circle(s, (28, 28, 34), (x + 1, y + 1), 4)   # тень
        pygame.draw.circle(s, color, (x, y), 3)
        pygame.draw.circle(s, (150, 150, 162), (x - 1, y - 1), 1)  # блик


def _robot_eye(s, cx, cy, r, glow=(255, 60, 46)):
    """Глубокая тёмная глазница + металлический ободок + жуткий светящийся зрачок."""
    pygame.draw.circle(s, (5, 5, 8), (cx, cy), r + 4)            # глубокая тьма глазницы
    pygame.draw.circle(s, (36, 36, 44), (cx, cy), r + 4, 3)      # металлическое веко
    pygame.draw.circle(s, (12, 12, 16), (cx, cy), r)
    pygame.draw.circle(s, tuple(int(c * 0.45) for c in glow), (cx, cy), int(r * 0.7))  # ореол
    pygame.draw.circle(s, glow, (cx, cy), max(4, r // 2))        # зрачок
    pygame.draw.circle(s, (255, 244, 228), (cx, cy), max(2, r // 4))  # яркий центр


def _crack(s, x1, y1, x2, y2, col=(16, 16, 20)):
    """Зазубренная трещина."""
    n = 7
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((x1 + (x2 - x1) * t + _rng.randint(-4, 4),
                    y1 + (y2 - y1) * t + _rng.randint(-4, 4)))
    pygame.draw.lines(s, col, False, pts, 2)


def _finish(s, seed=0):
    """Постобработка: объёмное затенение (свет сверху) + грязь/потёртости."""
    if not HAS_NP:
        return s
    rng = np.random.default_rng(seed)
    w, h = s.get_size()
    px = pygame.surfarray.pixels3d(s)
    al = pygame.surfarray.pixels_alpha(s)
    mask = al > 12
    # объём: сверху светлее, снизу темнее; по краям темнее
    grad = np.linspace(1.12, 0.5, h)[None, :]
    xc = np.linspace(-1, 1, w)[:, None]
    grad = grad * (1.0 - 0.24 * xc ** 2)
    # грязь: мелкая малоконтрастная зернистость (без блоков/«полосок»)
    nn = rng.uniform(0.9, 1.0, (w, h))
    shade = grad * nn
    for c in range(3):
        ch = px[:, :, c].astype(np.float32) * shade
        px[:, :, c] = np.where(mask, np.clip(ch, 0, 255), px[:, :, c]).astype(np.uint8)
    del px, al
    return s


def _tooth(s, x, top, w, h, up=True, col=(228, 226, 214)):
    if up:
        pygame.draw.polygon(s, col, [(x, top), (x + w, top), (x + w / 2, top + h)])
    else:
        pygame.draw.polygon(s, col, [(x, top), (x + w, top), (x + w / 2, top - h)])


def _draw_body(s, body, dark, metal, cx=120):
    """Округлое пузатое тело (как у Фредди): толстые лапы, большие ступни."""
    light = tuple(min(255, c + 24) for c in body)

    # Шея
    pygame.draw.rect(s, dark, (cx - 16, 118, 32, 30))

    # Ноги (толстые округлые: бедро → колено → голень → большая ступня)
    for sgn in (-1, 1):
        lx = cx + sgn * 26
        pygame.draw.circle(s, metal, (lx, 300), 13)                    # тазобедренный сустав
        pygame.draw.circle(s, dark, (lx, 300), 13, 2)
        pygame.draw.ellipse(s, body, (lx - 20, 296, 40, 58))          # бедро (толстое)
        pygame.draw.circle(s, metal, (lx, 352), 12)                    # колено
        pygame.draw.circle(s, dark, (lx, 352), 12, 2)
        pygame.draw.ellipse(s, body, (lx - 17, 348, 34, 48))         # голень
        pygame.draw.ellipse(s, dark, (lx - 27, 378, 60, 22))         # большая ступня
        pygame.draw.ellipse(s, body, (lx - 25, 375, 56, 20))
        for f in (-15, 0, 15):
            pygame.draw.circle(s, dark, (lx + f, 392), 4)           # пальцы стопы

    # Таз/пояс
    pygame.draw.rect(s, dark, (cx - 36, 276, 72, 22), border_radius=9)

    # Большой округлый живот
    belly = pygame.Rect(cx - 60, 144, 120, 138)
    pygame.draw.ellipse(s, body, belly)
    pygame.draw.ellipse(s, dark, belly, 2)
    pygame.draw.ellipse(s, light, (cx - 40, 192, 80, 82))            # светлая пузо-панель
    pygame.draw.ellipse(s, dark, (cx - 40, 192, 80, 82), 1)
    _rivets(s, [(cx - 46, 210), (cx + 46, 210), (cx - 40, 262), (cx + 40, 262)])

    # Руки (толстые округлые: плечо → локоть → предплечье → круглая кисть с пальцами)
    for sgn in (-1, 1):
        ax = cx + sgn * 70
        pygame.draw.circle(s, body, (cx + sgn * 54, 166), 22)        # круглое плечо-накладка
        pygame.draw.circle(s, dark, (cx + sgn * 54, 166), 22, 2)
        pygame.draw.ellipse(s, body, (ax - 16, 160, 32, 58))         # плечо
        pygame.draw.circle(s, metal, (ax, 220), 13)                   # локоть
        pygame.draw.circle(s, dark, (ax, 220), 13, 2)
        pygame.draw.ellipse(s, body, (ax - 15, 218, 30, 54))         # предплечье
        pygame.draw.circle(s, body, (ax, 286), 17)                    # круглая кисть
        pygame.draw.circle(s, dark, (ax, 286), 17, 1)
        for f in (-10, 0, 10):
            pygame.draw.ellipse(s, dark, (ax + f - 4, 294, 9, 22))   # пальцы

    # Бабочка сверху живота
    pygame.draw.polygon(s, (26, 26, 32), [(cx - 24, 150), (cx - 4, 161), (cx - 24, 172)])
    pygame.draw.polygon(s, (26, 26, 32), [(cx + 24, 150), (cx + 4, 161), (cx + 24, 172)])
    pygame.draw.circle(s, (26, 26, 32), (cx, 161), 6)


def make_elephant():
    """Слон-робот в полный рост."""
    s = _canvas()
    body = (98, 100, 110); dark = (60, 62, 72); metal = (140, 142, 152)
    _draw_body(s, body, dark, metal)
    hx, hy, hr = 120, 74, 58

    # Уши-пластины
    pygame.draw.ellipse(s, body, (hx - 92, hy - 44, 66, 96))
    pygame.draw.ellipse(s, body, (hx + 26, hy - 44, 66, 96))
    pygame.draw.ellipse(s, dark, (hx - 80, hy - 32, 44, 72))
    pygame.draw.ellipse(s, dark, (hx + 36, hy - 32, 44, 72))

    # Голова
    pygame.draw.circle(s, body, (hx, hy), hr)
    pygame.draw.circle(s, dark, (hx, hy), hr, 2)

    # Злые брови
    pygame.draw.polygon(s, dark, [(hx - 40, hy - 16), (hx - 8, hy - 4), (hx - 8, hy + 2), (hx - 40, hy - 8)])
    pygame.draw.polygon(s, dark, [(hx + 40, hy - 16), (hx + 8, hy - 4), (hx + 8, hy + 2), (hx + 40, hy - 8)])

    # Хобот (сегментированный)
    pygame.draw.rect(s, body, (hx - 12, hy + 6, 24, 80), border_radius=8)
    pygame.draw.rect(s, dark, (hx - 12, hy + 6, 24, 80), 2, border_radius=8)
    for yy in range(int(hy + 18), int(hy + 82), 12):
        pygame.draw.line(s, dark, (hx - 11, yy), (hx + 11, yy), 2)

    # Острые бивни
    pygame.draw.polygon(s, (216, 212, 196), [(hx - 26, hy + 40), (hx - 12, hy + 46), (hx - 20, hy + 82)])
    pygame.draw.polygon(s, (216, 212, 196), [(hx + 26, hy + 40), (hx + 12, hy + 46), (hx + 20, hy + 82)])

    _crack(s, hx - 34, hy - 28, hx - 8, hy + 42)       # трещины
    _crack(s, 100, 208, 110, 284)
    _finish(s, seed=11)                                 # объём + грязь
    _robot_eye(s, hx - 22, hy - 6, 15)                  # глаза поверх (ярко светятся)
    _robot_eye(s, hx + 22, hy - 6, 15)
    return s


def make_tiger(eye=(255, 200, 40)):
    """Тигр-робот в полный рост."""
    s = _canvas()
    body = (176, 100, 34); dark = (20, 18, 18); rust = (110, 64, 24); muzzle = (206, 196, 180)
    _draw_body(s, body, dark, rust)
    hx, hy, hr = 120, 74, 60

    # Уши
    pygame.draw.circle(s, body, (hx - 34, hy - 46), 22)
    pygame.draw.circle(s, body, (hx + 34, hy - 46), 22)
    pygame.draw.circle(s, dark, (hx - 34, hy - 46), 11)
    pygame.draw.circle(s, dark, (hx + 34, hy - 46), 11)

    # Голова
    pygame.draw.circle(s, body, (hx, hy), hr)
    pygame.draw.circle(s, rust, (hx, hy), hr, 2)
    pygame.draw.line(s, dark, (hx, hy - 58), (hx, hy - 38), 5)
    pygame.draw.line(s, dark, (hx - 30, hy - 48), (hx - 22, hy - 26), 4)
    pygame.draw.line(s, dark, (hx + 30, hy - 48), (hx + 22, hy - 26), 4)

    # Злые брови
    pygame.draw.polygon(s, dark, [(hx - 40, hy - 18), (hx - 8, hy - 6), (hx - 8, hy - 1), (hx - 40, hy - 10)])
    pygame.draw.polygon(s, dark, [(hx + 40, hy - 18), (hx + 8, hy - 6), (hx + 8, hy - 1), (hx + 40, hy - 10)])

    # Морда + оскал
    pygame.draw.ellipse(s, muzzle, (hx - 38, hy + 2, 76, 54))
    pygame.draw.rect(s, (18, 14, 14), (hx - 28, hy + 36, 56, 20), border_radius=4)
    for tx in range(int(hx - 24), int(hx + 22), 10):
        _tooth(s, tx, hy + 36, 8, 13, up=True)
    _tooth(s, hx - 28, hy + 36, 11, 24)
    _tooth(s, hx + 16, hy + 36, 11, 24)
    pygame.draw.polygon(s, (28, 22, 22), [(hx - 8, hy + 12), (hx + 8, hy + 12), (hx, hy + 22)])

    _crack(s, hx + 30, hy - 34, hx + 8, hy + 30)
    _crack(s, 96, 202, 108, 272)
    _finish(s, seed=22)
    _robot_eye(s, hx - 22, hy - 8, 15, glow=eye)
    _robot_eye(s, hx + 22, hy - 8, 15, glow=eye)
    return s


def make_hippo():
    """Бегемот-робот в полный рост."""
    s = _canvas()
    body = (108, 88, 122); dark = (74, 58, 88); metal = (150, 130, 162)
    _draw_body(s, body, dark, metal)
    hx, hy, hr = 120, 76, 60

    # Маленькие уши
    pygame.draw.circle(s, body, (hx - 46, hy - 44), 13)
    pygame.draw.circle(s, body, (hx + 46, hy - 44), 13)
    pygame.draw.circle(s, dark, (hx - 46, hy - 44), 6)
    pygame.draw.circle(s, dark, (hx + 46, hy - 44), 6)

    # Широкая голова
    pygame.draw.ellipse(s, body, (hx - 70, hy - 46, 140, 118))
    pygame.draw.ellipse(s, dark, (hx - 70, hy - 46, 140, 118), 2)

    # Огромная зубастая пасть (ровный ряд зубов)
    mouth = pygame.Rect(hx - 52, hy + 8, 104, 58)
    pygame.draw.rect(s, (14, 10, 16), mouth, border_radius=14)
    pygame.draw.rect(s, (40, 30, 46), mouth, 2, border_radius=14)
    n = 8
    tw = (mouth.width - 20) // n                 # одинаковая ширина зубов
    x_start = mouth.left + 10
    for i in range(n):
        tx = x_start + i * tw
        _tooth(s, tx, mouth.top + 2, tw - 2, 16, up=True)      # верхний ряд
        _tooth(s, tx, mouth.bottom - 2, tw - 2, 16, up=False)  # нижний ряд
    # Симметричные клыки
    _tooth(s, mouth.left + 6, mouth.bottom - 2, 14, 26, up=False)
    _tooth(s, mouth.right - 20, mouth.bottom - 2, 14, 26, up=False)

    # Ноздри и брови
    pygame.draw.circle(s, (36, 28, 42), (hx - 16, hy - 8), 6)
    pygame.draw.circle(s, (36, 28, 42), (hx + 16, hy - 8), 6)
    pygame.draw.polygon(s, dark, [(hx - 46, hy - 24), (hx - 10, hy - 14), (hx - 10, hy - 9), (hx - 46, hy - 18)])
    pygame.draw.polygon(s, dark, [(hx + 46, hy - 24), (hx + 10, hy - 14), (hx + 10, hy - 9), (hx + 46, hy - 18)])

    _crack(s, hx - 40, hy - 28, hx - 12, hy + 18)
    _crack(s, 100, 214, 112, 288)
    _finish(s, seed=33)
    _robot_eye(s, hx - 26, hy - 26, 14, glow=(255, 56, 44))
    _robot_eye(s, hx + 26, hy - 26, 14, glow=(255, 56, 44))
    return s


BUILDERS = {
    "elephant": make_elephant,
    "tiger":     make_tiger,
    "tiger_red": lambda: make_tiger(eye=(255, 40, 28)),   # для скримера при отключении питания
    "hippo":    make_hippo,
}


def build_all():
    return {name: fn() for name, fn in BUILDERS.items()}

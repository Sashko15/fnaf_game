# -*- coding: utf-8 -*-
"""
Генератор звуков на основе ШУМА с фильтрами (numpy) — звучит реалистичнее,
чем чистые синусоиды. Пишет WAV в папку sounds/.
Запуск:  python3 gen_sounds.py
"""
import os, wave
import numpy as np

RATE = 22050
SND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")
os.makedirs(SND, exist_ok=True)
rng = np.random.default_rng(7)


def save(name, x):
    x = np.clip(x, -1, 1)
    data = (x * 32767).astype("<i2").tobytes()
    with wave.open(os.path.join(SND, name + ".wav"), "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(data)


def white(n):
    return rng.uniform(-1, 1, n)


def brown(n):
    b = np.cumsum(white(n))
    b -= b.mean()
    return b / (np.max(np.abs(b)) + 1e-9)


def fftfilt(x, gains):
    """Фильтрация через FFT: gains(freqs)->массив коэффициентов."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    return np.fft.irfft(X * gains(f), len(x))


def lp(fc, order=2):
    return lambda f: 1.0 / (1.0 + (f / fc) ** (2 * order))


def hp(fc, order=2):
    return lambda f: (f / fc) ** (2 * order) / (1.0 + (f / fc) ** (2 * order))


def bp(lo, hi):
    L, H = lp(hi), hp(lo)
    return lambda f: L(f) * H(f)


def env(n, atk=0.005, rel=0.1):
    e = np.ones(n)
    a, r = int(atk * RATE), int(rel * RATE)
    if a > 0: e[:a] = np.linspace(0, 1, a)
    if r > 0: e[-r:] *= np.linspace(1, 0, r)
    return e


def modal(n, freqs, decays, amps):
    """Модальный синтез: сумма затухающих синусов (как звенит металл/колокол)."""
    t = np.arange(n) / RATE
    out = np.zeros(n)
    for fr, dc, am in zip(freqs, decays, amps):
        out += am * np.sin(2 * np.pi * fr * t + rng.uniform(0, 6.28)) * np.exp(-t * dc)
    return out


def norm(x, peak=0.9):
    return x / (np.max(np.abs(x)) + 1e-9) * peak


def loopify(x, fade=0.06):
    """Сделать петлю бесшовной: смешать хвост с началом."""
    f = int(fade * RATE)
    a = x[:len(x) - f].copy()
    tail = x[len(x) - f:]
    a[:f] = a[:f] * np.linspace(0, 1, f) + tail * np.linspace(1, 0, f)
    return a


# --- Вентилятор: воздушное «шшш» + низкий гул мотора ---
n = int(RATE * 2.5); t = np.arange(n) / RATE
air = fftfilt(white(n), bp(140, 1600))
rumble = fftfilt(brown(n), lp(170, 2))
mod = 0.86 + 0.14 * np.sin(2 * np.pi * 6 * t)          # лёгкая пульсация лопастей
save("fan", loopify(norm(air * 0.5 * mod + rumble * 0.7, 0.5)))

# --- Эмбиент: очень низкий гул комнаты + зловещие обертоны ---
n = int(RATE * 4); t = np.arange(n) / RATE
low = fftfilt(brown(n), lp(120, 2))
tone = 0.14 * np.sin(2 * np.pi * 49 * t) + 0.11 * np.sin(2 * np.pi * 49.6 * t) + 0.07 * np.sin(2 * np.pi * 73 * t)
save("ambient", loopify(norm(low * 0.8 + tone, 0.4)))

# Тяжёлый механический щелчок кнопки-выключателя (контакт + корпус + реле/пружина)
def _switch(nn):
    tt = np.arange(nn) / RATE
    click = fftfilt(white(nn) * np.exp(-tt * 300), bp(1500, 7000)) * 0.7               # контакт
    tock = (np.sin(2 * np.pi * 220 * tt) * np.exp(-tt * 80)
            + 0.6 * np.sin(2 * np.pi * 140 * tt) * np.exp(-tt * 70)) * 0.6              # «ток» корпуса
    relay = fftfilt(white(nn) * np.exp(-tt * 180), bp(800, 4000)) * 0.4                # реле/пружина
    return click + tock + relay

# --- Дверь: щелчок кнопки → тяжёлая ЖЕЛЕЗНАЯ дверь захлопывается (удар + звон + реверб) ---
n = int(RATE * 0.7); t = np.arange(n) / RATE
drop = fftfilt(white(n), bp(400, 2500)) * np.exp(-t * 9) * 0.10           # скрежет опускания
hi = int(0.10 * RATE); th = np.arange(n - hi) / RATE                      # УДАР захлопывания
bang = fftfilt(white(n - hi) * np.exp(-th * 45), bp(150, 7000)) * 0.9     # широкополосный «БАНГ»
sub = (np.sin(2 * np.pi * 46 * th) + 0.7 * np.sin(2 * np.pi * 33 * th)) * np.exp(-th * 9)   # «вуумп» массы
ring = modal(n - hi, [190, 300, 470, 700, 1050, 1600, 2300],
             [3, 4, 5, 7, 10, 14, 20], [1, 0.8, 0.6, 0.5, 0.35, 0.25, 0.18]) * np.exp(-th * 4.5)  # железный звон
thunk = np.sin(2 * np.pi * 95 * th) * np.exp(-th * 24) * 0.6              # контакт с рамой
hit = np.zeros(n); hit[hi:] = bang * 0.8 + sub + ring * 0.7 + thunk
s0 = drop + hit
swn = int(0.08 * RATE); s0[:swn] += _switch(swn) * 0.9                    # щелчок кнопки в начале
rev = np.zeros(n)                                                         # реверберация помещения
for dl, g in ((int(0.02 * RATE), 0.4), (int(0.045 * RATE), 0.26), (int(0.08 * RATE), 0.16), (int(0.13 * RATE), 0.1)):
    rev[dl:] += s0[:n - dl] * g
save("door", norm(np.tanh((s0 + rev * 0.45) * 1.15), 0.94) * env(n, 0.001, 0.1))

# --- Кнопка-выключатель: короткий тяжёлый щелчок (нажатие) ---
n = int(RATE * 0.13)
save("button", norm(_switch(n) * env(n, 0.0005, 0.02), 0.8))

# --- Слэм: тяжёлый железный удар в момент касания пола (мощный, плотный) ---
n = int(RATE * 0.6); t = np.arange(n) / RATE
crack = fftfilt(white(n) * np.exp(-t * 90), bp(120, 9000)) * 1.4          # массивный широкополосный удар
low = (np.sin(2 * np.pi * 54 * t) + 0.8 * np.sin(2 * np.pi * 38 * t)
       + 0.6 * np.sin(2 * np.pi * 80 * t)) * np.exp(-t * 13) * 1.1        # низ массы двери о пол
metal = np.zeros(n)                                                       # шумовой металл-клэнг (не тональный «бонг»)
for fc, dec, amp in ((520, 20, 0.5), (900, 26, 0.4), (1500, 32, 0.3), (2600, 40, 0.22)):
    metal += fftfilt(white(n), bp(fc * 0.9, fc * 1.1)) * np.exp(-t * dec) * amp
rattle = fftfilt(white(n), bp(200, 1800)) * np.exp(-t * 16) * 0.18        # дребезг/осколки
s = crack * 0.5 + low + metal + rattle
rev = np.zeros(n)                                                         # короткий плотный реверб
for dl, g in ((int(0.015 * RATE), 0.35), (int(0.035 * RATE), 0.20), (int(0.06 * RATE), 0.12)):
    rev[dl:] += s[:n - dl] * g
save("door_slam", norm(np.tanh((s + rev * 0.4) * 1.6) * env(n, 0.0003, 0.08), 0.99))

# --- Вентиляция: лязг металлической заслонки (серво → клак → защёлка) ---
n = int(RATE * 0.45); t = np.arange(n) / RATE
servo_f = np.linspace(900, 300, n)
servo = np.sin(2 * np.pi * np.cumsum(servo_f) / RATE) * np.exp(-t * 6) * 0.12
hi = int(0.09 * RATE); th = np.arange(n - hi) / RATE
clank = modal(n - hi, [320, 600, 980, 1500, 2100], [12, 16, 20, 26, 32],
              [1, 0.7, 0.5, 0.35, 0.25]) * np.exp(-th * 9)
thud = np.sin(2 * np.pi * 95 * th) * np.exp(-th * 20) * 0.6
imp = fftfilt(white(n - hi) * np.exp(-th * 60), bp(400, 5000)) * 0.4
hit = np.zeros(n); hit[hi:] = clank * 0.8 + thud + imp
latch = np.zeros(n); li = int(0.28 * RATE)                               # щелчок защёлки
if li < n:
    tl = np.arange(n - li) / RATE
    latch[li:] = fftfilt(white(n - li) * np.exp(-tl * 120), bp(1500, 6000)) * 0.25
vent_s = servo + hit + latch
swn = int(0.07 * RATE); vent_s[:swn] += _switch(swn) * 1.0               # щелчок кнопки в начале
save("vent", norm(vent_s, 0.85) * env(n, 0.001, 0.05))

# --- Стук: тяжёлая ЖЕЛЕЗНАЯ рука бьёт по железной двери (громко, реально) ---
def _knock_hit(nn):
    tt = np.arange(nn) / RATE
    imp = fftfilt(white(nn) * np.exp(-tt * 70), bp(150, 9000)) * 1.6              # жёсткий удар металла
    low = (np.sin(2 * np.pi * 80 * tt) + 0.7 * np.sin(2 * np.pi * 55 * tt)) * np.exp(-tt * 20)   # бум полотна
    metal = np.zeros(nn)                                                          # звонкий металл (шум-резонансы)
    for fc, dec, amp in ((700, 26, 0.5), (1300, 32, 0.4), (2400, 40, 0.3), (3800, 50, 0.2)):
        metal += fftfilt(white(nn), bp(fc * 0.9, fc * 1.1)) * np.exp(-tt * dec) * amp
    return np.tanh((imp * 0.6 + low + metal) * 1.5)
n = int(RATE * 0.55); knock = np.zeros(n)
for off in (0.0, 0.19):                                       # два тяжёлых удара
    hi = int(off * RATE); hn = int(0.30 * RATE)
    if hi + hn <= n:
        knock[hi:hi + hn] += _knock_hit(hn)
rev = np.zeros(n)                                             # реверб помещения
for dl, g in ((int(0.02 * RATE), 0.3), (int(0.05 * RATE), 0.18)):
    rev[dl:] += knock[:n - dl] * g
save("knock", norm(knock + rev * 0.4, 0.99))

# --- Стингер «увидел аниматроника в открытой двери»: агрессивный визг-удар ---
n = int(RATE * 0.6); t = np.arange(n) / RATE
impact = fftfilt(white(n) * np.exp(-t * 30), bp(200, 9000)) * 1.5          # резкий шумовой удар
screech = np.zeros(n)                                                      # диссонансный визг, падает вниз
for f0 in (2400, 2530, 3100, 3260):
    fsw = f0 * (1 - 0.55 * np.clip(t / 0.4, 0, 1))
    screech += np.sin(2 * np.pi * np.cumsum(fsw) / RATE + rng.uniform(0, 6.28))
screech = np.tanh(screech * 3.0) * np.exp(-t * 3.5)                        # тяжёлое искажение
scrape = fftfilt(white(n), bp(1500, 6000)) * (0.5 + 0.5 * np.sin(2 * np.pi * 60 * t)) * np.exp(-t * 6) * 0.5  # металл-скрежет
boom = (np.sin(2 * np.pi * 50 * t) + 0.7 * np.sin(2 * np.pi * 34 * t)) * np.exp(-t * 5)   # глубокий бас-удар
s = impact * 0.5 + screech * 0.7 + scrape + boom
rev = np.zeros(n)                                                          # реверб
for dl, g in ((int(0.02 * RATE), 0.4), (int(0.05 * RATE), 0.25), (int(0.09 * RATE), 0.15)):
    rev[dl:] += s[:n - dl] * g
save("sting", norm(np.tanh((s + rev * 0.4) * 1.8) * env(n, 0.0002, 0.1), 0.99))

# --- Демонический смех аниматроника: низкий, рычащий, металлический, реально жуткий ---
dur = 2.5; n = int(RATE * dur); laugh = np.zeros(n)
for i, st in enumerate((0.05, 0.42, 0.78, 1.12, 1.5)):       # медленные тяжёлые слоги
    hi = int(st * RATE); hl = int(0.30 * RATE)
    if hi + hl > n:
        break
    th = np.arange(hl) / RATE
    base = (84 - i * 6) * (1 - 0.15 * th / 0.30) + 5 * np.sin(2 * np.pi * 6 * th)   # очень низко, рычащее вибрато
    ph = 2 * np.pi * np.cumsum(base) / RATE
    buzz = sum((1.0 / (k ** 0.8)) * np.sin(k * ph) for k in range(1, 20))           # богатый низкий спектр
    voc = (fftfilt(buzz, bp(300, 700)) * 1.0 + fftfilt(buzz, bp(700, 1400)) * 0.6
           + fftfilt(buzz, bp(1400, 3000)) * 0.3)            # тёмная гласная «о/у»
    laugh[hi:hi + hl] += voc * np.exp(-((th - 0.10) / 0.08) ** 2)
t = np.arange(n) / RATE
laugh *= (0.7 + 0.3 * np.sin(2 * np.pi * 42 * t))            # кольцевая модуляция → демон-металл
drone = (np.sin(2 * np.pi * 45 * t) + 0.5 * np.sin(2 * np.pi * 45.5 * t)) * np.exp(-t * 0.6) * 0.25  # суб-дрон
breath = fftfilt(white(n), bp(200, 2000)) * 0.05 * np.exp(-t * 0.8)                 # дыхание
laugh = np.tanh((laugh + drone + breath) * 2.4)             # тяжёлое искажение
rev = np.zeros(n)                                           # длинный тёмный реверб
for dl, g in ((int(0.05 * RATE), 0.5), (int(0.12 * RATE), 0.35), (int(0.22 * RATE), 0.24), (int(0.35 * RATE), 0.15)):
    rev[dl:] += laugh[:n - dl] * g
save("laugh", norm(laugh + rev * 0.6, 0.9))

# --- Клик кнопки: чёткий механический «щёлк-щёлк» (как в FNAF) ---
n = int(RATE * 0.13)
click = np.zeros(n)
def _tick(start, sharp, amp):
    idx = int(start * RATE)
    m = n - idx
    tt = np.arange(m) / RATE
    seg = fftfilt(white(m), bp(1800, 7500)) * np.exp(-tt * sharp) * amp          # контакт
    seg += (np.sin(2 * np.pi * 2500 * tt) + 0.6 * np.sin(2 * np.pi * 3800 * tt)) \
           * np.exp(-tt * sharp * 1.3) * amp * 0.45                              # звонкий тон
    seg += np.sin(2 * np.pi * 300 * tt) * np.exp(-tt * sharp * 0.9) * amp * 0.25  # лёгкий «вес»
    click[idx:idx + m] += seg
_tick(0.0, 150, 1.0)      # нажатие
_tick(0.05, 190, 0.75)    # возврат
save("click", norm(click, 0.65))

# --- Камера: VHS-статика + серво-вжик ---
n = int(RATE * 0.5); t = np.arange(n) / RATE
static = fftfilt(white(n), bp(1000, 7000)) * np.exp(-t * 4)
whir_f = 900 * np.exp(-t * 6) + 120
whir = np.sin(2 * np.pi * np.cumsum(whir_f) / RATE) * np.exp(-t * 5) * 0.4
save("camera", norm(static * 0.6 + whir, 0.5) * env(n, 0.01, 0.15))

# --- Колокол 6 утра: модальный колокол с обертонами ---
n = int(RATE * 3); t = np.arange(n) / RATE
bell = modal(n, [660, 1318, 1980, 2640, 3300], [1.2, 1.6, 2.2, 3, 4], [1, 0.6, 0.4, 0.25, 0.15])
strike = white(n) * np.exp(-t * 80) * 0.3
save("bell", norm(bell + strike, 0.6))

# --- Разрядка: спадающий вой + гул ---
n = int(RATE * 1.2); t = np.arange(n) / RATE
f = np.linspace(320, 60, n)
whine = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-t * 1.5)
rumble = fftfilt(brown(n), lp(150, 2)) * np.exp(-t * 1.2)
save("power", norm(whine * 0.6 + rumble * 0.6, 0.7))

# --- СКРИМЕР: резкий хаотичный визг (формантный шум + дисторшн) ---
n = int(RATE * 1.8); t = np.arange(n) / RATE
base_f = 700 * np.exp(-t * 0.5) + 300
vib = 1 + 0.15 * np.sin(2 * np.pi * 30 * t) + 0.1 * np.sin(2 * np.pi * 13 * t)
carrier = np.sin(2 * np.pi * np.cumsum(base_f * vib) / RATE)
carrier += 0.7 * np.sin(2 * np.pi * np.cumsum(base_f * vib * 1.5) / RATE)   # диссонанс
noise = white(n)
form = fftfilt(noise, bp(700, 3000)) + 0.6 * fftfilt(noise, bp(1800, 4500))  # форманты визга
rough = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 55 * t) + 0.3 * white(n))      # хрип/дрожь
s = (carrier * 0.6 + form * 0.85) * rough
s += white(n) * np.exp(-t * 10) * 1.2                                         # удар в начале
s = np.tanh(s * 2.6)                                                          # дисторшн
save("scream", norm(s * env(n, 0.003, 0.18), 0.98))

# --- Жуткая музыка отключения питания (шкатулка + дрон) ---
notes = [440, 523, 622, 523, 466, 440, 415, 392]        # минорно-зловещая мелодия
note_dur = 0.6
n = int(RATE * note_dur * len(notes)); t = np.arange(n) / RATE
music = np.zeros(n)
for i, freq in enumerate(notes):
    start = int(i * note_dur * RATE); m = int(note_dur * RATE); tt = np.arange(m) / RATE
    tone = (np.sin(2 * np.pi * freq * tt) + 0.5 * np.sin(2 * np.pi * freq * 2 * tt)
            + 0.3 * np.sin(2 * np.pi * freq * 3 * tt)) * np.exp(-tt * 3.5)     # тембр шкатулки
    music[start:start + m] += tone
drone = 0.22 * np.sin(2 * np.pi * 55 * t) + 0.12 * np.sin(2 * np.pi * 55.5 * t)  # зловещий гул
save("poweroff_music", loopify(norm(music * 0.6 + drone, 0.55), 0.05))

# --- Часы: глубокий бой полуночи (заставка ночи) ---
n = int(RATE * 2.4); t = np.arange(n) / RATE
dec = np.exp(-t * 1.0)
bell = (np.sin(2 * np.pi * 150 * t)
        + 0.65 * np.sin(2 * np.pi * 300 * t) * np.exp(-t * 1.5)
        + 0.45 * np.sin(2 * np.pi * 450 * t) * np.exp(-t * 2.2)
        + 0.35 * np.sin(2 * np.pi * 227 * t)                      # инхармонический обертон
        + 0.25 * np.sin(2 * np.pi * 600 * t) * np.exp(-t * 3.0)) * dec
strike = white(n) * np.exp(-t * 45) * 0.35                        # удар молоточка
save("clock", norm(bell * 0.7 + strike, 0.62))

# --- Звонок телефона: электронная трель старого офисного аппарата (варблер) ---
dur = 6.0; n = int(RATE * dur); t = np.arange(n) / RATE
sw = (np.sin(2 * np.pi * 20 * t) >= 0).astype(float)     # 20 Гц переключение между двумя тонами
f = np.where(sw > 0.5, 1000.0, 800.0)
ph = 2 * np.pi * np.cumsum(f) / RATE
tone = 0.7 * np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)   # тембр пьезо-звонка
ring = np.zeros(n)
for burst in (0.1, 3.0):                                 # звонок ~1.5с, потом пауза
    gi = int(burst * RATE); bl = int(1.5 * RATE)
    ring[gi:gi + bl] = tone[gi:gi + bl] * env(bl, 0.008, 0.06)
rev = np.zeros(n)                                         # реверберация комнаты
for dl, g in ((int(0.018 * RATE), 0.34), (int(0.038 * RATE), 0.20)):
    rev[dl:] += ring[:n - dl] * g
ring = np.tanh((ring + rev * 0.35) * 1.15)
save("phone_ring", loopify(norm(ring, 0.6), 0.03))

# --- Музыка меню: эмбиент «лагающего телевизора» (петля) ---
dur = 8.0; n = int(RATE * dur); t = np.arange(n) / RATE
static = fftfilt(white(n), bp(300, 5000)) * 0.28                   # ТВ-статика
hum = (0.13 * np.sin(2 * np.pi * 50 * t)
       + 0.07 * np.sin(2 * np.pi * 100 * t)
       + 0.10 * np.sin(2 * np.pi * 55 * t))                       # сетевой гул + дрон
drone = fftfilt(brown(n), lp(90, 2)) * 0.5                        # низкий рокот
mix = static + hum + drone
for gt in [1.3, 2.7, 3.9, 5.1, 6.4, 7.2]:                         # глитчи: всплеск + провал
    gi = int(gt * RATE); gl = int(0.12 * RATE)
    if gi + gl < n:
        tt = np.arange(gl) / RATE
        mix[gi:gi + gl] += fftfilt(white(gl), bp(800, 7000)) * np.exp(-tt * 8) * 0.6
        mix[gi:gi + int(0.03 * RATE)] *= 0.2                       # цифровой дропаут
flicker = 1.0 + 0.10 * np.sin(2 * np.pi * 6 * t)                  # дрожь картинки
save("menu_music", loopify(norm(mix * flicker, 0.5), 0.08))

print("Реалистичные звуки сгенерированы в sounds/")

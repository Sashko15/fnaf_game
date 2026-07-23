# -*- coding: utf-8 -*-
"""
Генератор голоса «Phone Guy» через встроенный синтезатор речи macOS (`say`).
Синтез и обработка идут на 44100 Гц (чище), затем аккуратный даунсэмпл до 22050.
Голос оформлен как жутковатая старая плёнка/автоответчик, но с упором на
максимальную разборчивость, какую позволяет компактный голос.
Запуск:  python3 gen_voice.py   (только macOS)
"""
import os
import subprocess
import wave

import numpy as np

RATE = 22050          # итог для игры (совпадает с частотой микшера)
HI = 44100            # рабочая частота: синтез + эффекты (меньше алиасинга)
SND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")
os.makedirs(SND, exist_ok=True)
raw = os.path.join(SND, "_voice_raw.wav")

# [[slnc N]] — паузы между фразами для естественного темпа
TEXT = ("Hello? [[slnc 250]] Hello! Uh, welcome. [[slnc 200]] "
        "Tonight is your very first shift here. [[slnc 250]] "
        "I wanna warn you, [[slnc 120]] that at night, "
        "these cute little animatronics [[slnc 100]] can move around. [[slnc 250]] "
        "And, uh, yeah. [[slnc 150]] The company is not responsible if you get hurt. "
        "[[slnc 250]] So, [[slnc 120]] good luck!")


# --- 1. синтез речи (естественные голоса по очереди), рендер на 44100 ---
def _say(voice_args):
    subprocess.run(["say", *voice_args, "-o", raw,
                    "--data-format=LEI16@%d" % HI, "--file-format=WAVE", TEXT], check=True)

for cand in (["-v", "Daniel", "-r", "168"], ["-v", "Samantha", "-r", "168"],
             ["-v", "Alex", "-r", "168"], []):
    try:
        _say(cand)
        break
    except Exception:
        continue

# --- 2. загрузка ---
with wave.open(raw) as w:
    ch = w.getnchannels()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64)
if ch > 1:
    x = x.reshape(-1, ch).mean(1)
x /= 32768.0

# --- 3. лёгкий wow/flutter (плавающая высота изношенной кассеты, но спокойный) ---
t = np.arange(len(x)) / HI
wow = 1.0 + 0.0035 * np.sin(2 * np.pi * 0.6 * t) + 0.0022 * np.sin(2 * np.pi * 5.5 * t)
pos = np.cumsum(wow)
pos *= (len(x) - 1) / pos[-1]
y = np.interp(pos, np.arange(len(x)), x)

# --- 4. тонкое эхо старого автоответчика ---
def _delay(sig, ms, g):
    d = int(ms * HI / 1000)
    out = np.zeros(len(sig) + d)
    out[:len(sig)] += sig
    out[d:d + len(sig)] += sig * g
    return out[:len(sig)]
y = _delay(y, 90, 0.20)
y = _delay(y, 175, 0.10)

# --- 5. плавный EQ: срез низов/верхов старого динамика + подъём presence (~2.2 кГц) ---
f = np.fft.rfftfreq(len(y), 1 / HI)
gain = np.clip((f - 130) / 90, 0, 1) * np.clip((4000 - f) / 800, 0, 1)   # мягкие края
gain = gain * (1.0 + 0.55 * np.exp(-((f - 2200) / 900) ** 2))            # разборчивость
y = np.fft.irfft(np.fft.rfft(y) * gain, len(y))
y = np.tanh(y * 1.6)                                                      # мягкий тёплый грит

# --- 6. лента: тихий шум + сетевой гул + редкие мягкие дропауты ---
rng = np.random.default_rng(3)
hiss = np.fft.irfft(np.fft.rfft(rng.uniform(-1, 1, len(y))) * ((f > 1500) & (f < 5000)), len(y))
hum = 0.012 * np.sin(2 * np.pi * 60 * np.arange(len(y)) / HI)
y = y + hiss * 0.03 + hum
for _ in range(8):
    s = int(rng.integers(0, max(1, len(y) - HI // 40)))
    ln = int(rng.integers(HI // 300, HI // 90))
    y[s:s + ln] *= float(rng.uniform(0.2, 0.5))

# --- 6b. цифровые «лаги/глитчи» прицельно в резких (плохо звучащих) местах ---
fade = max(2, int(0.0015 * HI))
win = int(0.03 * HI)
nf = max(1, len(y) // win)
energy = np.array([np.sqrt(np.mean(y[i * win:(i + 1) * win] ** 2) + 1e-9) for i in range(nf)])
harsh = list(np.argsort(energy)[::-1][:max(6, nf // 10)])   # самые резкие кадры


def apply_glitch(s, L, kind):
    s = int(max(0, min(s, len(y) - L - fade - 1)))
    if kind == "freeze":                         # цифровой залип/лаг
        g = max(fade + 1, int(rng.integers(HI // 90, HI // 45)))
        grain = y[s:s + g].copy()
        seg = np.tile(grain, L // len(grain) + 1)[:L]
    elif kind == "static":                       # всплеск помех/гарбл
        seg = 0.22 * y[s:s + L] + 0.55 * rng.uniform(-1, 1, L)
    elif kind == "reverse":                      # реверс-щелчок
        seg = y[s:s + L][::-1].copy()
    else:                                        # crush — грубые ступеньки
        seg = np.round(y[s:s + L] * 3) / 3
    if L > 2 * fade:                             # мягкие края, чтобы не щёлкало
        w = np.linspace(0, 1, fade)
        seg[:fade] = seg[:fade] * w + y[s:s + fade] * (1 - w)
        seg[-fade:] = seg[-fade:] * w[::-1] + y[s + L - fade:s + L] * (1 - w[::-1])
    y[s:s + L] = seg


kinds = ["freeze", "freeze", "freeze", "static", "static", "reverse", "crush"]
for _ in range(5):                               # 5 глитчей в резких местах
    fr = int(harsh[int(rng.integers(0, len(harsh)))])
    apply_glitch(fr * win, int(rng.integers(HI // 20, HI // 8)),
                 kinds[int(rng.integers(0, len(kinds)))])
for _ in range(3):                               # 3 в случайных местах
    apply_glitch(int(rng.integers(int(0.1 * len(y)), int(0.95 * len(y)))),
                 int(rng.integers(HI // 22, HI // 10)), kinds[int(rng.integers(0, len(kinds)))])

# --- 7. чистый даунсэмпл 44100 -> 22050 (низы уже срезаны фильтром, алиасинга нет) ---
if len(y) % 2:
    y = y[:-1]
y = y[::2]
y = y / (np.max(np.abs(y)) + 1e-9) * 0.95

# --- 8. сохранить ---
data = (np.clip(y, -1, 1) * 32767).astype("<i2").tobytes()
with wave.open(os.path.join(SND, "phone_call.wav"), "w") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
    w.writeframes(data)
os.remove(raw)
print("phone_call.wav готов — %.1f сек" % (len(y) / RATE))

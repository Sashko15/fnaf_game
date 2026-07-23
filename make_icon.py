"""Вырезает квадратную иконку (морду монстра) из скриншота скримера
и сохраняет её как icon_1024.png (1024x1024)."""
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame

pygame.init()
SRC = "screenshots/jumpscare.png"
img = pygame.image.load(SRC)
W, H = img.get_size()
print("исходник:", W, "x", H)

# Морда примерно по центру, чуть выше середины. Берём квадрат.
size = 1650
cx = int(W * 0.49)
cy = int(H * 0.49)
x = max(0, min(cx - size // 2, W - size))
y = max(0, min(cy - size // 2, H - size))
print("crop:", x, y, size)

square = img.subsurface(pygame.Rect(x, y, size, size)).copy()
icon = pygame.transform.smoothscale(square, (1024, 1024))
pygame.image.save(icon, "icon_1024.png")
print("сохранено icon_1024.png")

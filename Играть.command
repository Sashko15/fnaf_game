#!/bin/bash
# Двойной клик по этому файлу запускает игру.
# cd "$(dirname "$0")" — перейти в папку, где лежит этот файл (и game.py).
cd "$(dirname "$0")"
python3 game.py

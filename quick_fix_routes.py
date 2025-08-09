#!/usr/bin/env python3
"""
Schnelle Reparatur für PyDocker Flask-Routen
"""

import re

# Lese die Datei
with open('app_simple.py', 'r', encoding='utf-8') as f:
    content = f.read()

print("🔧 Repariere Flask-Routen...")

# Finde alle falsch eingerückten @app.route Deklarationen und korrigiere sie
fixes = [
    # Route-Deklarationen
    (r'^[ \t]+(@app\.route\(.*?\))', r'\1'),
    # Log-Function Dekoratierer  
    (r'^[ \t]+(@log_function)', r'\1'),
    # Funktionsdefinitionen für Flask-Routen
    (r'^[ \t]+(def (api_|volumes|networks|templates|compose_|dockerhub_|system_|relay_)[^(]*\([^)]*\):)', r'\1'),
]

for pattern, replacement in fixes:
    content = re.sub(pattern, replacement, content, flags=re.MULTILINE)

print("✅ Routen-Einrückung korrigiert")

# Schreibe reparierte Datei
with open('app_simple.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("💾 Datei gespeichert")

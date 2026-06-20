"""
Analiza el CSV generado por extraer_v5.py y muestra:
- Todas las categorías únicas encontradas
- Cuáles quedaron como "Otro" (sin mapear)
- Genera el bloque de código listo para pegar en extraer_v5.py

Uso: python analizar_categorias.py lugares_con_categoria_XXXXXX.csv
"""

import csv
import sys
from collections import Counter


def analizar(ruta_csv):
    categorias_otro = []
    todas = []

    with open(ruta_csv, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cat = row.get("categoria_original", "").strip()
            tipo = row.get("tipo", "").strip()
            todas.append(cat)
            if tipo == "Otro" and cat:
                categorias_otro.append(cat)

    conteo_otro = Counter(categorias_otro)
    conteo_todas = Counter(todas)

    print("=" * 55)
    print("📊 TODAS LAS CATEGORÍAS ENCONTRADAS")
    print("=" * 55)
    for cat, n in conteo_todas.most_common():
        if cat:
            print(f"  {n:>3}x  {cat}")

    print()
    print("=" * 55)
    print('⚠️  CATEGORÍAS SIN MAPEAR (tipo = "Otro")')
    print("=" * 55)
    if not conteo_otro:
        print("  ✅ ¡Todas las categorías están mapeadas!")
    else:
        for cat, n in conteo_otro.most_common():
            print(f"  {n:>3}x  {cat}")

    # Genera el bloque de mapeo sugerido para pegar en extraer_v5.py
    if conteo_otro:
        print()
        print("=" * 55)
        print("📋 AGREGA ESTO A normalizar_tipo() en extraer_v5.py")
        print("    (revisa y ajusta el tipo sugerido)")
        print("=" * 55)
        print('        "Otro → Revisar": [')
        for cat in conteo_otro:
            print(f'            "{cat.lower()}",')
        print("        ],")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python analizar_categorias.py <archivo.csv>")
        sys.exit(1)
    analizar(sys.argv[1])

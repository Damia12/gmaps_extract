import glob

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

# --- CONFIGURACIÓN ----
# El CSV se detecta automáticamente (el más reciente que empiece con "lugares_con_categoria_")
# Para forzar uno específico, descomenta:
# NOMBRE_CSV = "lugares_con_categoria_20260528_125208.csv"
NOMBRE_EXCEL = "lista_con_enlaces.xlsx"
# Columnas generadas por extraer_v7.py:
# nombre | ciudad | tipo | calificacion | link
# ----------------------


def detectar_csv() -> str | None:
    """Busca el CSV más reciente generado por extraer_v7.py."""
    archivos = glob.glob("lugares_con_categoria_*.csv")
    if not archivos:
        return None
    return sorted(archivos)[-1]


def main():
    # ── Detección automática del CSV ─────────────────────────────────────────
    nombre_csv = detectar_csv()
    if not nombre_csv:
        print("❌ No se encontró ningún CSV 'lugares_con_categoria_*.csv'")
        print("   Asegúrate de correr extraer_v7.py primero.")
        input("Presiona Enter para salir...")
        return

    print(f"📂 Usando: {nombre_csv}")
    df = pd.read_csv(nombre_csv, encoding="utf-8-sig")

    # ── Validar columnas obligatorias ─────────────────────────────────────────
    for col in ("nombre", "link"):
        if col not in df.columns:
            print(f"❌ El CSV no tiene la columna '{col}'.")
            print(f"   Columnas disponibles: {list(df.columns)}")
            input("Presiona Enter para salir...")
            return

    tiene_ciudad = "ciudad" in df.columns
    tiene_tipo = "tipo" in df.columns
    tiene_calificacion = "calificacion" in df.columns

    print("📝 Creando archivo Excel con hipervínculos...")
    wb = Workbook()
    ws = wb.active
    ws.title = "Lugares"

    # ── Encabezados con formato ───────────────────────────────────────────────
    encabezados = ["Nombre (clic para abrir)", "Ciudad", "Tipo", "Calificación"]
    col_widths = [45, 18, 22, 14]

    estilo_header = Font(bold=True, color="FFFFFF")
    fondo_header = PatternFill("solid", fgColor="1F4E79")

    for col_idx, (titulo, ancho) in enumerate(zip(encabezados, col_widths), 1):
        celda = ws.cell(row=1, column=col_idx, value=titulo)
        celda.font = estilo_header
        celda.fill = fondo_header
        celda.alignment = Alignment(horizontal="center")
        ws.column_dimensions[celda.column_letter].width = ancho

    # ── Datos ─────────────────────────────────────────────────────────────────
    for idx, row in df.iterrows():
        fila = idx + 2

        nombre = str(row["nombre"]) if pd.notna(row["nombre"]) else ""
        enlace = str(row["link"]) if pd.notna(row["link"]) else ""
        ciudad = str(row["ciudad"]) if tiene_ciudad and pd.notna(row["ciudad"]) else ""
        tipo = str(row["tipo"]) if tiene_tipo and pd.notna(row["tipo"]) else ""
        calificacion = (
            str(row["calificacion"])
            if tiene_calificacion and pd.notna(row["calificacion"])
            else ""
        )

        # Columna A — nombre como hipervínculo
        celda_nombre = ws.cell(row=fila, column=1, value=nombre)
        if enlace.startswith("http"):
            celda_nombre.hyperlink = enlace
            celda_nombre.style = "Hyperlink"
        else:
            celda_nombre.value = f"{nombre} (enlace no válido)"

        ws.cell(row=fila, column=2, value=ciudad)
        ws.cell(row=fila, column=3, value=tipo)
        ws.cell(row=fila, column=4, value=calificacion)

    # ── Guardar ───────────────────────────────────────────────────────────────
    wb.save(NOMBRE_EXCEL)
    print(f"✅ ¡Archivo creado! → {NOMBRE_EXCEL}")
    print(f"   {len(df)} lugares procesados.")
    input("Presiona Enter para cerrar...")


if __name__ == "__main__":
    main()

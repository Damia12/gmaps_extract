"""
Extractor de listas de Google Maps con sesión guardada (estado_google.json)
Obtiene la categoría REAL de cada lugar desde su página de detalle.
"""

import asyncio
import csv
import json
import os
import re
import sys
from datetime import datetime

from playwright.async_api import async_playwright

# --- Configuración ---
ARCHIVO_SESION = "estado_google.json"
HEADLESS = False  # Cambia a True para que no se vea el navegador
ESPERA_SCROLL = 2
MAX_SCROLLS_SIN_NUEVOS = 5
MAX_SCROLLS_TOTAL = 50
# ------------------


def normalizar_tipo(categoria):
    """Clasifica la categoría en un tipo general."""
    if not categoria:
        return "Otro"
    c = categoria.lower()
    mapeo = {
        "Museo / Galería": [
            "museum",
            "art gallery",
            "war museum",
            "national museum",
            "science museum",
            "history museum",
            "natural history",
            "gallery",
            "exhibition",
            "memorial",
        ],
        "Restaurante / Bar": [
            "restaurant",
            "cafe",
            "cafeteria",
            "coffee",
            "sushi",
            "ramen",
            "yakitori",
            "udon",
            "soba",
            "bar",
            "izakaya",
            "sukiyaki",
            "bistro",
            "brasserie",
            "diner",
            "eatery",
            "food",
            "pizza",
            "burger",
            "steakhouse",
            "seafood",
            "bakery",
            "pastry",
            "ice cream",
            "dessert",
            "pub",
            "tavern",
            "brewery",
            "fast food",
            "street food",
            "noodle",
            "taco",
            "kebab",
        ],
        "Tienda": [
            "store",
            "shop",
            "market",
            "supermarket",
            "electronics",
            "cosmetics",
            "bookstore",
            "antiques",
            "toy store",
            "comic",
            "mall",
            "department store",
            "boutique",
            "clothing",
            "fashion",
            "jewelry",
            "furniture",
            "hardware",
            "pharmacy",
            "drugstore",
            "convenience store",
            "souvenir",
            "gift shop",
            "outlet",
        ],
        "Templo / Santuario": [
            "temple",
            "shrine",
            "pagoda",
            "sanctuary",
            "church",
            "cathedral",
            "mosque",
            "synagogue",
            "chapel",
            "monastery",
            "religious",
            "buddhist",
            "hindu",
            "shinto",
        ],
        "Parque / Jardín": [
            "park",
            "garden",
            "aquarium",
            "zoo",
            "botanical",
            "nature reserve",
            "forest",
            "national park",
            "beach",
            "lake",
            "river",
            "waterfall",
            "scenic",
            "viewpoint",
        ],
        "Hotel": [
            "hotel",
            "hostel",
            "ryokan",
            "inn",
            "lodge",
            "resort",
            "guesthouse",
            "bed and breakfast",
            "motel",
            "accommodation",
            "4-star hotel",
            "5-star hotel",
        ],
        "Castillo / Palacio": [
            "castle",
            "palace",
            "fortress",
            "fort",
            "citadel",
            "manor",
        ],
        "Atracción / Monumento": [
            "attraction",
            "monument",
            "landmark",
            "tower",
            "bridge",
            "statue",
            "ruins",
            "heritage",
            "historic",
            "world heritage",
            "observation",
            "viewpoint",
            "point of interest",
        ],
        "Entretenimiento": [
            "theater",
            "theatre",
            "cinema",
            "movie",
            "concert hall",
            "stadium",
            "arena",
            "amusement",
            "theme park",
            "arcade",
            "escape room",
            "bowling",
            "karaoke",
            "nightclub",
            "club",
        ],
        "Transporte": [
            "airport",
            "train station",
            "bus station",
            "subway",
            "port",
            "ferry",
            "terminal",
        ],
        "Sector Comercial": ["nihonbashi"],
        "Onsen": ["onsen"],
        "Casa de Te": ["tea house", "traditional teahouse"],
        "Caballos": ["racecourse"],
    }
    for tipo, palabras in mapeo.items():
        for palabra in palabras:
            if palabra in c:
                return tipo
    return "Otro"


def extraer_ciudad(direccion):
    """
    Extrae la ciudad desde una dirección de Google Maps.
    Ejemplos:
      "2 Chome-1 Asakusa, Taito City, Tokyo 111-0032, Japan"  → "Tokyo"
      "Sultanahmet, 34122 Fatih/İstanbul, Türkiye"            → "İstanbul"
      "1 Chome-1 Shinsaibashisuji, Chuo Ward, Osaka, Japan"   → "Osaka"
    """
    if not direccion:
        return ""

    CIUDADES_CONOCIDAS = [
        "Tokyo",
        "Osaka",
        "Kyoto",
        "Nara",
        "Hiroshima",
        "Yokohama",
        "Sapporo",
        "Fukuoka",
        "Nagoya",
        "Kobe",
        "Istanbul",
        "İstanbul",
        "Ankara",
        "Izmir",
        "İzmir",
        "Paris",
        "London",
        "Rome",
        "Roma",
        "Barcelona",
        "Madrid",
        "Berlin",
        "Amsterdam",
        "Vienna",
        "Wien",
        "Prague",
        "Praha",
        "Bangkok",
        "Seoul",
        "Beijing",
        "Shanghai",
        "Singapore",
        "New York",
        "Los Angeles",
        "Chicago",
    ]
    for ciudad in CIUDADES_CONOCIDAS:
        if ciudad.lower() in direccion.lower():
            return ciudad

    # Fallback: parsea por comas, ignora el país (última parte) y partes con solo números
    partes = [p.strip() for p in direccion.split(",") if p.strip()]
    if len(partes) >= 3:
        for parte in reversed(partes[:-1]):
            parte_limpia = re.sub(r"\d", "", parte).strip()
            if len(parte_limpia) > 2 and not parte_limpia.startswith("〒"):
                return parte_limpia
    elif len(partes) == 2:
        return partes[0]

    return ""


async def extraer_lugares(url):
    """Extrae la lista de lugares navegando a la página de detalles de cada uno."""
    lugares = []
    vistos = set()
    scroll_count = 0
    sin_nuevos = 0

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=HEADLESS)
        context = await browser.new_context(
            locale="en-US", extra_http_headers={"Accept-Language": "en-US,en;q=0.9"}
        )

        if os.path.exists(ARCHIVO_SESION):
            print("📂 Cargando sesión guardada...")
            with open(ARCHIVO_SESION, "r") as f:
                datos = json.load(f)
                await context.add_cookies(datos["cookies"])
        else:
            print(
                "⚠️ No se encontró el archivo de sesión. Ejecuta primero el script de login."
            )
            return []

        page = await context.new_page()
        print(f"🌐 Cargando lista: {url}")
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(5000)

        if "hl=" not in page.url:
            new_url = page.url + ("&hl=en" if "?" in page.url else "?hl=en")
            print(f"🌍 Forzando idioma inglés: {new_url}")
            await page.goto(new_url, wait_until="domcontentloaded")
            await page.wait_for_timeout(5000)

        input("👉 Presiona ENTER cuando la lista se haya cargado correctamente...")

        tarjetas = page.locator("div.BsJqK.xgHk6")
        categorias_no_encontradas = 0

        while sin_nuevos < MAX_SCROLLS_SIN_NUEVOS and scroll_count < MAX_SCROLLS_TOTAL:
            scroll_count += 1
            print(f"\n📜 Scroll {scroll_count}")
            total_tarjetas = await tarjetas.count()
            print(f"🔍 Tarjetas en la lista: {total_tarjetas}")

            for i in range(total_tarjetas):
                try:
                    tarjeta = tarjetas.nth(i)

                    # --- 1. Nombre ---
                    nombre_loc = tarjeta.locator("div.fontHeadlineSmall.rZF81c").first
                    if await nombre_loc.count() == 0:
                        continue
                    nombre = (await nombre_loc.inner_text()).strip()
                    if not nombre or nombre in vistos:
                        continue

                    # --- 2. Calificación ---
                    rating_loc = tarjeta.locator("span.MW4etd").first
                    rating_str = (
                        (await rating_loc.inner_text()).strip()
                        if await rating_loc.count() > 0
                        else ""
                    )
                    try:
                        rating = float(
                            rating_str
                        )  # Convierte a número decimal (ej. "4.3" → 4.3)
                    except ValueError:
                        rating = (
                            None  # Si no se puede convertir, asigna None (vacío en CSV)
                        )

                    # --- 3. Ir a la página de detalles ---
                    boton = tarjeta.locator("button.SMP2wb.fHEb6e").first
                    if await boton.count() == 0:
                        print(f"  ⚠️ No se encontró botón para {nombre}, saltando.")
                        continue

                    print(f"\n🔍 Procesando: {nombre}")
                    async with page.expect_navigation(
                        wait_until="domcontentloaded", timeout=15000
                    ):
                        await boton.click()
                    lugar_url = page.url
                    await page.wait_for_timeout(2000)

                    # --- 4. Extraer categoría ---
                    categoria = ""
                    SELECTORES_CATEGORIA = [
                        "button.DkEaL",
                        "div.DkEaL",
                        "span.DkEaL",
                        'button[jsaction*="pane.rating.category"]',
                        'button[jsaction*="category"]',
                        'a[href*="maps/search"]',
                        ".fontBodyMedium button",
                    ]
                    for selector in SELECTORES_CATEGORIA:
                        try:
                            elem = page.locator(selector).first
                            if await elem.count() > 0:
                                texto = (await elem.inner_text()).strip()
                                if (
                                    texto
                                    and len(texto) < 60
                                    and not texto.replace(".", "")
                                    .replace(",", "")
                                    .isdigit()
                                ):
                                    categoria = texto
                                    print(f"  📌 Selector '{selector}' → '{categoria}'")
                                    break
                        except Exception:
                            continue

                    if not categoria:
                        try:
                            html_snippet = await page.evaluate("""
                                () => {
                                    const el = document.querySelector('[class*="DkEaL"]');
                                    if (el) return el.innerText;
                                    const btns = document.querySelectorAll('div[role="main"] button');
                                    for (const b of btns) {
                                        const t = b.innerText.trim();
                                        if (t && t.length < 60 && !t.match(/^[\\d.,]+$/)) return t;
                                    }
                                    return '';
                                }
                            """)
                            if html_snippet:
                                categoria = html_snippet.strip()
                                print(f"  📌 Fallback JS → '{categoria}'")
                        except Exception:
                            pass

                    if categoria:
                        categoria = re.sub(r"[\d·]+", "", categoria).strip()
                        categoria = re.sub(r"\s+", " ", categoria).strip()

                    # --- 4b. Extraer dirección y ciudad ---
                    direccion = ""
                    ciudad = ""
                    SELECTORES_DIRECCION = [
                        'button[data-item-id="address"] .Io6YTe',
                        'button[aria-label*="ddress"] .Io6YTe',
                        '[data-item-id="address"] .fontBodyMedium',
                    ]
                    for sel in SELECTORES_DIRECCION:
                        try:
                            elem_dir = page.locator(sel).first
                            if await elem_dir.count() > 0:
                                direccion = (await elem_dir.inner_text()).strip()
                                break
                        except Exception:
                            continue

                    if not direccion:
                        try:
                            direccion = await page.evaluate("""
                                () => {
                                    const el = document.querySelector('[data-item-id="address"]');
                                    return el ? el.innerText.trim() : '';
                                }
                            """)
                        except Exception:
                            pass

                    if direccion:
                        ciudad = extraer_ciudad(direccion)
                        resumen = (
                            direccion[:60] + "..." if len(direccion) > 60 else direccion
                        )
                        print(f"  🏙️  Ciudad: '{ciudad}' (de: {resumen})")

                    tipo = normalizar_tipo(categoria)
                    if not categoria:
                        categorias_no_encontradas += 1
                        print(f"  ⚠️ No se pudo extraer la categoría para '{nombre}'")
                        print(f"     URL: {lugar_url}")
                    elif tipo == "Otro":
                        print(
                            f"  🟡 Categoría '{categoria}' no mapeada → quedó como 'Otro'"
                        )

                    # --- 5. Volver a la lista ---
                    await page.go_back()
                    await tarjetas.first.wait_for(state="attached", timeout=10000)
                    await page.wait_for_timeout(2000)

                    # --- 6. Guardar ---
                    lugares.append(
                        {
                            "nombre": nombre,
                            "ciudad": ciudad,
                            "tipo": tipo,
                            "calificacion": rating,
                            "link": lugar_url,
                        }
                    )
                    vistos.add(nombre)
                    print(f"  ✅ Categoría: '{categoria}' → {tipo}")

                except Exception as e:
                    print(f"  ⚠️ Error inesperado en tarjeta {i}: {str(e)[:100]}")
                    if "maps.google.com" not in page.url:
                        await page.goto(url)
                        await tarjetas.first.wait_for(state="attached", timeout=10000)
                    continue

            total_actual = await tarjetas.count()
            if total_actual == len(vistos):
                sin_nuevos += 1
                print(
                    f"\n⏸️  Sin nuevos lugares después del scroll ({sin_nuevos}/{MAX_SCROLLS_SIN_NUEVOS})"
                )
            else:
                sin_nuevos = 0
                print(f"\n📈 Progreso: {len(vistos)}/{total_actual} lugares extraídos.")

            await page.evaluate("""
                const panel = document.querySelector('div.m6QErb.DxyBCb');
                if (panel) panel.scrollBy(0, 700);
                else window.scrollBy(0, 700);
            """)
            await asyncio.sleep(ESPERA_SCROLL)

        print(
            f"\n🏁 Extracción finalizada. Categorías no encontradas: {categorias_no_encontradas}"
        )
        await browser.close()
        return lugares


def guardar_csv(lugares, ruta):
    if not lugares:
        print("❌ No se extrajo ningún lugar.")
        return
    campos = ["nombre", "ciudad", "tipo", "calificacion", "link"]
    with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        for lugar in lugares:
            fila = lugar.copy()
            cal = fila.get("calificacion")
            # Coma decimal para que Excel colombiano lo interprete como número (ej. 4,3)
            fila["calificacion"] = (
                f"{cal:.1f}".replace(".", ",") if isinstance(cal, float) else ""
            )
            writer.writerow(fila)
    print(f"\n✅ Exportación exitosa: {len(lugares)} lugares guardados en '{ruta}'")


async def main():
    if len(sys.argv) < 2:
        print("Uso: python extraer_v7.py <URL_DE_LA_LISTA>")
        sys.exit(1)
    url = sys.argv[1]
    print(f"⏰ Inicio del proceso: {datetime.now().strftime('%H:%M:%S')}")
    lugares = await extraer_lugares(url)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    guardar_csv(lugares, f"lugares_con_categoria_{timestamp}.csv")


if __name__ == "__main__":
    asyncio.run(main())

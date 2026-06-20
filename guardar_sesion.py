"""Script para generar estado_google.json - Ejecutar una vez para guardar la sesión de Google"""

import asyncio
import json

from playwright.async_api import async_playwright


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()
        await page.goto("https://accounts.google.com")
        input("👉 Inicia sesión en Google y presiona ENTER...")
        storage = await context.storage_state()
        with open("estado_google.json", "w") as f:
            json.dump(storage, f, indent=2)
        print("✅ Sesión guardada en estado_google.json")
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())

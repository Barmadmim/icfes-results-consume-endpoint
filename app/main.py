# ruta/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import checker
import asyncio
import json
from pathlib import Path

app = FastAPI(title="ICFES Checker API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(checker.router, prefix="/api/check")


@app.get("/")
def root():
    return {
        "message": "ICFES Checker API con Tor",
        "status": "running",
        "features": ["Tor Proxy", "Nginx Reverse Proxy", "Auto-retry"],
    }


@app.get("/health")
def health():
    return {"status": "ok", "message": "API running successfully"}


@app.get("/tor-check")
async def tor_check():
    """Verifica el estado de Tor"""
    import aiohttp
    import aiohttp_socks

    try:
        connector = aiohttp_socks.ProxyConnector.from_url("socks5://127.0.0.1:9050")
        async with aiohttp.ClientSession(connector=connector) as session:
            async with session.get("http://check.torproject.org/") as response:
                content = await response.text()
                tor_working = "Congratulations" in content
                return {
                    "tor_status": "working" if tor_working else "not working",
                    "your_ip": (
                        content.split("Your IP address appears to be: ")[1].split("<")[
                            0
                        ]
                        if tor_working
                        else "unknown"
                    ),
                }
    except Exception as e:
        return {"tor_status": "error", "error": str(e)}


# ====== CICLO AUTOMÁTICO ======
async def verificar_usuarios_periodicamente():
    from app.utils.icfes_client import verificar_usuario

    data_path = Path("app/data/personas.json")

    while True:
        try:
            print("🔄 Iniciando ronda de verificaciones con Tor...")

            with open(data_path, "r", encoding="utf-8") as f:
                personas = json.load(f)

            success_count = 0
            error_count = 0

            for i, persona in enumerate(personas):
                nombre = persona.get("nombre")
                print(f"🔍 [{i+1}/{len(personas)}] Verificando: {nombre}...")

                resultado = await verificar_usuario(persona, use_proxy=True)

                if resultado["status"] == "success":
                    success_count += 1
                    print(
                        f"✅ Éxito: {nombre}"
                        + (" (via Tor)" if resultado.get("via_tor") else "")
                    )
                else:
                    error_count += 1
                    print(
                        f"❌ Fallo: {nombre} - {resultado.get('error', 'Unknown error')}"
                    )

            print(f"📊 Ronda completa: {success_count} éxitos, {error_count} errores")
            print("🕓 Esperando 20 minutos para la siguiente ronda...")
            await asyncio.sleep(1200)  # 20 minutos entre rondas

        except Exception as e:
            print(f"⚠️ Error en el ciclo: {e}")
            await asyncio.sleep(60)  # Reintenta en 1 minuto


@app.on_event("startup")
async def startup_event():
    # Esperar un poco para que Tor se inicie
    await asyncio.sleep(15)
    asyncio.create_task(verificar_usuarios_periodicamente())

# ruta/app/utils/icfes_client.py
import aiohttp
import json
import asyncio
from datetime import datetime
from app.services.mailer import enviar_correo
import random
import aiohttp_socks

URL = "https://resultadosbackendoci.icfes.edu.co/api/segurity/autenticacionResultados"
HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}

DATA_FILE = "app/data/personas.json"
RESULTS_FILE = "app/data/resultados_ok.json"
COMPLETADOS_FILE = "app/data/completados.json"

# Configuración de proxies - Usando Tor
PROXY_LIST = ["socks5://127.0.0.1:9050"]

# Lista de User-Agents para rotar
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:90.0) Gecko/20100101 Firefox/90.0",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 14_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1",
]


def get_random_headers():
    return {**HEADERS, "User-Agent": random.choice(USER_AGENTS)}


def get_random_proxy():
    """Obtiene un proxy aleatorio de la lista (en este caso solo Tor)"""
    if PROXY_LIST:
        return random.choice(PROXY_LIST)
    return None


def persona_id(p):
    return f"{p['tipoDocumento']}-{p['numeroDocumento']}"


async def verificar_usuario(persona, use_proxy=True):
    """Verifica los resultados del ICFES usando Tor como proxy"""
    pid = persona_id(persona)
    print(f"\n🔹 Verificando {persona.get('nombre', pid)}")

    try:
        # Configurar proxy
        proxy_url = get_random_proxy() if use_proxy else None

        if proxy_url:
            print(f"🔄 Usando Tor proxy: {proxy_url}")
            connector = aiohttp_socks.ProxyConnector.from_url(proxy_url)
        else:
            connector = aiohttp.TCPConnector(verify_ssl=False)

        timeout = aiohttp.ClientTimeout(total=60)

        async with aiohttp.ClientSession(
            connector=connector, timeout=timeout, headers=get_random_headers()
        ) as session:

            async with session.post(URL, json=persona, ssl=False) as response:
                status = response.status
                if status == 200:
                    resp_json = await response.json()
                    print(f"✅ OK para {persona['nombre']} (via Tor)")

                    # Guardar resultados
                    try:
                        with open(RESULTS_FILE, "r", encoding="utf-8") as f:
                            results = json.load(f)
                    except FileNotFoundError:
                        results = []

                    results.append(
                        {
                            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "persona": persona,
                            "respuesta": resp_json,
                            "proxy_used": proxy_url if use_proxy else "Direct",
                        }
                    )

                    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
                        json.dump(results, f, ensure_ascii=False, indent=2)

                    # Añadir a completados
                    try:
                        with open(COMPLETADOS_FILE, "r", encoding="utf-8") as f:
                            completados = json.load(f)
                    except FileNotFoundError:
                        completados = []

                    if pid not in completados:
                        completados.append(pid)
                        with open(COMPLETADOS_FILE, "w", encoding="utf-8") as f:
                            json.dump(completados, f, ensure_ascii=False, indent=2)

                    # Enviar correo
                    if persona.get("email"):
                        try:
                            enviar_correo(
                                destinatario=persona["email"],
                                asunto=f"Resultado ICFES de {persona['nombre']}",
                                mensaje=f"Hola {persona['nombre']},\n\nTu resultado ha sido obtenido exitosamente.\n\nRespuesta:\n{json.dumps(resp_json, indent=2, ensure_ascii=False)}",
                            )
                        except Exception as email_error:
                            print(f"⚠️ Error enviando correo: {email_error}")

                    return {
                        "status": "success",
                        "persona": persona["nombre"],
                        "via_tor": use_proxy,
                    }
                else:
                    error_msg = f"Error HTTP {status} para {persona['nombre']}"
                    print(f"✴️ {error_msg}")
                    return {
                        "status": "error",
                        "persona": persona["nombre"],
                        "error": error_msg,
                    }

    except asyncio.TimeoutError:
        error_msg = f"Timeout para {persona['nombre']}"
        print(f"⏰ {error_msg}")
        return {"status": "error", "persona": persona["nombre"], "error": error_msg}

    except aiohttp.ClientError as e:
        error_msg = f"Error de conexión: {str(e)}"
        print(f"🌐 {error_msg} para {persona['nombre']}")

        # Intentar sin proxy si falla con Tor
        if use_proxy:
            print("🔄 Intentando sin proxy...")
            return await verificar_usuario(persona, use_proxy=False)
        else:
            return {"status": "error", "persona": persona["nombre"], "error": error_msg}

    except Exception as e:
        error_msg = f"Error general: {str(e)}"
        print(f"⚠️ {error_msg} para {persona['nombre']}")
        return {"status": "error", "persona": persona["nombre"], "error": error_msg}

    finally:
        # Pausa entre peticiones
        await asyncio.sleep(
            random.uniform(8, 15)
        )  # Pausa aleatoria entre 8-15 segundos

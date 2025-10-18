# ruta/app/routes/checker.py
from fastapi import APIRouter, HTTPException
from app.utils.icfes_client import verificar_usuario
from pydantic import BaseModel
from pathlib import Path
import json

router = APIRouter()

# Ruta al archivo JSON
DATA_PATH = Path("app/data/personas.json")


# Modelo para agregar personas
class Persona(BaseModel):
    nombre: str
    tipoDocumento: str
    numeroDocumento: str
    fechaNacimiento: str
    identificacionUnica: str
    email: str


# ✅ Listar personas
@router.get("/")
def listar_personas():
    if not DATA_PATH.exists():
        raise HTTPException(status_code=404, detail="Archivo de personas no encontrado")

    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {"personas": data}


# ✅ Ejecutar verificación manual
@router.post("/run")
async def ejecutar_verificacion():
    if not DATA_PATH.exists():
        raise HTTPException(status_code=404, detail="Archivo de personas no encontrado")

    with open(DATA_PATH, "r", encoding="utf-8") as f:
        personas = json.load(f)

    resultados = []
    for persona in personas:
        res = await verificar_usuario(persona)
        resultados.append(res)

    return {"ok": True, "resultados": resultados}


# ✅ Agregar una nueva persona al JSON
@router.post("/add")
def agregar_persona(persona: Persona):
    if not DATA_PATH.exists():
        raise HTTPException(status_code=404, detail="Archivo de personas no encontrado")

    with open(DATA_PATH, "r", encoding="utf-8") as f:
        personas = json.load(f)

    # Verificar duplicado por número de documento
    for p in personas:
        if p["numeroDocumento"] == persona.numeroDocumento:
            raise HTTPException(status_code=400, detail="La persona ya existe")

    personas.append(persona.dict())

    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(personas, f, indent=4, ensure_ascii=False)

    return {"mensaje": "Persona agregada correctamente", "persona": persona.dict()}

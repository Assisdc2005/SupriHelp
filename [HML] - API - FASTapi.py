from fastapi import FastAPI, Query
import json
import time
from threading import Thread
from worker_copilot import publicar_copilot  # import do worker Copilot

app = FastAPI()
TEMPO_CACHE = 300
ultima_atualizacao = 0
dados_cache = {}

# ===================== ROTAS =====================
@app.get("/convites")
def get_convites(cnpj: str = Query(default=None)):
    global dados_cache, ultima_atualizacao
    agora = time.time()

    try:
        # Ler cache
        with open("cache_linkana.json", "r", encoding="utf-8") as f:
            dados_cache = json.load(f)
    except:
        dados_cache = {}

    if agora - ultima_atualizacao > TEMPO_CACHE:
        ultima_atualizacao = agora
        # dispara publicação Copilot em background
        Thread(target=publicar_copilot, daemon=True).start()

    rows = dados_cache.get("data", {}).get("rows", []) if isinstance(dados_cache, dict) else dados_cache
    if cnpj:
        filtrado = [row for row in rows if row.get("Suppliers → Identifier") == cnpj]
        return {"total_encontrado": len(filtrado), "dados": filtrado}
    return {"total": len(rows), "dados": rows}

@app.get("/atualizarapi")
def atualizar_api():
    global ultima_atualizacao
    ultima_atualizacao = time.time()
    # dispara publicação Copilot em background
    Thread(target=publicar_copilot, daemon=True).start()
    return {"status": "API atualizada e Copilot publicado"}
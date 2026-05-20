import threading
import time
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query, Request, HTTPException, Depends
import uvicorn

# módulos responsáveis pela integração externa
from worker_linkana import extrair_dados
from worker_copilot import publicar_copilot


# =========================================================
# CONFIGURAÇÃO GLOBAL DA APLICAÇÃO
# =========================================================

# intervalo de atualização automática dos dados (em segundos)
TEMPO_CACHE = 300  # 5 minutos

# cache em memória onde os dados do Linkana ficam armazenados
# evita chamadas repetidas na API externa
dados_cache = {}

# timestamp da última atualização realizada
ultima_atualizacao = 0

# lock para impedir que duas execuções rodem ao mesmo tempo
# evita inconsistência de dados no cache
lock = threading.Lock()

# chave de acesso da API
# tenta ler da variável de ambiente "API_KEY"
# caso não exista, usa "jwt" como valor padrão
API_KEY = os.getenv("API_KEY", "jwt")


# =========================================================
# SEGURANÇA DA API
# =========================================================

def verificar_api_key(request: Request):
    """
    Função responsável por validar a autenticação da API.

    A chave pode ser enviada de duas formas:
    1 - via header (x-api-key)
    2 - via query parameter na URL (?api_key=...)

    Caso nenhuma das duas seja válida, a API retorna erro 401.
    """

    # verifica chave enviada no header
    api_key_header = request.headers.get("x-api-key")

    # verifica chave enviada na URL
    api_key_query = request.query_params.get("api_key")

    # valida se alguma das duas corresponde à chave configurada
    if api_key_header == API_KEY or api_key_query == API_KEY:
        return

    # se não bater, bloqueia acesso
    raise HTTPException(
        status_code=401,
        detail="Acesso não autorizado"
    )


# =========================================================
# FLUXO PRINCIPAL DE PROCESSAMENTO
# =========================================================

def executar_fluxo():
    """
    Executa o fluxo completo da integração:

    1. Extrai dados do Linkana
    2. Atualiza o cache local
    3. Registra o horário da atualização
    4. Publica os dados no Copilot
    """

    global dados_cache
    global ultima_atualizacao

    # lock impede que duas execuções rodem ao mesmo tempo
    with lock:
        try:
            print("[FLUXO] Iniciando extração Linkana...")

            # chama módulo responsável por coletar dados da API Linkana
            resultado = extrair_dados()

            # valida se a resposta veio sem erro
            if resultado and not resultado.get("erro"):

                # atualiza cache em memória
                dados_cache = resultado

                # salva timestamp da atualização
                ultima_atualizacao = time.time()

                # conta quantidade de registros recebidos
                total = len(resultado.get("data", {}).get("rows", []))
                print(f"[FLUXO] Registros atualizados: {total}")

                # publica dados no Copilot
                print("[FLUXO] Publicando no Copilot...")
                publicar_copilot()

            else:
                print("[FLUXO] Falha na extração:", resultado)

        except Exception as e:
            print("[FLUXO] ERRO:", str(e))


# =========================================================
# WORKER AUTOMÁTICO
# =========================================================

def atualizar_fluxo():
    """
    Worker responsável por executar o fluxo automaticamente
    em intervalos definidos.

    Esse processo roda continuamente em background.
    """

    while True:
        executar_fluxo()

        # aguarda o tempo configurado antes da próxima execução
        time.sleep(TEMPO_CACHE)


# =========================================================
# EVENTO DE INICIALIZAÇÃO DA API
# =========================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Evento executado quando a API inicia.

    Aqui iniciamos o worker automático que mantém
    os dados sempre atualizados em memória.
    """

    print("[MAIN] Inicializando worker Linkana")

    # cria thread em background para atualização automática
    thread = threading.Thread(target=atualizar_fluxo, daemon=True)
    thread.start()

    yield


# =========================================================
# INICIALIZAÇÃO DO FASTAPI
# =========================================================

app = FastAPI(
    lifespan=lifespan,

    # desabilita documentação automática em produção
    docs_url=None,
    redoc_url=None
)


# =========================================================
# ROTAS DA API
# =========================================================

@app.get("/status")
def status(auth: None = Depends(verificar_api_key)):
    """
    Endpoint de verificação de status da API.

    Retorna:
    - estado da API
    - timestamp da última atualização de dados
    """

    return {
        "status": "online",
        "ultima_atualizacao": ultima_atualizacao
    }


@app.get("/atualizar")
def atualizar(auth: None = Depends(verificar_api_key)):
    """
    Endpoint para forçar atualização manual do fluxo.

    Inicia uma nova thread executando o fluxo completo
    sem precisar esperar o ciclo automático.
    """

    threading.Thread(target=executar_fluxo, daemon=True).start()

    return {
        "status": "fluxo iniciado",
        "detalhe": "extração Linkana e publicação Copilot em execução"
    }


@app.get("/convites")
def get_convites(
    cnpj: str = Query(default=None),
    auth: None = Depends(verificar_api_key)
):
    """
    Endpoint principal de consulta de dados.

    Permite:
    - retornar todos os registros
    - filtrar registros por CNPJ
    """

    # obtém os registros armazenados no cache
    rows = dados_cache.get("data", {}).get("rows", [])

    # se um CNPJ foi informado, aplica filtro
    if cnpj:
        filtrado = [
            row for row in rows
            if row.get("CNPJ") == cnpj
        ]

        return {
            "total_encontrado": len(filtrado),
            "dados": filtrado
        }

    # caso não haja filtro, retorna todos os registros
    return {
        "total": len(rows),
        "dados": rows
    }


# =========================================================
# INICIALIZAÇÃO DO SERVIDOR
# =========================================================

if __name__ == "__main__":
    """
    Inicializa o servidor FastAPI usando Uvicorn.
    """

    uvicorn.run(
        "main:app",
        host="0.0.0.0",  # permite acesso externo
        port=8001,
        reload=False     # evita duplicação de threads
    )
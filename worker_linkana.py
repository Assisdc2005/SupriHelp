import requests
import re
import json
import os
import pickle
import time
from seleniumbase import Driver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import undetected_chromedriver as uc
from selenium_stealth import stealth


# =========================================================
# CONFIGURAÇÃO DE URLs E ARQUIVOS
# =========================================================

# URL principal do dashboard Linkana
DASHBOARD_URL = "https://app.linkana.com/srm/dashboards/default"

# Template da URL da API para extrair dados do card específico
CARD_URL_TEMPLATE = "https://linkana.metabaseapp.com/api/embed/dashboard/{jwt}/dashcard/1565/card/3603/json"

# Arquivo local onde os cookies serão salvos
COOKIE_FILE = "linkana_cookies.pkl"

# URL de login do Linkana
LOGIN_URL = "https://app.linkana.com/login"

# Credenciais para login
USERNAME = "integracaojwt@json.com"
PASSWORD = "Integração2026."


# =========================================================
# FUNÇÕES DE SESSÃO E COOKIES
# =========================================================

def criar_session():
    """
    Cria uma sessão HTTP com headers básicos para requests.
    """
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    })
    return session


def salvar_cookies(cookiejar):
    """
    Salva cookies em arquivo local para reutilização futura.
    """
    with open(COOKIE_FILE, "wb") as f:
        pickle.dump(cookiejar, f)


def carregar_cookies():
    """
    Carrega cookies do arquivo local e adiciona na sessão requests.
    Se não houver cookies, apenas retorna a sessão limpa.
    """
    session = criar_session()

    if os.path.exists(COOKIE_FILE):
        with open(COOKIE_FILE, "rb") as f:
            cookies = pickle.load(f)

        if isinstance(cookies, list):
            for c in cookies:
                session.cookies.set(
                    c["name"],
                    c["value"],
                    domain=c.get("domain"),
                    path=c.get("path")
                )
        else:
            session.cookies = cookies

        print("[LINKANA] Cookies carregados")
    else:
        print("[LINKANA] Nenhum cookie encontrado")

    return session


# =========================================================
# LOGIN VIA SELENIUM
# =========================================================

def login_via_selenium():
    """
    Realiza login no Linkana usando Selenium + undetected_chromedriver.

    Passos:
    1. Abre página de login
    2. Preenche email e senha
    3. Trata CAPTCHA se necessário
    4. Aguarda redirecionamento
    5. Coleta cookies e salva localmente
    """

    print("[LINKANA] Iniciando login via Selenium...")

    driver = Driver(
        uc=True,        # habilita undetected_chromedriver
        headless=False  # modo visível para debugging
    )

    driver.uc_open_with_reconnect(
        LOGIN_URL,
        reconnect_time=6  # tenta reconectar se houver falha inicial
    )

    try:
        # tenta clicar no CAPTCHA se existir
        try:
            driver.uc_gui_click_captcha()
        except:
            pass

        # preenche email
        WebDriverWait(driver, 20).until(
            EC.visibility_of_element_located((By.ID, "user[email]"))
        ).send_keys(USERNAME)

        # clica no botão continuar
        WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable((By.XPATH, "//button[@type='submit']"))
        ).click()

        # preenche senha
        WebDriverWait(driver, 20).until(
            EC.visibility_of_element_located((By.ID, "user[password]"))
        ).send_keys(PASSWORD)

        # clica no botão login
        WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable((By.XPATH, "//button[@type='submit']"))
        ).click()

        # espera redirecionamento final para dashboard
        WebDriverWait(driver, 60).until(
            EC.url_contains("app.linkana.com")
        )

        print("✅ Login realizado")

        # acessa dashboard
        driver.get(DASHBOARD_URL)

        # espera o iframe carregar
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.TAG_NAME, "iframe"))
        )

        time.sleep(3)  # pequeno delay para garantir carregamento completo

        # coleta cookies da sessão Selenium
        cookies = driver.get_cookies()
        cookiejar = requests.cookies.RequestsCookieJar()

        for c in cookies:
            cookiejar.set(
                c["name"],
                c["value"],
                domain=c.get("domain"),
                path=c.get("path")
            )

        # salva cookies em arquivo local
        salvar_cookies(cookiejar)

        driver.quit()

        return cookiejar

    except Exception as e:
        driver.quit()
        raise Exception(f"[LINKANA] Falha no login Selenium: {e}")


# =========================================================
# EXTRAÇÃO DE DADOS
# =========================================================

def extrair_dados():
    """
    Função principal que retorna os dados do dashboard Linkana em JSON.

    Passos:
    1. Tenta usar sessão com cookies salvos
    2. Se não funcionar, realiza login via Selenium
    3. Extrai JWT da página
    4. Monta URL da API do card
    5. Faz request e retorna JSON
    """

    # carrega cookies existentes ou cria sessão limpa
    session = carregar_cookies()

    resp = session.get(DASHBOARD_URL, allow_redirects=True)

    if resp.status_code != 200:
        print("[LINKANA] Tentando renovar sessão via request...")

        session.get(DASHBOARD_URL)
        resp = session.get(DASHBOARD_URL)

        # se ainda falhar, usa Selenium para login
        if resp.status_code != 200:
            print("[LINKANA] Sessão inválida, iniciando Selenium")
            cookies = login_via_selenium()
            session = criar_session()
            for c in cookies:
                session.cookies.set(
                    c.name,
                    c.value,
                    domain=c.domain,
                    path=c.path
                )
            resp = session.get(DASHBOARD_URL)

            if resp.status_code != 200:
                return {"erro": f"Falha ao acessar dashboard ({resp.status_code})"}

    # salva cookies atualizados
    salvar_cookies(session.cookies)

    html = resp.text

    # extrai JWT da página
    match = re.search(r'embed/dashboard/([^"/]+)', html)
    if not match:
        return {"erro": "JWT não encontrado"}

    jwt = match.group(1).split('#')[0]
    print("[LINKANA] JWT encontrado:", jwt)

    # monta URL final da API do card
    api_url = CARD_URL_TEMPLATE.format(jwt=jwt) + "?parameters={}&format_rows=true&pivot_results=false"

    headers = {
        "accept": "application/json",
        "x-metabase-client": "embedding-iframe",
        "x-metabase-embedded": "true"
    }

    # chama API do card
    resp_api = session.get(api_url, headers=headers)

    if resp_api.status_code != 200:
        return {"erro": f"Erro API {resp_api.status_code}"}

    # converte resposta em JSON
    json_data = resp_api.json()

    print("[LINKANA] Total registros:", len(json_data))
    print("STATUS DASHBOARD:", resp.status_code)
    print("URL FINAL:", resp.url)

    return {"data": {"rows": json_data}}
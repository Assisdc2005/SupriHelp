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

# URLs e arquivos
DASHBOARD_URL = "https://app.linkana.com/srm/dashboards/default"
CARD_URL_TEMPLATE = "https://linkana.metabaseapp.com/api/embed/dashboard/{jwt}/dashcard/1565/card/3603/json"
COOKIE_FILE = "linkana_cookies.pkl"
LOGIN_URL = "https://app.linkana.com/login"

USERNAME = "matheus.assis@amaggi.com.br"
PASSWORD = "Assis2005."


def criar_session():
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    })
    return session


def salvar_cookies(cookiejar):
    with open(COOKIE_FILE, "wb") as f:
        pickle.dump(cookiejar, f)


def carregar_cookies():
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


def login_via_selenium():

    print("[LINKANA] Iniciando login via Selenium...")

    driver = Driver(
        uc=True,
        headless=False
    )

    driver.uc_open_with_reconnect(
        LOGIN_URL,
        reconnect_time=6
    )

    try:

        try:
            driver.uc_gui_click_captcha()
        except:
            pass

        WebDriverWait(driver, 20).until(
            EC.visibility_of_element_located((By.ID, "user[email]"))
        ).send_keys(USERNAME)

        WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable((By.XPATH, "//button[@type='submit']"))
        ).click()

        WebDriverWait(driver, 20).until(
            EC.visibility_of_element_located((By.ID, "user[password]"))
        ).send_keys(PASSWORD)

        WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable((By.XPATH, "//button[@type='submit']"))
        ).click()

        WebDriverWait(driver, 60).until(
            EC.url_contains("app.linkana.com")
        )

        print("✅ Login realizado")

        driver.get(DASHBOARD_URL)

        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.TAG_NAME, "iframe"))
        )

        time.sleep(3)

        cookies = driver.get_cookies()

        cookiejar = requests.cookies.RequestsCookieJar()

        for c in cookies:
            cookiejar.set(
                c["name"],
                c["value"],
                domain=c.get("domain"),
                path=c.get("path")
            )

        salvar_cookies(cookiejar)

        driver.quit()

        return cookiejar

    except Exception as e:

        driver.quit()
        raise Exception(f"[LINKANA] Falha no login Selenium: {e}")


def extrair_dados():

    session = carregar_cookies()

    resp = session.get(DASHBOARD_URL, allow_redirects=True)

    if resp.status_code != 200:

        print("[LINKANA] Tentando renovar sessão via request...")

        session.get(DASHBOARD_URL)

        resp = session.get(DASHBOARD_URL)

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

    salvar_cookies(session.cookies)

    html = resp.text

    match = re.search(r'embed/dashboard/([^"/]+)', html)

    if not match:
        return {"erro": "JWT não encontrado"}

    jwt = match.group(1).split('#')[0]

    print("[LINKANA] JWT encontrado:", jwt)

    api_url = CARD_URL_TEMPLATE.format(jwt=jwt) + "?parameters={}&format_rows=true&pivot_results=false"

    headers = {
        "accept": "application/json",
        "x-metabase-client": "embedding-iframe",
        "x-metabase-embedded": "true"
    }

    resp_api = session.get(api_url, headers=headers)

    if resp_api.status_code != 200:
        return {"erro": f"Erro API {resp_api.status_code}"}

    json_data = resp_api.json()

    print("[LINKANA] Total registros:", len(json_data))
    print("STATUS DASHBOARD:", resp.status_code)
    print("URL FINAL:", resp.url)

    return {"data": {"rows": json_data}}
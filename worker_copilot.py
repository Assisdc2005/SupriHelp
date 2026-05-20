import sys
import os
import time
import pickle
from seleniumbase import Driver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

# =========================================================
# CONFIGURAÇÃO
# =========================================================

# URL principal do Copilot Studio
COPILOT_URL = "https://copilotstudio.microsoft.com/environments/Default-d369179f-4330-4652-b8f3-cbf871056d2f/bots/83503342-3225-f011-8c4d-00224832457c/overview"

# Diretório local onde o perfil do Chrome será salvo (persistência de sessão)
COPILOT_USER_DATA_DIR = r"C:\chrome_copilot"

# Arquivo local onde os cookies serão salvos
COOKIE_FILE = "copilot_cookies.pkl"


# =========================================================
# FUNÇÃO DE LOG SIMPLES
# =========================================================

def log(etapa, detalhe=""):
    """
    Exibe logs com timestamp e etapa.
    """
    from datetime import datetime
    agora = datetime.now().strftime("%H:%M:%S")
    print(f"[{agora}] [{etapa}] {detalhe}", flush=True)


# =========================================================
# FUNÇÕES DE COOKIES
# =========================================================

def salvar_cookies(driver):
    """
    Salva cookies da sessão Selenium em arquivo local.
    """
    try:
        cookies = driver.get_cookies()
        with open(COOKIE_FILE, "wb") as f:
            pickle.dump(cookies, f)
        log("COOKIES", "Cookies salvos com sucesso.")
    except Exception as e:
        log("COOKIES_ERRO", str(e))


def restaurar_cookies(driver):
    """
    Tenta restaurar cookies salvos para evitar login manual.
    Retorna True se cookies foram aplicados com sucesso.
    """
    if not os.path.exists(COOKIE_FILE):
        return False
    try:
        with open(COOKIE_FILE, "rb") as f:
            cookies = pickle.load(f)
        for cookie in cookies:
            driver.add_cookie(cookie)
        log("COOKIES", "Cookies restaurados.")
        return True
    except Exception as e:
        log("COOKIES_ERRO", str(e))
        return False


# =========================================================
# FUNÇÃO PRINCIPAL DE PUBLICAÇÃO
# =========================================================

def publicar_copilot():
    """
    Automação para publicar um bot no Copilot Studio usando SeleniumBase.
    Fluxo:
    1. Inicia Chrome em modo headless.
    2. Tenta restaurar cookies para evitar login.
    3. Acessa URL do bot.
    4. Clica no botão "Publicar" e confirma.
    5. Salva cookies atualizados.
    """
    driver = None

    try:
        log("COPILOT", "Iniciando execução standalone...")

        # Cria driver SeleniumBase com perfil persistente
        driver = Driver(
            headless=True,
            user_data_dir=COPILOT_USER_DATA_DIR,
            chromium_arg="--start-maximized "
                         "--profile-directory=Default "
                         "--no-sandbox "
                         "--disable-dev-shm-usage "
                         "--disable-blink-features=AutomationControlled"
        )

        wait = WebDriverWait(driver, 90)

        driver.get("https://copilotstudio.microsoft.com")

        # tenta restaurar cookies se existirem e atualiza a página
        restaurado = restaurar_cookies(driver)
        if restaurado:
            driver.refresh()

        # acessa página do bot específico
        driver.get(COPILOT_URL)

        log("COPILOT", "Aguardando interface do Copilot...")

        try:
            # aguarda botão "Publicar" clicável
            botao_publicar = wait.until(
                EC.element_to_be_clickable((
                    By.XPATH,
                    "//button[.//span[contains(text(),'Publicar')] or contains(.,'Publicar')]"
                ))
            )
        except TimeoutException:
            raise Exception(
                "Sessão inválida ou redirecionado para login. "
                "Login manual é necessário ao menos uma vez nesse ambiente."
            )

        log("COPILOT", "Sessão válida detectada.")

        # salva cookies após sessão válida
        salvar_cookies(driver)

        # rola até o botão e clica
        driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});",
            botao_publicar
        )
        time.sleep(1)
        driver.execute_script("arguments[0].click();", botao_publicar)
        log("COPILOT", "Botão Publicar clicado.")

        log("COPILOT", "Aguardando modal de confirmação...")

        # espera o modal de confirmação aparecer e clica
        botao_confirmar = wait.until(
            EC.element_to_be_clickable((
                By.CSS_SELECTOR,
                "button[data-testid='BotPublishingStates-confirm-publish']"
            ))
        )
        driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});",
            botao_confirmar
        )
        time.sleep(1)
        driver.execute_script("arguments[0].click();", botao_confirmar)
        log("COPILOT", "Confirmação clicada.")

        time.sleep(5)
        log("COPILOT", "Publicação iniciada com sucesso.")

    except Exception as e:
        log("ERRO", str(e))
        input("Pressione ENTER para sair...")

    finally:
        if driver:
            time.sleep(3)
            driver.quit()


# =========================================================
# EXECUÇÃO STANDALONE
# =========================================================

if __name__ == "__main__":
    publicar_copilot()
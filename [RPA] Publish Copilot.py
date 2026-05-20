from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import ElementClickInterceptedException, StaleElementReferenceException, TimeoutException
import time

# ----------------------------
# CONFIG INICIAL (HEADLESS)
# ----------------------------
driver_path = r"C:\Users\matheus.assis\Downloads\msedgedriver.exe"
service = Service(driver_path)

options = Options()
options.add_argument("--disable-gpu")
options.add_argument("--window-size=1920,1080")  # garante que elementos sejam visíveis mesmo headless

driver = webdriver.Edge(service=service, options=options)

url = "https://copilotstudio.microsoft.com/environments/Default-d369179f-4330-4652-b8f3-cbf871056d2f/bots/83503342-3225-f011-8c4d-00224832457c/overview"
driver.get(url)
time.sleep(10)

wait = WebDriverWait(driver, 40)

# ----------------------------
# AUXILIAR: espera o botão habilitar
# ----------------------------
def esperar_habilitar(elemento, timeout=40):
    print("⏳ Aguardando botão habilitar...")
    for _ in range(timeout * 2):
        try:
            if elemento.is_enabled():
                print("✔ Botão está habilitado!")
                return True
        except Exception:
            pass
        time.sleep(0.5)
    print("❌ Botão não habilitou a tempo.")
    return False

# ----------------------------
# AUXILIAR: buscar shadow root recursivo
# ----------------------------
def buscar_shadow(elemento, selectors):
    for sel in selectors:
        try:
            shadow_root = driver.execute_script("return arguments[0].shadowRoot", elemento)
            if shadow_root:
                return shadow_root.find_element(By.CSS_SELECTOR, sel)
        except Exception:
            continue
    return None

# ----------------------------
# FUNÇÃO: clicar botão normal + fallback + shadow DOM + iframe
# ----------------------------
def clicar_com_fallback(nome, xpaths=None, css_shadow=None, esperar_enable=False, retries=3):
    print(f"\n⏳ Procurando botão '{nome}'...")
    for attempt in range(1, retries + 1):
        try:
            # DOM principal
            if xpaths:
                for xpath in xpaths:
                    try:
                        elemento = WebDriverWait(driver, 10).until(
                            EC.element_to_be_clickable((By.XPATH, xpath))
                        )
                        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", elemento)
                        if esperar_enable and not esperar_habilitar(elemento):
                            raise Exception(f"❌ '{nome}' não habilitou a tempo.")
                        elemento.click()
                        print(f"✔ Clique no botão '{nome}' realizado no DOM principal.")
                        return
                    except (StaleElementReferenceException, ElementClickInterceptedException):
                        continue
                    except TimeoutException:
                        continue

            # Iframes
            iframes = driver.find_elements(By.TAG_NAME, "iframe")
            for idx, frame in enumerate(iframes):
                try:
                    driver.switch_to.frame(frame)
                    if xpaths:
                        for xpath in xpaths:
                            try:
                                elemento = WebDriverWait(driver, 8).until(
                                    EC.element_to_be_clickable((By.XPATH, xpath))
                                )
                                driver.execute_script("arguments[0].scrollIntoView({block:'center'});", elemento)
                                if esperar_enable and not esperar_habilitar(elemento):
                                    raise Exception(f"❌ '{nome}' não habilitou no iframe {idx}")
                                elemento.click()
                                print(f"✔ Clique no botão '{nome}' realizado no iframe {idx}.")
                                driver.switch_to.default_content()
                                return
                            except (StaleElementReferenceException, ElementClickInterceptedException):
                                continue
                    # Shadow DOM dentro do iframe
                    if css_shadow:
                        for host_selector, inner_selector in css_shadow:
                            try:
                                host = driver.find_element(By.CSS_SELECTOR, host_selector)
                                elemento = buscar_shadow(host, [inner_selector])
                                if elemento:
                                    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", elemento)
                                    driver.execute_script("arguments[0].click();", elemento)
                                    print(f"✔ Clique no botão '{nome}' no shadow DOM do iframe realizado.")
                                    driver.switch_to.default_content()
                                    return
                            except Exception:
                                continue
                finally:
                    driver.switch_to.default_content()

            # Shadow DOM fora do iframe
            if css_shadow:
                for host_selector, inner_selector in css_shadow:
                    try:
                        host = driver.find_element(By.CSS_SELECTOR, host_selector)
                        elemento = buscar_shadow(host, [inner_selector])
                        if elemento:
                            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", elemento)
                            driver.execute_script("arguments[0].click();", elemento)
                            print(f"✔ Clique no botão '{nome}' no shadow DOM fora do iframe realizado.")
                            return
                    except Exception:
                        continue

        except Exception as e:
            print(f"⚠️ Tentativa {attempt}/{retries} para '{nome}' falhou: {e}")
            time.sleep(1)

    raise Exception(f"❌ Botão '{nome}' NÃO foi encontrado ou clicado após {retries} tentativas!")

# ----------------------------
# EXECUÇÃO BOTÕES
# ----------------------------
time.sleep(1.5)

# Ignorar
clicar_com_fallback(
    "Ignorar",
    xpaths=["//button[@type='button' and text()='Ignorar']", "//button[contains(., 'Ignorar')]"]
)

# REMOVIDO: botão Confirmar

# Publicar
clicar_com_fallback(
    "Publicar",
    xpaths=["//button[@aria-label='Publicar']", "//button[contains(normalize-space(), 'Publicar')]"],
    esperar_enable=True
)

# Publicar (Confirmação Final)
clicar_com_fallback(
    "Publicar (Confirmação Final)",
    xpaths=[
        "//button[@data-testid='BotPublishingStates-confirm-publish']",
        "//button[@data-telemetry-id='BotPublishingStates-confirm-publish']",
        "//button[contains(., 'Publicar')]"
    ]
)

print("\n🎉 PROCESSO FINALIZADO COM SUCESSO! 🎉")
time.sleep(59)
driver.quit()
print("\n<UNK> Programa finalizado com sucesso!")
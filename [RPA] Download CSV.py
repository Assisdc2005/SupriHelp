# =====================================================================
# IMPORTS
# =====================================================================
from seleniumbase import Driver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pickle
import time

# =====================================================================
# CREDENCIAIS DE ACESSO
# =====================================================================
email = "matheus.assis@amaggi.com.br"
senha = "Assis2005."

# =====================================================================
# FASE 1: LOGIN VISÍVEL PARA CAPTCHA
# =====================================================================
driver = Driver(uc=True, headless=False)  # visível para poder clicar no captcha
url = "https://app.linkana.com/"

driver.maximize_window()
time.sleep(2)

try:
    print("\n⏳ Abrindo Linkana (visível para captcha)...")
    driver.uc_open_with_reconnect(url, reconnect_time=6)

    time.sleep(5)

    # Aqui é necessário clicar manualmente ou automático no captcha
    driver.uc_gui_click_captcha()
    print("✅ Site aberto e captcha (se houver) resolvido.")
    time.sleep(5)

    # Preencher email
    WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, "user[email]"))
    ).send_keys(email)
    print(f"✅ Email '{email}' preenchido.")
    time.sleep(3)

    # Submeter email
    WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, "//button[@type='submit']"))
    ).click()
    print("✅ Clique em 'Submit' do email realizado.")

    # Preencher senha
    WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, "user[password]"))
    ).send_keys(senha)
    print("✅ Senha preenchida.")
    time.sleep(5)

    # Submeter senha
    WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, "//button[@type='submit']"))
    ).click()
    print("✅ Clique em 'Submit' da senha realizado.")

    # Espera para o dashboard carregar completamente
    time.sleep(10)

    # =================================================================
    # SALVAR COOKIES PARA USO POSTERIOR
    # =================================================================
    pickle.dump(driver.get_cookies(), open("cookies.pkl", "wb"))
    print("✅ Cookies salvos para execução invisível futura.")

except Exception as e:
    print(f"\n💥 Erro durante login visível: {e}")

finally:
    driver.quit()
    print("\n✅ Driver visível finalizado. Agora podemos rodar invisível.")

# =====================================================================
# FASE 2: EXECUÇÃO INVISÍVEL USANDO COOKIES
# =====================================================================
driver = Driver(uc=True, headless=True)  # navegador invisível
driver.maximize_window()
driver.get("https://app.linkana.com/")

# Carregar cookies salvos
cookies = pickle.load(open("cookies.pkl", "rb"))
for cookie in cookies:
    driver.add_cookie(cookie)

# Atualizar a página para aplicar cookies e manter sessão logada
driver.refresh()
time.sleep(4)
print("\n✅ Sessão carregada em modo invisível.")

# =====================================================================
# NAVEGAÇÃO PARA DASHBOARD E OPERAÇÕES AUTOMATIZADAS
# =====================================================================
driver.get("https://app.linkana.com/srm/dashboards/default")
time.sleep(4)
xpath_fornecedor = "//div[@role='tab' and @aria-label='Fornecedores']"

iframes = WebDriverWait(driver, 10).until(
    EC.presence_of_all_elements_located((By.TAG_NAME, "iframe"))
)
print(f"\n🔍 Total iframes encontrados: {len(iframes)}")

found = False

for index, frame in enumerate(iframes):
    try:
        driver.switch_to.default_content()
        driver.switch_to.frame(frame)
        print(f"\n⏳ Tentando iframe {index}...")

        fornecedor_btn = WebDriverWait(driver, 3).until(
            EC.element_to_be_clickable((By.XPATH, xpath_fornecedor))
        )
        print(f"🟢 'Fornecedores' encontrado no iframe {index}")
        driver.execute_script("arguments[0].click();", fornecedor_btn)
        time.sleep(10)

        # Botão de menu
        menu_buttons = WebDriverWait(driver, 10).until(
            lambda d: [b for b in
                       d.find_elements(By.CSS_SELECTOR, "button[data-testid='public-or-embedded-dashcard-menu']") if
                       b.is_displayed() and b.is_enabled()]
        )
        time.sleep(10)

        if len(menu_buttons) >= 5:
            quinto_botao = menu_buttons[4]  # índice 4 = quinto botão
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", quinto_botao)
            time.sleep(10)  # pequeno delay para garantir renderização
            driver.execute_script("arguments[0].click();", quinto_botao)
            print("✅ Clique no quinto botão de menu realizado!")
        else:
            print(f"⚠️ Apenas {len(menu_buttons)} botões disponíveis, não é possível clicar no quinto.")

        # Botão download
        download_btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((
                By.XPATH,
                "//button[@aria-label='Fazer download de resultados']"
            ))
        )
        driver.execute_script("arguments[0].click();", download_btn)
        print("✅ Botão 'Fazer download de resultados' clicado com sucesso!")
        time.sleep(10)
        # Clique duplicado "Baixar"
        try:
            baixar_inside_iframe = WebDriverWait(driver, 3).until(
                EC.presence_of_element_located((
                    By.CSS_SELECTOR,
                    "button[data-testid='download-results-button']"
                ))
            )
            driver.execute_script("arguments[0].click();", baixar_inside_iframe)
            print("🟢 Clique inicial no 'Baixar' (iframe)")
        except:
            print("⚠️ Botão não encontrado no iframe (normal)")

        driver.switch_to.default_content()
        baixar_btn = WebDriverWait(driver, 15).until(
            EC.presence_of_all_elements_located((
                By.CSS_SELECTOR,
                "button[data-testid='download-results-button']"
            ))
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", baixar_btn[0])
        driver.execute_script("arguments[0].click();", baixar_btn[0])
        print("✅ Botão REAL 'Baixar' clicado com sucesso!")

        time.sleep(20)
        driver.quit()
        found = True
        break

    except Exception as e:
        print(f"❌ Erro no iframe {index}: {type(e).__name__} - {e}")

if not found:
    print("\n🚨 Nenhum iframe possui o botão 'Fornecedores' ou 'baixar'")

driver.quit()
print("\n✅ Execução invisível finalizada. Driver fechado.")

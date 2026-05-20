# main.py
import os
import time
import threading
import subprocess
import sys

# ===================================================
# CONFIGURAÇÕES DE PASTAS E ARQUIVOS
# ===================================================
DOWNLOAD_FOLDER = r"C:\Users\matheus.assis\PycharmProjects\Amaggi-Automações\downloaded_files"
PROCESSED_FOLDER = os.path.join(DOWNLOAD_FOLDER, "processed")
os.makedirs(PROCESSED_FOLDER, exist_ok=True)

python_exe = sys.executable

# ===================================================
# FUNÇÃO: RODAR SCRIPT 2 - MONITOR CSV → XLSX
# ===================================================
def monitor_csv():
    print("\n===== INICIANDO MONITORAMENTO CSV → XLSX =====\n")
    try:
        subprocess.run([
            python_exe,
            r"C:\Users\matheus.assis\PycharmProjects\Amaggi-Automações\[RPA] Tratar CSV para XLSX.py"
        ], check=True)
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Erro no monitoramento do Código 2: {e}\n")

# ===================================================
# FUNÇÃO: RODAR SCRIPT 1 - LINKANA DOWNLOADER
# ===================================================
def run_codigo1():
    print("\n===== INICIANDO CÓDIGO 1: Linkana Downloader =====\n")
    try:
        subprocess.run([
            python_exe,
            r"C:\Users\matheus.assis\PycharmProjects\Amaggi-Automações\Códigos em desenvolvimento\[RPA] Download CSV.py"
        ], check=True)
        print("\n✅ Código 1 finalizado!\n")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Erro ao executar Código 1: {e}\n")

# ===================================================
# FUNÇÃO: RODAR SCRIPT 3 - PUBLISH COPILOT
# ===================================================
def run_codigo3():
    print("\n===== INICIANDO CÓDIGO 3: Publish Copilot =====\n")
    try:
        subprocess.run([
            python_exe,
            r"C:\Users\matheus.assis\PycharmProjects\Amaggi-Automações\[RPA] Publish Copilot.py"
        ], check=True)
        print("\n✅ Código 3 finalizado!\n")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Erro ao executar Código 3: {e}\n")

# ===================================================
# LOOP PRINCIPAL - EXECUÇÃO A CADA 40 MINUTOS
# ===================================================
INTERVAL_MINUTES = 40

if __name__ == "__main__":
    # 1️⃣ Inicia monitoramento do Código 2 em background
    monitor_thread = threading.Thread(target=monitor_csv, daemon=True)
    monitor_thread.start()

    while True:
        print("\n===============================================")
        print(f"INICIANDO CICLO DE AUTOMAÇÃO - {time.ctime()}")
        print("===============================================")

        try:
            # 2️⃣ Rodar Código 1 (gera CSVs que o monitoramento vai pegar)
            run_codigo1()

            # 3️⃣ Rodar Código 3 (Copilot Studio) se necessário
            run_codigo3()

        except Exception as e:
            print(f"\n❌ ERRO NO LOOP PRINCIPAL: {type(e).__name__} - {e}\n")

        print(f"\n⏳ Aguardando {INTERVAL_MINUTES} minutos até o próximo ciclo...\n")
        time.sleep(INTERVAL_MINUTES * 200)

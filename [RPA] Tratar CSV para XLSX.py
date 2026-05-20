import os
import time
import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string
from datetime import datetime
import win32com.client

# ==============================
# CONFIGURAÇÕES
# ==============================
watch_folder = r"C:\Users\matheus.assis\PycharmProjects\Amaggi-Automações\downloaded_files"
destination_excel = r"C:\Users\matheus.assis\Amaggi Corp\Suprimentos - ChatBot\SupriHelp.xlsx"
table_name = "Tabela1"

processed_folder = os.path.join(watch_folder, "processed")
os.makedirs(processed_folder, exist_ok=True)

# ==============================
# FUNÇÃO: PROCESSAR CSV → XLSX
# ==============================
def convert_csv_to_xlsx(csv_path):
    df = pd.read_csv(csv_path, sep=",", dtype=str)
    xlsx_path = csv_path.replace(".csv", ".xlsx")

    df.to_excel(xlsx_path, index=False)
    print(f"📄 Convertido para XLSX: {xlsx_path}")

    return xlsx_path


# ==============================
# ESCREVER DADOS NA TABELA
# ==============================
def write_df_to_table(df, destination_excel, table_name):

    values = df.astype(object).where(pd.notnull(df), None).values.tolist()
    rows_count = len(values)

    wb = load_workbook(destination_excel)
    ws = wb.active

    table = None
    for t in ws._tables.values():
        if t.name == table_name:
            table = t
            break
    if not table:
        raise Exception(f"Tabela '{table_name}' não encontrada!")

    start_cell, end_cell = table.ref.split(":")

    start_col_letter = ''.join(filter(str.isalpha, start_cell))
    start_row = int(''.join(filter(str.isdigit, start_cell)))
    end_col_letter = ''.join(filter(str.isalpha, end_cell))
    end_row = int(''.join(filter(str.isdigit, end_cell)))  # 🔧 AJUSTE

    start_col_idx = column_index_from_string(start_col_letter)

    # ==============================
    # 🔧 LIMPAR APENAS DADOS DA TABELA (SEM MATAR A PLANILHA)
    # ==============================
    if end_row > start_row:
        ws.delete_rows(start_row + 1, end_row - start_row)

    # ==============================
    # ESCREVER NOVOS DADOS
    # ==============================
    insert_row = start_row + 1
    for i, row in enumerate(values):
        r = insert_row + i
        for j, val in enumerate(row):
            ws.cell(row=r, column=start_col_idx + j, value=val)

    # ==============================
    # 🔧 ATUALIZAR REF DA TABELA (OBRIGATÓRIO)
    # ==============================
    new_end_row = start_row + rows_count
    table.ref = f"{start_col_letter}{start_row}:{end_col_letter}{new_end_row}"

    # ==============================
    # 🔧 DIRTY CELL (FORÇA MUDANÇA REAL)
    # ==============================
    ws["ZZ1"] = f"updated_{datetime.now().isoformat()}"

    wb.save(destination_excel)
    wb.close()

    print(f"🔄 Tabela atualizada com {rows_count} linhas!")


# ==============================
# 🔥 FORÇAR SALVAMENTO HUMANO
# ==============================
def force_excel_human_save(excel_path):
    excel = win32com.client.Dispatch("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False

    wb = excel.Workbooks.Open(excel_path)
    wb.Save()
    wb.Close()

    excel.Quit()
    time.sleep(2)


# ==============================
# MONITORAMENTO DA PASTA
# ==============================
print("👀 Monitorando pasta por novos CSV...")

seen_files = set()

while True:
    files = [f for f in os.listdir(watch_folder) if f.lower().endswith(".csv")]

    for f in files:
        csv_path = os.path.join(watch_folder, f)

        if csv_path not in seen_files:
            print(f"📥 Detectado novo arquivo: {csv_path}")
            seen_files.add(csv_path)

            # 1) Converter CSV → XLSX
            xlsx_path = convert_csv_to_xlsx(csv_path)

            # 2) Atualizar tabela
            df = pd.read_excel(xlsx_path, dtype=str)
            write_df_to_table(df, destination_excel, table_name)

            # 🔥 FORÇA SHAREPOINT / ONEDRIVE
            force_excel_human_save(destination_excel)

            # 3) Mover arquivos para processed/
            os.rename(csv_path, os.path.join(processed_folder, os.path.basename(csv_path)))
            os.rename(xlsx_path, os.path.join(processed_folder, os.path.basename(xlsx_path)))

            print("📦 Arquivos movidos para /processed\n")

    time.sleep(30)

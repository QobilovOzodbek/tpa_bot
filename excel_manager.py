import openpyxl
import os

TSIKL_FILE = "tsikl_vaqti.xlsx"
ZAPCHAST_FILE = "zapchast_ostat.xlsx"

def init_files():
    """Agar fayllar mavjud bo'lmasa, namuna sifatida yaratib beradi"""
    if not os.path.exists(TSIKL_FILE):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["N", "uskuna", "qolip"])
        for i in range(1, 21):
            ws.append([i, f"Uskuna-{i}", f"Qolip-{i}"])
        wb.save(TSIKL_FILE)

    if not os.path.exists(ZAPCHAST_FILE):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["nom", "bolim", "sap_cod", "soni"])
        for i in range(1, 12):
            ws.append([f"Detal-{i}", f"Bo'lim-{(i%3)+1}", f"SAP-100{i}", 50])
        wb.save(ZAPCHAST_FILE)

def get_uskunalar():
    """tsikl_vaqti.xlsx dan uskuna va qoliplarni o'qiydi"""
    wb = openpyxl.load_workbook(TSIKL_FILE)
    ws = wb.active
    data = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] is not None:
            data.append({
                "n": row[0],
                "uskuna": str(row[1]),
                "qolip": str(row[2])
            })
    return data

def get_zapchastlar():
    """zapchast_ostat.xlsx dan barcha ehtiyot qismlarni o'qiydi"""
    wb = openpyxl.load_workbook(ZAPCHAST_FILE)
    ws = wb.active
    # Agar 4-ustun (soni) bo'lmasa, qo'shib qo'yamiz
    if ws.cell(row=1, column=4).value is None:
        ws.cell(row=1, column=4, value="soni")
        for r in range(2, ws.max_row + 1):
            if ws.cell(row=r, column=4).value is None:
                ws.cell(row=r, column=4, value=0)
        wb.save(ZAPCHAST_FILE)

    data = []
    for idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if row[0] is not None:
            data.append({
                "row_idx": idx,
                "nom": str(row[0]),
                "bolim": str(row[1]),
                "sap_cod": str(row[2]),
                "soni": int(row[3]) if row[3] is not None else 0
            })
    return data

def update_zapchast_soni(row_idx: int, delta: int):
    """Detal sonini o'zgartiradi (delta manfiy bo'lsa ayiradi, musbat bo'lsa qo'shadi)"""
    wb = openpyxl.load_workbook(ZAPCHAST_FILE)
    ws = wb.active
    current_val = ws.cell(row=row_idx, column=4).value
    current_val = int(current_val) if current_val is not None else 0
    
    new_val = current_val + delta
    if new_val < 0:
        return False, current_val
    
    ws.cell(row=row_idx, column=4, value=new_val)
    wb.save(ZAPCHAST_FILE)
    return True, new_val

def add_new_zapchast(nom: str, bolim: str, sap_cod: str, soni: int):
    """zapchast_ostat.xlsx ga yangi detal qo'shadi"""
    wb = openpyxl.load_workbook(ZAPCHAST_FILE)
    ws = wb.active
    ws.append([nom, bolim, sap_cod, soni])
    wb.save(ZAPCHAST_FILE)

def add_new_uskuna(uskuna: str, qolip: str):
    """tsikl_vaqti.xlsx ga yangi uskuna va qolip qo'shadi"""
    wb = openpyxl.load_workbook(TSIKL_FILE)
    ws = wb.active
    next_n = ws.max_row  # 1-qator sarlavha bo'lgani uchun max_row keyingi tartib raqamga teng
    ws.append([next_n, uskuna, qolip])
    wb.save(TSIKL_FILE)

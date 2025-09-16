import openpyxl
from decimal import Decimal
from io import BytesIO
from menu import get_db_connection

def migrate_all_yields():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT id, tech_doc
        FROM dishes
        WHERE tech_doc IS NOT NULL
          AND (yield = 0 OR yield IS NULL)
    """)
    rows = cur.fetchall()
    cur.close()

    update_sql = "UPDATE dishes SET yield = %s WHERE id = %s"
    count = 0

    for r in rows:
        blob = r['tech_doc']
        yv = Decimal("0.000")
        try:
            wb = openpyxl.load_workbook(BytesIO(blob), data_only=True)
            ws = wb.active
            for row in ws.iter_rows(min_row=4, values_only=True):
                raw = row[2] if len(row)>2 else None
                if isinstance(raw, str) and "вихід готової сировини" in raw.lower():
                    v = row[4] if len(row)>4 and row[4] is not None else \
                        (row[5] if len(row)>5 else None)
                    if v is not None:
                        yv = Decimal(str(v)).quantize(Decimal("0.000"))
                    break
        except Exception as e:
            print(f"[ID {r['id']}] Помилка читання Excel: {e}")
            continue

        if yv != Decimal("0.000"):
            try:
                c2 = conn.cursor()
                c2.execute(update_sql, (float(yv), r['id']))
                conn.commit()
                c2.close()
                count += 1
            except Exception as e:
                print(f"[ID {r['id']}] Помилка оновлення yield: {e}")

    conn.close()
    print(f"Міграція завершена: оновлено {count} записів.")

if __name__ == "__main__":
    migrate_all_yields()

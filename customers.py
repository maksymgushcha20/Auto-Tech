import tkinter as tk
from new_window import create_new_window
import mysql.connector
import tkinter.ttk as ttk
import tkcalendar as tkc
import re
import datetime
from tkinter import messagebox, simpledialog
import shutil
import io, os, sys, subprocess
from io import BytesIO
from PIL import Image, ImageTk
from copy import copy
from openpyxl.drawing.image import Image as XLImage
from openpyxl import load_workbook

customers_window = None
contact_windows = {}
orders_window = None
list_frame = None
order_windows = {}
category_window = None
dishes_windows  = {}
proposal_blocks = []
current_block  = None
proposal_path = None

current_orders_customer = None
orders_list_container = None
orders_canvas = None
scrollbar = None
new_order_window = None
current_orders_customer = None

VENDOR_NAME = "Андрій Труба"
VENDOR_PHONE = "+380936383564"

def refresh_orders_window():
    global orders_list_container, orders_canvas, scrollbar
    if not orders_list_container:
        return
    for w in orders_list_container.winfo_children():
        w.destroy()
    orders = load_orders(current_orders_customer)
    if not orders:
        tk.Label(orders_list_container, text="Замовлень немає.", bg='#004225', fg="white",
                 font=("Helvetica", 14)).pack(pady=20)
    else:
        for index, order in enumerate(orders, start=1):
            order_id = order[0]
            order_name = order[11]
            frame = tk.Frame(orders_list_container, bg='#004225')
            frame.pack(fill=tk.X, padx=10, pady=5)
            tk.Label(frame, text=f"{index}.", bg='#004225', fg="white",
                     font=("Helvetica", 14)).pack(side=tk.LEFT, padx=(0,10))
            lbl = tk.Label(frame, text=order_name, bg='#004225', fg="white",
                           font=("Helvetica", 14, "bold"), cursor="hand2")
            lbl.pack(side=tk.LEFT)
            lbl.bind("<Button-1>", lambda e, o=order: open_order_window(o))
            btn = tk.Button(frame, text='✖', bg='#004225', fg='red',
                            bd=0, cursor="hand2", font=("Helvetica", 14, "bold"),
                            command=lambda oid=order_id, fr=frame: delete_order(oid, fr))
            btn.pack(side=tk.RIGHT, padx=(10,0))
    orders_canvas.configure(scrollregion=orders_canvas.bbox("all"))
def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='TrueCatering',
        password='andriitruba',
        database='TrueCatering'
    )

def get_customer_dir(first_name: str, last_name: str) -> str:

    base = os.path.dirname(__file__)
    root = os.path.join(base, 'orders')
    os.makedirs(root, exist_ok=True)

    fn = first_name.strip()
    ln = last_name.strip()
    safe_cust = re.sub(r'[\\\/:*?"<>|\s]+', '_', f"{ln}_{fn}")
    path = os.path.join(root, safe_cust)
    os.makedirs(path, exist_ok=True)
    return path

def get_order_dir(first_name: str, last_name: str, order_name: str) -> str:

    cust_dir = get_customer_dir(first_name, last_name)

    ord_name = order_name.strip()
    safe_ord = re.sub(r'[\\\/:*?"<>|\s]+', '_', ord_name)
    path = os.path.join(cust_dir, safe_ord)
    os.makedirs(path, exist_ok=True)
    return path
def generate_proposal_file(first_name: str,
                           last_name: str,
                           order_name: str,
                           date_str: str,
                           service_format: str,
                           guests: int,
                           location_name: str,
                           time_period: str,
                           tc_contact_name: str,
                           tc_contact_phone: str,
                           client_name: str,
                           client_phone: str) -> str:

    base = os.path.dirname(__file__)
    tpl  = os.path.join(base, 'Шаблон пропозиції.xlsx')
    wb   = load_workbook(tpl)
    ws   = wb.active

    ws.cell(row=1, column=3).value = date_str
    ws.cell(row=2, column=3).value = service_format
    ws.cell(row=3, column=3).value = guests
    ws.cell(row=4, column=3).value = location_name
    ws.cell(row=5, column=3).value = time_period
    ws.cell(row=6, column=3).value = tc_contact_name
    ws.cell(row=7, column=3).value = tc_contact_phone

    try:
        ws.unmerge_cells('C8:G9')
    except:
        pass
    ws.merge_cells('C8:G8'); ws.merge_cells('C9:G9')
    ws.cell(row=8, column=3).value = client_name
    ws.cell(row=9, column=3).value = client_phone

    order_dir = get_order_dir(first_name, last_name, order_name)

    safe_name = re.sub(r'[\\\/:*?"<>|\s]+', '_', order_name.strip())
    fname     = f"{safe_name}.xlsx"
    out_path  = os.path.join(order_dir, fname)
    wb.save(out_path)

    return out_path

PERSONAL_TEMPLATE_PATH = os.path.join(
    os.path.dirname(__file__), "Шаблон персоналу.xlsx"
)

def generate_personal_file(order_id: int) -> str:

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT c.first_name, c.last_name, o.order_name
        FROM orders o
        JOIN Customers c ON c.id = o.customer_id
        WHERE o.order_id = %s
    """, (order_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()

    if not row:
        messagebox.showerror("Помилка", "Замовлення не знайдено.")
        return ""

    first_name, last_name, order_name = row

    order_dir = get_order_dir(first_name, last_name, order_name)
    os.makedirs(order_dir, exist_ok=True)

    out_path = os.path.join(order_dir, "Персонал.xlsx")

    try:
        shutil.copyfile(PERSONAL_TEMPLATE_PATH, out_path)
    except Exception as e:
        messagebox.showerror("Помилка", f"Не вдалося скопіювати шаблон персоналу:\n{e}")
        return ""

    return out_path

def open_personal_list_file(order: tuple):

    order_id = order[0]

    personal_path = generate_personal_file(order_id)
    if not personal_path:
        return

    if sys.platform.startswith('win'):
        os.startfile(personal_path)
    else:
        opener = 'open' if sys.platform=='darwin' else 'xdg-open'
        subprocess.call([opener, personal_path])

    try:
        with open(personal_path, 'rb') as f:
            updated_blob = f.read()
    except Exception as e:
        messagebox.showerror("Помилка", f"Не вдалося прочитати оновлений файл:\n{e}")
        return

    conn = get_db_connection()
    cur  = conn.cursor()
    cur.execute(
        "UPDATE documents "
        "   SET file_data=%s, document_name=%s, created_at=NOW() "
        " WHERE order_id=%s AND document_type='Персонал'",
        (updated_blob, os.path.basename(personal_path), order_id)
    )
    conn.commit()
    cur.close()
    conn.close()

def open_proposal_file(order: tuple):

    order_id = order[0]

    conn = get_db_connection()
    cur  = conn.cursor()
    cur.execute(
        "SELECT o.customer_id, c.first_name, c.last_name, o.order_name "
        "FROM orders o "
        "JOIN Customers c ON o.customer_id=c.id "
        "WHERE o.order_id=%s",
        (order_id,)
    )
    row = cur.fetchone()
    cur.close()
    conn.close()

    if not row:
        messagebox.showerror("Помилка", "Не знайдено даних замовлення.")
        return
    _, first_name, last_name, order_name = row

    order_dir = get_order_dir(first_name, last_name, order_name)

    conn = get_db_connection()
    cur  = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT document_name, file_data "
        "FROM documents "
        "WHERE order_id=%s AND document_type='Кількісна пропозиція'",
        (order_id,)
    )
    doc = cur.fetchone()
    cur.close()
    conn.close()

    if not doc:
        messagebox.showerror("Помилка", "Пропозиція не знайдена в базі.")
        return

    file_path = os.path.join(order_dir, doc['document_name'])

    if not os.path.exists(file_path):
        with open(file_path, 'wb') as f:
            f.write(doc['file_data'])

    if sys.platform.startswith('win'):
        os.startfile(file_path)
    else:
        opener = 'open' if sys.platform == 'darwin' else 'xdg-open'
        subprocess.call([opener, file_path])

def fetch_categories():
    conn = get_db_connection()
    cur  = conn.cursor(dictionary=True)
    cur.execute("SELECT id, name, photo FROM dish_categories ORDER BY name")
    rows = cur.fetchall()
    cur.close(); conn.close()
    return rows

def fetch_dishes_by_category_id(cat_id):
    conn = get_db_connection()
    cur  = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT
            d.id,
            d.name,
            d.photo,
            d.`yield`,     -- вихід порції (гр/мл)
            d.`price`      -- ціна, грн
        FROM dishes d
        WHERE d.category_id = %s
        ORDER BY d.name
    """, (cat_id,))
    rows = cur.fetchall()
    cur.close(); conn.close()
    return rows

def _normalize_hdr(s: str) -> str:
    return (
        s.replace('\n', ' ')
         .replace('\t',' ')
         .replace(',', '')
         .replace('.', '')
         .strip()
         .lower()
    )

def find_menu_columns_by_headers(ws, header_row: int) -> dict | None:

    want = {
        "name":    ["назва"],
        "qty":     ["кіл-сть шт", "кількість шт", "кільк шт"],
        "price":   ["ціна грн"],
        "yield":   ["вихід порції гр/мл", "вихід порції гр мл", "вихід гр/мл", "вихід гр мл"],
        "total_g": ["всього гр"],
        "sum":     ["сумма грн", "сума грн"],
    }

    found = {k: None for k in want}
    maxc = ws.max_column

    for c in range(1, maxc + 1):
        v = ws.cell(header_row, c).value
        if not isinstance(v, str):
            continue
        key = _normalize_hdr(v)
        key = " ".join(key.split())
        for tgt, aliases in want.items():
            if key in aliases:
                found[tgt] = c
                break

    if any(found[k] is None for k in found):
        return None

    return {
        "Назва":   found["name"],
        "Кіл-сть": found["qty"],
        "Ціна":    found["price"],
        "Вихід":   found["yield"],
        "Всього":  found["total_g"],
        "Сума":    found["sum"],
    }

def open_menu_category_picker(order=None, selected_items=None):
    if selected_items is None:
        selected_items = []

    win = tk.Toplevel()
    win.title("Меню — категорії")
    win.configure(bg="#004225")

    W, H = 1100, 700
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    x = max((sw - W) // 2, 0)
    y = max((sh - H) // 2, 0)
    win.geometry(f"{W}x{H}+{x}+{y}")
    win.attributes("-topmost", True)

    outer = tk.Frame(win, bg="#004225")
    outer.pack(fill=tk.BOTH, expand=True)

    canvas = tk.Canvas(outer, bg="#004225", highlightthickness=0, bd=0)
    vsb = tk.Scrollbar(outer, orient=tk.VERTICAL, command=canvas.yview)
    canvas.configure(yscrollcommand=vsb.set)
    canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    vsb.pack(side=tk.RIGHT, fill=tk.Y)

    grid = tk.Frame(canvas, bg="#004225")
    winid = canvas.create_window((0, 0), window=grid, anchor="nw")

    canvas.bind("<Configure>", lambda e: canvas.itemconfig(winid, width=e.width))
    grid.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

    def _wheel(ev):
        try:
            canvas.yview_scroll(-1 * (ev.delta // 120), "units")
        except tk.TclError:
            pass
    canvas.bind("<MouseWheel>", _wheel)
    win.protocol("WM_DELETE_WINDOW", lambda: (canvas.unbind("<MouseWheel>"), win.destroy()))

    for c in range(5):
        grid.grid_columnconfigure(c, weight=1, uniform="catcols")

    cats = fetch_categories()
    TILE_W, IMG_SZ, PAD = 180, 120, 10
    thumbs = []
    win._cat_imgs = thumbs

    def thumb(photo_blob):
        if not photo_blob:
            im = Image.new("RGBA", (IMG_SZ, IMG_SZ), (43, 106, 75, 255))
        else:
            try:
                raw = bytes(photo_blob) if isinstance(photo_blob, memoryview) else photo_blob
                im = Image.open(io.BytesIO(raw))
                w, h = im.size
                m = min(w, h)
                im = im.crop(((w - m)//2, (h - m)//2, (w + m)//2, (h + m)//2)).resize((IMG_SZ, IMG_SZ), Image.LANCZOS)
            except Exception:
                im = Image.new("RGBA", (IMG_SZ, IMG_SZ), (43, 106, 75, 255))
        return ImageTk.PhotoImage(im)

    def open_cat(cat_id, cat_name):
        canvas.unbind("<MouseWheel>")
        win.destroy()
        open_menu_grid_by_category(cat_id, cat_name, selected_items, order=order)

    for i, c in enumerate(cats):
        r, col = divmod(i, 5)
        tile = tk.Frame(grid, bg="#004225", width=TILE_W)
        tile.grid(row=r + 1, column=col, padx=PAD, pady=PAD, sticky="n")
        tile.grid_propagate(False)

        img = thumb(c["photo"]); thumbs.append(img)
        lbl = tk.Label(tile, image=img, bg="#004225", cursor="hand2")
        lbl.pack(pady=(0, 6))
        lbl.bind("<Button-1>", lambda e, cid=c["id"], nm=c["name"]: open_cat(cid, nm))

        name = tk.Label(tile, text=c["name"], bg="#004225", fg="white",
                        font=("Helvetica", 12, "bold"),
                        wraplength=TILE_W, justify="center", cursor="hand2")
        name.pack()
        name.bind("<Button-1>", lambda e, cid=c["id"], nm=c["name"]: open_cat(cid, nm))

def open_menu_grid_by_category(category_id, category_name, selected_items, parent=None, order=None):

    win = tk.Toplevel()
    win.title(f"Меню — {category_name}")
    win.configure(bg="#004225")

    W, H = 1100, 700
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    x = max((sw - W) // 2, 0); y = max((sh - H) // 2, 0)
    win.geometry(f"{W}x{H}+{x}+{y}")
    win.attributes("-topmost", True)

    outer = tk.Frame(win, bg="#004225"); outer.pack(fill=tk.BOTH, expand=True)

    canvas = tk.Canvas(outer, bg="#004225", highlightthickness=0, bd=0)
    vsb = tk.Scrollbar(outer, orient=tk.VERTICAL, command=canvas.yview)
    canvas.configure(yscrollcommand=vsb.set)
    canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True); vsb.pack(side=tk.RIGHT, fill=tk.Y)

    grid = tk.Frame(canvas, bg="#004225")
    winid = canvas.create_window((0, 0), window=grid, anchor="nw")
    canvas.bind("<Configure>", lambda e: canvas.itemconfig(winid, width=e.width))
    grid.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

    def _wheel(ev):
        try:
            canvas.yview_scroll(-1 * (ev.delta // 120), "units")
        except tk.TclError:
            pass
    canvas.bind("<MouseWheel>", _wheel)
    win.protocol("WM_DELETE_WINDOW", lambda: (canvas.unbind("<MouseWheel>"), win.destroy()))

    for c in range(5):
        grid.grid_columnconfigure(c, weight=1, uniform="dishcols")

    top = tk.Frame(grid, bg="#004225")
    top.grid(row=0, column=0, columnspan=5, pady=(10, 6), sticky="ew")

    tk.Button(
        top, text="← Назад до категорій",
        bg="#B8860B", fg="white", font=("Helvetica", 11, "bold"),
        padx=10, pady=4, cursor="hand2",
        command=lambda: (canvas.unbind("<MouseWheel>"),
                         win.destroy(),
                         open_menu_category_picker(order=order, selected_items=selected_items))
    ).pack(side=tk.LEFT, padx=(0, 8))

    def finish_and_write():
        if not selected_items:
            canvas.unbind("<MouseWheel>")
            win.destroy()
            return

        order_id = order[0] if order else None
        if not order_id:
            messagebox.showerror("Помилка", "Невідоме замовлення для збереження пропозиції.")
            return

        conn = get_db_connection(); cur = conn.cursor()
        cur.execute("""SELECT c.first_name, c.last_name, o.order_name
                       FROM orders o JOIN Customers c ON c.id=o.customer_id
                       WHERE o.order_id=%s""", (order_id,))
        row = cur.fetchone(); cur.close(); conn.close()
        if not row:
            messagebox.showerror("Помилка", "Не знайдено дані замовлення."); return
        first_name, last_name, order_name = row
        order_dir = get_order_dir(first_name, last_name, order_name)

        conn = get_db_connection(); cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT document_name, file_data
                       FROM documents
                       WHERE order_id=%s AND document_type='Кількісна пропозиція'""", (order_id,))
        doc = cur.fetchone(); cur.close(); conn.close()
        if not doc:
            messagebox.showerror("Помилка", "Пропозиція не знайдена в БД."); return

        file_path = os.path.join(order_dir, doc['document_name'])
        if not os.path.exists(file_path):
            with open(file_path, 'wb') as f: f.write(doc['file_data'])

        wb = load_workbook(file_path)
        ws = wb.active

        try:
            ws.column_dimensions["A"].width = max(ws.column_dimensions["A"].width or 0, 12)
        except Exception:
            ws.column_dimensions["A"].width = 12

        marker_row = None
        total_menu_row = None
        for r in range(1, ws.max_row + 1):
            for c in range(1, ws.max_column + 1):
                v = ws.cell(r, c).value
                if isinstance(v, str):
                    s = v.strip().upper()
                    if "ДОДАТКОВІ ВИТРАТИ" in s and marker_row is None:
                        marker_row = r
                    if "ВСЬОГО ПО МЕНЮ" in s and total_menu_row is None:
                        total_menu_row = r
            if marker_row and total_menu_row:
                break
        if marker_row is None:
            messagebox.showerror("Помилка", "У файлі не знайдено рядок «ДОДАТКОВІ ВИТРАТИ».")
            return

        HEADS = {
            "name":       ("назва",),
            "qty":        ("кіл-сть", "кіл-сть, шт", "кіль-сть", "кількість"),
            "price":      ("ціна", "ціна, грн"),
            "yield":      ("вихід порції", "вихід порції, гр/мл", "вихід, гр/мл"),
            "total_g":    ("всього, гр", "всього гр"),
            "sum":        ("сума", "сума, грн", "сумма, грн"),
        }
        header_row = None
        cols = {k: None for k in HEADS.keys()}

        def norm(x): return " ".join(str(x).lower().replace(",", " ").split())

        for r in range(1, marker_row):
            hits = 0
            local_map = {k: None for k in HEADS}
            for c in range(1, ws.max_column + 1):
                v = ws.cell(r, c).value
                if not isinstance(v, str): continue
                txt = norm(v)
                for key, aliases in HEADS.items():
                    if local_map[key] is None and any(a in txt for a in aliases):
                        local_map[key] = c
                        hits += 1
            if hits >= 4:
                header_row = r
                cols.update(local_map)
                break

        if not header_row or not cols["name"] or not cols["sum"]:
            cols = {"name": 2, "qty": 3, "price": 4, "yield": 5, "total_g": 6, "sum": 7}

        n = len(selected_items)
        template_row = marker_row - 1

        def copy_style(src, dst):
            dst.font = copy(src.font)
            dst.border = copy(src.border)
            dst.fill = copy(src.fill)
            dst.number_format = src.number_format
            dst.protection = copy(src.protection)
            dst.alignment = copy(src.alignment)

        ws.insert_rows(marker_row, amount=n)

        tpl_h = ws.row_dimensions[template_row].height
        for rr in range(marker_row, marker_row + n):
            ws.row_dimensions[rr].height = tpl_h

        min_c = min(v for v in cols.values() if v)
        max_c = max(v for v in cols.values() if v)
        for rr in range(marker_row, marker_row + n):
            for cc in range(min_c, max_c + 1):
                copy_style(ws.cell(template_row, cc), ws.cell(rr, cc))

        def W(r, key, value):
            c = cols.get(key)
            if c:
                ws.cell(r, c).value = value

        r = marker_row
        total_sum = 0.0
        for it in selected_items:
            qty   = int(it["qty"])
            yld   = float(it["yield"]) if it["yield"] is not None else 0.0
            price = float(it["price"]) if it["price"] is not None else 0.0
            total_g = qty * yld
            summ    = qty * price
            total_sum += summ

            photo_blob = it.get("photo")
            if photo_blob:
                try:
                    raw = bytes(photo_blob) if isinstance(photo_blob, memoryview) else photo_blob
                    pil_img = Image.open(BytesIO(raw))
                    # мініатюра, щоб не роздувати рядки
                    pil_img.thumbnail((64, 64), Image.LANCZOS)

                    img_stream = BytesIO()
                    pil_img.save(img_stream, format="PNG")
                    img_stream.seek(0)

                    xl_img = XLImage(img_stream)
                    ws.add_image(xl_img, f"A{r}")
                except Exception as e:
                    print(f"Не вдалося вставити фото для '{it.get('name','')}': {e}")

            W(r, "name",    it["name"])
            W(r, "qty",     qty)
            W(r, "price",   price)
            W(r, "yield",   yld)
            W(r, "total_g", total_g)
            W(r, "sum",     summ)

            r += 1

        if total_menu_row is None:
            for rr in range(1, ws.max_row + 1):
                for cc in range(1, ws.max_column + 1):
                    v = ws.cell(rr, cc).value
                    if isinstance(v, str) and "всього по меню" in v.strip().lower():
                        total_menu_row = rr; break
                if total_menu_row: break
        if total_menu_row:
            ws.cell(total_menu_row, cols["sum"]).value = total_sum

        wb.save(file_path)

        with open(file_path, 'rb') as f: updated_blob = f.read()
        conn = get_db_connection(); cur = conn.cursor()
        cur.execute("""UPDATE documents
                       SET file_data=%s, created_at=NOW()
                       WHERE order_id=%s AND document_type='Кількісна пропозиція'""",
                    (updated_blob, order_id))
        conn.commit(); cur.close(); conn.close()

        try:
            if sys.platform.startswith('win'):
                os.startfile(file_path)
            else:
                opener = 'open' if sys.platform == 'darwin' else 'xdg-open'
                subprocess.call([opener, file_path])
        except Exception:
            pass

        canvas.unbind("<MouseWheel>")
        win.destroy()

    tk.Button(
        top, text="✓ Створити пропозицію",
        bg="#FFA500", fg="black", font=("Helvetica", 11, "bold"),
        padx=10, pady=4, cursor="hand2",
        command=finish_and_write
    ).pack(side=tk.LEFT)

    TILE_W, IMG_SZ, PAD = 160, 110, 10
    thumbs = []; win._dish_imgs = thumbs

    def thumb(photo_blob):
        if not photo_blob:
            im = Image.new("RGBA", (IMG_SZ, IMG_SZ), (43,106,75,255))
        else:
            try:
                raw = bytes(photo_blob) if isinstance(photo_blob, memoryview) else photo_blob
                im = Image.open(io.BytesIO(raw))
                w, h = im.size; m = min(w, h)
                im = im.crop(((w-m)//2,(h-m)//2,(w+m)//2,(h+m)//2)).resize((IMG_SZ, IMG_SZ), Image.LANCZOS)
            except Exception:
                im = Image.new("RGBA", (IMG_SZ, IMG_SZ), (43,106,75,255))
        return ImageTk.PhotoImage(im)

    def ask_qty_and_add(d):
        q = simpledialog.askinteger("Кількість", f"Вкажіть кількість для «{d['name']}»:",
                                    minvalue=1, initialvalue=1, parent=win)
        if q:
            selected_items.append({
                "id": d["id"],
                "name": d["name"],
                "qty": q,
                "yield": float(d["yield"]) if d["yield"] is not None else 0.0,
                "price": float(d["price"]) if d["price"] is not None else 0.0,
                "photo": d["photo"],
            })

    dishes = fetch_dishes_by_category_id(category_id)
    for i, d in enumerate(dishes):
        r, c = divmod(i, 5); r += 1
        tile = tk.Frame(grid, bg="#004225", width=TILE_W)
        tile.grid(row=r, column=c, padx=PAD, pady=PAD, sticky="n"); tile.grid_propagate(False)

        img = thumb(d["photo"]); thumbs.append(img)
        img_lbl = tk.Label(tile, image=img, bg="#004225", cursor="hand2"); img_lbl.pack(pady=(0,6))
        img_lbl.bind("<Button-1>", lambda e, d=d: ask_qty_and_add(d))

        name_lbl = tk.Label(tile, text=d["name"], bg="#004225", fg="white",
                            font=("Helvetica", 10, "bold"),
                            wraplength=TILE_W, justify="center", cursor="hand2")
        name_lbl.pack()
        name_lbl.bind("<Button-1>", lambda e, d=d: ask_qty_and_add(d))



def save_selected_items_to_excel(selected_items):

    global proposal_path

    if not selected_items:
        messagebox.showwarning("Порожній список", "Ви не вибрали жодної страви.")
        return False

    if not proposal_path or not os.path.exists(proposal_path):
        messagebox.showerror("Помилка", "Файл пропозиції не знайдено. Спочатку створіть замовлення.")
        return False

    try:
        wb = load_workbook(proposal_path)
        ws = wb.active

        # Пошук рядків-орієнтирів
        dodatkovy_row = None
        total_menu_row = None

        for r in range(1, ws.max_row + 1):
            for c in range(1, ws.max_column + 1):
                v = ws.cell(row=r, column=c).value
                if isinstance(v, str):
                    s = v.strip().lower()
                    if "додаткові витрати" in s and dodatkovy_row is None:
                        dodatkovy_row = r
                    if "всього по меню" in s and total_menu_row is None:
                        total_menu_row = r

        if dodatkovy_row:
            insert_at = dodatkovy_row
        elif total_menu_row:
            insert_at = total_menu_row
        else:
            insert_at = None
            for r in range(1, ws.max_row + 1):
                for c in range(1, ws.max_column + 1):
                    v = ws.cell(row=r, column=c).value
                    if isinstance(v, str) and v.strip().lower() == "назва":
                        insert_at = r + 1
                        break
                if insert_at:
                    break
            if not insert_at:
                insert_at = ws.max_row + 1

        count = len(selected_items)
        ws.insert_rows(insert_at, amount=count)

        total_sum = 0.0
        for i, it in enumerate(selected_items):
            r = insert_at + i
            name  = it.get("name", "")
            qty   = float(it.get("qty", 0) or 0)
            price = float(it.get("price", 0) or 0)
            yld   = float(it.get("yield", 0) or 0)
            v_gram = qty * yld
            s_uah  = qty * price
            total_sum += s_uah

            ws.cell(row=r, column=2, value=name)
            ws.cell(row=r, column=3, value=qty)
            ws.cell(row=r, column=4, value=price)
            ws.cell(row=r, column=5, value=yld)
            ws.cell(row=r, column=6, value=v_gram)
            ws.cell(row=r, column=7, value=s_uah)

        if total_menu_row is None:
            for r in range(1, ws.max_row + 1):
                for c in range(1, ws.max_column + 1):
                    v = ws.cell(row=r, column=c).value
                    if isinstance(v, str) and "всього по меню" in v.strip().lower():
                        total_menu_row = r
                        break
                if total_menu_row:
                    break

        if total_menu_row:
            ws.cell(row=total_menu_row, column=7, value=total_sum)

        wb.save(proposal_path)
        return True

    except Exception as e:
        messagebox.showerror("Помилка", f"Не вдалося записати страви у пропозицію:\n{e}")
        return False

def list_customers(parent_window):
    global customers_window, list_frame

    if customers_window is not None and customers_window.winfo_exists():
        customers_window.lift()
        return

    customers_window = create_new_window(parent_window, "Список замовників", "Список замовників")
    customers_window.geometry('600x600')
    sw = customers_window.winfo_screenwidth()
    sh = customers_window.winfo_screenheight()
    customers_window.geometry(f"600x600+{(sw-600)//2}+{(sh-600)//2}")

    main_frame = tk.Frame(customers_window, bg='#004225')
    main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

    base_button_style = {
        "font": ("Comic Sans MS", 12, "bold"),
        "fg": "white",
        "padx": 10,
        "pady": 5,
    }

    btn_frame = tk.Frame(main_frame, bg='#004225')
    btn_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)

    tk.Button(
        btn_frame,
        text="Додати замовника",
        bg="#005f33",
        **base_button_style,
        command=add_customer
    ).pack(side=tk.LEFT, padx=5)

    tk.Button(
        btn_frame,
        text="Оновити",
        bg="#B8860B",
        **base_button_style,
        command=load_customer_list
    ).pack(side=tk.RIGHT, padx=5)

    canvas = tk.Canvas(main_frame, bg='#004225', highlightthickness=0)
    canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    sb = tk.Scrollbar(main_frame, orient=tk.VERTICAL, command=canvas.yview)
    sb.pack(side=tk.RIGHT, fill=tk.Y)
    canvas.configure(yscrollcommand=sb.set)

    list_frame = tk.Frame(canvas, bg='#004225', padx=10, pady=10)
    canvas.create_window((0, 0), window=list_frame, anchor='nw')
    list_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda e: canvas.itemconfig("all", width=e.width))

    load_customer_list()


def load_customer_list():
    global list_frame
    if list_frame is None:
        return
    for widget in list_frame.winfo_children():
        widget.destroy()

    customers = load_customers()

    for index, customer in enumerate(customers, start=1):
        customer_frame = tk.Frame(list_frame, bg='#004225', bd=2, relief=tk.RIDGE)
        customer_frame.pack(fill=tk.X, padx=5, pady=5)

        info_frame = tk.Frame(customer_frame, bg='#004225')
        info_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        full_name = f"{index}. {customer[1]} {customer[2]}"
        customer_label = tk.Label(info_frame, text=full_name, bg='#004225', fg="#FFD700",
                                  font=("Helvetica", 14, "bold"))
        customer_label.pack(anchor="w")
        customer_label.bind("<Button-1>", lambda event, c=customer: show_contact_info(c))

        button_frame = tk.Frame(customer_frame, bg='#004225')
        button_frame.pack(side=tk.RIGHT, padx=10, pady=10)

        def create_button(text, bg, fg, command):
            return tk.Button(button_frame, text=text, bg=bg, fg=fg,
                            font=("Helvetica", 12, "bold"), width=3, height=1,
                            command=command, relief=tk.FLAT, cursor="hand2")

        edit_button = create_button("✎", "#FFA500", "black",
                                    lambda c=customer: edit_customer(c))
        edit_button.pack(side=tk.LEFT, padx=5)

        delete_button = create_button("✖", "#FF4500", "black",
                                      lambda c=customer: delete_customer(c))
        delete_button.pack(side=tk.LEFT, padx=5)

def load_customers():
    customers = []
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT id, first_name, last_name, phone, email FROM Customers")
        customers = cursor.fetchall()
    except mysql.connector.Error as err:
        messagebox.showerror("Помилка", f"Не вдалося завантажити замовників: {err}")
    finally:
        cursor.close()
        connection.close()
    return customers

def load_orders(customer_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT o.order_id, o.customer_id, o.location_id, l.name_location, l.address, o.details, o.order_date,
                   o.service_format, o.guests, o.time_period, o.contact_name, o.order_name
            FROM orders o
            LEFT JOIN locations l ON o.location_id = l.id
            WHERE o.customer_id = %s
            """,
            (customer_id,)
        )
        orders = cursor.fetchall()
        return orders

    except mysql.connector.Error as err:
        messagebox.showerror("Помилка", f"Помилка при завантаженні замовлень: {err}")
        return []

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


def show_contact_info(customer):
    global contact_windows

    customer_id, first_name, last_name, phone, email = customer

    for cid in list(contact_windows.keys()):
        if contact_windows[cid].winfo_exists():
            contact_windows[cid].destroy()
        del contact_windows[cid]

    contact_window = tk.Toplevel()
    contact_windows[customer_id] = contact_window

    contact_window.title(f"Контактна інформація: {first_name} {last_name}")
    contact_window.configure(bg='#004225')

    width, height = 400, 300
    x, y = 50, 100
    contact_window.geometry(f"{width}x{height}+{x}+{y}")

    title_label = tk.Label(contact_window, text="Контактна інформація", bg='#004225', fg='white',
                           font=("Arial", 25, "bold"))
    title_label.pack(pady=10)

    info_frame = tk.Frame(contact_window, bg='#004225')
    info_frame.pack(pady=10)

    phone_icon = Image.open("pictures/icons/phone_number_icon.png").resize((30, 30), Image.LANCZOS)
    phone_photo = ImageTk.PhotoImage(phone_icon)
    phone_label = tk.Label(info_frame, image=phone_photo, bg='#004225')
    phone_label.grid(row=0, column=0, padx=15, pady=10)
    phone_text = tk.Label(info_frame, text=phone, bg='#004225', fg="white", font=("Arial", 20))
    phone_text.grid(row=0, column=1, padx=15, pady=10)

    email_icon = Image.open("pictures/icons/email_icon.png").resize((30, 30), Image.LANCZOS)
    email_photo = ImageTk.PhotoImage(email_icon)
    email_label = tk.Label(info_frame, image=email_photo, bg='#004225')
    email_label.grid(row=1, column=0, padx=15, pady=10)
    email_text = tk.Label(info_frame, text=email, bg='#004225', fg="white", font=("Arial", 20))
    email_text.grid(row=1, column=1, padx=15, pady=10)

    order_icon = Image.open("pictures/icons/order_icon.png").resize((30, 30), Image.LANCZOS)
    order_photo = ImageTk.PhotoImage(order_icon)
    order_label = tk.Label(info_frame, image=order_photo, bg='#004225')
    order_label.grid(row=2, column=0, padx=15, pady=10)
    orders_text = tk.Label(info_frame, text="Список замовлень", bg='#004225', fg="white",
                           font=("Arial", 20), cursor="hand2")
    orders_text.grid(row=2, column=1, padx=15, pady=10)
    orders_text.bind("<Button-1>", lambda e: show_orders(customer))

    phone_label.image = phone_photo
    email_label.image = email_photo
    order_label.image = order_photo

    contact_window.protocol("WM_DELETE_WINDOW", lambda: close_contact_window(customer_id))


def close_contact_window(customer_id):
    if customer_id in contact_windows:
        contact_windows[customer_id].destroy()
        del contact_windows[customer_id]

def show_orders(customer):
    global orders_window, orders_list_container, orders_canvas, scrollbar, current_orders_customer

    if orders_window and orders_window.winfo_exists():
        orders_window.destroy()

    current_orders_customer = customer[0]
    first_name, last_name = customer[1], customer[2]

    orders_window = tk.Toplevel()
    orders_window.title(f"Замовлення від {first_name} {last_name}")
    orders_window.configure(bg='#004225')
    w, h = 600, 600
    sw, sh = orders_window.winfo_screenwidth(), orders_window.winfo_screenheight()
    orders_window.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    tk.Label(
        orders_window,
        text=f"Замовлення від {first_name} {last_name}",
        bg='#004225', fg='white',
        font=("Helvetica", 20, "bold")
    ).pack(pady=10)

    frame = tk.Frame(orders_window, bg='#004225')
    frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

    orders_canvas = tk.Canvas(frame, bg='#004225', highlightthickness=0)
    orders_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    scrollbar = tk.Scrollbar(frame, orient=tk.VERTICAL, command=orders_canvas.yview)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    orders_canvas.configure(yscrollcommand=scrollbar.set)

    orders_list_container = tk.Frame(orders_canvas, bg='#004225')
    orders_canvas.create_window((0, 0), window=orders_list_container, anchor='nw')

    def on_frame_configure(e):
        orders_canvas.configure(scrollregion=orders_canvas.bbox("all"))
    orders_list_container.bind("<Configure>", on_frame_configure)

    refresh_orders_window()

    tk.Button(
        orders_window,
        text="Нове замовлення",
        bg="#B8860B", fg="white",
        font=("Comic Sans MS", 14, "bold"),
        width=20,
        command=lambda: create_new_order(customer[0], first_name, last_name)
    ).pack(pady=10)


def delete_order(order_id, frame):
    answer = messagebox.askyesno("Підтвердження", "Ви впевнені, що бажаєте видалити це замовлення?")
    if not answer:
        return
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM documents WHERE order_id = %s", (order_id,))
        cur.execute("DELETE FROM orders WHERE order_id = %s", (order_id,))
        conn.commit()
        # більше немає messagebox.showinfo("Успіх", ...)
        frame.destroy()
    except mysql.connector.Error as err:
        messagebox.showerror("Помилка", f"Не вдалося видалити замовлення: {err}")
    finally:
        cur.close()
        conn.close()


def open_order_window(order):
    global order_windows, proposal_path

    order_id   = order[0]
    order_name = order[11]

    if order_id in order_windows and order_windows[order_id].winfo_exists():
        order_windows[order_id].lift()
        return

    win = tk.Toplevel()
    order_windows[order_id] = win

    win.title(f"Замовлення: {order_name}")
    win.configure(bg='#004225')
    w, h = 450, 270
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    x, y = (sw - w) // 2, (sh - h) // 2
    win.geometry(f"{w}x{h}+{x}+{y}")

    def on_close():
        win.destroy()
        del order_windows[order_id]
    win.protocol("WM_DELETE_WINDOW", on_close)

    buttons_frame = tk.Frame(win, bg='#004225')
    buttons_frame.pack(pady=10)

    top_btn_frame = tk.Frame(buttons_frame, bg='#004225')
    top_btn_frame.pack(pady=5)

    open_proposal_button = tk.Button(
        top_btn_frame, text="Кількісна пропозиція",
        command=lambda o=order: open_proposal_file(o),
        font=("Comic Sans MS", 12), bg='#FFD700', fg='black', width=20
    )
    open_proposal_button.pack(side=tk.LEFT, padx=(0, 5))

    create_button = tk.Button(
        top_btn_frame, text="Створити",
        command=lambda: open_menu_category_picker(order=order),
        font=("Comic Sans MS", 10, "bold"), bg='#FFA500', fg='black', width=12, height=1
    )
    create_button.pack(side=tk.LEFT)

    open_menu_button = tk.Button(
        buttons_frame, text="Меню",
        command=lambda: open_menu_list_file(order),
        font=("Comic Sans MS", 12), bg='#E6E6FA', fg='black', width=20
    )
    open_menu_button.pack(pady=5)

    open_equipment_button = tk.Button(
        buttons_frame, text="Заявка на обладнання",
        command=lambda: open_equipment_list_file(order),
        font=("Comic Sans MS", 12), bg='#87CEFA', fg='black', width=20
    )
    open_equipment_button.pack(pady=5)

    open_technological_button = tk.Button(
        buttons_frame, text="Технологічний документ",
        command=lambda: open_technological_list_file(order),
        font=("Comic Sans MS", 12), bg='#98FB98', fg='black', width=20
    )
    open_technological_button.pack(pady=5)

    open_personal_button = tk.Button(
        buttons_frame, text="Персонал",
        command=lambda: open_personal_list_file(order),
        font=("Comic Sans MS", 12), bg='#FFB6C1', fg='black', width=20
    )
    open_personal_button.pack(pady=5)

def get_locations():
    try:
        conn = get_db_connection()
        cur  = conn.cursor()
        cur.execute("SELECT name_location, address FROM locations")
        locs = cur.fetchall()
        return [f"{l[0]}, {l[1]}" for l in locs]
    except mysql.connector.Error as e:
        messagebox.showerror("Помилка", f"Не вдалось отримати локації: {e}")
        return []
    finally:
        cur.close()
        conn.close()

def create_new_order(customer_id, first_name, last_name):
    global new_order_window, current_orders_customer

    current_orders_customer = customer_id

    if new_order_window and new_order_window.winfo_exists():
        new_order_window.lift()
        return

    new_order_window = tk.Toplevel()
    new_order_window.title(f"Нове замовлення для {first_name} {last_name}")
    new_order_window.configure(bg='#004225')
    new_order_window.geometry('600x520+100+100')

    frm = tk.Frame(new_order_window, bg='#004225')
    frm.pack(padx=20, pady=10, fill=tk.BOTH, expand=True)

    labels = [
        "Дата заходу:", "Формат обслуговування:", "Кількість гостей:",
        "Місце проведення:", "Час проведення:",
        "Контактна особа клієнта:", "Телефон контактної особи клієнта:"
    ]
    for i, txt in enumerate(labels):
        tk.Label(frm, text=txt, bg='#004225', fg='white',
                 font=("Helvetica",12,'bold'))\
          .grid(row=i, column=0, sticky='e', pady=5, padx=5)

    date_ent   = tkc.DateEntry(frm, date_pattern='dd-mm-yyyy', font=("Helvetica",12))
    date_ent.grid(row=0, column=1, pady=5, padx=5)

    serv_cb    = ttk.Combobox(frm, values=["Конференція","Фуршет"], state='readonly', font=("Helvetica",12))
    serv_cb.current(0)
    serv_cb.grid(row=1, column=1, pady=5, padx=5)

    guests_ent = tk.Entry(frm, font=("Helvetica",12))
    guests_ent.grid(row=2, column=1, pady=5, padx=5)

    loc_cb = ttk.Combobox(frm, values=get_locations(), state='readonly', font=("Helvetica",12), width=25)
    loc_cb.grid(row=3, column=1, pady=5, padx=5)

    time_ent    = tk.Entry(frm, font=("Helvetica",12))
    time_ent.insert(0,"HH:MM-HH:MM")
    time_ent.grid(row=4, column=1, pady=5, padx=5)

    client_ent  = tk.Entry(frm, font=("Helvetica",12))
    client_ent.grid(row=5, column=1, pady=5, padx=5)

    phone_ent   = tk.Entry(frm, font=("Helvetica",12))
    phone_ent.grid(row=6, column=1, pady=5, padx=5)

    tk.Label(frm, text="Контактна особа True Catering:", bg='#004225', fg='white',
             font=("Helvetica",12,'bold'))\
      .grid(row=7, column=0, sticky='e', pady=5, padx=5)

    vendor_var = tk.StringVar(value="Андрій Труба")
    tk.Radiobutton(frm, text="Андрій Труба", variable=vendor_var, value="Андрій Труба",
                   bg='#004225', fg='white', selectcolor='#004225')\
      .grid(row=7, column=1, sticky='w')
    tk.Radiobutton(frm, text="Ярош Наталія", variable=vendor_var, value="Ярош Наталія",
                   bg='#004225', fg='white', selectcolor='#004225')\
      .grid(row=8, column=1, sticky='w')

    phone_map = {
        "Андрій Труба": "+380936383564",
        "Ярош Наталія": "+380933685670"
    }

    tk.Button(
        new_order_window,
        text="Зберегти",
        bg="#FFD700", fg="black",
        font=("Helvetica",14,'bold'),
        command=lambda: save_new_order(
            customer_id, first_name, last_name,
            date_ent.get(), serv_cb.get(), guests_ent.get(),
            loc_cb.get(), time_ent.get(),
            client_ent.get(), phone_ent.get(),
            vendor_var.get(), phone_map[vendor_var.get()]
        )
    ).pack(pady=20)


def save_new_order(customer_id,
                   first_name, last_name,
                   date_str, service_format, guests, location,
                   time_period, client_name, client_phone,
                   tc_contact_name, tc_contact_phone):

    global new_order_window, proposal_path

    if not all([date_str, service_format, guests, location,
                time_period, client_name, client_phone,
                tc_contact_name, tc_contact_phone]):
        messagebox.showwarning("Увага", "Заповніть всі поля.")
        return

    try:
        dt = datetime.datetime.strptime(date_str, "%d-%m-%Y")
    except ValueError:
        messagebox.showwarning("Увага", "Невірний формат дати; DD-MM-YYYY.")
        return
    if not guests.isdigit():
        messagebox.showwarning("Увага", "Кількість гостей має бути числом.")
        return
    guests = int(guests)

    loc_name = location.split(',')[0]
    conn     = get_db_connection()
    cur      = conn.cursor()
    cur.execute("SELECT id FROM locations WHERE name_location=%s", (loc_name,))
    row = cur.fetchone()
    if not row:
        messagebox.showerror("Помилка", "Локацію не знайдено.")
        cur.close()
        conn.close()
        return
    location_id = row[0]

    order_name = f"{loc_name} - {guests} гостей"
    cur.execute(
        """
        INSERT INTO orders
          (customer_id, location_id, order_date, service_format,
           guests, time_period, contact_name, order_name)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (customer_id, location_id, dt, service_format,
         guests, time_period, client_name, order_name)
    )
    order_id = cur.lastrowid

    conn.commit()

    out_path = generate_proposal_file(
        first_name, last_name, order_name,
        date_str, service_format, guests,
        loc_name, time_period,
        tc_contact_name, tc_contact_phone,
        client_name, client_phone
    )
    proposal_path = out_path
    with open(out_path, 'rb') as f:
        blob = f.read()
    cur.execute(
        """
        INSERT INTO documents
          (order_id, document_type, document_name, file_data, created_at)
        VALUES (%s, 'Кількісна пропозиція', %s, %s, NOW())
        """,
        (order_id, os.path.basename(out_path), blob)
    )

    personal_path = generate_personal_file(order_id)

    if not personal_path or not os.path.exists(personal_path):
        messagebox.showerror(
            "Помилка",
            "Не вдалося створити файл 'Персонал.xlsx'. Файл не буде збережений у БД."
        )
    else:
        with open(personal_path, 'rb') as f:
            p_blob = f.read()
        cur.execute(
            """
            INSERT INTO documents
              (order_id, document_type, document_name, file_data, created_at)
            VALUES (%s, 'Персонал', %s, %s, NOW())
            """,
            (order_id, os.path.basename(personal_path), p_blob)
        )

    conn.commit()
    cur.close()
    conn.close()

    new_order_window.destroy()
    new_order_window = None
    refresh_orders_window()


def add_customer():
    add_window = tk.Toplevel()
    add_window.title("Додати замовника")

    window_width = 400
    window_height = 250

    screen_width = add_window.winfo_screenwidth()
    screen_height = add_window.winfo_screenheight()
    x = (screen_width // 2) - (window_width // 2)
    y = (screen_height // 2) - (window_height // 2)
    add_window.geometry(f"{window_width}x{window_height}+{x}+{y}")
    add_window.config(bg="#f0f0f0")

    input_frame = tk.Frame(add_window, bg="#f0f0f0")
    input_frame.pack(pady=20, padx=20, fill=tk.BOTH, expand=True)

    tk.Label(input_frame, text="Ім'я:", bg="#f0f0f0", font=("Helvetica", 12)).grid(row=0, column=0, sticky="e", pady=5)
    name_entry = tk.Entry(input_frame, width=30, font=("Helvetica", 12))
    name_entry.grid(row=0, column=1, pady=5, padx=5)

    tk.Label(input_frame, text="Прізвище:", bg="#f0f0f0", font=("Helvetica", 12)).grid(row=1, column=0, sticky="e", pady=5)
    surname_entry = tk.Entry(input_frame, width=30, font=("Helvetica", 12))
    surname_entry.grid(row=1, column=1, pady=5, padx=5)

    tk.Label(input_frame, text="Номер телефону:", bg="#f0f0f0", font=("Helvetica", 12)).grid(row=2, column=0, sticky="e", pady=5)
    phone_entry = tk.Entry(input_frame, width=30, font=("Helvetica", 12))
    phone_entry.grid(row=2, column=1, pady=5, padx=5)

    tk.Label(input_frame, text="Електронна адреса:", bg="#f0f0f0", font=("Helvetica", 12)).grid(row=3, column=0, sticky="e", pady=5)
    email_entry = tk.Entry(input_frame, width=30, font=("Helvetica", 12))
    email_entry.grid(row=3, column=1, pady=5, padx=5)

    def save_customer():
        name = name_entry.get().strip()
        surname = surname_entry.get().strip()
        phone = phone_entry.get().strip()
        email = email_entry.get().strip()

        if not (name and surname and phone):
            messagebox.showwarning("Увага", "Заповніть обов'язкові поля.")
            return

        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO Customers (first_name, last_name, phone, email) VALUES (%s, %s, %s, %s)",
                (name, surname, phone, email)
            )
            conn.commit()
            add_window.destroy()
            load_customer_list()
        except mysql.connector.Error as err:
            messagebox.showerror("Помилка", f"Не вдалося додати замовника: {err}")
        finally:
            cur.close()
            conn.close()

    save_button = tk.Button(add_window, text="Зберегти", bg="#4CAF50", fg="white",
                            font=("Helvetica", 12, "bold"), command=save_customer)
    save_button.pack(pady=10)

def edit_customer(selected_customer):
    edit_window = tk.Toplevel()
    edit_window.title("Редагувати замовника")

    window_width = 400
    window_height = 250

    screen_width = edit_window.winfo_screenwidth()
    screen_height = edit_window.winfo_screenheight()
    x = (screen_width // 2) - (window_width // 2)
    y = (screen_height // 2) - (window_height // 2)
    edit_window.geometry(f"{window_width}x{window_height}+{x}+{y}")
    edit_window.config(bg="#f0f0f0")

    input_frame = tk.Frame(edit_window, bg="#f0f0f0")
    input_frame.pack(pady=20, padx=20, fill=tk.BOTH, expand=True)

    tk.Label(input_frame, text="Ім'я:", bg="#f0f0f0", font=("Helvetica", 12)).grid(row=0, column=0, sticky="e", pady=5)
    name_entry = tk.Entry(input_frame, width=30, font=("Helvetica", 12))
    name_entry.grid(row=0, column=1, pady=5, padx=5)
    name_entry.insert(0, selected_customer[1])

    tk.Label(input_frame, text="Прізвище:", bg="#f0f0f0", font=("Helvetica", 12)).grid(row=1, column=0, sticky="e", pady=5)
    surname_entry = tk.Entry(input_frame, width=30, font=("Helvetica", 12))
    surname_entry.grid(row=1, column=1, pady=5, padx=5)
    surname_entry.insert(0, selected_customer[2])

    tk.Label(input_frame, text="Номер телефону:", bg="#f0f0f0", font=("Helvetica", 12)).grid(row=2, column=0, sticky="e", pady=5)
    phone_entry = tk.Entry(input_frame, width=30, font=("Helvetica", 12))
    phone_entry.grid(row=2, column=1, pady=5, padx=5)
    phone_entry.insert(0, selected_customer[3])

    tk.Label(input_frame, text="Електронна адреса:", bg="#f0f0f0", font=("Helvetica", 12)).grid(row=3, column=0, sticky="e", pady=5)
    email_entry = tk.Entry(input_frame, width=30, font=("Helvetica", 12))
    email_entry.grid(row=3, column=1, pady=5, padx=5)
    email_entry.insert(0, selected_customer[4])

    def save_changes():
        new_name = name_entry.get().strip()
        new_surname = surname_entry.get().strip()
        new_phone = phone_entry.get().strip()
        new_email = email_entry.get().strip()

        if not (new_name and new_surname and new_phone):
            messagebox.showerror("Помилка", "Всі поля мають бути заповнені!")
            return

        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute(
                """UPDATE Customers SET first_name=%s, last_name=%s, phone=%s, email=%s 
                   WHERE id=%s""",
                (new_name, new_surname, new_phone, new_email, selected_customer[0])
            )
            conn.commit()
            edit_window.destroy()
            load_customer_list()
        except mysql.connector.Error as err:
            messagebox.showerror("Помилка", f"Не вдалося оновити замовника: {err}")
        finally:
            cur.close()
            conn.close()

    save_button = tk.Button(edit_window, text="Зберегти зміни", bg="#4CAF50", fg="white",
                            font=("Helvetica", 12, "bold"), command=save_changes)
    save_button.pack(pady=10)

def delete_customer(selected_customer):
    answer = messagebox.askyesno(
        "Підтвердження",
        f"Ви дійсно хочете видалити замовника {selected_customer[1]} {selected_customer[2]}?"
    )
    if not answer:
        return
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM Customers WHERE id=%s", (selected_customer[0],))
        conn.commit()
        load_customer_list()
    except mysql.connector.Error as err:
        messagebox.showerror("Помилка", f"Не вдалося видалити замовника: {err}")
    finally:
        cur.close()
        conn.close()

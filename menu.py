import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
from new_window import create_new_window
import mysql.connector
import io
import os
import subprocess
import hashlib
import openpyxl
import re
from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING
from functools import partial
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
import threading
import time
import locale
from contextlib import contextmanager
from io import BytesIO

menu_window = None
open_windows = {}
control_buttons_frame = None
header_label = None

def on_ctrl_key(event):
    if event.keycode == 67:
        event.widget.event_generate("<<Copy>>")
        return "break"
    elif event.keycode == 86:
        event.widget.event_generate("<<Paste>>")
        return "break"
    elif event.keycode == 88:
        event.widget.event_generate("<<Cut>>")
        return "break"

def bind_ctrl_shortcuts(widget):
    widget.bind("<Control-KeyPress>", on_ctrl_key, add="+")

def show_window(key, create_func, *args, **kwargs):
    if key in open_windows and open_windows[key].winfo_exists():
        open_windows[key].lift()
        return open_windows[key]
    window = create_func(*args, **kwargs)
    open_windows[key] = window
    window.protocol("WM_DELETE_WINDOW", lambda win=window, k=key: on_window_close(win, k))
    return window

def on_window_close(window, key):
    window.destroy()
    if key in open_windows:
        del open_windows[key]

pool_config = {
    'host': '127.0.0.1',
    'user': 'TrueCatering',
    'password': 'andriitruba',
    'database': 'TrueCatering',
    'pool_name': 'mypool',
    'pool_size': 32
}

pool = mysql.connector.pooling.MySQLConnectionPool(**pool_config)

def get_db_connection():
    return pool.get_connection()

@contextmanager
def db_connection():
    conn = get_db_connection()
    try:
        yield conn
    finally:
        conn.close()

def load_category_names():
    with db_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT id, name FROM dish_categories")
        categories = cursor.fetchall()
        cursor.close()
    return categories

def load_dish_categories():
    with db_connection() as connection:
        cursor = connection.cursor()
        query = "SELECT name, photo FROM dish_categories"
        cursor.execute(query)
        categories = cursor.fetchall()
        cursor.close()
    return categories
def get_dishes_by_category(category):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    query = """
        SELECT dishes.id, dishes.name, dishes.cost_price, dishes.yield, dishes.price, dishes.photo
        FROM dishes
        JOIN dish_categories ON dishes.category_id = dish_categories.id
        WHERE dish_categories.name = %s
    """
    cursor.execute(query, (category,))
    dish_list = cursor.fetchall()
    cursor.close()
    connection.close()
    return dish_list

def create_add_category_window(parent, refresh_callback):
    add_window = tk.Toplevel(parent)
    add_window.title("Додати категорію")
    add_window.configure(bg="#004225")
    window_width = 500
    window_height = 300
    screen_width = add_window.winfo_screenwidth()
    screen_height = add_window.winfo_screenheight()
    x = (screen_width // 2) - (window_width // 2)
    y = (screen_height // 2) - (window_height // 2)
    add_window.geometry(f'{window_width}x{window_height}+{x}+{y}')

    lbl = tk.Label(add_window, text="Назва категорії:", bg="#004225", fg="white", font=("Comic Sans MS", 14))
    lbl.pack(pady=5)
    name_entry = tk.Entry(add_window, font=("Comic Sans MS", 14))
    name_entry.pack(pady=5)
    bind_ctrl_shortcuts(name_entry)

    tk.Label(add_window, text="Шлях до зображення:", bg="#004225", fg="white", font=("Comic Sans MS", 14)).pack(pady=5)
    image_frame = tk.Frame(add_window, bg="#004225")
    image_frame.pack(pady=5)
    image_path_entry = tk.Entry(image_frame, font=("Comic Sans MS", 14), width=30)
    image_path_entry.pack(side=tk.LEFT, padx=5)
    bind_ctrl_shortcuts(image_path_entry)

    def choose_image():
        file_path = filedialog.askopenfilename(title="Виберіть зображення",
                                               filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.gif")])
        if file_path:
            image_path_entry.delete(0, tk.END)
            image_path_entry.insert(0, file_path)

    browse_button = tk.Button(image_frame, text="Обрати...", command=choose_image,
                              font=("Comic Sans MS", 12), bg="#005f33", fg="white")
    browse_button.pack(side=tk.LEFT, padx=5)

    def save_category():
        name = name_entry.get().strip()
        image_path = image_path_entry.get().strip()
        if not name or not image_path:
            messagebox.showerror("Помилка", "Будь ласка, введіть назву та виберіть зображення.")
            return
        connection = get_db_connection()
        cursor = connection.cursor()
        with open(image_path, 'rb') as file:
            binary_photo = file.read()
        insert_query = "INSERT INTO dish_categories (name, photo) VALUES (%s, %s)"
        cursor.execute(insert_query, (name, binary_photo))
        connection.commit()
        cursor.close()
        connection.close()
        messagebox.showinfo("Успіх", "Категорію додано!")
        add_window.destroy()
        refresh_callback()

    save_button = tk.Button(add_window, text="Зберегти", command=save_category,
                            font=("Comic Sans MS", 14), bg="#005f33", fg="white")
    save_button.pack(pady=10)
    return add_window

def create_delete_category_window(parent, refresh_callback):
    deletion_window = tk.Toplevel(parent)
    deletion_window.title("Видалити категорію")
    deletion_window.configure(bg="#004225")
    window_width = 400
    window_height = 400
    screen_width = deletion_window.winfo_screenwidth()
    screen_height = deletion_window.winfo_screenheight()
    x = (screen_width // 2) - (window_width // 2)
    y = (screen_height // 2) - (window_height // 2)
    deletion_window.geometry(f'{window_width}x{window_height}+{x}+{y}')

    tk.Label(deletion_window, text="Виберіть категорію для видалення:", bg="#004225", fg="white",
             font=("Comic Sans MS", 14)).pack(pady=10)

    category_listbox = tk.Listbox(deletion_window, font=("Comic Sans MS", 12))
    categories = load_dish_categories()
    for category in categories:
        category_listbox.insert(tk.END, category[0])
    category_listbox.pack(pady=10)

    def perform_deletion():
        selected_index = category_listbox.curselection()
        if not selected_index:
            messagebox.showerror("Помилка", "Будь ласка, виберіть категорію для видалення.")
            return
        selected_category = category_listbox.get(selected_index)
        connection = get_db_connection()
        cursor = connection.cursor()
        try:
            delete_query = "DELETE FROM dish_categories WHERE name = %s"
            cursor.execute(delete_query, (selected_category,))
            connection.commit()
            if cursor.rowcount > 0:
                messagebox.showinfo("Успіх", f"Категорія '{selected_category}' успішно видалена.")
                deletion_window.destroy()
                refresh_callback()
            else:
                messagebox.showerror("Помилка", f"Не вдалося видалити категорію '{selected_category}'.")
        finally:
            cursor.close()
            connection.close()

    delete_button = tk.Button(deletion_window, text="Видалити", command=perform_deletion,
                              font=("Comic Sans MS", 14), bg="#8B0000", fg="white")
    delete_button.pack(pady=10)
    return deletion_window

def normalize_name(s: str) -> str:
    s = s.replace('\u00A0', ' ').replace('\r', '')
    s = " ".join(s.strip().split())
    while s and s[0] in "-–—":
        s = s[1:].strip()
    return s

def create_add_dish_window(parent):
    cats = load_category_names()
    cat_dict = {name: cid for cid, name in cats}

    def choose_file(entry, ftypes):
        path = filedialog.askopenfilename(parent=dish_window,
                                          filetypes=ftypes)
        if path:
            entry.delete(0, tk.END)
            entry.insert(0, path)

    def save_dish():
        name    = name_e.get().strip()
        price_s = price_e.get().strip()
        img_p   = img_e.get().strip()
        tech_p  = tech_e.get().strip()
        cat_name= cat_cb.get().strip()
        cat_id  = cat_dict.get(cat_name)

        if not (name and price_s and img_p and tech_p and cat_id):
            messagebox.showerror("Помилка", "Усі поля мають бути заповнені!")
            return

        try:
            img = Image.open(img_p)
            w,h = img.size; m = min(w,h)
            img = img.crop(((w-m)/2, (h-m)/2, (w+m)/2, (h+m)/2)) \
                     .resize((100,100), Image.LANCZOS)
            buf = io.BytesIO(); img.save(buf, format='PNG')
            photo_bin = buf.getvalue()
        except Exception as e:
            messagebox.showerror("Помилка", f"Фото: {e}")
            return

        try:
            wb = openpyxl.load_workbook(tech_p, data_only=True)
            ws = wb.active
        except Exception as e:
            messagebox.showerror("Помилка", f"Excel: {e}")
            return

        yield_val = None
        for row in ws.iter_rows(min_row=4, values_only=True):
            raw = row[2] if len(row)>2 else None
            if not raw or (isinstance(raw, str) and raw.startswith('#')):
                continue
            if isinstance(raw, str) and "вихід готової сировини" in raw.lower():
                v = row[4] if len(row)>4 and row[4] is not None else (row[5] if len(row)>5 else None)
                if isinstance(v, str):
                    v = v.replace(',', '.').strip()
                try:
                    yield_val = Decimal(str(v))
                except:
                    yield_val = None
                break

        if yield_val is None:
            messagebox.showerror("Помилка", "Не вдалося прочитати вихід з Excel!")
            return

        try:
            price_val = int(float(price_s))
        except:
            messagebox.showerror("Помилка", "Невірний формат ціни!")
            return

        computed = Decimal('0')
        missing = []
        for row in ws.iter_rows(min_row=4, values_only=True):
            raw = row[2] if len(row)>2 else None
            if not raw or (isinstance(raw, str) and raw.startswith('#')):
                continue

            ing = normalize_name(str(raw)).lower()
            if any(kw in ing for kw in ("брутто","нетто","вихід готової сировини")) or ing.endswith("н/ф"):
                continue

            gw = row[4] if len(row)>4 else None
            if gw is None:
                continue
            if isinstance(gw, str):
                try:
                    gw = Decimal(gw.replace(',', '.').strip())
                except:
                    continue
            else:
                gw = Decimal(str(gw))

            price_kg = None
            try:
                conn = get_db_connection()
                cur  = conn.cursor(dictionary=True)
                cur.execute(
                    "SELECT price_per_kg FROM ingredients WHERE LOWER(name)=LOWER(%s)",
                    (ing,)
                )
                r = cur.fetchone()
                cur.close(); conn.close()
                if r and r.get('price_per_kg') is not None:
                    price_kg = Decimal(str(r['price_per_kg']))
                else:
                    conn = get_db_connection()
                    cur  = conn.cursor(dictionary=True)
                    cur.execute(
                        "SELECT price FROM equipment WHERE LOWER(name)=LOWER(%s)",
                        (ing,)
                    )
                    r2 = cur.fetchone()
                    cur.close(); conn.close()
                    if r2 and r2.get('price') is not None:
                        price_kg = Decimal(str(r2['price']))
            except Exception as e:
                messagebox.showerror("Помилка", f"Помилка інгредієнта '{ing}': {e}")
                return

            if price_kg is None:
                missing.append(ing)
                continue

            part_cost = gw * price_kg
            computed += part_cost
            print(f"DEBUG: ingredient={ing}, gross_weight={gw}, "
                  f"price_per_kg={price_kg}, part_cost={part_cost}, total={computed}")

        print(f"=== TOTAL COST BEFORE ROUNDING: {computed} ===")

        if missing:
            messagebox.showerror("Помилка", "Відсутні в базі:\n" + ", ".join(missing))
            return

        rounded = ((computed / Decimal('2'))
                   .quantize(Decimal('1'), rounding=ROUND_CEILING)
                   * Decimal('2'))
        print(f"=== TOTAL COST AFTER ROUNDING TO MULTIPLE OF 2: {rounded} ===")
        cost_price = int(rounded)

        try:
            conn = get_db_connection()
            cur  = conn.cursor()
            with open(tech_p, 'rb') as f:
                tech_bin = f.read()
            cur.execute(
                """
                INSERT INTO dishes
                  (photo, name, cost_price, yield, price, tech_doc, category_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s)
                """,
                (photo_bin, name, cost_price, yield_val, price_val, tech_bin, cat_id)
            )
            conn.commit()
        except Exception as e:
            messagebox.showerror("Помилка", f"Збереження: {e}")
            return
        finally:
            try: cur.close(); conn.close()
            except: pass

        dish_window.destroy()
        show_dishes_by_category(cat_name)

    dish_window = tk.Toplevel(parent)
    dish_window.title("Додати нову страву")
    dish_window.transient(parent)
    dish_window.grab_set()
    dish_window.focus_force()
    dish_window.geometry("400x530")
    sw, sh = dish_window.winfo_screenwidth(), dish_window.winfo_screenheight()
    dish_window.geometry(f"+{(sw//2)-200}+{(sh//2)-300}")

    tk.Label(dish_window, text="Категорія:", font=("Helvetica",12)).pack(pady=(10,0))
    cat_cb = ttk.Combobox(dish_window, values=[n for _,n in cats], font=("Helvetica",12))
    cat_cb.pack(pady=(0,20)); bind_ctrl_shortcuts(cat_cb)

    tk.Label(dish_window, text="Назва:", font=("Helvetica",12)).pack()
    name_e = tk.Entry(dish_window, font=("Helvetica",12), bd=1, relief=tk.FLAT)
    name_e.pack(pady=(0,20)); bind_ctrl_shortcuts(name_e)

    tk.Label(dish_window, text="Ціна:", font=("Helvetica",12)).pack()
    price_e = tk.Entry(dish_window, font=("Helvetica",12), bd=1, relief=tk.FLAT)
    price_e.pack(pady=(0,20)); bind_ctrl_shortcuts(price_e)

    tk.Label(dish_window, text="Шлях до фото:", font=("Helvetica",12)).pack()
    img_e = tk.Entry(dish_window, font=("Helvetica",12), bd=1, relief=tk.FLAT)
    img_e.pack(pady=(0,10)); bind_ctrl_shortcuts(img_e)
    tk.Button(
        dish_window, text="Обрати фото…", font=("Helvetica",12),
        bg="#005f33", fg="white",
        command=lambda: choose_file(img_e, [("Image files","*.png;*.jpg;*.jpeg;*.gif")])
    ).pack(pady=5)

    tk.Label(dish_window, text="Тех.документ (Excel):", font=("Helvetica",12)).pack(pady=(10,0))
    tech_e = tk.Entry(dish_window, font=("Helvetica",12), bd=1, relief=tk.FLAT)
    tech_e.pack(pady=(0,10)); bind_ctrl_shortcuts(tech_e)
    tk.Button(
        dish_window, text="Обрати Excel…", font=("Helvetica",12),
        bg="#005f33", fg="white",
        command=lambda: choose_file(tech_e, [("Excel files","*.xlsx;*.xls")])
    ).pack(pady=5)

    tk.Button(
        dish_window, text="Зберегти", font=("Helvetica",12),
        bg="#4CAF50", fg="white", relief=tk.FLAT,
        command=save_dish
    ).pack(pady=20)

    return dish_window


def parse_tech_doc(path):
    try:
        wb = openpyxl.load_workbook(path, data_only=True)
        ws = wb.active
    except Exception as e:
        messagebox.showerror("Помилка", f"Excel: {e}")
        return None, None, None

    yield_val = None
    for row in ws.iter_rows(min_row=4, values_only=True):
        raw = row[2] if len(row)>2 else None
        if not raw or (isinstance(raw, str) and raw.startswith('#')):
            continue
        if "вихід готової сировини" in str(raw).lower():
            v = row[4] if len(row)>4 and row[4] is not None else (row[5] if len(row)>5 else None)
            if isinstance(v, str):
                v = v.replace(',', '.').strip()
            try:
                yield_val = Decimal(v)
            except:
                yield_val = None
            break

    if yield_val is None:
        messagebox.showerror("Помилка", "Не вдалося прочитати «Вихід» із тех.документу!")
        return None, None, None

    computed = Decimal('0')
    missing = []
    for row in ws.iter_rows(min_row=4, values_only=True):
        raw = row[2] if len(row)>2 else None
        if not raw or (isinstance(raw, str) and raw.startswith('#')):
            continue

        ing = normalize_name(str(raw)).lower()
        if any(kw in ing for kw in ("брутто","нетто","вихід готової сировини")) or ing.endswith("н/ф"):
            continue

        gw = row[4] if len(row)>4 else None
        if gw is None:
            continue
        if isinstance(gw, str):
            try:
                gw = Decimal(gw.replace(',', '.').strip())
            except:
                continue
        else:
            gw = Decimal(str(gw))

        price_kg = None
        if price_kg is None:
            missing.append(ing)
            continue

        part_cost = gw * price_kg
        computed += part_cost
        print(f"DEBUG(tech_doc): ingredient={ing}, gross_weight={gw}, "
              f"price_per_kg={price_kg}, part_cost={part_cost}, total={computed}")

    print(f"=== TOTAL COST BEFORE ROUNDING (tech_doc): {computed} ===")

    if missing:
        messagebox.showerror("Помилка", "Відсутні в БД:\n" + ", ".join(missing))
        return None, None, None

    rounded = ((computed / Decimal('2'))
               .quantize(Decimal('1'), rounding=ROUND_CEILING)
               * Decimal('2'))
    print(f"=== TOTAL COST AFTER ROUNDING (tech_doc): {rounded} ===")
    cost_price = int(rounded)

    try:
        with open(path, 'rb') as f:
            tech_data = f.read()
    except:
        tech_data = None

    return yield_val, cost_price, tech_data

def create_edit_dish_window(parent, dish_id, category):
    try:
        conn = get_db_connection()
        cur  = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM dishes WHERE id = %s", (dish_id,))
        dish = cur.fetchone()
        cur.close(); conn.close()
    except Exception as e:
        messagebox.showerror("Помилка", f"Не вдалося завантажити страву: {e}")
        return None

    if not dish:
        messagebox.showerror("Помилка", "Страву не знайдено!")
        return None

    def choose_file(entry, ftypes):
        path = filedialog.askopenfilename(
            parent=win,
            filetypes=ftypes
        )
        if path:
            entry.delete(0, tk.END)
            entry.insert(0, path)

    def choose_image(entry):
        choose_file(entry, [("Image files","*.png;*.jpg;*.jpeg;*.gif")])

    def parse_tech_doc(path):
        try:
            wb = openpyxl.load_workbook(path, data_only=True)
            ws = wb.active
        except Exception as e:
            messagebox.showerror("Помилка", f"Excel: {e}")
            return None, None, None

        yield_val = None
        for row in ws.iter_rows(min_row=4, values_only=True):
            raw = row[2] if len(row)>2 else None
            if not raw or (isinstance(raw, str) and raw.startswith('#')):
                continue
            if isinstance(raw, str) and "вихід готової сировини" in raw.lower():
                v = row[4] if len(row)>4 and row[4] is not None else (row[5] if len(row)>5 else None)
                if isinstance(v, str):
                    v = v.replace(',', '.').strip()
                try:
                    yield_val = Decimal(v)
                except:
                    yield_val = None
                break

        if yield_val is None:
            messagebox.showerror("Помилка", "Не вдалося прочитати «Вихід» із тех.документу!")
            return None, None, None

        computed = Decimal('0')
        missing = []
        for row in ws.iter_rows(min_row=4, values_only=True):
            raw = row[2] if len(row)>2 else None
            if not raw or (isinstance(raw, str) and raw.startswith('#')):
                continue

            ing = normalize_name(str(raw)).lower()
            if any(kw in ing for kw in ("брутто","нетто","вихід готової сировини")) or ing.endswith("н/ф"):
                continue

            gw = row[4] if len(row)>4 else None
            if gw is None:
                continue
            if isinstance(gw, str):
                try:
                    gw = Decimal(gw.replace(',', '.').strip())
                except:
                    continue
            else:
                gw = Decimal(str(gw))

            price_kg = None
            try:
                conn2 = get_db_connection()
                cur2  = conn2.cursor(dictionary=True)
                cur2.execute(
                    "SELECT price_per_kg FROM ingredients WHERE LOWER(name)=LOWER(%s)", (ing,)
                )
                r = cur2.fetchone()
                cur2.close(); conn2.close()
                if r and r.get('price_per_kg') is not None:
                    price_kg = Decimal(str(r['price_per_kg']))
                else:
                    conn2 = get_db_connection()
                    cur2  = conn2.cursor(dictionary=True)
                    cur2.execute(
                        "SELECT price FROM equipment WHERE LOWER(name)=LOWER(%s)", (ing,)
                    )
                    r2 = cur2.fetchone()
                    cur2.close(); conn2.close()
                    if r2 and r2.get('price') is not None:
                        price_kg = Decimal(str(r2['price']))
            except Exception as e:
                messagebox.showerror("Помилка", f"Інгредієнт '{ing}': {e}")
                return None, None, None

            if price_kg is None:
                missing.append(ing)
                continue

            part_cost = gw * price_kg
            computed += part_cost
            print(f"DEBUG(edit): ingredient={ing}, gross_weight={gw}, "
                  f"price_per_kg={price_kg}, part_cost={part_cost}, total={computed}")

        print(f"=== TOTAL BEFORE ROUNDING (edit): {computed} ===")

        if missing:
            messagebox.showerror("Помилка", "Відсутні в БД:\n" + ", ".join(missing))
            return None, None, None

        rounded = ((computed / Decimal('2'))
                   .quantize(Decimal('1'), rounding=ROUND_CEILING)
                   * Decimal('2'))
        print(f"=== TOTAL AFTER ROUNDING (edit): {rounded} ===")

        cost_price = int(rounded)

        try:
            with open(path, 'rb') as f:
                tech_bin = f.read()
        except:
            tech_bin = dish['tech_doc']

        return yield_val, cost_price, tech_bin

    def save_changes():
        new_name    = name_e.get().strip()
        new_price_s = price_e.get().strip()
        new_img     = img_e.get().strip()
        new_tech    = tech_e.get().strip()

        if not (new_name and new_price_s):
            messagebox.showerror("Помилка", "Назва та ціна є обов’язковими!")
            return

        try:
            new_price = int(float(new_price_s))
        except:
            messagebox.showerror("Помилка", "Невірний формат ціни!")
            return

        if new_img:
            try:
                im = Image.open(new_img)
                w,h = im.size; m = min(w,h)
                im = im.crop(((w-m)/2,(h-m)/2,(w+m)/2,(h+m)/2)) \
                       .resize((100,100), Image.LANCZOS)
                buf = io.BytesIO(); im.save(buf, format='PNG')
                photo_bin = buf.getvalue()
            except Exception as e:
                messagebox.showerror("Помилка", f"Фото: {e}")
                return
        else:
            photo_bin = dish['photo']

        if new_tech:
            yv, cp, tech_bin = parse_tech_doc(new_tech)
            if yv is None:
                return
        else:
            yv       = dish['yield']
            cp       = dish['cost_price']
            tech_bin = dish['tech_doc']

        try:
            conn3 = get_db_connection()
            cur3  = conn3.cursor()
            cur3.execute("""
                UPDATE dishes
                SET photo=%s, name=%s, cost_price=%s,
                    yield=%s, price=%s, tech_doc=%s
                WHERE id=%s
            """, (
                photo_bin, new_name, cp,
                yv,        new_price, tech_bin,
                dish_id
            ))
            conn3.commit()
        except Exception as e:
            messagebox.showerror("Помилка", f"Оновлення: {e}")
            return
        finally:
            try: cur3.close(); conn3.close()
            except: pass

        win.destroy()
        show_dishes_by_category(category)

    win = tk.Toplevel(parent)
    win.title("Редагувати страву")
    win.transient(parent)
    win.grab_set()
    win.focus_force()
    win.geometry("400x420")
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    win.geometry(f"+{(sw//2)-200}+{(sh//2)-300}")

    tk.Label(win, text="Назва:", font=("Helvetica",12)).pack(pady=(10,0))
    name_e = tk.Entry(win, font=("Helvetica",12), bd=1, relief=tk.FLAT)
    name_e.pack(pady=(0,10)); name_e.insert(0, dish['name']); bind_ctrl_shortcuts(name_e)

    tk.Label(win, text="Ціна:", font=("Helvetica",12)).pack()
    price_e = tk.Entry(win, font=("Helvetica",12), bd=1, relief=tk.FLAT)
    price_e.pack(pady=(0,10)); price_e.insert(0, dish['price']); bind_ctrl_shortcuts(price_e)

    tk.Label(win, text="Новий шлях до фото (опц.):", font=("Helvetica",12)).pack(pady=(10,0))
    img_e = tk.Entry(win, font=("Helvetica",12), bd=1, relief=tk.FLAT)
    img_e.pack(pady=(0,10))
    tk.Button(win, text="Обрати фото…", font=("Helvetica",12),
              bg="#005f33", fg="white",
              command=lambda: choose_image(img_e)
    ).pack(pady=5)

    tk.Label(win, text="Новий тех.документ (Excel, опц.):", font=("Helvetica",12)).pack(pady=(10,0))
    tech_e = tk.Entry(win, font=("Helvetica",12), bd=1, relief=tk.FLAT)
    tech_e.pack(pady=(0,10))
    tk.Button(win, text="Обрати Excel…", font=("Helvetica",12),
              bg="#005f33", fg="white",
              command=lambda: choose_file(tech_e, [("Excel files","*.xlsx;*.xls")])
    ).pack(pady=5)

    tk.Button(win, text="Зберегти зміни", font=("Helvetica",12),
              bg="#4CAF50", fg="white", relief=tk.FLAT,
              command=save_changes
    ).pack(pady=20)

    return win


def display_categories():
    global menu_window, header_label, control_buttons_frame
    if not menu_window or not menu_window.winfo_exists():
        return
    original_width = 500
    original_height = 715
    screen_width = menu_window.winfo_screenwidth()
    screen_height = menu_window.winfo_screenheight()
    x = (screen_width // 2) - (original_width // 2)
    y = (screen_height // 2) - (original_height // 2)
    menu_window.geometry(f"{original_width}x{original_height}+{x}+{y}")
    for widget in menu_window.winfo_children():
        if widget not in [header_label, control_buttons_frame]:
            widget.destroy()
    header_label.config(text="Меню",)
    if not (control_buttons_frame and control_buttons_frame.winfo_exists()):
        control_buttons_frame = tk.Frame(menu_window, bg="#004225")
        control_buttons_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)
    else:
        for widget in control_buttons_frame.winfo_children():
            widget.destroy()
    new_dish_button = tk.Button(
        control_buttons_frame,
        text="Нова страва",
        command=lambda: show_window("add_dish", create_add_dish_window, menu_window),
        font=("Comic Sans MS", 12),
        bg="#B8860B",
        fg="white"
    )
    new_dish_button.pack(side=tk.LEFT, padx=10)
    right_buttons_frame = tk.Frame(control_buttons_frame, bg="#004225")
    right_buttons_frame.pack(side=tk.RIGHT)
    add_category_button = tk.Button(
        right_buttons_frame,
        text="Додати категорію",
        command=lambda: show_window("add_category", create_add_category_window, menu_window, display_categories),
        font=("Comic Sans MS", 12),
        bg="#005f33",
        fg="white"
    )
    add_category_button.pack(side=tk.LEFT, padx=10)
    delete_category_button = tk.Button(
        right_buttons_frame,
        text="Видалити категорію",
        command=lambda: show_window("delete_category", create_delete_category_window, menu_window, display_categories),
        font=("Comic Sans MS", 12),
        bg="#8B0000",
        fg="white"
    )
    delete_category_button.pack(side=tk.LEFT, padx=10)
    container_frame = tk.Frame(menu_window, bg="#004225")
    container_frame.pack(expand=True, fill=tk.BOTH, pady=20)
    container_frame.grid_columnconfigure(0, weight=1)
    categories = load_dish_categories()
    icons = {}
    for category_name, photo_data in categories:
        if photo_data:
            try:
                image = Image.open(io.BytesIO(photo_data)).resize((50, 50), Image.LANCZOS)
                icons[category_name] = ImageTk.PhotoImage(image)
            except Exception as e:
                print(f"Error loading image for {category_name}: {e}")
                icons[category_name] = None
        else:
            icons[category_name] = None
    for index, (category_name, _) in enumerate(categories):
        category_frame = tk.Frame(
            container_frame,
            bg="#004225",
            cursor="hand2",
            bd=1,
            relief=tk.SOLID
        )
        category_frame.grid(row=index, column=0, padx=5, pady=5, sticky="nsew")
        category_frame.bind("<Button-1>", lambda e, cat=category_name: show_dishes_by_category(cat))
        content_frame = tk.Frame(category_frame, bg="#004225")
        content_frame.pack(padx=5, pady=5, anchor="center")
        category_label = tk.Label(
            content_frame,
            text=category_name,
            bg="#004225",
            fg="white",
            font=("Comic Sans MS", 14, "bold")
        )
        category_label.pack(side=tk.LEFT)
        category_label.bind("<Button-1>", lambda e, cat=category_name: show_dishes_by_category(cat))
        if icons[category_name]:
            icon_label = tk.Label(content_frame, image=icons[category_name], bg="#004225")
            icon_label.pack(side=tk.LEFT, padx=(5, 0))
            icon_label.bind("<Button-1>", lambda e, cat=category_name: show_dishes_by_category(cat))
            icon_label.image = icons[category_name]

def show_dishes_by_category(category):
    global menu_window, control_buttons_frame, header_label

    new_width, new_height = 1400, 700
    sw, sh = menu_window.winfo_screenwidth(), menu_window.winfo_screenheight()
    menu_window.geometry(f"{new_width}x{new_height}+{(sw-new_width)//2}+{(sh-new_height)//2}")
    if control_buttons_frame and control_buttons_frame.winfo_exists():
        control_buttons_frame.pack_forget()
    for w in menu_window.winfo_children():
        if w not in [header_label]:
            w.destroy()
    header_label.config(text=category)

    content = tk.Frame(menu_window, bg="#004225")
    content.pack(fill=tk.BOTH, expand=True)
    content.columnconfigure(0, weight=1)
    content.rowconfigure([0,2], weight=0)
    content.rowconfigure(1, weight=1)

    top = tk.Frame(content, bg="#004225")
    top.grid(row=0, column=0, sticky="ew")
    tk.Label(top, text="Пошук:", font=("Comic Sans MS",12),
             bg="#004225", fg="white").pack(side=tk.LEFT, padx=(10,5))
    search_entry = tk.Entry(top, font=("Comic Sans MS",12), width=20)
    search_entry.pack(side=tk.LEFT, padx=(0,10))
    bind_ctrl_shortcuts(search_entry)
    sort_order = tk.StringVar(value="asc")
    sort_btn = tk.Button(top, text="Сортувати від А до Я",
                         font=("Comic Sans MS",12),
                         bg="#B8860B", fg="white")
    sort_btn.pack(side=tk.RIGHT, padx=10, pady=10)

    dishes_frame = tk.Frame(content, bg="#191e26")
    dishes_frame.grid(row=1, column=0, sticky="nsew")
    columns = ("name","cost_price","yield","price","tech_doc")
    tree = ttk.Treeview(dishes_frame, columns=columns,
                        show="tree headings", height=20)
    tree.pack(fill=tk.BOTH, expand=True)

    style = ttk.Style()
    style.theme_use("default")
    style.configure("Treeview.Heading",
                    font=("Helvetica",14,"bold"),
                    background="#005f33", foreground="white")
    style.configure("Treeview", font=("Helvetica",12), rowheight=120)
    style.map("Treeview", background=[("selected","#4CAF50")])

    # Заголовки та ширини
    tree.heading("#0", text="Фото", anchor="center")
    tree.column("#0", width=130, anchor="center", stretch=False)
    tree.heading("name", text="Назва страви", anchor="center")
    tree.heading("cost_price", text="Собівартість", anchor="center")
    tree.heading("yield", text="Вихід", anchor="center")
    tree.heading("price", text="Ціна", anchor="center")
    tree.heading("tech_doc", text="Тех.документ", anchor="center")
    tree.column("name", width=350, anchor="center")
    tree.column("cost_price", width=150, anchor="center")
    tree.column("yield", width=70, anchor="center")
    tree.column("price", width=50, anchor="center")
    tree.column("tech_doc", width=200, anchor="center")

    btns = tk.Frame(content, bg="#004225")
    btns.grid(row=2, column=0, sticky="ew")
    btns.columnconfigure(0, weight=1)
    tk.Button(btns, text="Назад", font=("Comic Sans MS", 12),
              bg="#005f33", fg="white",
              command=display_categories).pack(side=tk.LEFT, padx=10, pady=10)

    btns = tk.Frame(content, bg="#004225")
    btns.grid(row=2, column=0, sticky="ew")
    btns.columnconfigure(0, weight=1)

    tk.Button(btns, text="Назад", font=("Comic Sans MS", 12),
              bg="#005f33", fg="white",
              command=display_categories).pack(side=tk.LEFT, padx=10, pady=10)

    def delete_dish():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning("Увага", "Виберіть страву.")
            return
        if not messagebox.askyesno("Підтвердження", "Видалити страву?"):
            return
        iid = sel[0]
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("DELETE FROM dishes WHERE id=%s", (iid,))
            conn.commit()
            cur.close()
            conn.close()
            tree.delete(iid)
        except Exception as e:
            messagebox.showerror("Помилка", str(e))

    delete_btn = tk.Button(btns, text="Видалити", font=("Comic Sans MS", 12),
                           bg="#8B0000", fg="white",
                           command=delete_dish)
    delete_btn.pack(side=tk.RIGHT, padx=10, pady=10)

    def export_dishes_to_excel():
        wb = Workbook()
        ws = wb.active
        ws.title = "Страви"

        thin = Side(border_style="thin", color="000000")
        all_border = Border(left=thin, right=thin, top=thin, bottom=thin)

        headers = [
            ("Назва позиції", "FFC000"),
            ("Собівартість", "92D050"),
            ("Вихід", "00B0F0")
        ]

        for col_idx, (title, fill_color) in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col_idx, value=title)
            cell.fill = PatternFill("solid", fgColor=fill_color)
            cell.font = Font(name="Times New Roman", bold=True, color="000000")
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = all_border

        for row_idx, d in enumerate(original_list, start=2):
            c1 = ws.cell(row=row_idx, column=1, value=d["name"])
            c1.font = Font(name="Times New Roman")
            c1.alignment = Alignment(horizontal="left", vertical="center")
            c1.border = all_border

            c2 = ws.cell(row=row_idx, column=2, value=float(d["cost_price"]))
            c3 = ws.cell(row=row_idx, column=3, value=float(d["yield"]))
            for c in (c2, c3):
                c.font = Font(name="Times New Roman")
                c.alignment = Alignment(horizontal="center", vertical="center")
                c.border = all_border
            c3.number_format = "0.000"

        for col in ws.columns:
            max_length = max(len(str(cell.value)) for cell in col if cell.value is not None)
            letter = col[0].column_letter
            ws.column_dimensions[letter].width = max_length + 2

        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx;*.xls")],
            title="Зберегти Excel документ"
        )
        if path:
            try:
                wb.save(path)
                messagebox.showinfo("Успіх", "Дані успішно експортовано в Excel.")
            except Exception as e:
                messagebox.showerror("Помилка", f"Не вдалося зберегти файл: {e}")

    export_btn = tk.Button(btns, text="Експорт в Excel",
                           font=("Comic Sans MS", 12),
                           bg="#005f33", fg="white",
                           command=export_dishes_to_excel)
    export_btn.pack(side=tk.RIGHT, padx=10, pady=10)

    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT id, name, cost_price, yield, price, photo, tech_doc
            FROM dishes
            WHERE category_id = (
              SELECT id FROM dish_categories WHERE name=%s
            )
        """, (category,))
        original_list = cur.fetchall()
        cur.close(); conn.close()
    except Exception as e:
        messagebox.showerror("Помилка", str(e))
        return

    image_list = []
    desired_image_size = 100

    def update_treeview(data):
        nonlocal image_list
        tree.delete(*tree.get_children())
        image_list.clear()

        for record in data:
            yv = Decimal(str(record['yield'])).quantize(Decimal("0.000"))
            y_str = f"{yv:.3f}"
            photo_img = None
            if record['photo']:
                try:
                    img = Image.open(io.BytesIO(record['photo']))
                    w, h = img.size
                    m = min(w, h)
                    img = img.crop(((w - m) / 2, (h - m) / 2, (w + m) / 2, (h + m) / 2)) \
                        .resize((desired_image_size, desired_image_size), Image.LANCZOS)
                    photo_img = ImageTk.PhotoImage(img)
                    image_list.append(photo_img)
                except Exception:
                    photo_img = None

            tree.insert("", "end", iid=record['id'],
                        image=photo_img,
                        values=(
                            record['name'],
                            f"{record['cost_price']:.2f}",
                            y_str,
                            f"{record['price']:.2f}",
                            "Відкрити"
                        ))

        tree.image_list = image_list

    try:
        locale.setlocale(locale.LC_ALL, 'uk_UA.UTF-8')
        def ukr_key(s): return locale.strxfrm(s)
    except:
        def ukr_key(s): return s

    def apply_filters():
        q = search_entry.get().strip().lower()
        if q:
            filtered = [d for d in original_list if q in d['name'].lower()]
        else:
            filtered = original_list[:]
        asc = (sort_order.get() == "asc")
        filtered.sort(key=lambda d: ukr_key(d['name']), reverse=not asc)
        update_treeview(filtered)

    search_entry.bind("<Return>", lambda e: apply_filters())
    def toggle_sort():
        if sort_order.get() == "asc":
            sort_order.set("desc")
            sort_btn.config(text="Сортувати від Я до А")
        else:
            sort_order.set("asc")
            sort_btn.config(text="Сортувати від А до Я")
        apply_filters()
    sort_btn.config(command=toggle_sort)

    apply_filters()

    def on_double_click(event):
        sel = tree.selection()
        if sel:
            show_window(f"edit_dish_{sel[0]}",
                        create_edit_dish_window,
                        menu_window, sel[0], category)
    tree.bind("<Double-1>", on_double_click)

    def compute_md5(fp, chunk=8192):
        h = hashlib.md5()
        with open(fp,"rb") as f:
            for c in iter(lambda: f.read(chunk), b""):
                h.update(c)
        return h.hexdigest()

    def open_excel(iid):
        def task():
            try:
                conn2 = get_db_connection()
                cur2 = conn2.cursor(dictionary=True)
                cur2.execute("SELECT tech_doc FROM dishes WHERE id=%s", (iid,))
                rec = cur2.fetchone()
                cur2.close(); conn2.close()
                if not rec or not rec['tech_doc']:
                    return menu_window.after(0,
                        lambda: messagebox.showerror("Помилка","Документ відсутній"))
                tmp = f"temp_{iid}.xlsx"
                with open(tmp,'wb') as f: f.write(rec['tech_doc'])
                orig = compute_md5(tmp)
                if os.name=='nt':
                    os.system(f'start /wait "" "{tmp}"')
                else:
                    os.system(f'open "{tmp}"')
                    menu_window.after(0,
                        lambda: messagebox.showinfo("","Після редагування закрийте Excel"))
                time.sleep(1)
                new = compute_md5(tmp)
                if orig != new:
                    def ask_save():
                        if messagebox.askyesno("Зберегти","Зберегти зміни?"):
                            with open(tmp,'rb') as uf: upd=uf.read()
                            conn3=get_db_connection()
                            cur3=conn3.cursor()
                            cur3.execute("UPDATE dishes SET tech_doc=%s WHERE id=%s",
                                         (upd,iid))
                            conn3.commit(); cur3.close(); conn3.close()
                        try: os.remove(tmp)
                        except: pass
                    menu_window.after(0, ask_save)
                else:
                    try: os.remove(tmp)
                    except: pass

            except Exception as e:
                menu_window.after(0,
                    lambda: messagebox.showerror("Помилка", str(e)))

        threading.Thread(target=task, daemon=True).start()

    def on_click(event):
        col = tree.identify_column(event.x)
        row = tree.identify_row(event.y)
        if col == '#5' and row:
            open_excel(row)

    tree.bind("<Button-1>", on_click)


def recalculate_all_dishes_thread():
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT id, tech_doc, cost_price FROM dishes")
        dishes = cur.fetchall()
        cur.close()
        conn.close()
    except Exception:
        return

    for dish in dishes:
        try:
            wb = openpyxl.load_workbook(io.BytesIO(dish['tech_doc']), data_only=True)
            ws = wb.active
        except Exception:
            continue

        computed_cost = Decimal('0.0')
        for row in ws.iter_rows(min_row=4, values_only=True):
            raw_name = row[2] if len(row) > 2 else None
            if not raw_name:
                continue
            ingredient_name = ' '.join(str(raw_name).split()).strip()
            ingredient_name = re.sub(r'^-\s*', '', ingredient_name)
            lower_name = ingredient_name.lower()
            if ("брутто" in lower_name or "нетто" in lower_name or
                "вихід готової сировини" in lower_name or lower_name.endswith("н/ф")):
                continue
            gross_weight_raw = row[4] if len(row) > 4 else None
            if gross_weight_raw is None:
                continue
            if isinstance(gross_weight_raw, str):
                gross_weight_raw = gross_weight_raw.replace(',', '.').strip()
            try:
                gross_weight = Decimal(gross_weight_raw)
            except Exception:
                continue

            price_value = None
            try:
                conn = get_db_connection()
                cur = conn.cursor(dictionary=True)
                cur.execute("SELECT price_per_kg FROM ingredients WHERE LOWER(name) = LOWER(%s)", (ingredient_name,))
                result = cur.fetchone()
                if result is None:
                    cur.execute("SELECT price FROM equipment WHERE LOWER(name) = LOWER(%s)", (ingredient_name,))
                    equipment_result = cur.fetchone()
                    if equipment_result:
                        price_value = Decimal(str(equipment_result['price']).replace(',', '.').strip())
                else:
                    price_value = Decimal(str(result['price_per_kg']).replace(',', '.').strip())
                cur.close()
                conn.close()
            except Exception:
                continue

            if price_value is None:
                continue

            computed_cost += gross_weight * price_value

        try:
            rounded_cost = ((computed_cost / Decimal('2')).quantize(Decimal('1'), rounding=ROUND_CEILING)) * Decimal('2')
            final_cost_int = int(rounded_cost)
        except Exception:
            continue

        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("UPDATE dishes SET cost_price = %s WHERE id = %s", (final_cost_int, dish['id']))
            conn.commit()
            cur.close()
            conn.close()
        except Exception:
            continue

def recalculate_all_dishes():
    threading.Thread(target=recalculate_all_dishes_thread, daemon=True).start()
    menu_window.after(30000, recalculate_all_dishes)

def create_menu(parent_window):
    global menu_window, header_label, control_buttons_frame
    if menu_window is not None and menu_window.winfo_exists():
        menu_window.lift()
        return
    menu_window = create_new_window(parent_window, "Меню", "Меню True Catering", show_header=False)
    width = 500
    height = 700
    menu_window.geometry(f'{width}x{height}')
    screen_width = menu_window.winfo_screenwidth()
    screen_height = menu_window.winfo_screenheight()
    x = (screen_width // 2) - (width // 2)
    y = (screen_height // 2) - (height // 2)
    menu_window.geometry(f'{width}x{height}+{x}+{y}')
    header_label = tk.Label(menu_window, text="Меню", font=("Comic Sans MS", 30), bg="#004225", fg="white")
    header_label.pack(side=tk.TOP, pady=10)
    control_buttons_frame = tk.Frame(menu_window, bg="#004225")
    control_buttons_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)
    display_categories()
    menu_window.after(30000, recalculate_all_dishes)

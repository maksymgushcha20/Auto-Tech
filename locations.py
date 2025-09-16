import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from new_window import create_new_window
import mysql.connector
import io
import os
from PIL import Image, ImageTk

info_windows = {}

location_window = None

def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='TrueCatering',
        password='andriitruba',
        database='TrueCatering'
    )

def create_location(parent_window):
    global location_window

    if location_window is not None and location_window.winfo_exists():
        location_window.lift()
        return

    location_window = create_new_window(parent_window, "Список локацій", "Список локацій", show_header=False)
    width = 1000
    height = 600
    location_window.geometry(f'{width}x{height}')

    screen_width = location_window.winfo_screenwidth()
    screen_height = location_window.winfo_screenheight()
    x = (screen_width // 2) - (width // 2)
    y = (screen_height // 2) - (height // 2)
    location_window.geometry(f'{width}x{height}+{x}+{y}')

    header_label = tk.Label(location_window, text="Список локацій", font=("Comic Sans MS", 30),
                            bg="#004225", fg="white")
    header_label.pack(side=tk.TOP, pady=10)

    def load_locations(tree):
        for item in tree.get_children():
            tree.delete(item)
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, name_location, address, contact_person FROM locations")
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        for row in rows:
            tree.insert('', 'end', iid=row[0], values=(row[1], row[2], row[3]))

    def add_new_location():
        add_window = tk.Toplevel(location_window)
        add_window.title("Нова локація")
        add_window.transient(location_window)
        wdw = 500
        wdh = 600
        sw = add_window.winfo_screenwidth()
        sh = add_window.winfo_screenheight()
        x = (sw // 2) - (wdw // 2)
        y = (sh // 2) - (wdh // 2)
        add_window.geometry(f"{wdw}x{wdh}+{x}+{y}")

        tk.Label(add_window, text="Назва локації:", font=("Helvetica", 12)).pack(pady=(10, 0))
        name_entry = tk.Entry(add_window, font=("Helvetica", 12))
        name_entry.pack(pady=(0, 10))

        tk.Label(add_window, text="Адреса:", font=("Helvetica", 12)).pack(pady=(10, 0))
        address_entry = tk.Entry(add_window, font=("Helvetica", 12))
        address_entry.pack(pady=(0, 10))

        tk.Label(add_window, text="Контактна особа:", font=("Helvetica", 12)).pack(pady=(10, 0))
        contact_entry = tk.Entry(add_window, font=("Helvetica", 12))
        contact_entry.pack(pady=(0, 10))

        tk.Label(add_window, text="Інформація про локацію:", font=("Helvetica", 12)).pack(pady=(10, 0))
        info_entry = tk.Entry(add_window, font=("Helvetica", 12))
        info_entry.pack(pady=(0, 10))

        tk.Label(add_window, text="Оцінка за складність замовлень (1-5):", font=("Helvetica", 12)).pack(pady=(10, 0))
        order_spin = tk.Spinbox(add_window, from_=1, to=5, font=("Helvetica", 12), width=5)
        order_spin.pack(pady=(0, 10))

        tk.Label(add_window, text="Оцінка за в'їзд/розвантаження (1-5):", font=("Helvetica", 12)).pack(pady=(10, 0))
        equip_spin = tk.Spinbox(add_window, from_=1, to=5, font=("Helvetica", 12), width=5)
        equip_spin.pack(pady=(0, 10))

        tk.Label(add_window, text="Оцінка за технічну зону (1-5):", font=("Helvetica", 12)).pack(pady=(10, 0))
        tech_spin = tk.Spinbox(add_window, from_=1, to=5, font=("Helvetica", 12), width=5)
        tech_spin.pack(pady=(0, 10))

        tk.Label(add_window, text="Фото локації:", font=("Helvetica", 12)).pack(pady=(10, 0))
        photo_path = tk.Entry(add_window, font=("Helvetica", 12), width=30)
        photo_path.pack(pady=(0, 10))

        def choose_photo():
            file_path = filedialog.askopenfilename(
                title="Виберіть фото локації",
                filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.gif")])
            if file_path:
                photo_path.delete(0, tk.END)
                photo_path.insert(0, file_path)

        tk.Button(add_window, text="Обрати...", command=choose_photo,
                  font=("Helvetica", 12), bg="#005f33", fg="white").pack(pady=(0, 10))

        def save_location():
            name = name_entry.get().strip()
            address = address_entry.get().strip()
            contact = contact_entry.get().strip()
            info = info_entry.get().strip()
            order_val = order_spin.get().strip()
            equip_val = equip_spin.get().strip()
            tech_val = tech_spin.get().strip()
            photo_val = photo_path.get().strip()

            if not (name and address and contact and info and order_val and equip_val and tech_val):
                messagebox.showerror("Помилка", "Всі поля, крім фото, мають бути заповнені!")
                return

            binary_photo = None
            if photo_val:
                try:
                    img = Image.open(photo_val)
                    with io.BytesIO() as output:
                        img.save(output, format='PNG')
                        binary_photo = output.getvalue()
                except Exception as e:
                    messagebox.showerror("Помилка", f"Не вдалося відкрити фото:\n{e}")
                    return

            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                sql = """INSERT INTO locations
                         (name_location, address, contact_person, location_info,
                          rating_order_complexity, rating_equipment, rating_tech_zone, photo)
                         VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"""
                cursor.execute(sql, (name, address, contact, info,
                                     order_val, equip_val, tech_val, binary_photo))
                conn.commit()
                cursor.close()
                conn.close()
                messagebox.showinfo("Успіх", "Локацію додано успішно!")
                add_window.destroy()
                load_locations(tree)
            except Exception as e:
                messagebox.showerror("Помилка", f"Не вдалося додати локацію: {e}")

        tk.Button(add_window, text="Зберегти", command=save_location,
                  bg="#4CAF50", fg="white", font=("Helvetica", 12)).pack(pady=20)

    def delete_location(treeview):
        sel = treeview.selection()
        if not sel:
            messagebox.showwarning("Увага", "Виберіть локацію для видалення.")
            return
        loc_id = sel[0]
        confirm = messagebox.askyesno("Підтвердження", "Ви впевнені, що хочете видалити вибрану локацію?")
        if confirm:
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM locations WHERE id = %s", (loc_id,))
                conn.commit()
                cursor.close()
                conn.close()
                treeview.delete(loc_id)
                messagebox.showinfo("Успіх", "Локацію видалено успішно!")
            except Exception as e:
                messagebox.showerror("Помилка", f"Не вдалося видалити локацію: {e}")

    def get_location_details(location_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM locations WHERE id = %s", (location_id,))
        details = cursor.fetchone()
        cursor.close()
        conn.close()
        return details

    def show_location_info(location_id):
        if not location_id:
            return
        if location_id in info_windows and info_windows[location_id].winfo_exists():
            info_windows[location_id].lift()
            return

        details = get_location_details(location_id)
        if not details:
            messagebox.showerror("Помилка", "Не вдалося завантажити інформацію про локацію.")
            return

        info_window = tk.Toplevel(location_window)
        info_window.title("")
        wdw = 800
        wdh = 600
        sw = info_window.winfo_screenwidth()
        sh = info_window.winfo_screenheight()
        x = (sw // 2) - (wdw // 2)
        y = (sh // 2) - (wdh // 2)
        info_window.geometry(f"{wdw}x{wdh}+{x}+{y}")
        info_window.configure(bg="#FFFFFF")
        info_windows[location_id] = info_window
        info_window.protocol("WM_DELETE_WINDOW", lambda: info_window.destroy() or info_windows.pop(location_id, None))

        left_frame = tk.Frame(info_window, bg="#F0F0F0")
        left_frame.grid(row=0, column=0, sticky="nsew")
        right_frame = tk.Frame(info_window, bg="#F0F0F0")
        right_frame.grid(row=0, column=1, sticky="nsew")
        info_window.grid_columnconfigure(0, weight=1)
        info_window.grid_columnconfigure(1, weight=1)
        info_window.grid_rowconfigure(0, weight=1)

        header = tk.Label(left_frame, text=details['name_location'], font=("Helvetica", 18, "bold"),
                          bg="#F0F0F0", fg="#004225")
        header.pack(padx=10, pady=(10,5), anchor="nw")

        info_text = f"Інформація: {details.get('location_info', '')}\n"
        info_label = tk.Label(left_frame, text=info_text, font=("Helvetica", 14),
                              bg="#F0F0F0", anchor="nw", justify="left")
        info_label.pack(padx=10, pady=5, anchor="nw")

        def display_stars(frame, label_text, rating):
            row_frame = tk.Frame(frame, bg="#F0F0F0")
            row_frame.pack(padx=10, pady=5, anchor="w")
            tk.Label(row_frame, text=label_text, font=("Helvetica", 12), bg="#F0F0F0")\
                .pack(side=tk.LEFT)
            try:
                star_img = Image.open(r"C:\KPI\Python projects\Auto technological\pictures\rating.png")
                star_img = star_img.resize((20, 20), Image.LANCZOS)
                star_photo = ImageTk.PhotoImage(star_img)
            except Exception as e:
                messagebox.showerror("Помилка", f"Не вдалося завантажити зірочку:\n{e}")
                return
            try:
                count = int(rating) if rating is not None else 1
            except:
                count = 1
            for i in range(count):
                lbl = tk.Label(row_frame, image=star_photo, bg="#F0F0F0")
                lbl.image = star_photo
                lbl.pack(side=tk.LEFT, padx=2)

        display_stars(left_frame, "Складність замовлень:", details.get('rating_order_complexity', 1))
        display_stars(left_frame, "В'їзд/розвантаження:", details.get('rating_equipment', 1))
        display_stars(left_frame, "Технічна зона:", details.get('rating_tech_zone', 1))

        right_frame.grid_propagate(False)
        photo_data = details.get('photo')
        if photo_data:
            try:
                img = Image.open(io.BytesIO(photo_data))
                img = img.resize((wdw//2, wdh), Image.LANCZOS)
                photo_img = ImageTk.PhotoImage(img)
                photo_label = tk.Label(right_frame, image=photo_img, bg="#F0F0F0")
                photo_label.image = photo_img
                photo_label.place(relx=0, rely=0, relwidth=1, relheight=1)
            except Exception as e:
                tk.Label(right_frame, text=f"Не вдалося завантажити фото:\n{e}",
                         font=("Helvetica", 12), bg="#F0F0F0")\
                  .pack(fill=tk.BOTH, expand=True)
        else:
            tk.Label(right_frame, text="Фото відсутнє", font=("Helvetica", 12),
                     bg="#F0F0F0").pack(fill=tk.BOTH, expand=True)

    content_frame = tk.Frame(location_window, bg="#004225")
    content_frame.pack(expand=True, fill=tk.BOTH)

    table_frame = tk.Frame(content_frame)
    table_frame.pack(expand=True, fill=tk.BOTH, padx=10, pady=10)

    scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    columns = ('name_location', 'address', 'contact_person')
    tree = ttk.Treeview(table_frame, columns=columns, show='headings', yscrollcommand=scrollbar.set)
    style = ttk.Style()
    style.theme_use("default")
    style.configure("Treeview.Heading", font=("Helvetica", 14, "bold"), background="#005f33", foreground="white")
    style.configure("Treeview", font=("Helvetica", 12), foreground="black", rowheight=30)
    style.map('Treeview', background=[('selected', '#4CAF50')])
    tree.heading('name_location', text='Назва локації', anchor='center')
    tree.heading('address', text='Адреса', anchor='center')
    tree.heading('contact_person', text='Контактна особа', anchor='center')
    tree.column('name_location', anchor='center', width=200)
    tree.column('address', anchor='center', width=300)
    tree.column('contact_person', anchor='center', width=200)
    tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.config(command=tree.yview)

    load_locations(tree)

    def on_double_click(event):
        sel = tree.selection()
        if sel:
            location_id = sel[0]
            show_location_info(location_id)
    tree.bind("<Double-1>", on_double_click)

    buttons_frame = tk.Frame(location_window, bg="#004225")
    buttons_frame.pack(side=tk.BOTTOM, fill=tk.X)

    new_loc_btn = tk.Button(buttons_frame, text="Нова локація",
                              command=add_new_location,
                              font=("Helvetica", 12), bg="#005f33", fg="white")
    new_loc_btn.pack(side=tk.LEFT, padx=10, pady=10)

    del_loc_btn = tk.Button(buttons_frame, text="Видалити локацію",
                              command=lambda: delete_location(tree),
                              font=("Helvetica", 12), bg="#8B0000", fg="white")
    del_loc_btn.pack(side=tk.RIGHT, padx=10, pady=10)

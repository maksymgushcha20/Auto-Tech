import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
import io
import mysql.connector
from new_window import create_new_window

personal_window = None
header_label = None
control_buttons_frame = None


def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='TrueCatering',
        password='andriitruba',
        database='TrueCatering'
    )
def add_new_person():
    add_window = tk.Toplevel()
    add_window.title("Новий співробітник")
    w, h = 550, 400
    add_window.geometry(f"{w}x{h}")
    screen_w = add_window.winfo_screenwidth()
    screen_h = add_window.winfo_screenheight()
    x = (screen_w // 2) - (w // 2)
    y = (screen_h // 2) - (h // 2)
    add_window.geometry(f"{w}x{h}+{x}+{y}")
    add_window.configure(bg="#004225")

    top_label = tk.Label(
        add_window,
        text="Новий співробітник",
        font=("Comic Sans MS", 18, "bold"),
        bg="#004225",
        fg="white",
        bd=0,
        highlightthickness=0
    )
    top_label.pack(pady=10)

    form_frame = tk.Frame(add_window, bg="#004225")
    form_frame.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

    tk.Label(form_frame, text="ПІБ:", font=("Comic Sans MS", 12), bg="#004225", fg="white") \
        .grid(row=0, column=0, sticky="e", pady=5)
    full_name_entry = tk.Entry(form_frame, font=("Comic Sans MS", 12))
    full_name_entry.grid(row=0, column=1, pady=5, padx=5)

    tk.Label(form_frame, text="Телефон:", font=("Comic Sans MS", 12), bg="#004225", fg="white") \
        .grid(row=1, column=0, sticky="e", pady=5)
    phone_entry = tk.Entry(form_frame, font=("Comic Sans MS", 12))
    phone_entry.grid(row=1, column=1, pady=5, padx=5)

    tk.Label(form_frame, text="Email:", font=("Comic Sans MS", 12), bg="#004225", fg="white") \
        .grid(row=2, column=0, sticky="e", pady=5)
    email_entry = tk.Entry(form_frame, font=("Comic Sans MS", 12))
    email_entry.grid(row=2, column=1, pady=5, padx=5)

    tk.Label(form_frame, text="Категорія:", font=("Comic Sans MS", 12), bg="#004225", fg="white") \
        .grid(row=3, column=0, sticky="e", pady=5)
    categories = load_personal_categories_from_db()
    category_dict = {name: cid for (cid, name) in categories}
    category_names = list(category_dict.keys())
    category_combobox = ttk.Combobox(form_frame, values=category_names, font=("Comic Sans MS", 12))
    category_combobox.grid(row=3, column=1, pady=5, padx=5)

    tk.Label(form_frame, text="Фото (опціонально):", font=("Comic Sans MS", 12), bg="#004225", fg="white") \
        .grid(row=4, column=0, sticky="e", pady=5)
    photo_path_var = tk.StringVar()
    photo_entry = tk.Entry(form_frame, textvariable=photo_path_var, font=("Comic Sans MS", 12), width=25)
    photo_entry.grid(row=4, column=1, pady=5, padx=5, sticky="w")

    def choose_photo():
        filepath = filedialog.askopenfilename(
            title="Виберіть фото",
            filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.gif;*.bmp")]
        )
        if filepath:
            photo_path_var.set(filepath)

    browse_btn = tk.Button(
        form_frame,
        text="Оглянути...",
        command=choose_photo,
        font=("Comic Sans MS", 10),
        bg="#B8860B",
        fg="white",
        bd=0,
        highlightthickness=0
    )
    browse_btn.grid(row=4, column=2, padx=5)

    def save_person():
        fullname = full_name_entry.get().strip()
        phone = phone_entry.get().strip()
        email = email_entry.get().strip()
        selected_cat_name = category_combobox.get().strip()
        photo_path = photo_path_var.get().strip()

        if not fullname:
            messagebox.showerror("Помилка", "Поле ПІБ не може бути порожнім.")
            return
        if not selected_cat_name or selected_cat_name not in category_dict:
            messagebox.showerror("Помилка", "Будь ласка, оберіть категорію.")
            return

        cat_id = category_dict[selected_cat_name]
        binary_photo = None
        if photo_path:
            try:
                img = Image.open(photo_path)
                with io.BytesIO() as output:
                    img.save(output, format='PNG')
                    binary_photo = output.getvalue()
            except Exception as e:
                messagebox.showerror("Помилка", f"Не вдалося відкрити фото:\n{e}")
                return

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            sql = """INSERT INTO personal (full_name, phone, email, category_id, photo)
                     VALUES (%s, %s, %s, %s, %s)"""
            cursor.execute(sql, (fullname, phone, email, cat_id, binary_photo))
            conn.commit()
            cursor.close()
            conn.close()
            messagebox.showinfo("Успіх", "Нового співробітника додано!")
            add_window.destroy()
            display_categories()
        except Exception as e:
            messagebox.showerror("Помилка БД", f"Не вдалося додати співробітника:\n{e}")

    save_btn = tk.Button(
        add_window,
        text="Зберегти",
        command=save_person,
        font=("Comic Sans MS", 14),
        bg="#B8860B",
        fg="white",
        bd=0,
        highlightthickness=0
    )
    save_btn.pack(pady=10)


def show_personal_by_category(category_id, category_name):
    big_window = tk.Toplevel()
    big_window.title(f"Категорія: {category_name}")
    w, h = 450, 500
    big_window.geometry(f"{w}x{h}")
    sw = big_window.winfo_screenwidth()
    sh = big_window.winfo_screenheight()
    x = (sw // 2) - (w // 2)
    y = (sh // 2) - (h // 2)
    big_window.geometry(f"{w}x{h}+{x}+{y}")
    big_window.configure(bg="#004225")

    title_label = tk.Label(
        big_window,
        text=f"Категорія: {category_name}",
        font=("Comic Sans MS", 20, "bold"),
        bg="#004225",
        fg="white"
    )
    title_label.pack(side=tk.TOP, fill=tk.X, pady=10)

    search_frame = tk.Frame(big_window, bg="#004225")
    search_frame.pack(fill=tk.X, padx=20, pady=5)
    search_label = tk.Label(search_frame, text="Пошук:", font=("Comic Sans MS", 12), bg="#004225", fg="white")
    search_label.pack(side=tk.LEFT)
    search_entry = tk.Entry(search_frame, font=("Comic Sans MS", 12), width=30)
    search_entry.pack(side=tk.LEFT, padx=5)

    persons = load_personal_in_category(category_id)
    if not persons:
        msg_label = tk.Label(
            big_window,
            text="Немає співробітників у цій категорії.",
            font=("Comic Sans MS", 14),
            bg="#004225",
            fg="white"
        )
        msg_label.pack(expand=True)
        return

    persons.sort(key=lambda x: x[1].lower())
    original_list = persons[:]

    container_frame = tk.Frame(big_window, bg="#004225")
    container_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=10)

    columns = ("#", "ПІБ")
    tree = ttk.Treeview(container_frame, columns=columns, show="headings", height=15)
    tree.heading("#", text="#")
    tree.heading("ПІБ", text="ПІБ")
    tree.column("#", width=50, anchor="center")
    tree.column("ПІБ", anchor="w")
    tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    scrollbar = ttk.Scrollbar(container_frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side=tk.RIGHT, fill="y")

    def update_treeview(data):
        tree.delete(*tree.get_children())
        for i, (pid, full_name) in enumerate(data, start=1):
            tree.insert("", "end", iid=pid, values=(i, full_name))

    def apply_search():
        query = search_entry.get().strip().lower()
        if query:
            filtered = [person for person in original_list if query in person[1].lower()]
        else:
            filtered = original_list
        update_treeview(filtered)
    search_entry.bind("<Return>", lambda event: apply_search())

    update_treeview(original_list)

    def on_double_click(event):
        selected = tree.selection()
        if selected:
            person_id = selected[0]
            show_person_passport(person_id)

    tree.bind("<Double-1>", on_double_click)

def show_person_passport(person_id):
    passport_window = tk.Toplevel()
    passport_window.title("Паспорт співробітника")
    w, h = 600, 400
    passport_window.geometry(f"{w}x{h}")
    sw = passport_window.winfo_screenwidth()
    sh = passport_window.winfo_screenheight()
    x = (sw // 2) - (w // 2)
    y = (sh // 2) - (h // 2)
    passport_window.geometry(f"{w}x{h}+{x}+{y}")
    passport_window.configure(bg="#004225")

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT full_name, phone, email, photo FROM personal WHERE id = %s", (person_id,))
        person_data = cursor.fetchone()
        cursor.close()
        conn.close()
    except Exception as e:
        messagebox.showerror("Помилка БД", f"Не вдалося завантажити дані співробітника:\n{e}")
        passport_window.destroy()
        return

    if not person_data:
        messagebox.showerror("Помилка", "Такого співробітника не існує.")
        passport_window.destroy()
        return

    title_label = tk.Label(passport_window, text="Паспорт співробітника",
                           font=("Comic Sans MS", 18, "bold"),
                           bg="#004225", fg="white")
    title_label.pack(side=tk.TOP, fill=tk.X, pady=10)

    content_frame = tk.Frame(passport_window, bg="#004225")
    content_frame.pack(expand=True, fill=tk.BOTH)
    content_frame.grid_columnconfigure(0, weight=1)
    content_frame.grid_columnconfigure(1, weight=1)
    content_frame.grid_rowconfigure(0, weight=1)

    info_frame = tk.Frame(content_frame, bg="#004225")
    info_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
    tk.Label(info_frame, text=f"ПІБ: {person_data['full_name']}",
             font=("Comic Sans MS", 14), bg="#004225", fg="white") \
        .pack(anchor="center", pady=5)
    tk.Label(info_frame, text=f"Телефон: {person_data['phone']}",
             font=("Comic Sans MS", 14), bg="#004225", fg="white") \
        .pack(anchor="center", pady=5)
    tk.Label(info_frame, text=f"Email: {person_data['email']}",
             font=("Comic Sans MS", 14), bg="#004225", fg="white") \
        .pack(anchor="center", pady=5)

    photo_frame = tk.Frame(content_frame, bg="#004225")
    photo_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
    photo_data = person_data['photo']
    if photo_data:
        try:
            img = Image.open(io.BytesIO(photo_data))
            img.thumbnail((150, 150), Image.LANCZOS)
            photo_img = ImageTk.PhotoImage(img)
            photo_label = tk.Label(photo_frame, image=photo_img)
            photo_label.image = photo_img
            photo_label.pack(anchor="center")
        except Exception as e:
            tk.Label(photo_frame, text=f"[Фото пошкоджене]\n{e}",
                     font=("Comic Sans MS", 12), bg="#004225", fg="white") \
                .pack(anchor="center")

    button_frame = tk.Frame(passport_window, bg="#004225")
    button_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=5)

    def delete_current_person():
        confirm = messagebox.askyesno("Підтвердження", "Ви дійсно бажаєте видалити цього співробітника?")
        if confirm:
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM personal WHERE id = %s", (person_id,))
                conn.commit()
                cursor.close()
                conn.close()
                messagebox.showinfo("Успіх", "Співробітника успішно видалено.")
                passport_window.destroy()
                display_categories()
            except Exception as e:
                messagebox.showerror("Помилка БД", f"Не вдалося видалити співробітника:\n{e}")

    delete_btn = tk.Button(
        button_frame,
        text="Видалити співробітника",
        font=("Comic Sans MS", 12),
        bg="#B8860B",
        fg="white",
        command=delete_current_person
    )
    delete_btn.pack(anchor="center", pady=5)


def load_personal_categories_from_db():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, category_name FROM personal_categories ORDER BY category_name")
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        return results
    except Exception as e:
        messagebox.showerror("Помилка БД", f"Не вдалося завантажити категорії для Combobox:\n{e}")
        return []


def load_personal_categories():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, category_name FROM personal_categories ORDER BY category_name")
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        return results
    except Exception as e:
        messagebox.showerror("Помилка БД", f"Не вдалося завантажити категорії:\n{e}")
        return []


def load_personal_in_category(category_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = "SELECT id, full_name FROM personal WHERE category_id = %s"
        cursor.execute(query, (category_id,))
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        return results
    except Exception as e:
        messagebox.showerror("Помилка БД", f"Не вдалося завантажити список співробітників:\n{e}")
        return []


def display_categories():
    global personal_window, header_label, control_buttons_frame
    if not personal_window or not personal_window.winfo_exists():
        return

    for widget in personal_window.winfo_children():
        if widget not in [header_label, control_buttons_frame]:
            widget.destroy()

    header_label.config(text="Персонал")
    control_buttons_frame.pack(side=tk.BOTTOM, fill=tk.X)

    for widget in control_buttons_frame.winfo_children():
        widget.destroy()

    control_buttons_frame.columnconfigure(0, weight=1)
    control_buttons_frame.columnconfigure(1, weight=1)
    control_buttons_frame.columnconfigure(2, weight=1)

    new_person_button = tk.Button(
        control_buttons_frame,
        text="Новий співробітник",
        command=add_new_person,
        font=("Comic Sans MS", 12),
        bg="#B8860B",
        fg="white"
    )
    new_person_button.grid(row=0, column=1, pady=10)

    container_frame = tk.Frame(personal_window, bg="#004225")
    container_frame.pack(expand=True, fill=tk.BOTH)

    categories = load_personal_categories()  # Список категорій
    container_frame.grid_columnconfigure(0, weight=1)
    for index, (cat_id, category_name) in enumerate(categories):
        category_frame = tk.Frame(
            container_frame,
            bg="#004225",
            cursor="hand2",
            bd=1,
            relief=tk.SOLID
        )
        category_frame.grid(row=index, column=0, padx=5, pady=5, sticky="nsew")
        category_frame.bind(
            "<Button-1>",
            lambda e, cid=cat_id, cname=category_name: show_personal_by_category(cid, cname)
        )
        content_frame = tk.Frame(category_frame, bg="#004225")
        content_frame.pack(padx=5, pady=5)
        category_label = tk.Label(
            content_frame,
            text=category_name,
            bg="#004225",
            fg="white",
            font=("Comic Sans MS", 16, "bold")
        )
        category_label.pack(side=tk.LEFT, padx=5)
        category_label.bind(
            "<Button-1>",
            lambda e, cid=cat_id, cname=category_name: show_personal_by_category(cid, cname)
        )

def create_personal(parent_window):
    global personal_window, header_label, control_buttons_frame
    if personal_window is not None and personal_window.winfo_exists():
        personal_window.lift()
        return

    personal_window = create_new_window(parent_window, "Персонал", "Персонал", show_header=False)
    width = 500
    height = 400
    personal_window.geometry(f'{width}x{height}')
    screen_width = personal_window.winfo_screenwidth()
    screen_height = personal_window.winfo_screenheight()
    x = (screen_width // 2) - (width // 2)
    y = (screen_height // 2) - (height // 2)
    personal_window.geometry(f'{width}x{height}+{x}+{y}')

    header_label = tk.Label(personal_window, text="Персонал", font=("Comic Sans MS", 30),
                            bg="#004225", fg="white")
    header_label.pack(side=tk.TOP, pady=10, fill=tk.X)

    control_buttons_frame = tk.Frame(personal_window, bg="#004225")
    control_buttons_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)

    display_categories()

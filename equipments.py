import tkinter as tk
from tkinter import ttk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
from new_window import create_new_window
import mysql.connector
import io
import locale
import functools

equipment_window = None

def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='TrueCatering',
        password='andriitruba',
        database='TrueCatering'
    )

def load_categories_from_db():
    connection = get_db_connection()
    cursor = connection.cursor()
    query = "SELECT name, photo FROM category"
    cursor.execute(query)
    categories = cursor.fetchall()
    cursor.close()
    connection.close()
    return categories

def get_equipment_by_category(category):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    query = """
        SELECT id, name, price, rental_price, loss_or_damage, quantity_in_stock, photo FROM equipment
        WHERE category_id IN (SELECT id FROM category WHERE name = %s)
    """
    cursor.execute(query, (category,))
    equipment_list = cursor.fetchall()
    cursor.close()
    connection.close()
    return equipment_list

def create_entry_with_copy_paste(master, **kwargs):
    entry = tk.Entry(master, **kwargs)
    entry.bind("<Control-c>", lambda event: entry.event_generate("<<Copy>>"))
    entry.bind("<Control-v>", lambda event: entry.event_generate("<<Paste>>"))
    entry.bind("<Control-x>", lambda event: entry.event_generate("<<Cut>>"))
    return entry

def create_equipment(parent_window):
    global equipment_window, header_label, control_buttons_frame

    if equipment_window is not None and equipment_window.winfo_exists():
        equipment_window.lift()
        return

    equipment_window = create_new_window(parent_window, "Список обладнання", "Список обладнання", show_header=False)
    width = 1400
    height = 700
    equipment_window.geometry(f'{width}x{height}')

    screen_width = equipment_window.winfo_screenwidth()
    screen_height = equipment_window.winfo_screenheight()

    x = (screen_width // 2) - (width // 2)
    y = (screen_height // 2) - (height // 2)

    equipment_window.geometry(f'{width}x{height}+{x}+{y}')
    header_label = tk.Label(equipment_window, text="Список обладнання", font=("Comic Sans MS", 30), bg="#004225", fg="white")
    header_label.pack(side=tk.TOP, pady=10)

    control_buttons_frame = tk.Frame(equipment_window, bg="#004225")
    control_buttons_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)

    def add_new_category():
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
            insert_query = "INSERT INTO category (name, photo) VALUES (%s, %s)"
            cursor.execute(insert_query, (name, binary_photo))
            connection.commit()
            cursor.close()
            connection.close()

            add_window.destroy()
            display_categories()

        def choose_image():
            file_path = filedialog.askopenfilename(title="Виберіть зображення",
                                                   filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.gif")])
            if file_path:
                image_path_entry.delete(0, tk.END)
                image_path_entry.insert(0, file_path)

        add_window = tk.Toplevel(equipment_window)
        add_window.title("Додати категорію")
        add_window.configure(bg="#004225")

        window_width = 500
        window_height = 300
        screen_width = add_window.winfo_screenwidth()
        screen_height = add_window.winfo_screenheight()
        x = (screen_width // 2) - (window_width // 2)
        y = (screen_height // 2) - (window_height // 2)
        add_window.geometry(f'{window_width}x{window_height}+{x}+{y}')

        tk.Label(add_window, text="Назва категорії:", bg="#004225", fg="white", font=("Comic Sans MS", 14)).pack(pady=5)
        name_entry = create_entry_with_copy_paste(add_window, font=("Comic Sans MS", 14))
        name_entry.pack(pady=5)

        tk.Label(add_window, text="Шлях до зображення:", bg="#004225", fg="white", font=("Comic Sans MS", 14)).pack(pady=5)
        image_frame = tk.Frame(add_window, bg="#004225")
        image_frame.pack(pady=5)

        image_path_entry = create_entry_with_copy_paste(image_frame, font=("Comic Sans MS", 14), width=30)
        image_path_entry.pack(side=tk.LEFT, padx=5)

        browse_button = tk.Button(image_frame, text="Обрати...", command=choose_image,
                                  font=("Comic Sans MS", 12), bg="#005f33", fg="white")
        browse_button.pack(side=tk.LEFT, padx=5)

        save_button = tk.Button(add_window, text="Зберегти", command=save_category,
                                font=("Comic Sans MS", 14), bg="#005f33", fg="white")
        save_button.pack(pady=10)

    def delete_category():
        def perform_deletion():
            selected_index = category_listbox.curselection()
            if not selected_index:
                messagebox.showerror("Помилка", "Будь ласка, виберіть категорію для видалення.")
                return

            selected_category = category_listbox.get(selected_index)

            connection = get_db_connection()
            cursor = connection.cursor()
            try:
                delete_query = "DELETE FROM category WHERE name = %s"
                cursor.execute(delete_query, (selected_category,))
                connection.commit()
                if cursor.rowcount > 0:
                    messagebox.showinfo("Успіх", f"Категорія '{selected_category}' успішно видалена.")
                    deletion_window.destroy()
                    display_categories()
                else:
                    messagebox.showerror("Помилка", f"Не вдалося видалити категорію '{selected_category}'.")
            finally:
                cursor.close()
                connection.close()

        deletion_window = tk.Toplevel(equipment_window)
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
        categories = load_categories_from_db()
        for category in categories:
            category_listbox.insert(tk.END, category[0])
        category_listbox.pack(pady=10)

        delete_button = tk.Button(deletion_window, text="Видалити", command=perform_deletion,
                                  font=("Comic Sans MS", 14), bg="#8B0000", fg="white")
        delete_button.pack(pady=10)

    def add_new_equipment():
        equipment_add_window = tk.Toplevel()
        equipment_add_window.title("Додати нове обладнання")
        equipment_add_window.geometry("400x600")

        screen_width = equipment_add_window.winfo_screenwidth()
        screen_height = equipment_add_window.winfo_screenheight()
        x = (screen_width // 2) - 200
        y = (screen_height // 2) - 300
        equipment_add_window.geometry(f'+{x}+{y}')

        def load_category_names():
            connection = get_db_connection()
            cursor = connection.cursor()
            cursor.execute("SELECT id, name FROM category")
            categories = cursor.fetchall()
            cursor.close()
            connection.close()
            return categories

        category_names = load_category_names()
        category_dict = {name: id for id, name in category_names}

        def save_equipment():
            name = name_entry.get().strip()
            price = price_entry.get().strip()
            rental_price = rental_price_entry.get().strip()
            loss_or_damage = loss_or_damage_entry.get().strip()
            quantity_in_stock = quantity_in_stock_entry.get().strip()
            image_path = image_path_entry.get().strip()
            selected_category_name = category_combobox.get()
            category_id = category_dict.get(selected_category_name)

            if not (name and price and rental_price and loss_or_damage and quantity_in_stock and image_path and category_id):
                messagebox.showerror("Помилка", "Всі поля мають бути заповнені!")
                return

            try:
                img = Image.open(image_path)
                width, height = img.size
                min_dimension = min(width, height)
                left = (width - min_dimension) / 2
                top = (height - min_dimension) / 2
                right = (width + min_dimension) / 2
                bottom = (height + min_dimension) / 2
                img = img.crop((left, top, right, bottom))
                desired_size = 100
                img = img.resize((desired_size, desired_size), Image.LANCZOS)
                with io.BytesIO() as output:
                    img.save(output, format='PNG')
                    binary_photo = output.getvalue()
            except Exception as e:
                messagebox.showerror("Помилка", f"Помилка завантаження фото: {e}")
                return

            try:
                connection = get_db_connection()
                cursor = connection.cursor()
                insert_query = """INSERT INTO equipment (photo, name, price, rental_price, loss_or_damage, 
                                quantity_in_stock, category_id) VALUES (%s, %s, %s, %s, %s, %s, %s)"""
                cursor.execute(insert_query, (binary_photo, name, price, rental_price, loss_or_damage,
                                              quantity_in_stock, category_id))
                connection.commit()
                messagebox.showinfo("Успіх", "Обладнання успішно додане!")
                equipment_add_window.destroy()
                display_categories()
            except Exception as e:
                messagebox.showerror("Помилка", f"Помилка збереження даних: {e}")
            finally:
                cursor.close()
                connection.close()

        tk.Label(equipment_add_window, text="Категорія:", bg="#f0f0f0", font=("Helvetica", 12)).pack(pady=(10, 0))
        category_combobox = ttk.Combobox(equipment_add_window, values=[name for id, name in category_names],
                                         font=("Helvetica", 12))
        category_combobox.pack(pady=(0, 20))

        tk.Label(equipment_add_window, text="Назва:", bg="#f0f0f0", font=("Helvetica", 12)).pack(pady=(20, 0))
        name_entry = create_entry_with_copy_paste(equipment_add_window, font=("Helvetica", 12), bd=1, relief=tk.FLAT)
        name_entry.pack(pady=(0, 20))

        tk.Label(equipment_add_window, text="Ціна:", bg="#f0f0f0", font=("Helvetica", 12)).pack(pady=(0, 0))
        price_entry = create_entry_with_copy_paste(equipment_add_window, font=("Helvetica", 12), bd=1, relief=tk.FLAT)
        price_entry.pack(pady=(0, 20))

        tk.Label(equipment_add_window, text="Ціна оренди:", bg="#f0f0f0", font=("Helvetica", 12)).pack(pady=(0, 0))
        rental_price_entry = create_entry_with_copy_paste(equipment_add_window, font=("Helvetica", 12), bd=1, relief=tk.FLAT)
        rental_price_entry.pack(pady=(0, 20))

        tk.Label(equipment_add_window, text="Втрата/бій:", bg="#f0f0f0", font=("Helvetica", 12)).pack(pady=(0, 0))
        loss_or_damage_entry = create_entry_with_copy_paste(equipment_add_window, font=("Helvetica", 12), bd=1, relief=tk.FLAT)
        loss_or_damage_entry.pack(pady=(0, 20))

        tk.Label(equipment_add_window, text="Кількість на складі:", bg="#f0f0f0", font=("Helvetica", 12)).pack(pady=(0, 0))
        quantity_in_stock_entry = create_entry_with_copy_paste(equipment_add_window, font=("Helvetica", 12), bd=1, relief=tk.FLAT)
        quantity_in_stock_entry.pack(pady=(0, 20))

        tk.Label(equipment_add_window, text="Шлях до фото:", bg="#f0f0f0", font=("Helvetica", 12)).pack(pady=(0, 0))
        image_path_entry = create_entry_with_copy_paste(equipment_add_window, font=("Helvetica", 12), bd=1, relief=tk.FLAT)
        image_path_entry.pack(pady=(0, 10))

        tk.Button(equipment_add_window, text="Обрати фото...", command=lambda: choose_image(image_path_entry),
                  font=("Helvetica", 12), bg="#005f33", fg="white").pack(pady=10)

        tk.Button(equipment_add_window, text="Зберегти", command=save_equipment, bg="#4CAF50", fg="white",
                  font=("Helvetica", 12), relief=tk.FLAT).pack(pady=20)

        def choose_image(entry_widget):
            file_path = filedialog.askopenfilename(title="Виберіть зображення",
                                                   filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.gif")])
            if file_path:
                entry_widget.delete(0, tk.END)
                entry_widget.insert(0, file_path)

    def display_categories():
        global control_buttons_frame

        if not equipment_window.winfo_exists():
            return

        for widget in equipment_window.winfo_children():
            if widget not in [header_label, control_buttons_frame]:
                widget.destroy()
        header_label.config(text="Список обладнання")

        control_buttons_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)

        for widget in control_buttons_frame.winfo_children():
            widget.destroy()

        new_equipment_button = tk.Button(control_buttons_frame, text="Нове обладнання",
                                         command=add_new_equipment,
                                         font=("Comic Sans MS", 12), bg="#B8860B", fg="white")
        new_equipment_button.pack(side=tk.LEFT, padx=10)

        right_buttons_frame = tk.Frame(control_buttons_frame, bg="#004225")
        right_buttons_frame.pack(side=tk.RIGHT)

        add_category_button = tk.Button(right_buttons_frame, text="Додати категорію", command=add_new_category,
                                        font=("Comic Sans MS", 12), bg="#005f33", fg="white")
        add_category_button.pack(side=tk.LEFT, padx=10)

        delete_category_button = tk.Button(right_buttons_frame, text="Видалити категорію", command=delete_category,
                                           font=("Comic Sans MS", 12), bg="#8B0000", fg="white")
        delete_category_button.pack(side=tk.LEFT, padx=10)

        categories_frame = tk.Frame(equipment_window, bg="#004225")
        categories_frame.pack(expand=True, fill=tk.BOTH, pady=20)

        categories = load_categories_from_db()
        icons = {}
        for category_name, photo_data in categories:
            try:
                image = Image.open(io.BytesIO(photo_data)).resize((70, 70), Image.LANCZOS)
                icons[category_name] = ImageTk.PhotoImage(image)
            except Exception as e:
                print(f"Error loading image for {category_name}: {e}")
                icons[category_name] = None

        columns = 4
        for index, (category_name, _) in enumerate(categories):
            row = index // columns
            col = index % columns
            category_frame = tk.Frame(categories_frame, bg="#004225", cursor="hand2")
            category_frame.grid(row=row, column=col, padx=20, pady=10, sticky="nsew")
            category_frame.bind("<Button-1>",
                                lambda e, cat=category_name: show_equipment_by_category(cat))

            content_frame = tk.Frame(category_frame, bg="#004225")
            content_frame.pack(fill=tk.BOTH, expand=True)

            if icons[category_name]:
                icon_label = tk.Label(content_frame, image=icons[category_name], bg="#004225")
                icon_label.pack(side=tk.LEFT)
                icon_label.image = icons[category_name]

            category_label = tk.Label(content_frame, text=category_name, bg="#004225", fg="white",
                                      font=("Comic Sans MS", 16, "bold"))
            category_label.pack(side=tk.LEFT, padx=10)
            category_label.bind("<Button-1>",
                                lambda e, cat=category_name: show_equipment_by_category(cat))

        for col in range(columns):
            categories_frame.grid_columnconfigure(col, weight=1)

    try:
        locale.setlocale(locale.LC_ALL, 'uk_UA.UTF-8')
    except:
        print("Попередження: Не вдалося встановити локаль uk_UA.UTF-8. Використовуємо стандартне сортування.")

    def show_equipment_by_category(category):
        global control_buttons_frame, equipment_window, header_label
        if control_buttons_frame and control_buttons_frame.winfo_exists():
            control_buttons_frame.pack_forget()
        for widget in equipment_window.winfo_children():
            if widget not in [header_label, control_buttons_frame]:
                widget.destroy()
        header_label.config(text=category)

        content_frame = tk.Frame(equipment_window, bg="#004225")
        content_frame.pack(expand=True, fill=tk.BOTH)
        content_frame.columnconfigure(0, weight=1)
        content_frame.rowconfigure(0, weight=0)
        content_frame.rowconfigure(1, weight=1)
        content_frame.rowconfigure(2, weight=0)

        top_buttons_frame = tk.Frame(content_frame, bg="#004225")
        top_buttons_frame.grid(row=0, column=0, sticky="ew")
        search_label = tk.Label(top_buttons_frame, text="Пошук:", font=("Comic Sans MS", 12),
                                bg="#004225", fg="white")
        search_label.pack(side=tk.LEFT, padx=(10, 5))
        search_entry = create_entry_with_copy_paste(top_buttons_frame, font=("Comic Sans MS", 12), width=20)
        search_entry.pack(side=tk.LEFT, padx=(0, 10))
        sort_order = tk.StringVar(value='asc')
        sort_button = tk.Button(top_buttons_frame, text="Сортувати від А до Я", font=("Comic Sans MS", 12),
                                bg="#B8860B", fg="white",
                                command=lambda: toggle_sort_order())
        sort_button.pack(side=tk.RIGHT, padx=10, pady=10)

        equipment_frame = tk.Frame(content_frame, bg="#191e26")
        equipment_frame.grid(row=1, column=0, sticky="nsew")
        buttons_frame = tk.Frame(content_frame, bg="#004225")
        buttons_frame.grid(row=2, column=0, sticky="ew")
        buttons_frame.columnconfigure(0, weight=1)
        back_button = tk.Button(buttons_frame, text="Назад", command=display_categories,
                                font=("Comic Sans MS", 12), bg="#005f33", fg="white")
        back_button.pack(side=tk.LEFT, padx=10, pady=10)
        delete_button = tk.Button(buttons_frame, text="Вилучити", command=lambda: delete_equipment(),
                                  font=("Comic Sans MS", 12), bg="#8B0000", fg="white")
        delete_button.pack(side=tk.RIGHT, padx=10, pady=10)

        columns = ("name", "price", "rental_price", "loss_or_damage", "quantity_in_stock")
        tree = ttk.Treeview(equipment_frame, columns=columns, show="tree headings", height=20)
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview.Heading", font=("Helvetica", 14, "bold"),
                        background="#005f33", foreground="white")
        style.configure("Treeview", font=("Helvetica", 12), foreground="black", rowheight=100)
        style.map('Treeview', background=[('selected', '#4CAF50')])
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree.heading("#0", text="Фото", anchor='center')
        tree.column("#0", anchor='center', width=130, stretch=tk.NO)
        tree.heading("name", text="Назва", anchor='center')
        tree.heading("price", text="Ціна", anchor='center')
        tree.heading("rental_price", text="Ціна оренди", anchor='center')
        tree.heading("loss_or_damage", text="Втрата/бій", anchor='center')
        tree.heading("quantity_in_stock", text="Кількість на складі", anchor='center')
        tree.column("name", anchor='center', width=400)
        tree.column("price", anchor='center', width=80)
        tree.column("rental_price", anchor='center', width=80)
        tree.column("loss_or_damage", anchor='center', width=80)
        tree.column("quantity_in_stock", anchor='center', width=80)
        scrollbar = ttk.Scrollbar(equipment_frame, orient=tk.VERTICAL, command=tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        tree.configure(yscrollcommand=scrollbar.set)

        equipment_list = get_equipment_by_category(category)
        original_equipment_list = equipment_list[:]
        image_list = []

        def update_treeview():
            tree.delete(*tree.get_children())
            image_list.clear()
            for item in equipment_list:
                if item['photo']:
                    img = Image.open(io.BytesIO(item['photo']))
                    img = img.resize((90, 90), Image.LANCZOS)
                    img_with_bg = Image.new('RGBA', (100, 100), (255, 255, 255, 0))
                    img_with_bg.paste(img, ((100 - 90) // 2, (100 - 90) // 2))
                    photo = ImageTk.PhotoImage(img_with_bg)
                    image_list.append(photo)
                    item_id = item['id']
                    tree.insert("", "end", iid=item_id, image=photo,
                                values=(item['name'], item['price'], item['rental_price'],
                                        item['loss_or_damage'], item['quantity_in_stock']))
                else:
                    item_id = item['id']
                    tree.insert("", "end", iid=item_id,
                                values=(item['name'], item['price'], item['rental_price'],
                                        item['loss_or_damage'], item['quantity_in_stock']))
            tree.image_list = image_list

        def apply_filters():
            query = search_entry.get().strip().lower()
            if query:
                filtered = [item for item in original_equipment_list if query in item['name'].lower()]
            else:
                filtered = original_equipment_list[:]
            def cmp_func(a, b):
                return locale.strcoll(a['name'].lower(), b['name'].lower())
            cmp_key = functools.cmp_to_key(cmp_func)
            filtered.sort(key=cmp_key, reverse=(sort_order.get() != 'asc'))
            nonlocal equipment_list
            equipment_list = filtered
            update_treeview()

        def toggle_sort_order():
            if sort_order.get() == 'asc':
                sort_order.set('desc')
                sort_button.config(text="Сортувати від Я до А")
            else:
                sort_order.set('asc')
                sort_button.config(text="Сортувати від А до Я")
            apply_filters()

        search_entry.bind("<Return>", lambda event: apply_filters())
        tree.bind("<Double-1>", lambda event: on_double_click())

        def on_double_click():
            selected_item = tree.selection()
            if not selected_item:
                return
            item_id = selected_item[0]
            edit_equipment(item_id)

        def delete_equipment():
            selected_item = tree.selection()
            if not selected_item:
                messagebox.showwarning("Увага", "Будь ласка, виберіть обладнання для видалення.")
                return
            item_id = selected_item[0]
            confirm = messagebox.askyesno("Підтвердження", "Ви впевнені, що хочете видалити вибране обладнання?")
            if confirm:
                try:
                    connection = get_db_connection()
                    cursor = connection.cursor()
                    delete_query = "DELETE FROM equipment WHERE id = %s"
                    cursor.execute(delete_query, (item_id,))
                    connection.commit()
                    cursor.close()
                    connection.close()
                    tree.delete(item_id)
                    messagebox.showinfo("Успіх", "Обладнання успішно видалено.")
                except Exception as e:
                    messagebox.showerror("Помилка", f"Не вдалося видалити обладнання: {e}")

        def edit_equipment(item_id):
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM equipment WHERE id = %s", (item_id,))
            equip = cursor.fetchone()
            cursor.close()
            connection.close()
            if not equip:
                messagebox.showerror("Помилка", "Не вдалося знайти вибране обладнання.")
                return
            edit_window = tk.Toplevel()
            edit_window.title("Редагувати обладнання")
            edit_window.geometry("400x600")
            edit_window.transient(equipment_window)
            sw = edit_window.winfo_screenwidth()
            sh = edit_window.winfo_screenheight()
            x = (sw // 2) - 200
            y = (sh // 2) - 300
            edit_window.geometry(f'+{x}+{y}')

            def save_changes():
                new_name = name_entry.get().strip()
                new_price = price_entry.get().strip()
                new_rental_price = rental_price_entry.get().strip()
                new_loss_or_damage = loss_or_damage_entry.get().strip()
                new_quantity_in_stock = quantity_in_stock_entry.get().strip()
                image_path = image_path_entry.get().strip()
                if not (new_name and new_price and new_rental_price and new_loss_or_damage and new_quantity_in_stock):
                    messagebox.showerror("Помилка", "Всі поля мають бути заповнені!")
                    return
                if image_path:
                    try:
                        img = Image.open(image_path)
                        width, height = img.size
                        min_dimension = min(width, height)
                        left = (width - min_dimension) / 2
                        top = (height - min_dimension) / 2
                        right = (width + min_dimension) / 2
                        bottom = (height + min_dimension) / 2
                        img = img.crop((left, top, right, bottom))
                        img = img.resize((100, 100), Image.LANCZOS)
                        with io.BytesIO() as output:
                            img.save(output, format='PNG')
                            binary_photo = output.getvalue()
                    except Exception as e:
                        messagebox.showerror("Помилка", f"Помилка завантаження фото: {e}")
                        return
                else:
                    binary_photo = equip['photo']
                try:
                    connection = get_db_connection()
                    cursor = connection.cursor()
                    update_query = """UPDATE equipment SET name=%s, price=%s, rental_price=%s, loss_or_damage=%s,
                                      quantity_in_stock=%s, photo=%s WHERE id=%s"""
                    cursor.execute(update_query, (new_name, new_price, new_rental_price, new_loss_or_damage,
                                                  new_quantity_in_stock, binary_photo, item_id))
                    connection.commit()
                    cursor.close()
                    connection.close()
                    messagebox.showinfo("Успіх", "Обладнання успішно оновлено.")
                    edit_window.destroy()
                    show_equipment_by_category(category)
                except Exception as e:
                    messagebox.showerror("Помилка", f"Помилка збереження даних: {e}")

            tk.Label(edit_window, text="Назва:", font=("Helvetica", 12)).pack(pady=(20, 0))
            name_entry = create_entry_with_copy_paste(edit_window, font=("Helvetica", 12))
            name_entry.pack(pady=(0, 10))
            name_entry.insert(0, equip['name'])
            tk.Label(edit_window, text="Ціна:", font=("Helvetica", 12)).pack(pady=(0, 0))
            price_entry = create_entry_with_copy_paste(edit_window, font=("Helvetica", 12))
            price_entry.pack(pady=(0, 10))
            price_entry.insert(0, equip['price'])
            tk.Label(edit_window, text="Ціна оренди:", font=("Helvetica", 12)).pack(pady=(0, 0))
            rental_price_entry = create_entry_with_copy_paste(edit_window, font=("Helvetica", 12))
            rental_price_entry.pack(pady=(0, 10))
            rental_price_entry.insert(0, equip['rental_price'])
            tk.Label(edit_window, text="Втрата/бій:", font=("Helvetica", 12)).pack(pady=(0, 0))
            loss_or_damage_entry = create_entry_with_copy_paste(edit_window, font=("Helvetica", 12))
            loss_or_damage_entry.pack(pady=(0, 10))
            loss_or_damage_entry.insert(0, equip['loss_or_damage'])
            tk.Label(edit_window, text="Кількість на складі:", font=("Helvetica", 12)).pack(pady=(0, 0))
            quantity_in_stock_entry = create_entry_with_copy_paste(edit_window, font=("Helvetica", 12))
            quantity_in_stock_entry.pack(pady=(0, 10))
            quantity_in_stock_entry.insert(0, equip['quantity_in_stock'])
            tk.Label(edit_window, text="Шлях до нового фото (опціонально):", font=("Helvetica", 12)).pack(pady=(0, 0))
            image_path_entry = create_entry_with_copy_paste(edit_window, font=("Helvetica", 12))
            image_path_entry.pack(pady=(0, 10))
            tk.Button(edit_window, text="Обрати фото...", command=lambda: choose_image(image_path_entry),
                      font=("Helvetica", 12), bg="#005f33", fg="white").pack(pady=10)
            tk.Button(edit_window, text="Зберегти зміни", command=save_changes,
                      bg="#4CAF50", fg="white", font=("Helvetica", 12)).pack(pady=20)

            def choose_image(entry_widget):
                file_path = filedialog.askopenfilename(title="Виберіть зображення",
                                                       filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.gif")])
                if file_path:
                    entry_widget.delete(0, tk.END)
                    entry_widget.insert(0, file_path)

        apply_filters()

    display_categories()

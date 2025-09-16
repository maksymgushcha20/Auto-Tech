import tkinter as tk
from tkinter import ttk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
from new_window import create_new_window
import mysql.connector
import io
import locale
import functools

ingredients_window = None
ingredient_images = {}

def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='TrueCatering',
        password='andriitruba',
        database='TrueCatering'
    )

def load_ingredient_categories():
    connection = get_db_connection()
    cursor = connection.cursor()
    query = "SELECT name, photo FROM ingredient_categories"
    cursor.execute(query)
    categories = cursor.fetchall()
    cursor.close()
    connection.close()
    return categories

def get_ingredients_by_category(category):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    query = """
        SELECT ingredients.id, ingredients.name, ingredients.price_per_kg, ingredients.photo
        FROM ingredients
        JOIN ingredient_categories ON ingredients.category_id = ingredient_categories.id
        WHERE ingredient_categories.name = %s
    """
    cursor.execute(query, (category,))
    ingredient_list = cursor.fetchall()
    cursor.close()
    connection.close()
    return ingredient_list

def create_entry_with_copy_paste(master, **kwargs):
    entry = tk.Entry(master, **kwargs)
    entry.bind("<Control-KeyPress>", on_ctrl_key, add="+")
    return entry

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

def create_list_ingredients(parent_window):
    global ingredients_window, header_label, control_buttons_frame

    if ingredients_window is not None and ingredients_window.winfo_exists():
        ingredients_window.lift()
        return

    ingredients_window = create_new_window(parent_window, "Список інгредієнтів", "Список інгредієнтів", show_header=False)
    width = 1000
    height = 650
    ingredients_window.geometry(f'{width}x{height}')

    screen_width = ingredients_window.winfo_screenwidth()
    screen_height = ingredients_window.winfo_screenheight()

    x = (screen_width // 2) - (width // 2)
    y = (screen_height // 2) - (height // 2)

    ingredients_window.geometry(f'{width}x{height}+{x}+{y}')
    header_label = tk.Label(ingredients_window, text="Інгредієнти", font=("Comic Sans MS", 30), bg="#004225", fg="white")
    header_label.pack(side=tk.TOP, pady=10)

    control_buttons_frame = tk.Frame(ingredients_window, bg="#004225")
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
            insert_query = "INSERT INTO ingredient_categories (name, photo) VALUES (%s, %s)"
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

        add_window = tk.Toplevel(ingredients_window)
        add_window.title("Додати категорію")
        add_window.configure(bg="#004225")

        window_width = 500
        window_height = 300
        sw = add_window.winfo_screenwidth()
        sh = add_window.winfo_screenheight()
        x = (sw // 2) - (window_width // 2)
        y = (sh // 2) - (window_height // 2)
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
                delete_query = "DELETE FROM ingredient_categories WHERE name = %s"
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

        deletion_window = tk.Toplevel(ingredients_window)
        deletion_window.title("Видалити категорію")
        deletion_window.configure(bg="#004225")

        window_width = 400
        window_height = 400
        sw = deletion_window.winfo_screenwidth()
        sh = deletion_window.winfo_screenheight()
        x = (sw // 2) - (window_width // 2)
        y = (sh // 2) - (window_height // 2)
        deletion_window.geometry(f'{window_width}x{window_height}+{x}+{y}')

        tk.Label(deletion_window, text="Виберіть категорію для видалення:", bg="#004225", fg="white",
                 font=("Comic Sans MS", 14)).pack(pady=10)

        category_listbox = tk.Listbox(deletion_window, font=("Comic Sans MS", 12))
        categories = load_ingredient_categories()
        for category in categories:
            category_listbox.insert(tk.END, category[0])
        category_listbox.pack(pady=10)

        delete_button = tk.Button(deletion_window, text="Видалити", command=perform_deletion,
                                  font=("Comic Sans MS", 14), bg="#8B0000", fg="white")
        delete_button.pack(pady=10)

    def add_new_ingredient():
        ingredient_window = tk.Toplevel()
        ingredient_window.title("Додати новий інгредієнт")
        ingredient_window.geometry("400x450")

        sw = ingredient_window.winfo_screenwidth()
        sh = ingredient_window.winfo_screenheight()
        x = (sw // 2) - 200
        y = (sh // 2) - 300
        ingredient_window.geometry(f'+{x}+{y}')

        def load_category_names():
            connection = get_db_connection()
            cursor = connection.cursor()
            cursor.execute("SELECT id, name FROM ingredient_categories")
            categories = cursor.fetchall()
            cursor.close()
            connection.close()
            return categories

        category_names = load_category_names()
        category_dict = {name: id for id, name in category_names}

        def save_ingredient():
            name = name_entry.get().strip()
            price_per_kg = price_entry.get().strip()
            image_path = image_path_entry.get().strip()
            selected_category_name = category_combobox.get()
            category_id = category_dict.get(selected_category_name)

            if not (name and price_per_kg and image_path and category_id):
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
                insert_query = """INSERT INTO ingredients (photo, name, price_per_kg, category_id) VALUES (%s, %s, %s, %s)"""
                cursor.execute(insert_query, (binary_photo, name, price_per_kg, category_id))
                connection.commit()
                messagebox.showinfo("Успіх", "Інгредієнт успішно додано!")
                ingredient_window.destroy()
                show_ingredients_by_category(selected_category_name)
            except Exception as e:
                messagebox.showerror("Помилка", f"Помилка збереження даних: {e}")
            finally:
                cursor.close()
                connection.close()

        tk.Label(ingredient_window, text="Категорія:", bg="#f0f0f0", font=("Helvetica", 12)).pack(pady=(10, 0))
        category_combobox = ttk.Combobox(ingredient_window, values=[name for id, name in category_names],
                                         font=("Helvetica", 12))
        category_combobox.pack(pady=(0, 20))

        tk.Label(ingredient_window, text="Назва:", bg="#f0f0f0", font=("Helvetica", 12)).pack(pady=(20, 0))
        name_entry = create_entry_with_copy_paste(ingredient_window, font=("Helvetica", 12), bd=1, relief=tk.FLAT)
        name_entry.pack(pady=(0, 20))

        tk.Label(ingredient_window, text="Ціна за кг:", bg="#f0f0f0", font=("Helvetica", 12)).pack(pady=(0, 0))
        price_entry = create_entry_with_copy_paste(ingredient_window, font=("Helvetica", 12), bd=1, relief=tk.FLAT)
        price_entry.pack(pady=(0, 20))

        tk.Label(ingredient_window, text="Шлях до фото:", bg="#f0f0f0", font=("Helvetica", 12)).pack(pady=(0, 0))
        image_path_entry = create_entry_with_copy_paste(ingredient_window, font=("Helvetica", 12), bd=1, relief=tk.FLAT)
        image_path_entry.pack(pady=(0, 10))

        tk.Button(ingredient_window, text="Обрати фото...", command=lambda: choose_image(image_path_entry),
                  font=("Helvetica", 12), bg="#005f33", fg="white").pack(pady=10)

        tk.Button(ingredient_window, text="Зберегти", command=save_ingredient, bg="#4CAF50", fg="white",
                  font=("Helvetica", 12), relief=tk.FLAT).pack(pady=20)

        def choose_image(entry_widget):
            file_path = filedialog.askopenfilename(title="Виберіть зображення",
                                                   filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.gif")])
            if file_path:
                entry_widget.delete(0, tk.END)
                entry_widget.insert(0, file_path)

    def display_categories():
        global control_buttons_frame

        if not ingredients_window.winfo_exists():
            return

        for widget in ingredients_window.winfo_children():
            if widget not in [header_label, control_buttons_frame]:
                widget.destroy()

        header_label.config(text="Інгредієнти")
        control_buttons_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)

        for widget in control_buttons_frame.winfo_children():
            widget.destroy()

        new_ingredient_button = tk.Button(
            control_buttons_frame,
            text="Новий інгредієнт",
            command=add_new_ingredient,
            font=("Comic Sans MS", 12),
            bg="#B8860B",
            fg="white"
        )
        new_ingredient_button.pack(side=tk.LEFT, padx=10)

        right_buttons_frame = tk.Frame(control_buttons_frame, bg="#004225")
        right_buttons_frame.pack(side=tk.RIGHT)

        add_category_button = tk.Button(
            right_buttons_frame,
            text="Додати категорію",
            command=add_new_category,
            font=("Comic Sans MS", 12),
            bg="#005f33",
            fg="white"
        )
        add_category_button.pack(side=tk.LEFT, padx=10)

        delete_category_button = tk.Button(
            right_buttons_frame,
            text="Видалити категорію",
            command=delete_category,
            font=("Comic Sans MS", 12),
            bg="#8B0000",
            fg="white"
        )
        delete_category_button.pack(side=tk.LEFT, padx=10)

        container_frame = tk.Frame(ingredients_window, bg="#004225")
        container_frame.pack(expand=True, fill=tk.BOTH)

        categories = load_ingredient_categories()
        icons = {}
        for category_name, photo_data in categories:
            try:
                img = Image.open(io.BytesIO(photo_data))
                img.thumbnail((70, 70), Image.LANCZOS)
                base_img = Image.new('RGBA', (70, 70), (255, 255, 255, 0))
                new_w, new_h = img.size
                left = (70 - new_w) // 2
                top = (70 - new_h) // 2
                base_img.paste(img, (left, top), mask=img if img.mode == 'RGBA' else None)
                icons[category_name] = ImageTk.PhotoImage(base_img)
            except:
                icons[category_name] = None

        for col in range(3):
            container_frame.grid_columnconfigure(col, weight=1, uniform="cols")

        columns = 3
        rows = (len(categories) + columns - 1) // columns

        for index, (category_name, _) in enumerate(categories):
            row = index // 3
            col = index % 3

            category_frame = tk.Frame(
                container_frame,
                bg="#004225",
                cursor="hand2",
                bd=1,
                relief=tk.SOLID
            )
            category_frame.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")
            category_frame.bind("<Button-1>", lambda e, cat=category_name: show_ingredients_by_category(cat))

            content_frame = tk.Frame(category_frame, bg="#004225")
            content_frame.pack(padx=5, pady=5)

            if icons[category_name]:
                icon_label = tk.Label(content_frame, image=icons[category_name], bg="#004225")
                icon_label.pack(side=tk.LEFT, padx=5)
                icon_label.image = icons[category_name]

            category_label = tk.Label(
                content_frame,
                text=category_name,
                bg="#004225",
                fg="white",
                font=("Comic Sans MS", 16, "bold")
            )
            category_label.pack(side=tk.LEFT, padx=5)
            category_label.bind("<Button-1>", lambda e, cat=category_name: show_ingredients_by_category(cat))

    try:
        locale.setlocale(locale.LC_ALL, 'uk_UA.UTF-8')
    except:
        print("Попередження: Не вдалося встановити локаль uk_UA.UTF-8. Використовуємо стандартне сортування.")

    def show_ingredients_by_category(category):
        global control_buttons_frame

        if control_buttons_frame and control_buttons_frame.winfo_exists():
            control_buttons_frame.pack_forget()

        for widget in ingredients_window.winfo_children():
            if widget not in [header_label, control_buttons_frame]:
                widget.destroy()

        header_label.config(text=category)

        content_frame = tk.Frame(ingredients_window, bg="#004225")
        content_frame.pack(expand=True, fill=tk.BOTH)

        content_frame.columnconfigure(0, weight=1)
        content_frame.rowconfigure(0, weight=0)
        content_frame.rowconfigure(1, weight=1)
        content_frame.rowconfigure(2, weight=0)

        # Верхня панель (пошук, сортування)
        top_buttons_frame = tk.Frame(content_frame, bg="#004225")
        top_buttons_frame.grid(row=0, column=0, sticky="ew")

        search_label = tk.Label(
            top_buttons_frame,
            text="Пошук:",
            font=("Comic Sans MS", 12),
            bg="#004225",
            fg="white"
        )
        search_label.pack(side=tk.LEFT, padx=(10, 5))

        search_entry = tk.Entry(
            top_buttons_frame,
            font=("Comic Sans MS", 12),
            width=20
        )
        search_entry.pack(side=tk.LEFT, padx=(0, 10))

        sort_order = tk.StringVar(value='asc')
        sort_button = tk.Button(
            top_buttons_frame,
            text="Сортувати від А до Я",
            font=("Comic Sans MS", 12),
            bg="#B8860B",
            fg="white",
            command=lambda: toggle_sort_order()
        )
        sort_button.pack(side=tk.RIGHT, padx=10, pady=10)

        ingredients_frame = tk.Frame(content_frame, bg="#191e26")
        ingredients_frame.grid(row=1, column=0, sticky="nsew")

        buttons_frame = tk.Frame(content_frame, bg="#004225")
        buttons_frame.grid(row=2, column=0, sticky="ew")
        buttons_frame.columnconfigure(0, weight=1)

        back_button = tk.Button(
            buttons_frame, text="Назад", command=display_categories,
            font=("Comic Sans MS", 12), bg="#005f33", fg="white"
        )
        back_button.pack(side=tk.LEFT, padx=10, pady=10)

        delete_button = tk.Button(
            buttons_frame, text="Видалити",
            command=lambda: delete_ingredient(),
            font=("Comic Sans MS", 12), bg="#8B0000", fg="white"
        )
        delete_button.pack(side=tk.RIGHT, padx=10, pady=10)

        columns = ("name", "price_per_kg")
        tree = ttk.Treeview(ingredients_frame, columns=columns, show="tree headings", height=20)

        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview.Heading", font=("Helvetica", 14, "bold"), background="#005f33", foreground="white")
        style.configure("Treeview", font=("Helvetica", 12), foreground="black", rowheight=120)
        style.map('Treeview', background=[('selected', '#4CAF50')])

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tree.heading("#0", text="Фото", anchor='center')
        tree.column("#0", anchor='center', width=130, stretch=tk.NO)

        tree.heading("name", text="Назва", anchor='center')
        tree.heading("price_per_kg", text="Ціна за кг", anchor='center')

        tree.column("name", anchor='center', width=200)
        tree.column("price_per_kg", anchor='center', width=100)

        scrollbar = ttk.Scrollbar(ingredients_frame, orient=tk.VERTICAL, command=tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        tree.configure(yscrollcommand=scrollbar.set)

        original_list = get_ingredients_by_category(category)
        image_list = []
        desired_image_size = 100

        global ingredients_tree
        ingredients_tree = tree

        def update_treeview(data):
            tree.delete(*tree.get_children())
            image_list.clear()
            for item in data:
                photo = None
                if item['photo']:
                    try:
                        img = Image.open(io.BytesIO(item['photo']))
                        width, height = img.size
                        min_dim = min(width, height)
                        left = (width - min_dim) / 2
                        top = (height - min_dim) / 2
                        right = (width + min_dim) / 2
                        bottom = (height + min_dim) / 2
                        img = img.crop((left, top, right, bottom))
                        img = img.resize((desired_image_size, desired_image_size), Image.LANCZOS)
                        img_with_bg = Image.new('RGBA', (desired_image_size, desired_image_size), (255, 255, 255, 0))
                        img_with_bg.paste(img, (0, 0))
                        photo = ImageTk.PhotoImage(img_with_bg)
                        image_list.append(photo)
                    except:
                        photo = None

                item_id = item['id']
                if photo:
                    tree.insert("", "end", iid=item_id, image=photo, values=(item['name'], item['price_per_kg']))
                else:
                    tree.insert("", "end", iid=item_id, values=(item['name'], item['price_per_kg']))
            tree.image_list = image_list

        def apply_filters():
            query = search_entry.get().strip().lower()
            if query:
                filtered = [x for x in original_list if query in x['name'].lower()]
            else:
                filtered = original_list[:]

            def cmp_func(a, b):
                return locale.strcoll(a['name'].lower(), b['name'].lower())

            cmp_key = functools.cmp_to_key(cmp_func)

            if sort_order.get() == 'asc':
                filtered.sort(key=cmp_key)
            else:
                filtered.sort(key=cmp_key, reverse=True)

            update_treeview(filtered)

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
            edit_ingredient(item_id)

        def delete_ingredient():
            selected_item = tree.selection()
            if not selected_item:
                messagebox.showwarning("Увага", "Будь ласка, виберіть інгредієнт для видалення.")
                return
            item_id = selected_item[0]
            confirm = messagebox.askyesno("Підтвердження", "Ви впевнені, що хочете видалити вибраний інгредієнт?")
            if confirm:
                try:
                    connection = get_db_connection()
                    cursor = connection.cursor()
                    delete_query = "DELETE FROM ingredients WHERE id = %s"
                    cursor.execute(delete_query, (item_id,))
                    connection.commit()
                    cursor.close()
                    connection.close()
                    tree.delete(item_id)
                    messagebox.showinfo("Успіх", "Інгредієнт успішно видалено.")
                except Exception as e:
                    messagebox.showerror("Помилка", f"Не вдалося видалити інгредієнт: {e}")

        def edit_ingredient(item_id):
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM ingredients WHERE id = %s", (item_id,))
            ingredient = cursor.fetchone()
            cursor.close()
            connection.close()

            if not ingredient:
                messagebox.showerror("Помилка", "Не вдалося знайти вибраний інгредієнт.")
                return

            edit_window = tk.Toplevel()
            edit_window.title("Редагувати інгредієнт")
            edit_window.geometry("400x350")
            edit_window.transient(ingredients_window)

            sw = edit_window.winfo_screenwidth()
            sh = edit_window.winfo_screenheight()
            x = (sw // 2) - 200
            y = (sh // 2) - 300
            edit_window.geometry(f'+{x}+{y}')

            def save_changes():
                new_name = name_entry.get().strip()
                new_price_per_kg = price_entry.get().strip()
                image_path = image_path_entry.get().strip()

                if not (new_name and new_price_per_kg):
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
                        new_img = ImageTk.PhotoImage(img)
                    except Exception as e:
                        messagebox.showerror("Помилка", f"Помилка завантаження фото: {e}")
                        return
                else:
                    binary_photo = ingredient['photo']
                    new_img = None

                try:
                    connection = get_db_connection()
                    cursor = connection.cursor()
                    update_query = """UPDATE ingredients 
                                         SET name=%s, price_per_kg=%s, photo=%s 
                                         WHERE id=%s"""
                    cursor.execute(update_query, (new_name, new_price_per_kg, binary_photo, item_id))
                    connection.commit()
                    cursor.close()
                    connection.close()
                    edit_window.destroy()

                    current_values = ingredients_tree.item(item_id, "values")
                    new_values = (new_name, new_price_per_kg)
                    ingredients_tree.item(item_id, values=new_values)
                    if new_img:
                        ingredients_tree.item(item_id, image=new_img)
                        global ingredient_images
                        ingredient_images[
                            item_id] = new_img

                except Exception as e:
                    messagebox.showerror("Помилка", f"Помилка збереження даних: {e}")

            tk.Label(edit_window, text="Назва:", font=("Helvetica", 12)).pack(pady=(20, 0))
            name_entry = create_entry_with_copy_paste(edit_window, font=("Helvetica", 12))
            name_entry.pack(pady=(0, 10))
            name_entry.insert(0, ingredient['name'])

            tk.Label(edit_window, text="Ціна за кг:", font=("Helvetica", 12)).pack(pady=(0, 0))
            price_entry = create_entry_with_copy_paste(edit_window, font=("Helvetica", 12))
            price_entry.pack(pady=(0, 10))
            price_entry.insert(0, str(ingredient['price_per_kg'] or ""))

            tk.Label(edit_window, text="Шлях до нового фото (опціонально):", font=("Helvetica", 12)).pack(pady=(0, 0))
            image_path_entry = create_entry_with_copy_paste(edit_window, font=("Helvetica", 12))
            image_path_entry.pack(pady=(0, 10))

            tk.Button(edit_window, text="Обрати фото...",
                      command=lambda: choose_image(image_path_entry),
                      font=("Helvetica", 12), bg="#005f33", fg="white").pack(pady=10)

            tk.Button(edit_window, text="Зберегти зміни", command=save_changes,
                      bg="#4CAF50", fg="white", font=("Helvetica", 12)).pack(pady=20)

            def choose_image(entry_widget):
                file_path = filedialog.askopenfilename(
                    title="Виберіть зображення",
                    filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.gif")]
                )
                if file_path:
                    entry_widget.delete(0, tk.END)
                    entry_widget.insert(0, file_path)

        def apply_filters():
            query = search_entry.get().strip().lower()
            if query:
                filtered = [x for x in original_list if query in x['name'].lower()]
            else:
                filtered = original_list[:]

            def cmp_func(a, b):
                return locale.strcoll(a['name'].lower(), b['name'].lower())

            cmp_key = functools.cmp_to_key(cmp_func)

            if sort_order.get() == 'asc':
                filtered.sort(key=cmp_key)
            else:
                filtered.sort(key=cmp_key, reverse=True)

            update_treeview(filtered)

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
            edit_ingredient(item_id)

        def delete_ingredient():
            selected_item = tree.selection()
            if not selected_item:
                messagebox.showwarning("Увага", "Будь ласка, виберіть інгредієнт для видалення.")
                return
            item_id = selected_item[0]
            confirm = messagebox.askyesno("Підтвердження", "Ви впевнені, що хочете видалити вибраний інгредієнт?")
            if confirm:
                try:
                    connection = get_db_connection()
                    cursor = connection.cursor()
                    delete_query = "DELETE FROM ingredients WHERE id = %s"
                    cursor.execute(delete_query, (item_id,))
                    connection.commit()
                    cursor.close()
                    connection.close()
                    tree.delete(item_id)
                    messagebox.showinfo("Успіх", "Інгредієнт успішно видалено.")
                except Exception as e:
                    messagebox.showerror("Помилка", f"Не вдалося видалити інгредієнт: {e}")

        update_treeview(original_list)

        search_entry.bind("<Return>", lambda event: apply_filters())
        tree.bind("<Double-1>", lambda event: on_double_click())

        apply_filters()

        def update_treeview(data):
            tree.delete(*tree.get_children())
            image_list.clear()
            for item in data:
                photo = None
                if item['photo']:
                    try:
                        img = Image.open(io.BytesIO(item['photo']))
                        width, height = img.size
                        min_dim = min(width, height)
                        left = (width - min_dim) / 2
                        top = (height - min_dim) / 2
                        right = (width + min_dim) / 2
                        bottom = (height + min_dim) / 2
                        img = img.crop((left, top, right, bottom))
                        img = img.resize((desired_image_size, desired_image_size), Image.LANCZOS)
                        img_with_bg = Image.new('RGBA', (desired_image_size, desired_image_size), (255, 255, 255, 0))
                        img_with_bg.paste(img, (0, 0))
                        photo = ImageTk.PhotoImage(img_with_bg)
                        image_list.append(photo)
                    except:
                        photo = None

                item_id = item['id']
                if photo:
                    tree.insert("", "end", iid=item_id, image=photo, values=(item['name'], item['price_per_kg']))
                else:
                    tree.insert("", "end", iid=item_id, values=(item['name'], item['price_per_kg']))
            tree.image_list = image_list

        original_list = get_ingredients_by_category(category)
        image_list = []
        desired_image_size = 100

    display_categories()

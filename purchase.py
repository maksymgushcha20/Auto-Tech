import tkinter as tk
from tkinter import filedialog, messagebox
from new_window import create_new_window
import mysql.connector
from collections import defaultdict
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Border, Side
import random
import os
from openpyxl.utils import get_column_letter
from difflib import SequenceMatcher
import unicodedata
import re

purchase_window = None

def clean_ingredient_name(name):
    if not name or not isinstance(name, str):
        return ""
    name = unicodedata.normalize("NFKD", str(name))
    name = re.sub(r'^- ', '', name)
    name = re.sub(r'\s+', ' ', name)
    name = name.strip()
    name = " ".join(name.split())
    name = name.replace("-", "").replace("'", "").replace("’", "").replace("(", "").replace(")", "").lower()
    return name

def clean_display_name(name):
    if not name or not isinstance(name, str):
        return ""
    name = unicodedata.normalize("NFKD", str(name))
    # Remove leading dash and space if present
    name = re.sub(r'^- ', '', name)
    name = re.sub(r'\s+', ' ', name)
    name = name.strip()
    name = " ".join(name.split())
    return name

def is_dish_name(original_name):
    if not original_name or not isinstance(original_name, str):
        return False
    first_char = original_name.strip()[0]
    return first_char.isupper()

def is_semifinished(name):
    if not name or not isinstance(name, str):
        return False
    return name.strip().endswith("н/ф")

def get_db_connection():
    try:
        return mysql.connector.connect(
            host='localhost',
            user='TrueCatering',
            password='andriitruba',
            database='TrueCatering'
        )
    except mysql.connector.Error as e:
        messagebox.showerror("Database Error", f"Error connecting to database: {str(e)}")
        return None

def load_ingredients_from_db():
    try:
        conn = get_db_connection()
        if conn is None:
            return {}
        cursor = conn.cursor()
        cursor.execute("""
            SELECT i.name, i.price_per_kg, c.name as category 
            FROM ingredients i 
            JOIN ingredient_categories c ON i.category_id = c.id
        """)
        ingredients = {clean_ingredient_name(row[0]): {'price': row[1], 'category': row[2]} for row in cursor.fetchall()}
        conn.close()
        return ingredients
    except mysql.connector.Error as e:
        messagebox.showerror("Database Error", f"Error loading ingredients: {str(e)}")
        return {}

def find_similar_ingredient(ingredient, db_ingredients):
    best_match = None
    threshold = 0.85
    highest = threshold
    for db_ing in db_ingredients:
        ratio = SequenceMatcher(None, ingredient, db_ing).ratio()
        if ratio > highest:
            highest = ratio
            best_match = db_ing
    return best_match or ingredient

def process_tech_file(file_path):
    ingredients_dict = defaultdict(float)
    missing_ingredients = set()

    try:
        excel_data = pd.read_excel(file_path, sheet_name=None, header=None)

        for sheet_name, data in excel_data.items():

            original_ingredients = data.iloc[4:, 2].astype(str)
            quantities = pd.to_numeric(data.iloc[4:, 8], errors='coerce')

            temp_data = pd.DataFrame({
                'ОригінальнаНазва': original_ingredients,
                'Кількість': quantities
            }).dropna()

            temp_data = temp_data[~temp_data['ОригінальнаНазва'].apply(is_dish_name)]
            temp_data = temp_data[~temp_data['ОригінальнаНазва'].apply(is_semifinished)]

            for index, row in temp_data.iterrows():
                ingredient = clean_ingredient_name(row['ОригінальнаНазва'])
                original_ingredient = row['ОригінальнаНазва']
                if original_ingredient.startswith(" ") or original_ingredient.startswith("-") or original_ingredient.endswith(" "):
                    print(f"Попередження: Знайдено пробіли або дефіс у '{original_ingredient}', очищено до '{ingredient}'")
                quantity = row['Кількість']
                if quantity > 0:
                    ingredients_dict[ingredient] += quantity
                else:
                    missing_ingredients.add(ingredient)
                    print(f"Попередження: Вага для {ingredient} дорівнює 0 або не визначена.")

        return ingredients_dict, missing_ingredients

    except Exception as e:
        messagebox.showerror("File Error", f"Помилка при обробці файлу {file_path}: {str(e)}")
        return defaultdict(float), set()

def process_multiple_files(file_paths):
    combined_ingredients = defaultdict(float)
    combined_missing = set()

    for file_path in file_paths:
        ingredients_dict, missing_ingredients = process_tech_file(file_path)
        for ingredient, weight in ingredients_dict.items():
            combined_ingredients[ingredient] += weight
        combined_missing.update(missing_ingredients)

    return combined_ingredients, combined_missing

def categorize_ingredients(ingredients_dict):
    categorized_data = []
    db_ingredients = load_ingredients_from_db()

    for ingredient, weight in ingredients_dict.items():
        normalized_ingredient = clean_ingredient_name(ingredient)
        print(f"Нормалізована назва: {normalized_ingredient}, Оригінал: {ingredient}, Кількість: {weight}")  # Debug log
        if normalized_ingredient in db_ingredients:
            category = db_ingredients[normalized_ingredient]['category']
        else:
            similar_ingredient = find_similar_ingredient(normalized_ingredient, db_ingredients)
            if similar_ingredient in db_ingredients:
                print(f"Знайдено схожий інгредієнт: {normalized_ingredient} → {similar_ingredient}")
                category = db_ingredients[similar_ingredient]['category']
            else:
                category = 'Невідомо'
                print(f"Інгредієнт не знайдено в базі: {normalized_ingredient}")

        found = False
        for item in categorized_data:
            if clean_ingredient_name(item['Інгредієнт']) == normalized_ingredient:
                item['Кількість'] += weight
                found = True
                break
        if not found:
            categorized_data.append({
                'Категорія': category,
                'Інгредієнт': ingredient,
                'Кількість': weight
            })

    category_order = ['Риба', 'М\'ясо', 'Овочі', 'Фрукти', 'Молочні вироби', 'Бакалія', 'Інше', 'Напої', 'Невідомо']
    categorized_data.sort(key=lambda x: category_order.index(x['Категорія']) if x['Категорія'] in category_order else len(category_order))
    return categorized_data

def generate_light_unique_color(used_colors):
    while True:
        r = random.randint(150, 255)
        g = random.randint(150, 255)
        b = random.randint(150, 255)
        color = f"{r:02x}{g:02x}{b:02x}"
        if color not in used_colors:
            return color

def create_excel_output(categorized_data, missing_ingredients, file_paths):
    output_dir = os.path.dirname(file_paths[0])
    base_name = os.path.splitext(os.path.basename(file_paths[0]))[0]
    output_path = os.path.join(output_dir, f"{base_name} (закупка).xlsx")

    wb = Workbook()
    ws = wb.active
    ws.title = "Закупка"

    headers = ['Категорія', 'Інгредієнт', 'Кількість']
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)

    thin_border = Border(left=Side(style='thin'),
                         right=Side(style='thin'),
                         top=Side(style='thin'),
                         bottom=Side(style='thin'))
    thick_border = Border(left=Side(style='thick'),
                          right=Side(style='thick'),
                          top=Side(style='thick'),
                          bottom=Side(style='thick'))

    for cell in ws[1]:
        cell.border = thick_border

    category_colors = {
        'Риба': 'FFD1DC',
        'М\'ясо': 'FFECB3',
        'Овочі': 'C8E6C9',
        'Фрукти': 'BBDEFB',
        'Молочні вироби': 'FFCCBC',
        'Бакалія': 'FFF9C4',
        'Інше': 'F5F5F5',
        'Напої': 'B3E5FC',
        'Невідомо': 'E0E0E0'
    }

    used_colors = set(category_colors.values())

    for row_data in categorized_data:
        display_ingredient = clean_display_name(row_data['Інгредієнт'])
        ws.append([row_data['Категорія'], display_ingredient, row_data['Кількість']])
        category = row_data['Категорія']
        if category not in category_colors:
            new_color = generate_light_unique_color(used_colors)
            category_colors[category] = new_color
            used_colors.add(new_color)

        row_idx = ws.max_row
        for col_idx in range(1, 4):  # Columns 1 to 3
            ws.cell(row=row_idx, column=col_idx).border = thin_border

    if categorized_data:
        ws.append([''] * 3)
        row_idx = ws.max_row
        for col_idx in range(1, 4):
            ws.cell(row=row_idx, column=col_idx).border = thin_border

    if missing_ingredients:
        ws.append(['Відсутні в базі:'])
        ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
        row_idx = ws.max_row
        for col_idx in range(1, 4):
            ws.cell(row=row_idx, column=col_idx).border = thin_border

        for ingredient in sorted(missing_ingredients):
            # Clean ingredient name before writing
            cleaned_ingredient = clean_display_name(ingredient)
            ws.append(['', cleaned_ingredient, ''])
            row_idx = ws.max_row
            for col_idx in range(1, 4):
                ws.cell(row=row_idx, column=col_idx).border = thin_border

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        category_cell = row[0]
        if category_cell.value and category_cell.value in category_colors:
            fill = PatternFill(start_color=category_colors[category_cell.value],
                              end_color=category_colors[category_cell.value], fill_type="solid")
            for cell in row[:3]:
                cell.fill = fill
                cell.border = thin_border

    for col in ws.columns:
        max_length = max(len(str(cell.value)) if cell.value is not None else 0 for cell in col)
        ws.column_dimensions[get_column_letter(col[0].column)].width = max_length * 1.2

    wb.save(output_path)
    messagebox.showinfo("Успіх", f"Результати збережено у файлі: {output_path}")

def create_purchase(parent_window):
    global purchase_window

    if purchase_window is not None and purchase_window.winfo_exists():
        purchase_window.lift()
        return

    purchase_window = create_new_window(parent_window, "Закупка", "Закупка", show_header=False)
    width = 400
    height = 200
    purchase_window.geometry(f'{width}x{height}')

    screen_width = purchase_window.winfo_screenwidth()
    screen_height = purchase_window.winfo_screenheight()
    x = (screen_width // 2) - (width // 2)
    y = (screen_height // 2) - (height // 2)
    purchase_window.geometry(f'{width}x{height}+{x}+{y}')

    header_label = tk.Label(purchase_window, text="Закупка", font=("Comic Sans MS", 30), bg="#004225", fg="white")
    header_label.pack(side=tk.TOP, pady=10)

    load_button = tk.Button(
        purchase_window,
        text="Завантажити файли",
        font=("Comic Sans MS", 16),
        bg="#191e26",
        fg="white",
        borderwidth=4,
        command=lambda: load_files(parent_window)
    )
    load_button.pack(pady=20)

def load_files(parent_window):
    file_paths = filedialog.askopenfilenames(
        title="Виберіть технологічні файли (Excel)",
        filetypes=(("Excel files", "*.xlsx"), ("All files", "*.*")),
        multiple=True
    )

    if file_paths:
        ingredients_dict, missing_ingredients = process_multiple_files(file_paths)
        if not ingredients_dict:
            messagebox.showwarning("Попередження", "Не вдалося обробити жоден файл або файли порожні.")
            return
        categorized_data = categorize_ingredients(ingredients_dict)
        create_excel_output(categorized_data, missing_ingredients, file_paths)

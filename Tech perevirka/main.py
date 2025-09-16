import tkinter as tk
from tkinter import filedialog, messagebox
import mysql.connector
import io
import locale
import functools
import re
import pandas as pd

def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='TrueCatering',
        password='andriitruba',
        database='TrueCatering'
    )

def normalize_ing(name):
    n = name.replace('"', '').replace('\n', ' ').strip().lower()
    n = re.sub(r"^[\d\-\s\.]+", "", n)
    n = re.sub(r'\s+', ' ', n)
    return n


EXCLUDE_WORDS = ["брутто", "нетто", "вага", "собівартість", "коментарі", "о.в."]


def get_all_db_ingredients():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM ingredients")
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return [normalize_ing(r[0]) for r in results if r[0]]

def parse_multiple_technological_file(file_path):
    with open(file_path, encoding='utf-8') as f:
        raw_lines = f.readlines()
    lines = [line.strip() for line in raw_lines if line.strip()]
    if not lines:
        return []

    blocks = []
    current_block = []
    for line in lines:
        if re.match(r'^\d+(\.\d+)?\s+', line):
            if current_block:
                blocks.append(current_block)
            current_block = [line]
        else:
            current_block.append(line)
    if current_block:
        blocks.append(current_block)

    results = []
    for block in blocks:
        dish_name = block[0]
        header_index = None
        for i, line in enumerate(block):
            if "інгредієнти" in line.lower():
                header_index = i
                break
        if header_index is None:
            continue  # Пропускаємо блок, якщо не знайдено заголовок
        tech_ingredients = []
        for line in block[header_index + 1:]:
            if line.lower().startswith("вихід"):
                break

            if "\t" in line:
                parts = line.split("\t")
            else:
                parts = re.split(r'\s{2,}', line)
            if parts:
                ing = parts[0].strip()
                ing = re.sub(r"^[\d\-\s\.]+", "", ing)
                ing = ing.replace('"', '').strip()
                if any(word in ing.lower() for word in EXCLUDE_WORDS):
                    continue
                if re.search(r'н\s*/\s*ф', ing.lower()):
                    continue
                tech_ingredients.append(ing)
        results.append((dish_name, tech_ingredients))
    return results

def parse_multiple_technological_excel(file_path):
    df = pd.read_excel(file_path, header=None)
    df = df.fillna('').astype(str)

    lines = ["\t".join(row.tolist()).strip() for _, row in df.iterrows() if any(row)]
    if not lines:
        return []
    blocks = []
    current_block = []
    for line in lines:
        if re.match(r'^\d+(\.\d+)?\s+', line):
            if current_block:
                blocks.append(current_block)
            current_block = [line]
        else:
            current_block.append(line)
    if current_block:
        blocks.append(current_block)

    results = []
    for block in blocks:
        dish_name = block[0]
        header_index = None
        for i, line in enumerate(block):
            if "інгредієнти" in line.lower():
                header_index = i
                break
        if header_index is None:
            continue
        ingredients = []
        for line in block[header_index + 1:]:
            if line.lower().startswith("вихід"):
                break
            parts = line.split("\t")
            if parts:
                ing = parts[0].strip()
                ing = re.sub(r"^[\d\-\s\.]+", "", ing)
                ing = ing.replace('"', '').strip()
                if any(word in ing.lower() for word in EXCLUDE_WORDS):
                    continue
                if re.search(r'н\s*/\s*ф', ing.lower()):
                    continue
                ingredients.append(ing)
        results.append((dish_name, ingredients))
    return results

def check_ingredients(tech_ingredients, db_ingredients):
    found = []
    missing = []
    for ti in tech_ingredients:
        normalized = normalize_ing(ti)
        if normalized in db_ingredients:
            found.append(ti)
        else:
            missing.append(ti)
    return found, missing

def load_technological_files():
    file_paths = filedialog.askopenfilenames(
        title="Виберіть технологічний файл(и)",
        filetypes=[("Excel files", "*.xlsx;*.xls"), ("Text files", "*.txt"), ("All files", "*.*")]
    )
    if not file_paths:
        return

    aggregated_result = ""
    db_ingredients = get_all_db_ingredients()

    for file_path in file_paths:
        if file_path.lower().endswith(('.xlsx', '.xls')):
            tables = parse_multiple_technological_excel(file_path)
        else:
            tables = parse_multiple_technological_file(file_path)
        if not tables:
            continue
        for dish_name, tech_ingredients in tables:
            found, missing = check_ingredients(tech_ingredients, db_ingredients)
            dish_result = f"Страва: {dish_name}\n\nНаявні інгредієнти в базі даних:\n"
            for ing in found:
                dish_result += f" - {ing}\n"
            dish_result += "\nВідсутні інгредієнти в базі даних:\n"
            for ing in missing:
                dish_result += f" - {ing}\n"
            dish_result += "\n" + "=" * 50 + "\n\n"
            aggregated_result += dish_result

    if not aggregated_result:
        messagebox.showinfo("Результат", "Не знайдено даних для обробки.")
        return

    first_file = file_paths[0]
    output_file = first_file.rsplit('.', 1)[0] + "_results.txt"
    try:
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(aggregated_result)
        messagebox.showinfo("Результат", f"Результати перевірки збережено у файлі:\n{output_file}")
    except Exception as e:
        messagebox.showerror("Помилка", f"Не вдалося зберегти результати:\n{e}")


def main():
    root = tk.Tk()
    root.title("Перевірка технологічних файлів страв")
    root.geometry("400x300")

    btn = tk.Button(root, text="Завантажити технологічний(і) файл(и)",
                    command=load_technological_files, font=("Helvetica", 12))
    btn.pack(pady=80)

    root.mainloop()


if __name__ == '__main__':
    try:
        locale.setlocale(locale.LC_ALL, 'uk_UA.UTF-8')
    except Exception as e:
        print("Попередження: Не вдалося встановити локаль uk_UA.UTF-8.", e)
    main()

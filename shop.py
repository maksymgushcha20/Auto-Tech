import tkinter as tk
from tkinter import ttk, messagebox
from new_window import create_new_window
import mysql.connector

shop_window = None

def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='TrueCatering',
        password='andriitruba',
        database='TrueCatering'
    )

def create_shop(parent_window):
    global shop_window

    if shop_window is not None and shop_window.winfo_exists():
        shop_window.lift()
        return

    location_window = create_new_window(parent_window, "Закупка", "Закупка", show_header=False)
    width = 1000
    height = 600
    location_window.geometry(f'{width}x{height}')

    screen_width = location_window.winfo_screenwidth()
    screen_height = location_window.winfo_screenheight()
    x = (screen_width // 2) - (width // 2)
    y = (screen_height // 2) - (height // 2)
    location_window.geometry(f'{width}x{height}+{x}+{y}')

    header_label = tk.Label(location_window, text="Розрахунок закупки/ок", font=("Comic Sans MS", 30), bg="#004225", fg="white")
    header_label.pack(side=tk.TOP, pady=10)


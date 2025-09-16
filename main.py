import tkinter as tk
from calendar_evants import create_calendar
from menu import create_menu
from purchase import create_purchase
from ingredients import create_list_ingredients
from equipments import create_equipment
from locations import create_location
from personal import create_personal
from shop import create_shop
from PIL import Image, ImageTk
from customers import list_customers
import os

base_path = os.path.dirname(os.path.abspath(__file__))

window = tk.Tk()
window.title("TCS")

screen_width = window.winfo_screenwidth()
screen_height = window.winfo_screenheight()

window.geometry(f"{screen_width}x{screen_height}")
window.maxsize(screen_width, screen_height)
window.resizable(True, True)

image_path = os.path.join(base_path, "pictures", "main_screen.jpg")
bg_image = Image.open(image_path)
bg_image = bg_image.resize((screen_width, screen_height), Image.LANCZOS)
bg_photo = ImageTk.PhotoImage(bg_image)

canvas = tk.Canvas(window, width=screen_width, height=screen_height)
canvas.pack(fill=tk.BOTH, expand=True)
canvas.create_image(0, 0, anchor=tk.NW, image=bg_photo)

canvas.create_text(screen_width // 2, 50, text="True catering system",
                   fill="white", font=("Comic Sans MS", 36, "bold"))

button_width = int(screen_width * 0.2)
button_height = int(screen_height * 0.06)

customer_path    = os.path.join(base_path, "pictures", "icons", "person_icon.png")
menu_icon_path   = os.path.join(base_path, "pictures", "icons", "menu_icon.png")
calendar_icon_path = os.path.join(base_path, "pictures", "icons", "calendar_icon.png")
ingredients_path = os.path.join(base_path, "pictures", "icons", "ingredient_icon.png")
equipment_path   = os.path.join(base_path, "pictures", "icons", "equipment_icon.png")
location_path    = os.path.join(base_path, "pictures", "icons", "location_icon.png")
personal_path    = os.path.join(base_path, "pictures", "icons", "personal_icon.png")
shop_path    = os.path.join(base_path, "pictures", "icons", "shop_icon.png")

customer_image    = ImageTk.PhotoImage(Image.open(customer_path).resize((35, 35), Image.LANCZOS))
menu_icon_image   = ImageTk.PhotoImage(Image.open(menu_icon_path).resize((35, 35), Image.LANCZOS))
calendar_icon_image = ImageTk.PhotoImage(Image.open(calendar_icon_path).resize((35, 35), Image.LANCZOS))
ingredients_image = ImageTk.PhotoImage(Image.open(ingredients_path).resize((35, 35), Image.LANCZOS))
equipment_image   = ImageTk.PhotoImage(Image.open(equipment_path).resize((35, 35), Image.LANCZOS))
location_image    = ImageTk.PhotoImage(Image.open(location_path).resize((35, 35), Image.LANCZOS))
personal_image    = ImageTk.PhotoImage(Image.open(personal_path).resize((35, 35), Image.LANCZOS))
shop_image    = ImageTk.PhotoImage(Image.open(shop_path).resize((35, 35), Image.LANCZOS))

customer_button = tk.Button(canvas, text="Список замовників", font=("Comic Sans MS", 20), bg="#191e26", fg="white",
                            image=customer_image, compound=tk.RIGHT, highlightthickness=2, highlightbackground="white",
                            borderwidth=6, width=button_width, height=button_height, command=lambda: list_customers(window))
canvas.create_window(screen_width * 0.15, screen_height * 0.3, anchor=tk.CENTER, window=customer_button)

menu_button = tk.Button(canvas, text="Меню True Catering", font=("Comic Sans MS", 20), bg="#191e26", fg="white",
                        image=menu_icon_image, compound=tk.RIGHT, highlightthickness=2, highlightbackground="white",
                        borderwidth=6, width=button_width, height=button_height, command=lambda: create_menu(window))
canvas.create_window(screen_width * 0.15, screen_height * 0.5, anchor=tk.CENTER, window=menu_button)

calendar_button = tk.Button(canvas, text="Календар заходів", font=("Comic Sans MS", 20), bg="#191e26", fg="white",
                            image=calendar_icon_image, compound=tk.RIGHT, highlightthickness=2, highlightbackground="white",
                            borderwidth=6, width=button_width, height=button_height, command=lambda: create_calendar(window))
canvas.create_window(screen_width * 0.15, screen_height * 0.7, anchor=tk.CENTER, window=calendar_button)

ingredients_button = tk.Button(canvas, text="Список інгредієнтів", font=("Comic Sans MS", 20), bg="#191e26", fg="white",
                               image=ingredients_image, compound=tk.RIGHT, highlightthickness=2, highlightbackground="white",
                               borderwidth=6, width=button_width, height=button_height, command=lambda: create_list_ingredients(window))
canvas.create_window(screen_width * 0.88, screen_height * 0.2, anchor=tk.CENTER, window=ingredients_button)

equipment_button = tk.Button(canvas, text="Список обладнання", font=("Comic Sans MS", 20), bg="#191e26", fg="white",
                             image=equipment_image, compound=tk.RIGHT, highlightthickness=2, highlightbackground="white",
                             borderwidth=6, width=button_width, height=button_height, command=lambda: create_equipment(window))
canvas.create_window(screen_width * 0.88, screen_height * 0.4, anchor=tk.CENTER, window=equipment_button)

location_button = tk.Button(canvas, text="Список локацій", font=("Comic Sans MS", 20), bg="#191e26", fg="white",
                            image=location_image, compound=tk.RIGHT, highlightthickness=2, highlightbackground="white",
                            borderwidth=6, width=button_width, height=button_height, command=lambda: create_location(window))
canvas.create_window(screen_width * 0.88, screen_height * 0.6, anchor=tk.CENTER, window=location_button)

personal_button = tk.Button(canvas, text="Персонал", font=("Comic Sans MS", 20), bg="#191e26", fg="white",
                            image=personal_image, compound=tk.RIGHT, highlightthickness=2, highlightbackground="white",
                            borderwidth=6, width=button_width, height=button_height, command=lambda: create_personal(window))
canvas.create_window(screen_width * 0.88, screen_height * 0.8, anchor=tk.CENTER, window=personal_button)

shop_button = tk.Button(canvas, text="Закупка", font=("Comic Sans MS", 20), bg="#191e26", fg="white",
                            image=shop_image, compound=tk.RIGHT, highlightthickness=2, highlightbackground="white",
                            borderwidth=6, width=button_width, height=button_height, command=lambda: create_purchase(window))
canvas.create_window(screen_width * 0.5, screen_height * 0.83, anchor=tk.CENTER, window=shop_button)

try:
    window.mainloop()
except KeyboardInterrupt:
    print("Програма була перервана.")

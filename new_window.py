import tkinter as tk

def create_new_window(parent_window, window_name, title, show_header=True):
    new_window = tk.Toplevel(parent_window)
    new_window.title(window_name)
    new_window.configure(bg='#004225')

    width = 1000
    height = 600
    new_window.geometry(f'{width}x{height}')

    screen_width = new_window.winfo_screenwidth()
    screen_height = new_window.winfo_screenheight()

    x = (screen_width // 2) - (width // 2)
    y = (screen_height // 2) - (height // 2)

    new_window.geometry(f'{width}x{height}+{x}+{y}')

    if show_header:
        header = tk.Label(new_window, text=title, font=("Comic Sans MS", 30), bg="#004225", fg="white")
        header.pack(side=tk.TOP, pady=20)

    return new_window

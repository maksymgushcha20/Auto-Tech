import tkinter as tk
from tkcalendar import Calendar
from new_window import create_new_window
from tkinter import messagebox
import mysql.connector
import datetime
from customers import open_proposal_file, open_personal_list_file

calendar_window = None

def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='TrueCatering',
        password='andriitruba',
        database='TrueCatering'
    )

def get_all_orders_full():

    by_date = {}
    conn = get_db_connection()
    cur  = conn.cursor()
    cur.execute("""
        SELECT o.order_date, l.name_location, c.first_name, c.last_name, o.guests
        FROM orders o
        JOIN customers c ON o.customer_id = c.id
        JOIN locations l ON o.location_id  = l.id
    """)
    for d, loc, fn, ln, g in cur.fetchall():
        if isinstance(d, datetime.datetime):
            d = d.date()
        info = f"{loc} – {fn} {ln} – {g}"
        by_date.setdefault(d, []).append(info)
    cur.close()
    conn.close()
    return by_date

def get_orders_by_date(d):

    conn = get_db_connection()
    cur  = conn.cursor()
    cur.execute("""
        SELECT o.order_id, c.first_name, c.last_name, o.order_name,
               o.order_date, o.service_format, o.guests,
               o.location_id, o.time_period, o.contact_name
        FROM orders o
        JOIN customers c ON o.customer_id=c.id
        WHERE o.order_date = %s
        ORDER BY o.time_period ASC
    """, (d.strftime("%Y-%m-%d"),))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def open_order_window(order):

    order_id   = order[0]
    first_name = order[1]
    last_name  = order[2]
    order_name = order[3]

    win = tk.Toplevel()
    win.title(f"Замовлення: {order_name}")
    win.configure(bg='#004225')
    win.geometry("300x300+500+300")

    frm = tk.Frame(win, bg='#004225')
    frm.pack(pady=20)

    tk.Button(
        frm,
        text="Кількісна пропозиція",
        command=lambda o=order: open_proposal_file(o),
        font=("Comic Sans MS", 12),
        bg='#FFD700', fg='black',
        width=20
    ).pack(pady=5)

    tk.Button(
        frm,
        text="Меню",
        command=lambda o=order: open_menu_file(o),
        font=("Comic Sans MS", 12),
        bg='#FFA500', fg='black',
        width=20
    ).pack(pady=5)

    tk.Button(
        frm,
        text="Заявка на обладнання",
        command=lambda o=order: open_equipment_list_file(o),
        font=("Comic Sans MS", 12),
        bg='#87CEFA', fg='black',
        width=20
    ).pack(pady=5)

    tk.Button(
        frm,
        text="Технологічний документ",
        command=lambda o=order: open_technological_list_file(o),
        font=("Comic Sans MS", 12),
        bg='#98FB98', fg='black',
        width=20
    ).pack(pady=5)

    tk.Button(
        frm,
        text="Персонал",
        command=lambda o=order: open_personal_list_file(o),
        font=("Comic Sans MS", 12),
        bg='#FFB6C1', fg='black',
        width=20
    ).pack(pady=5)

    def on_close():
        win.destroy()
    win.protocol("WM_DELETE_WINDOW", on_close)


def delete_order(order_id, frame):

    if not messagebox.askyesno("Підтвердження", "Ви впевнені, що бажаєте видалити це замовлення?"):
        return
    conn = get_db_connection()
    cur  = conn.cursor()
    cur.execute("DELETE FROM documents WHERE order_id = %s", (order_id,))
    cur.execute("DELETE FROM orders    WHERE order_id = %s", (order_id,))
    conn.commit()
    cur.close(); conn.close()
    frame.destroy()
    messagebox.showinfo("Успіх", "Замовлення успішно видалено.")

def on_date_selected(date_str):

    d      = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
    orders = get_orders_by_date(d)

    win = tk.Toplevel()
    win.title(f"Замовлення на {date_str}")
    win.configure(bg='#004225')
    win.geometry("600x600+400+100")

    tk.Label(
        win,
        text=f"Замовлення на {date_str}",
        font=('Arial',16,'bold'),
        bg='#004225', fg='white'
    ).pack(pady=10)

    container = tk.Frame(win, bg='#004225')
    container.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

    if not orders:
        tk.Label(
            container,
            text="Замовлень немає.",
            bg='#004225', fg='white',
            font=("Helvetica",14)
        ).pack(pady=20)
        return

    canvas = tk.Canvas(container, bg='#004225', highlightthickness=0)
    canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scroll = tk.Scrollbar(container, orient=tk.VERTICAL, command=canvas.yview)
    scroll.pack(side=tk.RIGHT, fill=tk.Y)
    canvas.configure(yscrollcommand=scroll.set)

    list_frame = tk.Frame(canvas, bg='#004225')
    canvas.create_window((0,0), window=list_frame, anchor='nw')
    list_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

    for idx, order in enumerate(orders, 1):
        oid        = order[0]
        order_name = order[3]

        row = tk.Frame(list_frame, bg='#004225')
        row.pack(fill=tk.X, pady=5, padx=10)
        tk.Label(
            row,
            text=f"{idx}.",
            bg='#004225', fg='white',
            font=("Helvetica",14)
        ).pack(side=tk.LEFT, padx=(0,10))

        lbl = tk.Label(
            row,
            text=order_name,
            bg='#004225', fg='white',
            font=("Helvetica",14,"bold"),
            cursor="hand2"
        )
        lbl.pack(side=tk.LEFT)
        lbl.bind("<Button-1>", lambda e, o=order: open_order_window(o))

        tk.Button(
            row, text='✖',
            bg='#004225', fg='red',
            bd=0,
            font=("Helvetica",14,"bold"),
            cursor="hand2",
            command=lambda oid=oid, f=row: delete_order(oid, f)
        ).pack(side=tk.RIGHT, padx=(10,0))

def create_calendar(parent):

    global calendar_window
    if calendar_window and calendar_window.winfo_exists():
        calendar_window.lift()
        return

    calendar_window = create_new_window(parent, "Календар заходів", "Календар заходів")
    calendar_window.configure(bg='#004225')
    frm = tk.Frame(calendar_window, bg='#004225', bd=2, relief='solid')
    frm.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

    orders_by_date = get_all_orders_full()
    cal = Calendar(
        frm,
        selectmode='day',
        date_pattern='y-mm-dd',
        showweeknumbers=False,
        show_events=True,
        background='white',
        foreground='black',
        normalbackground='white',
        normalforeground='black',
        weekendbackground='white',
        weekendforeground='black',
        othermonthbackground='white',
        othermonthforeground='black',
        selectbackground='white',
        selectforeground='black',
        tooltipbackground='lightyellow',
        tooltipforeground='black',
        font=("Comic Sans MS",10),
        headersfont=("Comic Sans MS",12,'bold')
    )

    cal.pack(fill=tk.BOTH, expand=True)

    tooltip = tk.Label(
        calendar_window,
        bg='lightyellow', fg='black',
        relief='solid', bd=1,
        justify='left', font=("Arial",10),
        wraplength=250
    )
    tooltip.place_forget()

    def show_tt(date, event):
        tooltip.config(text="\n".join(orders_by_date[date]))
        x = event.x_root - calendar_window.winfo_rootx() + 15
        y = event.y_root - calendar_window.winfo_rooty() + 15
        tooltip.place(x=x, y=y)

    def hide_tt(event=None):
        tooltip.place_forget()

    def refresh_calendar():
        cal.calevent_remove('all')
        mon, yr = cal.get_displayed_month()
        for dt in orders_by_date:
            if dt.year == yr and dt.month == mon:
                cal.calevent_create(dt, '', 'has_order')
        cal.tag_config(
            'has_order',
            background='yellow',
            foreground='black'
        )

        cells = getattr(cal, "_calendar", None) or getattr(cal, "_cal", None)
        flat = []
        if isinstance(cells, list):
            for row in cells:
                if isinstance(row, list):
                    flat.extend(row)
                else:
                    flat.append(row)
        elif cells:
            flat = cells.winfo_children()

        for lbl in flat:
            lbl.unbind("<Enter>")
            lbl.unbind("<Leave>")

        for lbl in flat:
            txt = lbl.cget("text")
            if not txt.isdigit():
                continue
            day = int(txt)
            try:
                date_obj = datetime.date(yr, mon, day)
            except ValueError:
                continue
            if date_obj in orders_by_date:
                lbl.bind("<Enter>", lambda e, d=date_obj: show_tt(d, e))
                lbl.bind("<Leave>", hide_tt)

    refresh_calendar()
    cal.bind("<<CalendarMonthChanged>>", lambda e: refresh_calendar())
    cal.bind("<<CalendarSelected>>", lambda e: (on_date_selected(cal.get_date()), refresh_calendar()))

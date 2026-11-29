#!/usr/bin/env python3
import tkinter as tk
import subprocess
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(BASE_DIR, 'iris-micro.sh')

root = tk.Tk()
root.title('Iris Micro')
root.geometry('400x300')
root.resizable(False, False)
root.configure(bg='#161616')

temperature = tk.IntVar(value=2500)
brightness = tk.IntVar(value=100)

pending = None
process = None


def apply():
    global pending, process

    pending = None

    if process is not None and process.poll() is None:
        pending = root.after(100, apply)
        return

    process = subprocess.Popen(
        [
            'sh',
            SCRIPT,
            str(temperature.get()),
            str(brightness.get())
        ],
        cwd=BASE_DIR
    )


def update(value=None):
    global pending

    temp_label.config(
        text='Blue light: ' + str(temperature.get()) + ' K'
    )

    brightness_label.config(
        text='Brightness: ' + str(brightness.get()) + '%'
    )

    if pending is not None:
        root.after_cancel(pending)

    pending = root.after(100, apply)


def reset():
    temperature.set(6500)
    brightness.set(100)
    update()


def label(text, size=12):
    return tk.Label(
        root,
        text=text,
        font=('Sans', size),
        bg='#161616',
        fg='white'
    )


def slider(variable, minimum, maximum, resolution):
    return tk.Scale(
        root,
        variable=variable,
        from_=minimum,
        to=maximum,
        resolution=resolution,
        orient=tk.HORIZONTAL,
        command=update,
        showvalue=False,
        length=340,
        bg='#161616',
        fg='white',
        troughcolor='#404040',
        activebackground='#ffb347',
        highlightthickness=0,
        bd=0,
        sliderlength=20
    )


label('Iris Micro', 22).pack(pady=15)

temp_label = label('Blue light: 2500 K')
temp_label.pack()

slider(temperature, 1000, 6500, 100).pack(pady=8)

brightness_label = label('Brightness: 100%')
brightness_label.pack()

slider(brightness, 10, 100, 1).pack(pady=8)

tk.Button(
    root,
    text='Reset',
    command=reset,
    bg='#303030',
    fg='white',
    activebackground='#505050',
    activeforeground='white',
    relief=tk.FLAT,
    width=15
).pack(pady=15)

root.after(100, apply)
root.mainloop()

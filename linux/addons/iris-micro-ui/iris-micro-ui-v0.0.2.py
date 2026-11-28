#!/usr/bin/env python3
import tkinter as tk
import subprocess
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(BASE_DIR, 'iris-micro.sh')

BG = '#111318'
CARD = '#1c1f26'
TEXT = '#f5f5f7'
MUTED = '#858995'
ACCENT = '#ffb76b'

root = tk.Tk()
root.title('Iris Micro')
root.geometry('440x420')
root.resizable(False, False)
root.configure(bg=BG)

temperature = tk.IntVar(value=3400)
brightness = tk.IntVar(value=80)

pending = None
process = None


def apply():
    global pending, process

    pending = None

    if process is not None and process.poll() is None:
        pending = root.after(50, apply)
        return

    process = subprocess.Popen(
        [
            'sh',
            SCRIPT,
            str(temperature.get()),
            str(brightness.get())
        ],
        cwd=BASE_DIR,
        stdout=subprocess.DEVNULL
    )


def update():
    global pending

    if pending is not None:
        root.after_cancel(pending)

    pending = root.after(80, apply)


def interpolate(color1, color2, ratio):
    color1 = color1.lstrip('#')
    color2 = color2.lstrip('#')

    a = [int(color1[i:i + 2], 16) for i in (0, 2, 4)]
    b = [int(color2[i:i + 2], 16) for i in (0, 2, 4)]

    rgb = [
        int(a[i] + (b[i] - a[i]) * ratio)
        for i in range(3)
    ]

    return '#%02x%02x%02x' % tuple(rgb)


class ModernSlider(tk.Canvas):

    def __init__(
        self,
        parent,
        variable,
        minimum,
        maximum,
        step,
        colors,
        callback
    ):
        super().__init__(
            parent,
            width=350,
            height=38,
            bg=CARD,
            highlightthickness=0,
            bd=0,
            cursor='hand2'
        )

        self.variable = variable
        self.minimum = minimum
        self.maximum = maximum
        self.step = step
        self.colors = colors
        self.callback = callback

        self.left = 14
        self.right = 336
        self.center = 19

        self.bind('<Button-1>', self.move)
        self.bind('<B1-Motion>', self.move)
        self.bind('<ButtonRelease-1>', self.move)

        self.bind('<Left>', lambda e: self.adjust(-1))
        self.bind('<Right>', lambda e: self.adjust(1))

        self.variable.trace_add('write', self.redraw)

        self.redraw()

    def move(self, event):
        self.focus_set()

        ratio = (
            (event.x - self.left) /
            (self.right - self.left)
        )

        ratio = max(0, min(1, ratio))

        value = self.minimum + ratio * (
            self.maximum - self.minimum
        )

        value = round(value / self.step) * self.step

        self.variable.set(
            max(self.minimum, min(self.maximum, value))
        )

        self.callback()

    def adjust(self, direction):
        value = self.variable.get() + direction * self.step

        self.variable.set(
            max(self.minimum, min(self.maximum, value))
        )

        self.callback()

    def redraw(self, *args):
        self.delete('all')

        width = self.right - self.left
        segments = len(self.colors) - 1

        # Gradient track
        for i in range(width + 1):
            ratio = i / width

            position = ratio * segments
            index = min(int(position), segments - 1)
            local_ratio = position - index

            color = interpolate(
                self.colors[index],
                self.colors[index + 1],
                local_ratio
            )

            x = self.left + i

            self.create_line(
                x, self.center - 5,
                x, self.center + 5,
                fill=color
            )

        # Rounded track edges
        self.create_oval(
            self.left - 5,
            self.center - 5,
            self.left + 5,
            self.center + 5,
            fill=self.colors[0],
            outline=''
        )

        self.create_oval(
            self.right - 5,
            self.center - 5,
            self.right + 5,
            self.center + 5,
            fill=self.colors[-1],
            outline=''
        )

        ratio = (
            (self.variable.get() - self.minimum) /
            (self.maximum - self.minimum)
        )

        x = self.left + ratio * width

        # Handle shadow
        self.create_oval(
            x - 13,
            self.center - 11,
            x + 13,
            self.center + 15,
            fill='#101116',
            outline=''
        )

        # Handle
        self.create_oval(
            x - 11,
            self.center - 11,
            x + 11,
            self.center + 11,
            fill='#ffffff',
            outline='#d9d9df',
            width=1
        )


def create_section(
    title,
    variable,
    suffix,
    minimum,
    maximum,
    step,
    colors,
    left_text,
    right_text,
    value_color
):
    card = tk.Frame(root, bg=CARD)
    card.pack(fill='x', padx=22, pady=6)

    header = tk.Frame(card, bg=CARD)
    header.pack(fill='x', padx=16, pady=(14, 0))

    tk.Label(
        header,
        text=title,
        font=('Sans', 12, 'bold'),
        bg=CARD,
        fg=TEXT
    ).pack(side='left')

    value_label = tk.Label(
        header,
        font=('Sans', 16, 'bold'),
        bg=CARD,
        fg=value_color
    )

    value_label.pack(side='right')

    def refresh(*args):
        value_label.config(
            text=str(variable.get()) + suffix
        )

    variable.trace_add('write', refresh)
    refresh()

    ModernSlider(
        card,
        variable,
        minimum,
        maximum,
        step,
        colors,
        update
    ).pack(pady=(8, 0))

    footer = tk.Frame(card, bg=CARD)
    footer.pack(fill='x', padx=22, pady=(0, 12))

    tk.Label(
        footer,
        text=left_text,
        font=('Sans', 9),
        bg=CARD,
        fg=MUTED
    ).pack(side='left')

    tk.Label(
        footer,
        text=right_text,
        font=('Sans', 9),
        bg=CARD,
        fg=MUTED
    ).pack(side='right')


def reset():
    temperature.set(3400)
    brightness.set(80)
    update()


# Header

header = tk.Frame(root, bg=BG)
header.pack(fill='x', padx=26, pady=(22, 12))

logo = tk.Canvas(
    header,
    width=48,
    height=48,
    bg=BG,
    highlightthickness=0
)

logo.pack(side='left', padx=(0, 12))

logo.create_oval(
    1, 1, 47, 47,
    fill='#252832',
    outline=''
)

logo.create_oval(
    10, 9, 36, 37,
    fill=ACCENT,
    outline=''
)

logo.create_oval(
    21, 5, 43, 28,
    fill='#252832',
    outline=''
)

heading = tk.Frame(header, bg=BG)
heading.pack(side='left')

tk.Label(
    heading,
    text='Iris Micro',
    font=('Sans', 22, 'bold'),
    bg=BG,
    fg=TEXT
).pack(anchor='w')

tk.Label(
    heading,
    text='Display comfort',
    font=('Sans', 10),
    bg=BG,
    fg=MUTED
).pack(anchor='w')


# Blue light

create_section(
    'Blue light',
    temperature,
    ' K',
    0,
    6500,
    100,
    ['#ff6534', '#ffcf91', '#83baff'],
    'Warmer',
    'Cooler',
    ACCENT
)


# Brightness

create_section(
    'Brightness',
    brightness,
    '%',
    0,
    100,
    1,
    ['#30323a', '#ffffff'],
    'Dimmer',
    'Brighter',
    TEXT
)


# Reset button

reset_button = tk.Button(
    root,
    text='Reset to defaults',
    command=reset,
    font=('Sans', 11, 'bold'),
    bg='#292d36',
    fg=TEXT,
    activebackground='#414651',
    activeforeground=TEXT,
    relief=tk.FLAT,
    bd=0,
    cursor='hand2',
    pady=10
)

reset_button.pack(
    fill='x',
    padx=22,
    pady=(12, 8)
)

reset_button.bind(
    '<Enter>',
    lambda e: reset_button.config(bg='#383d48')
)

reset_button.bind(
    '<Leave>',
    lambda e: reset_button.config(bg='#292d36')
)

tk.Label(
    root,
    text='Iris Micro  ·  Display control',
    font=('Sans', 9),
    bg=BG,
    fg=MUTED
).pack(pady=5)

root.after(100, apply)
root.mainloop()

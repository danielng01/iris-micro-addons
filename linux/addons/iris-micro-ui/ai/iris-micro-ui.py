#!/usr/bin/env python3
import tkinter as tk
import subprocess
import os
import logging
import sys
import json
import queue
import re
import threading
import urllib.error
import urllib.request
from pathlib import Path

logging.basicConfig(
    level=logging.DEBUG if '--debug' in sys.argv[1:] else logging.WARNING,
    format='%(asctime)s %(levelname)s %(message)s',
)
logger = logging.getLogger('iris-micro')
logger.debug('Starting %s', os.path.abspath(__file__))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(BASE_DIR, 'iris-micro.sh')
BG = '#111318'
CARD = '#1c1f26'
TEXT = '#f5f5f7'
MUTED = '#858995'
ACCENT = '#ffb76b'
OLLAMA_MODEL = 'gemma4:e4b'

root = tk.Tk()
root.title('Iris Micro')
root.geometry('440x545')
root.resizable(False, False)
root.configure(bg=BG)
CONFIG_DIR = os.path.join(os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config'), 'iris-micro')
ENV_FILE = os.path.join(CONFIG_DIR, 'settings.env')


def load_settings():
    try:
        with open(ENV_FILE, 'r') as f:
            for line in f:
                key, sep, value = line.strip().partition('=')
                if sep and key in ('IRIS_TEMPERATURE', 'IRIS_BRIGHTNESS'):
                    os.environ[key] = value
    except OSError:
        pass


def get_setting(key, default, minimum, maximum):
    try:
        return max(minimum, min(maximum, int(os.environ.get(key, default))))
    except ValueError:
        return default


load_settings()
temperature = tk.IntVar(value=get_setting('IRIS_TEMPERATURE', 3400, 1000, 6500))
brightness = tk.IntVar(value=get_setting('IRIS_BRIGHTNESS', 80, 10, 100))


def save_settings():
    os.environ['IRIS_TEMPERATURE'] = str(temperature.get())
    os.environ['IRIS_BRIGHTNESS'] = str(brightness.get())
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(ENV_FILE + '.tmp', 'w') as f:
            f.write('IRIS_TEMPERATURE=' + os.environ['IRIS_TEMPERATURE'] + '\n')
            f.write('IRIS_BRIGHTNESS=' + os.environ['IRIS_BRIGHTNESS'] + '\n')
        os.replace(ENV_FILE + '.tmp', ENV_FILE)
    except OSError as error:
        print('Unable to save settings:', error)

pending = None
process = None

LOGO_DATA = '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'
logo_original = tk.PhotoImage(data=LOGO_DATA)
logo_image = logo_original.subsample(2, 2)
root.iconphoto(True, logo_original)

def apply(on_started=None):
    global pending, process
    pending = None
    if process is not None and process.poll() is None:
        pending = root.after(50, apply, on_started)
        return
    logger.debug('Running %s with %s K and %s%% brightness', SCRIPT, temperature.get(), brightness.get())
    process = subprocess.Popen(['sh', SCRIPT, str(temperature.get()),
                                str(brightness.get())], cwd=BASE_DIR,
                               stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
    if on_started is not None:
        on_started(process)

def update():
    global pending
    save_settings()
    if pending is None:
        pending = root.after(80, apply)

def request_display_tool(command):
    tools = [
        ('set_brightness', 'percent', 10, 100,
         'Set screen brightness (яркост) in percent.'),
        ('set_blue_light', 'kelvin', 1000, 6500,
         'Set screen color temperature in Kelvin (синя светлина, цветна температура). '
         'Lower Kelvin means warmer colors and less blue light.'),
    ]
    payload = {
        'model': OLLAMA_MODEL,
        'stream': False,
        'think': False,
        'options': {'temperature': 0, 'num_predict': 256},
        'messages': [{'role': 'user', 'content': command}],
        'tools': [{
            'type': 'function',
            'function': {
                'name': name,
                'description': description,
                'parameters': {
                    'type': 'object',
                    'properties': {argument: {
                        'type': 'integer', 'minimum': minimum, 'maximum': maximum,
                        'description': description,
                    }},
                    'required': [argument],
                },
            },
        } for name, argument, minimum, maximum, description in tools],
    }
    request = urllib.request.Request(
        'http://127.0.0.1:11434/api/chat',
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
    )
    logger.debug('POST %s, model=%s, command=%r', request.full_url, OLLAMA_MODEL, command)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=30) as response:
        data = json.load(response)
    logger.debug('Ollama response: %s', json.dumps(data, ensure_ascii=False))
    calls = data.get('message', {}).get('tool_calls') or []
    if len(calls) == 1:
        function = calls[0].get('function', {})
        arguments = function.get('arguments', {})
        for name, argument, minimum, maximum, _ in tools:
            if function.get('name') == name:
                value = arguments.get(argument)
                if isinstance(value, str) and value.isdigit():
                    value = int(value)
                if type(value) is int and minimum <= value <= maximum:
                    return name, argument, value
    raise ValueError('The model did not return a valid tool call. Try “brightness to 40%” or “blue light to 2700 K”.')


def submit_command(event=None):
    command = command_entry.get().strip()
    if not command or command_button['state'] == tk.DISABLED:
        return
    command_button.config(state=tk.DISABLED)
    command_status.config(text='Thinking… (' + OLLAMA_MODEL + ')')
    result = queue.Queue()

    def worker():
        try:
            result.put(request_display_tool(command))
        except urllib.error.HTTPError as error:
            logger.error('Ollama HTTP %s', error.code)
            result.put('Run ollama pull ' + OLLAMA_MODEL + '.' if error.code == 404
                       else 'Ollama returned HTTP error ' + str(error.code) + '.')
        except OSError as error:
            logger.error('Ollama connection or read error: %s', error)
            result.put('Check that Ollama is running on port 11434.')
        except (ValueError, TypeError, AttributeError) as error:
            logger.error('Ollama response rejected: %s', error)
            result.put('The model did not return a valid tool call. Try “brightness to 40%” or “blue light to 2700 K”.')

    def finish(text):
        command_status.config(text=text)
        command_button.config(state=tk.NORMAL)

    def check_apply(child, stages):
        exit_code = child.poll()
        if exit_code is None:
            root.after(50, check_apply, child, stages)
            return
        finish(stages + ('\nDone' if exit_code == 0
                         else '\nFailed to apply settings (exit code ' + str(exit_code) + ').'))

    def invoke(name, value, selected, signature):
        global pending
        stages = selected + '\nCalling function: ' + signature
        command_status.config(text=stages)
        setting = brightness if name == 'set_brightness' else temperature
        setting.set(value)
        save_settings()
        if pending is not None:
            root.after_cancel(pending)
        apply(lambda child: check_apply(child, stages))

    def check_result():
        try:
            value = result.get_nowait()
        except queue.Empty:
            root.after(50, check_result)
            return
        if isinstance(value, str):
            finish(value)
            return
        name, argument, setting_value = value
        signature = f'{name}({argument}={setting_value})'
        selected = 'Selected function: ' + signature
        command_status.config(text=selected)
        root.after(250, invoke, name, setting_value, selected, signature)

    threading.Thread(target=worker, daemon=True).start()
    root.after(50, check_result)


def interpolate(a, b, ratio):
    x = [int(a[i:i+2], 16) for i in (1, 3, 5)]
    y = [int(b[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(round(v+(w-v)*ratio) for v,w in zip(x,y))

class ModernSlider(tk.Canvas):
    def __init__(self, parent, variable, maximum, step, colors, minimum=0):
        super().__init__(parent, width=350, height=38, bg=CARD,
                         highlightthickness=0, cursor='hand2', takefocus=True)
        self.variable = variable
        self.maximum = maximum
        self.minimum = minimum
        self.step = step
        self.left, self.right = 14, 336
        width = self.right-self.left
        for i in range(width+1):
            p = i/width*(len(colors)-1)
            j = min(int(p),len(colors)-2)
            color = interpolate(colors[j],colors[j+1],p-j)
            self.create_line(self.left+i,14,self.left+i,24,fill=color)
        for x,c in [(self.left,colors[0]),(self.right,colors[-1])]:
            self.create_oval(x-5,14,x+5,24,fill=c,outline='')
        self.handle = self.create_oval(0,8,22,30,fill='white',outline='#d9d9df')
        self.bind('<Button-1>', self.move)
        self.bind('<B1-Motion>', self.move)
        self.bind('<Left>', lambda e: self.adjust(-1))
        self.bind('<Right>', lambda e: self.adjust(1))
        variable.trace_add('write', self.redraw)
        self.redraw()

    def move(self, event):
        self.focus_set()
        ratio = max(0,min(1,(event.x-self.left)/(self.right-self.left)))
        self.variable.set(round((self.minimum+ratio*(self.maximum-self.minimum))/self.step)*self.step)
        update()

    def adjust(self, direction):
        self.variable.set(max(self.minimum,min(self.maximum,self.variable.get()+direction*self.step)))
        update()

    def redraw(self, *args):
        x = self.left+(self.right-self.left)*(self.variable.get()-self.minimum)/(self.maximum-self.minimum)
        self.coords(self.handle,x-11,8,x+11,30)

def section(title, variable, suffix, maximum, step, colors, left, right, accent, minimum=0):
    card = tk.Frame(root,bg=CARD)
    card.pack(fill='x',padx=22,pady=6)
    header = tk.Frame(card,bg=CARD)
    header.pack(fill='x',padx=16,pady=(14,0))
    tk.Label(header,text=title,font=('Sans',12,'bold'),bg=CARD,fg=TEXT).pack(side='left')
    value = tk.Label(header,font=('Sans',16,'bold'),bg=CARD,fg=accent)
    value.pack(side='right')
    def refresh(*args):
        value.config(text=str(variable.get())+suffix)
    variable.trace_add('write',refresh)
    refresh()
    ModernSlider(card,variable,maximum,step,colors,minimum).pack(pady=(8,0))
    footer = tk.Frame(card,bg=CARD)
    footer.pack(fill='x',padx=22,pady=(0,12))
    for text,side in [(left,'left'),(right,'right')]:
        tk.Label(footer,text=text,font=('Sans',9),bg=CARD,fg=MUTED).pack(side=side)

def reset():
    temperature.set(3400)
    brightness.set(80)
    update()

header = tk.Frame(root,bg=BG)
header.pack(fill='x',padx=26,pady=(22,12))
tk.Label(header,image=logo_image,bg=BG,bd=0).pack(side='left',padx=(0,12))
heading = tk.Frame(header,bg=BG)
heading.pack(side='left')
tk.Label(heading,text='Iris Micro',font=('Sans',22,'bold'),bg=BG,fg=TEXT).pack(anchor='w')
tk.Label(heading,text='Display comfort',font=('Sans',10),bg=BG,fg=MUTED).pack(anchor='w')
section('Blue light',temperature,' K',6500,100,['#ff6534','#ffcf91','#83baff'],'Warmer','Cooler',ACCENT,minimum=1000)
section('Brightness',brightness,'%',100,1,['#30323a','#ffffff'],'Dimmer','Brighter',TEXT,minimum=10)
button = tk.Button(root,text='Reset to defaults',command=reset,font=('Sans',11,'bold'),
                   bg='#292d36',fg=TEXT,activebackground='#414651',activeforeground=TEXT,
                   relief=tk.FLAT,bd=0,cursor='hand2',pady=10)
button.pack(fill='x',padx=22,pady=(12,8))
button.bind('<Enter>',lambda e: button.config(bg='#383d48'))
button.bind('<Leave>',lambda e: button.config(bg='#292d36'))
command_row = tk.Frame(root, bg=BG)
command_row.pack(fill='x', padx=22, pady=(5, 0))
command_entry = tk.Entry(command_row, bg=CARD, fg=TEXT, insertbackground=TEXT,
                         relief=tk.FLAT, font=('Sans', 11))
command_entry.pack(side='left', fill='x', expand=True, ipady=8)
command_entry.bind('<Return>', submit_command)
command_button = tk.Button(command_row, text='Run', command=submit_command,
                           bg='#292d36', fg=TEXT, relief=tk.FLAT, padx=10, pady=6)
command_button.pack(side='right', padx=(8, 0))
command_status = tk.Label(root, text='Examples: brightness to 40% · blue light to 2700 K', bg=BG, fg=MUTED,
                          wraplength=395, font=('Sans', 9))
command_status.pack(pady=(5, 0))


voice_process = None
VOICE_SEGMENT = re.compile(r'^\[[\d:.,]+\s+-->\s+[\d:.,]+\]\s*(.*)$')


def stop_listening():
    global voice_process
    child = voice_process
    voice_process = None
    if child is not None and child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()


def read_voice(output, events):
    with output:
        for raw_line in output:
            line = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', raw_line).strip()
            if not line:
                continue
            print('[Whisper raw] ' + line, flush=True)
            if 'Start speaking' in line:
                events.put(('ready', ''))
                continue
            if line.startswith(('###', 'whisper_', 'stream:', 'main:', 'init:', 'ggml_', 'system_info:', 'SDL')):
                continue
            match = VOICE_SEGMENT.match(line)
            transcript = (match[1] if match else line).strip()
            transcript = re.sub(r'\[[^\]]*\]|\([^)]*\)', '', transcript).strip()
            if not re.search(r'[A-Za-z0-9]', transcript):
                continue
            print('[Whisper] ' + transcript, flush=True)
            events.put(('preview', transcript))
            if re.search(r'\b(brightness|blue light|temperature|screen|display|brighter|dimmer|warmer|cooler)\b', transcript, re.I) and (re.search(r'\d', transcript) or re.search(r'\b(one|two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand)\b', transcript, re.I)):
                events.put(('transcript', transcript))
    events.put(('closed', ''))


def watch_voice(child, events):
    if child is not voice_process:
        return
    while True:
        try:
            kind, transcript = events.get_nowait()
        except queue.Empty:
            root.after(50, watch_voice, child, events)
            return

        if kind == 'ready':
            command_status.config(text='Listening… Say one display command.')
        elif kind == 'preview':
            command_entry.delete(0, tk.END)
            command_entry.insert(0, transcript)
            command_status.config(text='Heard: ' + transcript)
        elif kind == 'transcript':
            stop_listening()
            voice_button.config(text='Start listening')
            command_entry.delete(0, tk.END)
            command_entry.insert(0, transcript)
            command_button.config(state=tk.NORMAL)
            submit_command()
            return
        elif kind == 'closed':
            exit_code = child.poll()
            stop_listening()
            voice_button.config(text='Start listening')
            command_button.config(state=tk.NORMAL)
            command_status.config(text=f'Whisper stopped (exit: {exit_code}). Check the terminal.')
            return


def toggle_listening():
    global voice_process
    if voice_process is not None:
        stop_listening()
        voice_button.config(text='Start listening')
        command_button.config(state=tk.NORMAL)
        command_status.config(text='Microphone stopped.')
        return
    if command_button['state'] == tk.DISABLED:
        return

    whisper_dir = Path.home() / 'whisper.cpp'
    executable = whisper_dir / 'build/bin/whisper-stream'
    model = next((p for p in (whisper_dir / 'models/ggml-small.en.bin', whisper_dir / 'models/ggml-base.en.bin', whisper_dir / 'models/ggml-base.bin') if p.is_file()), whisper_dir / 'models/ggml-base.en.bin')
    for path in (executable, model):
        if not path.is_file():
            command_status.config(text=f'Missing Whisper file: {path.name}')
            print(f'Missing Whisper file: {path}', file=sys.stderr, flush=True)
            return

    try:
        voice_process = subprocess.Popen(
            [
                'stdbuf', '-o0', str(executable), '-m', str(model), '-l', 'en',
                '--no-gpu', '-t', '6', '--step', '1000', '--length', '5000',
            ],
            cwd=whisper_dir,
            env={**os.environ, 'SDL_AUDIODRIVER': 'alsa'},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            encoding='utf-8',
            errors='replace',
        )
    except OSError as error:
        command_status.config(text='Could not start Whisper. Check the terminal.')
        print(f'Could not start Whisper: {error}', file=sys.stderr, flush=True)
        return

    child = voice_process
    events = queue.Queue()
    command_button.config(state=tk.DISABLED)
    voice_button.config(text='Stop listening')
    command_status.config(text='Starting Whisper…')
    threading.Thread(target=read_voice, args=(child.stdout, events), daemon=True).start()
    root.after(50, watch_voice, child, events)


voice_button = tk.Button(command_row, text='Start listening', command=toggle_listening,
                         bg='#292d36', fg=TEXT, relief=tk.FLAT, padx=10, pady=6)
voice_button.pack(side='right', padx=(8, 0))


def on_close():
    global pending
    stop_listening()
    save_settings()
    if pending is not None:
        root.after_cancel(pending)
        pending = None
        if process is not None and process.poll() is None:
            root.after(50, on_close_pending)
            return
        apply()
    root.destroy()


def on_close_pending():
    if process is not None and process.poll() is None:
        root.after(50, on_close_pending)
        return
    apply()
    root.destroy()


# Global X11 shortcuts (independent of Tk window focus)
import ctypes as C
import ctypes.util

class XKeyEvent(C.Structure):
    _fields_ = [('type', C.c_int), ('serial', C.c_ulong),
                ('send_event', C.c_int), ('display', C.c_void_p),
                ('window', C.c_ulong), ('root', C.c_ulong),
                ('subwindow', C.c_ulong), ('time', C.c_ulong),
                ('x', C.c_int), ('y', C.c_int), ('x_root', C.c_int),
                ('y_root', C.c_int), ('state', C.c_uint),
                ('keycode', C.c_uint), ('same_screen', C.c_int)]

class XEvent(C.Union):
    _fields_ = [('type', C.c_int), ('key', XKeyEvent), ('pad', C.c_long * 24)]


def start_global_shortcuts():
    x = C.CDLL(ctypes.util.find_library('X11') or 'libX11.so.6')
    def bind(name, result, *args):
        f = getattr(x, name)
        f.restype = result
        f.argtypes = args
        return f
    D, U, I = C.c_void_p, C.c_ulong, C.c_int
    display = bind('XOpenDisplay', D, C.c_char_p)(None)
    if not display:
        raise RuntimeError('Cannot open X11 display')
    window = bind('XDefaultRootWindow', U, D)(display)
    keysym = bind('XStringToKeysym', U, C.c_char_p)
    keycode = bind('XKeysymToKeycode', C.c_ubyte, D, U)
    grab = bind('XGrabKey', I, D, I, C.c_uint, U, I, I, I)
    sync = bind('XSync', I, D, I)
    pending_events = bind('XPending', I, D)
    next_event = bind('XNextEvent', I, D, C.POINTER(XEvent))
    close = bind('XCloseDisplay', I, D)
    actions = {}
    errors = []
    handler_type = C.CFUNCTYPE(I, D, D)
    @handler_type
    def error_handler(d, event):
        errors.append(True)
        return 0
    set_handler = bind('XSetErrorHandler', D, D)
    old = set_handler(C.cast(error_handler, D))
    try:
        for modifiers, name, variable, delta, low, high in [
            (12, b'Up', temperature, 500, 1000, 6500),
            (12, b'Down', temperature, -500, 1000, 6500),
            (12, b'Prior', brightness, 10, 10, 100),
            (12, b'Next', brightness, -10, 10, 100),
            (4, b'Prior', temperature, 500, 1000, 6500),
            (4, b'Next', temperature, -500, 1000, 6500),
        ]:
            code = keycode(display, keysym(name))
            if not code:
                continue
            actions[(code, modifiers)] = (variable, delta, low, high)
            # Control + Alt, with Caps Lock / Num Lock ignored.
            for extra in (0, 2, 16, 18):
                grab(display, code, modifiers | extra, window, 0, 1, 1)
            sync(display, 0)
            if errors:
                print('Shortcut conflict:', name.decode(), flush=True)
                errors.clear()
    finally:
        set_handler(old)

    def poll():
        while pending_events(display):
            event = XEvent()
            next_event(display, C.byref(event))
            if event.type == 2:
                action = actions.get((event.key.keycode, event.key.state & 0xED))
                if action is None:
                    continue
                variable, delta, low, high = action
                variable.set(max(low, min(high, variable.get() + delta)))
                update()
        root.after(20, poll)

    root.after(20, poll)
    root.bind('<Destroy>', lambda e: close(display) if e.widget is root else None, add='+')

try:
    start_global_shortcuts()
except (OSError, RuntimeError) as error:
    print('Global shortcuts unavailable:', error, flush=True)

root.protocol('WM_DELETE_WINDOW', on_close)
update()
try:
    root.mainloop()
finally:
    stop_listening()

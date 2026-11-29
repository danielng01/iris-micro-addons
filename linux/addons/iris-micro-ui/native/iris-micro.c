
#define _POSIX_C_SOURCE 200809L

#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <limits.h>
#include <signal.h>

#define WIDTH 400
#define HEIGHT 280
#define SLIDER_X 30
#define SLIDER_W 340

static Display *display;
static Window window;
static GC gc;

static int temperature = 3400;
static int brightness = 80;
static int dragging = 0;

static char script_path[PATH_MAX];

static unsigned long background = 0x161616;
static unsigned long foreground = 0xFFFFFF;
static unsigned long accent = 0xE8A34D;
static unsigned long track = 0x444444;

static int clamp(int value, int min, int max)
{
    if (value < min) return min;
    if (value > max) return max;
    return value;
}

static void init_script_path(void)
{
    char executable[PATH_MAX];

    ssize_t len = readlink(
        "/proc/self/exe",
        executable,
        sizeof(executable) - 1
    );

    if (len < 0) {
        snprintf(
            script_path,
            sizeof(script_path),
            "./iris-micro.sh"
        );
        return;
    }

    executable[len] = '\0';

    char *slash = strrchr(executable, '/');

    if (slash)
        *slash = '\0';

    snprintf(
        script_path,
        sizeof(script_path),
        "%s/iris-micro.sh",
        executable
    );
}

static void apply_gamma(void)
{
    char temp[16];
    char bright[16];

    snprintf(temp, sizeof(temp), "%d", temperature);
    snprintf(bright, sizeof(bright), "%d", brightness);

    pid_t pid = fork();

    if (pid == 0) {

        execl(
            "/bin/sh",
            "sh",
            script_path,
            temp,
            bright,
            (char *)NULL
        );

        perror("Cannot execute iris-micro.sh");
        _exit(127);
    }

    if (pid < 0) {
        perror("fork");
        return;
    }

    int status;

    if (waitpid(pid, &status, 0) < 0) {
        perror("waitpid");
    }
}

static void rectangle(
    int x, int y, int w, int h,
    unsigned long color
)
{
    XSetForeground(display, gc, color);

    XFillRectangle(
        display, window, gc,
        x, y, w, h
    );
}

static void text(
    int x, int y,
    const char *value,
    unsigned long color
)
{
    XSetForeground(display, gc, color);

    XDrawString(
        display, window, gc,
        x, y, value, strlen(value)
    );
}

static void slider(
    int y, int value, int min, int max
)
{
    int position =
        (value - min) * SLIDER_W / (max - min);

    rectangle(SLIDER_X, y, SLIDER_W, 6, track);
    rectangle(SLIDER_X, y, position, 6, accent);

    XSetForeground(display, gc, accent);

    XFillArc(
        display, window, gc,
        SLIDER_X + position - 8,
        y - 5,
        16, 16,
        0, 360 * 64
    );
}

static void draw(void)
{
    char label[128];

    rectangle(0, 0, WIDTH, HEIGHT, background);

    text(30, 30, "IRIS MICRO", accent);

    snprintf(
        label, sizeof(label),
        "Color temperature: %d K",
        temperature
    );

    text(30, 65, label, foreground);

    slider(85, temperature, 1000, 6500);

    text(30, 115, "1000 K", foreground);
    text(330, 115, "6500 K", foreground);

    snprintf(
        label, sizeof(label),
        "Brightness: %d%%",
        brightness
    );

    text(30, 150, label, foreground);

    slider(170, brightness, 10, 100);

    text(30, 200, "10%", foreground);
    text(345, 200, "100%", foreground);

    rectangle(30, 225, 340, 35, track);

    text(180, 247, "Reset", foreground);

    XFlush(display);
}

static void update_slider(int x)
{
    int position = clamp(
        x - SLIDER_X, 0, SLIDER_W
    );

    int old_temperature = temperature;
    int old_brightness = brightness;

    if (dragging == 1) {
        temperature =
            1000 + position * 5500 / SLIDER_W;

        temperature =
            ((temperature + 50) / 100) * 100;
    }

    if (dragging == 2) {
        brightness =
            10 + position * 90 / SLIDER_W;
    }

    if (temperature != old_temperature ||
        brightness != old_brightness) {

        draw();
        apply_gamma();
    }
}

int main(void)
{
    init_script_path();

    if (access(script_path, R_OK) != 0) {
        fprintf(
            stderr,
            "Cannot find script: %s\n",
            script_path
        );
        return 1;
    }

    display = XOpenDisplay(NULL);

    if (!display) {
        fprintf(stderr, "Cannot open X11 display\n");
        return 1;
    }

    int screen = DefaultScreen(display);

    window = XCreateSimpleWindow(
        display,
        RootWindow(display, screen),
        100, 100,
        WIDTH, HEIGHT,
        0,
        background,
        background
    );

    XStoreName(display, window, "Iris Micro");

    XSizeHints hints = {0};

    hints.flags = PMinSize | PMaxSize;
    hints.min_width = WIDTH;
    hints.max_width = WIDTH;
    hints.min_height = HEIGHT;
    hints.max_height = HEIGHT;

    XSetWMNormalHints(display, window, &hints);

    XSelectInput(
        display,
        window,
        ExposureMask |
        ButtonPressMask |
        ButtonReleaseMask |
        PointerMotionMask
    );

    Atom wm_delete = XInternAtom(
        display, "WM_DELETE_WINDOW", False
    );

    XSetWMProtocols(
        display, window, &wm_delete, 1
    );

    gc = XCreateGC(display, window, 0, NULL);

    XMapWindow(display, window);

    XEvent event;

    while (1) {
        XNextEvent(display, &event);

        switch (event.type) {

            case Expose:
                draw();
                break;

            case ButtonPress: {
                if (event.xbutton.button != Button1)
                    break;

                int x = event.xbutton.x;
                int y = event.xbutton.y;

                if (y >= 70 && y <= 105) {
                    dragging = 1;
                    update_slider(x);
                }

                else if (y >= 155 && y <= 190) {
                    dragging = 2;
                    update_slider(x);
                }

                else if (
                    x >= 30 && x <= 370 &&
                    y >= 225 && y <= 260
                ) {
                    temperature = 6500;
                    brightness = 100;

                    draw();
                    apply_gamma();
                }

                break;
            }

            case MotionNotify:
                if (dragging) {

                    XEvent latest;

                    while (XCheckTypedWindowEvent(
                        display,
                        window,
                        MotionNotify,
                        &latest
                    )) {
                        event = latest;
                    }

                    update_slider(event.xmotion.x);
                }
                break;

            case ButtonRelease:
                if (event.xbutton.button == Button1)
                    dragging = 0;
                break;

            case ClientMessage:
                if ((Atom)event.xclient.data.l[0]
                    == wm_delete) {

                    XFreeGC(display, gc);
                    XDestroyWindow(display, window);
                    XCloseDisplay(display);

                    return 0;
                }
                break;
        }
    }
}

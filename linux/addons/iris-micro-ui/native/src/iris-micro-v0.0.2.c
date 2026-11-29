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
#include <errno.h>

#define WIDTH 440
#define HEIGHT 350

#define SLIDER_X 38
#define SLIDER_W 364

#define TEMP_Y 131
#define BRIGHT_Y 249

#define BG          0x111318
#define CARD        0x1C1F26
#define TEXT        0xF5F5F7
#define MUTED       0x858995
#define ACCENT      0xFFB76B
#define BUTTON      0x292D36
#define BUTTON_HOVER 0x393E49
#define GREEN       0x80C69A
#define RED         0xFF7777

static Display *display;
static Window window;
static Pixmap buffer;
static GC gc;

static XFontStruct *font_small;
static XFontStruct *font_normal;
static XFontStruct *font_title;
static XFontStruct *font_value;

static int temperature = 3400;
static int brightness = 80;
static int dragging = 0;
static int reset_hover = 0;
static int apply_status = 0;

static char script_path[PATH_MAX];

static int clamp(int value, int min, int max)
{
    if (value < min) return min;
    if (value > max) return max;

    return value;
}

static void init_script_path(void)
{
    ssize_t len = readlink(
        "/proc/self/exe",
        script_path,
        sizeof(script_path) - 1
    );

    if (len < 0 ||
        (size_t)len >= sizeof(script_path) - 1) {

        fprintf(stderr, "Cannot resolve executable path\n");
        exit(EXIT_FAILURE);
    }

    script_path[len] = '\0';

    char *slash = strrchr(script_path, '/');

    if (!slash) {
        fprintf(stderr, "Invalid executable path\n");
        exit(EXIT_FAILURE);
    }

    const char suffix[] = "/iris-micro.sh";

    if ((size_t)(slash - script_path) + sizeof(suffix)
        > sizeof(script_path)) {

        fprintf(stderr, "Script path too long\n");
        exit(EXIT_FAILURE);
    }

    memcpy(slash, suffix, sizeof(suffix));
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
        apply_status = -1;
        return;
    }

    int status;
    pid_t result;

    do {
        result = waitpid(pid, &status, 0);
    } while (result < 0 && errno == EINTR);

    if (result < 0) {
        perror("waitpid");
        apply_status = -1;
        return;
    }

    if (WIFEXITED(status) &&
        WEXITSTATUS(status) == 0) {

        apply_status = 1;
    }
    else {
        apply_status = -1;
        fprintf(stderr, "Failed to apply gamma\n");
    }
}

static void rectangle(
    int x, int y,
    int w, int h,
    unsigned long color
)
{
    if (w <= 0 || h <= 0)
        return;

    XSetForeground(display, gc, color);

    XFillRectangle(
        display, buffer, gc,
        x, y, w, h
    );
}

static void circle(
    int x, int y,
    int radius,
    unsigned long color
)
{
    XSetForeground(display, gc, color);

    XFillArc(
        display, buffer, gc,
        x - radius,
        y - radius,
        radius * 2,
        radius * 2,
        0, 360 * 64
    );
}

static void rounded_rectangle(
    int x, int y,
    int w, int h,
    int radius,
    unsigned long color
)
{
    radius = clamp(
        radius, 0,
        (w < h ? w : h) / 2
    );

    rectangle(
        x + radius, y,
        w - radius * 2, h,
        color
    );

    rectangle(
        x, y + radius,
        w, h - radius * 2,
        color
    );

    circle(x + radius, y + radius, radius, color);

    circle(
        x + w - radius,
        y + radius,
        radius, color
    );

    circle(
        x + radius,
        y + h - radius,
        radius, color
    );

    circle(
        x + w - radius,
        y + h - radius,
        radius, color
    );
}

static void text(
    int x, int y,
    const char *value,
    unsigned long color,
    XFontStruct *font
)
{
    XSetForeground(display, gc, color);
    XSetFont(display, gc, font->fid);

    XDrawString(
        display, buffer, gc,
        x, y,
        value, (int)strlen(value)
    );
}

static void text_right(
    int x, int y,
    const char *value,
    unsigned long color,
    XFontStruct *font
)
{
    int width = XTextWidth(
        font, value, (int)strlen(value)
    );

    text(x - width, y, value, color, font);
}

static void text_center(
    int x, int y,
    const char *value,
    unsigned long color,
    XFontStruct *font
)
{
    int width = XTextWidth(
        font, value, (int)strlen(value)
    );

    text(x - width / 2, y, value, color, font);
}

static XFontStruct *load_font(const char *name)
{
    XFontStruct *font = XLoadQueryFont(
        display, name
    );

    if (!font)
        font = XLoadQueryFont(display, "fixed");

    if (!font) {
        fprintf(stderr, "Cannot load X11 font\n");
        exit(EXIT_FAILURE);
    }

    return font;
}

static unsigned long mix_color(
    unsigned long a,
    unsigned long b,
    double t
)
{
    int ar = (a >> 16) & 255;
    int ag = (a >> 8) & 255;
    int ab = a & 255;

    int br = (b >> 16) & 255;
    int bg = (b >> 8) & 255;
    int bb = b & 255;

    int r = ar + (int)((br - ar) * t);
    int g = ag + (int)((bg - ag) * t);
    int blue = ab + (int)((bb - ab) * t);

    return
        ((unsigned long)r << 16) |
        ((unsigned long)g << 8) |
        (unsigned long)blue;
}

static unsigned long temperature_color(double t)
{
    if (t < 0.45) {

        return mix_color(
            0xFF752C,
            0xFFC17A,
            t / 0.45
        );
    }

    return mix_color(
        0xFFC17A,
        0xC6DEFF,
        (t - 0.45) / 0.55
    );
}

static void gradient_slider(
    int y,
    int value,
    int min,
    int max,
    int is_temperature
)
{
    int position =
        (value - min) * SLIDER_W / (max - min);

    for (int i = 0; i < SLIDER_W; i++) {

        double t =
            (double)i / (SLIDER_W - 1);

        unsigned long color;

        if (is_temperature) {
            color = temperature_color(t);
        }
        else {
            color = mix_color(
                0x383B43,
                0xF5F5F7,
                t
            );
        }

        rectangle(
            SLIDER_X + i,
            y - 4,
            1, 8,
            color
        );
    }

    unsigned long left_color =
        is_temperature ? 0xFF752C : 0x383B43;

    unsigned long right_color =
        is_temperature ? 0xC6DEFF : 0xF5F5F7;

    circle(
        SLIDER_X,
        y, 4,
        left_color
    );

    circle(
        SLIDER_X + SLIDER_W,
        y, 4,
        right_color
    );

    int knob_x = SLIDER_X + position;

    /* Slider handle shadow */

    circle(knob_x, y + 2, 12, 0x101115);

    /* Dark outline */

    circle(knob_x, y, 11, BG);

    /* White handle */

    circle(knob_x, y, 8, TEXT);
}

static void draw_header(void)
{
    /* Crescent moon logo */

    circle(38, 36, 11, ACCENT);
    circle(43, 31, 10, BG);

    text(
        58, 37,
        "Iris Micro",
        TEXT,
        font_title
    );

    text(
        58, 54,
        "DISPLAY COMFORT",
        MUTED,
        font_small
    );

    rounded_rectangle(
        340, 23,
        76, 24,
        12, CARD
    );

    const char *status_text = "Ready";
    unsigned long status_color = MUTED;

    if (apply_status == 1) {
        status_text = "Active";
        status_color = GREEN;
    }

    if (apply_status == -1) {
        status_text = "Error";
        status_color = RED;
    }

    circle(352, 35, 3, status_color);

    text(
        361, 39,
        status_text,
        status_color,
        font_small
    );
}

static void draw_temperature(void)
{
    char label[64];

    rounded_rectangle(
        20, 76,
        400, 108,
        14, CARD
    );

    text(
        36, 101,
        "COLOR TEMPERATURE",
        MUTED,
        font_small
    );

    snprintf(
        label, sizeof(label),
        "%d K", temperature
    );

    text_right(
        402, 108,
        label,
        ACCENT,
        font_value
    );

    gradient_slider(
        TEMP_Y,
        temperature,
        1000, 6500,
        1
    );

    text(
        36, 162,
        "1000 K - Warm",
        MUTED,
        font_small
    );

    text_right(
        404, 162,
        "6500 K - Cool",
        MUTED,
        font_small
    );
}

static void draw_brightness(void)
{
    char label[64];

    rounded_rectangle(
        20, 196,
        400, 98,
        14, CARD
    );

    text(
        36, 222,
        "BRIGHTNESS",
        MUTED,
        font_small
    );

    snprintf(
        label, sizeof(label),
        "%d%%", brightness
    );

    text_right(
        402, 229,
        label,
        TEXT,
        font_value
    );

    gradient_slider(
        BRIGHT_Y,
        brightness,
        10, 100,
        0
    );

    text(
        36, 278,
        "10% - Dim",
        MUTED,
        font_small
    );

    text_right(
        404, 278,
        "100% - Bright",
        MUTED,
        font_small
    );
}

static void draw_reset(void)
{
    rounded_rectangle(
        20, 306,
        400, 30,
        8,
        reset_hover ? BUTTON_HOVER : BUTTON
    );

    text_center(
        WIDTH / 2,
        326,
        "Reset to normal",
        TEXT,
        font_normal
    );
}

static void draw(void)
{
    rectangle(
        0, 0,
        WIDTH, HEIGHT,
        BG
    );

    draw_header();
    draw_temperature();
    draw_brightness();
    draw_reset();

    /* Double buffering prevents flickering */

    XCopyArea(
        display,
        buffer,
        window,
        gc,
        0, 0,
        WIDTH, HEIGHT,
        0, 0
    );

    XFlush(display);
}

static void update_slider(int x)
{
    int position = clamp(
        x - SLIDER_X,
        0, SLIDER_W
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
        draw();
    }
}

static int inside_reset(int x, int y)
{
    return
        x >= 20 && x <= 420 &&
        y >= 306 && y <= 336;
}

static void update_hover(int x, int y)
{
    int hover = inside_reset(x, y);

    if (hover != reset_hover) {

        reset_hover = hover;
        draw();
    }
}

static void cleanup(void)
{
    XFreeFont(display, font_small);
    XFreeFont(display, font_normal);
    XFreeFont(display, font_title);
    XFreeFont(display, font_value);

    XFreePixmap(display, buffer);
    XFreeGC(display, gc);

    XDestroyWindow(display, window);
    XCloseDisplay(display);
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

        return EXIT_FAILURE;
    }

    display = XOpenDisplay(NULL);

    if (!display) {
        fprintf(stderr, "Cannot open X11 display\n");
        return EXIT_FAILURE;
    }

    int screen = DefaultScreen(display);

    int screen_width = DisplayWidth(
        display, screen
    );

    int screen_height = DisplayHeight(
        display, screen
    );

    window = XCreateSimpleWindow(
        display,
        RootWindow(display, screen),
        (screen_width - WIDTH) / 2,
        (screen_height - HEIGHT) / 2,
        WIDTH, HEIGHT,
        0, BG, BG
    );

    XStoreName(
        display, window,
        "Iris Micro"
    );

    XSizeHints hints = {0};

    hints.flags =
        PMinSize | PMaxSize | PPosition;

    hints.x = (screen_width - WIDTH) / 2;
    hints.y = (screen_height - HEIGHT) / 2;

    hints.min_width = WIDTH;
    hints.max_width = WIDTH;
    hints.min_height = HEIGHT;
    hints.max_height = HEIGHT;

    XSetWMNormalHints(
        display, window, &hints
    );

    XClassHint class_hint;

    class_hint.res_name = "iris-micro";
    class_hint.res_class = "IrisMicro";

    XSetClassHint(
        display, window, &class_hint
    );

    XSelectInput(
        display,
        window,
        ExposureMask |
        ButtonPressMask |
        ButtonReleaseMask |
        PointerMotionMask |
        LeaveWindowMask
    );

    Atom wm_delete = XInternAtom(
        display,
        "WM_DELETE_WINDOW",
        False
    );

    XSetWMProtocols(
        display, window,
        &wm_delete, 1
    );

    gc = XCreateGC(
        display, window,
        0, NULL
    );

    buffer = XCreatePixmap(
        display,
        window,
        WIDTH, HEIGHT,
        DefaultDepth(display, screen)
    );

    font_small = load_font(
        "-*-helvetica-medium-r-normal--10-*-*-*-*-*-*-*"
    );

    font_normal = load_font(
        "-*-helvetica-medium-r-normal--14-*-*-*-*-*-*-*"
    );

    font_title = load_font(
        "-*-helvetica-bold-r-normal--20-*-*-*-*-*-*-*"
    );

    font_value = load_font(
        "-*-helvetica-bold-r-normal--24-*-*-*-*-*-*-*"
    );

    XMapWindow(display, window);

    XEvent event;

    while (1) {

        XNextEvent(display, &event);

        switch (event.type) {

            case Expose:

                if (event.xexpose.count == 0)
                    draw();

                break;

            case ButtonPress: {

                if (event.xbutton.button != Button1)
                    break;

                int x = event.xbutton.x;
                int y = event.xbutton.y;

                if (
                    x >= SLIDER_X - 14 &&
                    x <= SLIDER_X + SLIDER_W + 14 &&
                    y >= TEMP_Y - 20 &&
                    y <= TEMP_Y + 20
                ) {

                    dragging = 1;
                    update_slider(x);
                }

                else if (
                    x >= SLIDER_X - 14 &&
                    x <= SLIDER_X + SLIDER_W + 14 &&
                    y >= BRIGHT_Y - 20 &&
                    y <= BRIGHT_Y + 20
                ) {

                    dragging = 2;
                    update_slider(x);
                }

                else if (inside_reset(x, y)) {

                    temperature = 6500;
                    brightness = 100;

                    draw();
                    apply_gamma();
                    draw();
                }

                break;
            }

            case MotionNotify:

                /* Discard outdated motion events */

                while (
                    XCheckTypedWindowEvent(
                        display,
                        window,
                        MotionNotify,
                        &event
                    )
                ) {}

                if (dragging) {

                    update_slider(
                        event.xmotion.x
                    );
                }
                else {

                    update_hover(
                        event.xmotion.x,
                        event.xmotion.y
                    );
                }

                break;

            case ButtonRelease:

                if (event.xbutton.button == Button1) {

                    if (dragging) {

                        update_slider(
                            event.xbutton.x
                        );
                    }

                    dragging = 0;

                    update_hover(
                        event.xbutton.x,
                        event.xbutton.y
                    );
                }

                break;

            case LeaveNotify:

                if (reset_hover) {

                    reset_hover = 0;
                    draw();
                }

                break;

            case ClientMessage:

                if (
                    (Atom)event.xclient.data.l[0]
                    == wm_delete
                ) {

                    cleanup();
                    return EXIT_SUCCESS;
                }

                break;
        }
    }
}

#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <libinput.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static volatile sig_atomic_t running = 1;

static void handle_signal(int sig) {
    (void)sig;
    running = 0;
}

static int open_restricted(const char *path, int flags, void *user_data) {
    (void)user_data;
    (void)flags;
    int fd = open(path, O_RDONLY | O_NONBLOCK | O_CLOEXEC);
    return fd < 0 ? -errno : fd;
}

static void close_restricted(int fd, void *user_data) {
    (void)user_data;
    close(fd);
}

static const struct libinput_interface li_interface = {
    .open_restricted = open_restricted,
    .close_restricted = close_restricted,
};

static void print_json_escaped(const char *s) {
    putchar('"');
    for (; *s; s++) {
        if (*s == '"' || *s == '\\') {
            putchar('\\');
            putchar(*s);
        } else if ((unsigned char)*s >= 0x20) {
            putchar(*s);
        }
    }
    putchar('"');
}

static void handle_events(struct libinput *li) {
    struct libinput_event *ev;
    while ((ev = libinput_get_event(li)) != NULL) {
        enum libinput_event_type type = libinput_event_get_type(ev);

        switch (type) {
            case LIBINPUT_EVENT_DEVICE_ADDED: {
                struct libinput_device *dev = libinput_event_get_device(ev);
                const char *name = libinput_device_get_name(dev);
                printf("{\"type\":\"device_added\",\"name\":");
                print_json_escaped(name ? name : "unknown");
                printf("}\n");
                break;
            }
            case LIBINPUT_EVENT_DEVICE_REMOVED: {
                struct libinput_device *dev = libinput_event_get_device(ev);
                const char *name = libinput_device_get_name(dev);
                printf("{\"type\":\"device_removed\",\"name\":");
                print_json_escaped(name ? name : "unknown");
                printf("}\n");
                break;
            }
            case LIBINPUT_EVENT_GESTURE_SWIPE_BEGIN: {
                struct libinput_event_gesture *gev = libinput_event_get_gesture_event(ev);
                printf("{\"type\":\"swipe_begin\",\"fingers\":%d,\"time\":%llu}\n",
                       libinput_event_gesture_get_finger_count(gev),
                       (unsigned long long)libinput_event_gesture_get_time_usec(gev));
                break;
            }
            case LIBINPUT_EVENT_GESTURE_SWIPE_UPDATE: {
                struct libinput_event_gesture *gev = libinput_event_get_gesture_event(ev);
                printf("{\"type\":\"swipe_update\",\"fingers\":%d,\"dx\":%.4f,\"dy\":%.4f,\"dx_raw\":%.4f,\"dy_raw\":%.4f,\"time\":%llu}\n",
                       libinput_event_gesture_get_finger_count(gev),
                       libinput_event_gesture_get_dx(gev),
                       libinput_event_gesture_get_dy(gev),
                       libinput_event_gesture_get_dx_unaccelerated(gev),
                       libinput_event_gesture_get_dy_unaccelerated(gev),
                       (unsigned long long)libinput_event_gesture_get_time_usec(gev));
                break;
            }
            case LIBINPUT_EVENT_GESTURE_SWIPE_END: {
                struct libinput_event_gesture *gev = libinput_event_get_gesture_event(ev);
                printf("{\"type\":\"swipe_end\",\"fingers\":%d,\"cancelled\":%s,\"time\":%llu}\n",
                       libinput_event_gesture_get_finger_count(gev),
                       libinput_event_gesture_get_cancelled(gev) ? "true" : "false",
                       (unsigned long long)libinput_event_gesture_get_time_usec(gev));
                break;
            }
            case LIBINPUT_EVENT_GESTURE_PINCH_BEGIN: {
                struct libinput_event_gesture *gev = libinput_event_get_gesture_event(ev);
                printf("{\"type\":\"pinch_begin\",\"fingers\":%d,\"time\":%llu}\n",
                       libinput_event_gesture_get_finger_count(gev),
                       (unsigned long long)libinput_event_gesture_get_time_usec(gev));
                break;
            }
            case LIBINPUT_EVENT_GESTURE_PINCH_UPDATE: {
                struct libinput_event_gesture *gev = libinput_event_get_gesture_event(ev);
                printf("{\"type\":\"pinch_update\",\"fingers\":%d,\"dx\":%.4f,\"dy\":%.4f,\"scale\":%.5f,\"angle\":%.4f,\"time\":%llu}\n",
                       libinput_event_gesture_get_finger_count(gev),
                       libinput_event_gesture_get_dx(gev),
                       libinput_event_gesture_get_dy(gev),
                       libinput_event_gesture_get_scale(gev),
                       libinput_event_gesture_get_angle_delta(gev),
                       (unsigned long long)libinput_event_gesture_get_time_usec(gev));
                break;
            }
            case LIBINPUT_EVENT_GESTURE_PINCH_END: {
                struct libinput_event_gesture *gev = libinput_event_get_gesture_event(ev);
                printf("{\"type\":\"pinch_end\",\"fingers\":%d,\"scale\":%.5f,\"cancelled\":%s,\"time\":%llu}\n",
                       libinput_event_gesture_get_finger_count(gev),
                       libinput_event_gesture_get_scale(gev),
                       libinput_event_gesture_get_cancelled(gev) ? "true" : "false",
                       (unsigned long long)libinput_event_gesture_get_time_usec(gev));
                break;
            }
            case LIBINPUT_EVENT_GESTURE_HOLD_BEGIN: {
                struct libinput_event_gesture *gev = libinput_event_get_gesture_event(ev);
                printf("{\"type\":\"hold_begin\",\"fingers\":%d,\"time\":%llu}\n",
                       libinput_event_gesture_get_finger_count(gev),
                       (unsigned long long)libinput_event_gesture_get_time_usec(gev));
                break;
            }
            case LIBINPUT_EVENT_GESTURE_HOLD_END: {
                struct libinput_event_gesture *gev = libinput_event_get_gesture_event(ev);
                printf("{\"type\":\"hold_end\",\"fingers\":%d,\"cancelled\":%s,\"time\":%llu}\n",
                       libinput_event_gesture_get_finger_count(gev),
                       libinput_event_gesture_get_cancelled(gev) ? "true" : "false",
                       (unsigned long long)libinput_event_gesture_get_time_usec(gev));
                break;
            }
            case LIBINPUT_EVENT_POINTER_SCROLL_FINGER: {
                struct libinput_event_pointer *pev = libinput_event_get_pointer_event(ev);
                double dx = 0.0, dy = 0.0;
                if (libinput_event_pointer_has_axis(pev, LIBINPUT_POINTER_AXIS_SCROLL_HORIZONTAL)) {
                    dx = libinput_event_pointer_get_scroll_value(pev, LIBINPUT_POINTER_AXIS_SCROLL_HORIZONTAL);
                }
                if (libinput_event_pointer_has_axis(pev, LIBINPUT_POINTER_AXIS_SCROLL_VERTICAL)) {
                    dy = libinput_event_pointer_get_scroll_value(pev, LIBINPUT_POINTER_AXIS_SCROLL_VERTICAL);
                }
                printf("{\"type\":\"scroll_finger\",\"dx\":%.4f,\"dy\":%.4f,\"time\":%llu}\n",
                       dx, dy,
                       (unsigned long long)libinput_event_pointer_get_time_usec(pev));
                break;
            }
            default:
                break;
        }

        libinput_event_destroy(ev);
    }
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "Usage: %s /dev/input/eventX [...]\n", argv[0]);
        return 2;
    }

    setvbuf(stdout, NULL, _IOLBF, 0);

    struct sigaction sa;
    memset(&sa, 0, sizeof(sa));
    sa.sa_handler = handle_signal;
    sigaction(SIGINT, &sa, NULL);
    sigaction(SIGTERM, &sa, NULL);

    struct libinput *li = libinput_path_create_context(&li_interface, NULL);
    if (!li) {
        fprintf(stderr, "Failed to create libinput context\n");
        return 1;
    }

    int added = 0;
    for (int i = 1; i < argc; i++) {
        struct libinput_device *dev = libinput_path_add_device(li, argv[i]);
        if (!dev) {
            fprintf(stderr, "Failed to add device %s\n", argv[i]);
        } else {
            added++;
        }
    }

    if (added == 0) {
        libinput_unref(li);
        return 1;
    }

    libinput_dispatch(li);
    handle_events(li);

    struct pollfd pfd = {
        .fd = libinput_get_fd(li),
        .events = POLLIN,
        .revents = 0,
    };

    while (running) {
        int rc = poll(&pfd, 1, 500);
        if (rc < 0) {
            if (errno == EINTR) continue;
            break;
        }
        if (rc > 0 && (pfd.revents & POLLIN)) {
            if (libinput_dispatch(li) < 0) break;
            handle_events(li);
        }
    }

    libinput_unref(li);
    return 0;
}

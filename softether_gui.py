#!/usr/bin/env python3
"""
Minimal SoftEther VPN Client GUI.

Wraps `vpncmd` to manage ONE saved connection profile.

Prerequisites:
  - The SoftEther VPN Client service (vpnclient) must already be running
    (use the "Start vpnclient" button, or `sudo ./vpnclient start` manually).
  - The first time you run this GUI, click "Locate vpncmd..." and browse to
    the folder where you ran `make` (the one containing the vpncmd binary).
    That location is remembered for next time.
"""

import json
import os
import subprocess
import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog, messagebox, ttk

ACCOUNT_NAME = "MyVPN"
NIC_NAME = "VPN"
CONFIG_FILE = os.path.expanduser("~/.softether_gui_config.json")
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
IFACE_SCRIPT = os.path.join(SCRIPT_DIR, "setup-softether-iface.sh")

# --- Earth-tone dark palette --------------------------------------------------
BG = "#1B1B16"                    # window background (warm near-black)
SURFACE_VARIANT = "#2E3226"       # entry fields, log background (dark moss)
PRIMARY = "#8A9A7B"                # sage green accent (filled buttons)
PRIMARY_HOVER = "#9FAE90"
PRIMARY_PRESSED = "#6E805F"
ON_PRIMARY = "#20291B"             # dark text on sage buttons
SECONDARY_CONTAINER = "#54503F"    # warm taupe (tonal buttons)
SECONDARY_HOVER = "#68624D"
SECONDARY_PRESSED = "#443F31"
ON_SECONDARY_CONTAINER = "#E8E3D3"
ON_SURFACE = "#E5E1D3"             # warm off-white body text
ON_SURFACE_VARIANT = "#B9B6A6"     # muted labels
OUTLINE = "#8C8873"

SUCCESS = "#5C7A4A"                 # deeper olive green - command ran clean
SUCCESS_HOVER = "#6E8F59"
SUCCESS_PRESSED = "#4A6339"
ON_SUCCESS = "#F1F5EC"

ERROR = "#8C4A42"                   # muted terracotta - command failed
ERROR_HOVER = "#A15D54"
ERROR_PRESSED = "#703B35"
ON_ERROR = "#F5E9E7"


def load_config():
    try:
        with open(CONFIG_FILE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_config(data):
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f)


class RoundedButton(tk.Canvas):
    """A small clickable canvas that draws itself as a rounded pill button."""

    def __init__(self, parent, text, command=None, bg=PRIMARY, fg=ON_PRIMARY,
                 hover_bg=PRIMARY_HOVER, pressed_bg=PRIMARY_PRESSED,
                 font=("Sans", 10, "bold"), radius=16, padx=18, pady=9, width=None):
        f = tkfont.Font(font=font)
        w = width if width is not None else f.measure(text) + padx * 2
        h = f.metrics("linespace") + pady * 2
        super().__init__(parent, width=w, height=h, bg=BG, highlightthickness=0, bd=0, cursor="hand2")

        self.command = command
        self.bg_color = bg
        self.hover_color = hover_bg
        self.pressed_color = pressed_bg
        self.base_bg, self.base_hover, self.base_pressed = bg, hover_bg, pressed_bg

        points = [
            2 + radius, 2, w - 2 - radius, 2, w - 2, 2, w - 2, 2 + radius,
            w - 2, h - 2 - radius, w - 2, h - 2, w - 2 - radius, h - 2, 2 + radius, h - 2,
            2, h - 2, 2, h - 2 - radius, 2, 2 + radius, 2, 2,
        ]
        self.shape = self.create_polygon(points, smooth=True, fill=bg, outline=bg)
        self.create_text(w / 2, h / 2, text=text, fill=fg, font=font)

        for seq, handler in (
            ("<Enter>", self._on_enter),
            ("<Leave>", self._on_leave),
            ("<ButtonPress-1>", self._on_press),
            ("<ButtonRelease-1>", self._on_release),
        ):
            self.bind(seq, handler)

    def _on_enter(self, _event):
        self.itemconfig(self.shape, fill=self.hover_color, outline=self.hover_color)

    def _on_leave(self, _event):
        self.itemconfig(self.shape, fill=self.bg_color, outline=self.bg_color)

    def _on_press(self, _event):
        self.itemconfig(self.shape, fill=self.pressed_color, outline=self.pressed_color)

    def _on_release(self, _event):
        self.itemconfig(self.shape, fill=self.hover_color, outline=self.hover_color)
        if self.command:
            self.command()

    def set_status(self, status):
        """status: 'success', 'error', or None to reset to the button's normal colors."""
        if status == "success":
            bg, hover, pressed = SUCCESS, SUCCESS_HOVER, SUCCESS_PRESSED
        elif status == "error":
            bg, hover, pressed = ERROR, ERROR_HOVER, ERROR_PRESSED
        else:
            bg, hover, pressed = self.base_bg, self.base_hover, self.base_pressed
        self.bg_color, self.hover_color, self.pressed_color = bg, hover, pressed
        self.itemconfig(self.shape, fill=bg, outline=bg)


def filled_button(parent, text, command, width=None):
    return RoundedButton(parent, text, command, bg=PRIMARY, fg=ON_PRIMARY,
                          hover_bg=PRIMARY_HOVER, pressed_bg=PRIMARY_PRESSED, width=width)


def tonal_button(parent, text, command, width=None):
    return RoundedButton(parent, text, command, bg=SECONDARY_CONTAINER, fg=ON_SECONDARY_CONTAINER,
                          hover_bg=SECONDARY_HOVER, pressed_bg=SECONDARY_PRESSED, width=width)


def apply_theme(root):
    root.configure(bg=BG)
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure("TFrame", background=BG)
    style.configure("TLabel", background=BG, foreground=ON_SURFACE, font=("Sans", 10))
    style.configure("Header.TLabel", background=BG, foreground=PRIMARY, font=("Sans", 11, "bold"))
    style.configure("Muted.TLabel", background=BG, foreground=ON_SURFACE_VARIANT, font=("Sans", 9))

    style.configure(
        "TEntry", fieldbackground=SURFACE_VARIANT, foreground=ON_SURFACE, insertcolor=ON_SURFACE,
        bordercolor=OUTLINE, lightcolor=SURFACE_VARIANT, darkcolor=SURFACE_VARIANT, padding=6, borderwidth=1,
    )
    style.map("TEntry", bordercolor=[("focus", PRIMARY)])

    style.configure(
        "TCheckbutton", background=BG, foreground=ON_SURFACE, font=("Sans", 10),
        indicatorbackground=SURFACE_VARIANT, indicatordiameter=14,
    )
    style.map("TCheckbutton", indicatorbackground=[("selected", PRIMARY)], background=[("active", BG)])

    style.configure("Vertical.TScrollbar", background=SURFACE_VARIANT, troughcolor=BG, bordercolor=BG)


class App:
    def __init__(self, root):
        self.root = root
        root.title("SoftEther Quick Connect")
        root.minsize(480, 480)
        apply_theme(root)

        self.config = load_config()
        self.vpncmd_dir = self.config.get("vpncmd_dir", "")

        root.grid_rowconfigure(0, weight=0)
        root.grid_rowconfigure(1, weight=1)
        root.grid_columnconfigure(0, weight=1)

        top = ttk.Frame(root, padding=16)
        top.grid(row=0, column=0, sticky="w")

        ttk.Label(top, text="vpncmd folder", style="Header.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4)
        )
        self.dir_label = ttk.Label(top, text=self.vpncmd_dir or "(not set)", style="Muted.TLabel")
        self.dir_label.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 4))
        tonal_button(top, "Locate vpncmd...", self.safe(self.locate_vpncmd)).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(0, 14)
        )

        labels = ["Username", "Password", "Hub Name", "Server IP", "Port", "Max TCP Connections"]
        self.vars = {}
        for i, label in enumerate(labels, start=3):
            ttk.Label(top, text=label + ":").grid(row=i, column=0, sticky="w", pady=4, padx=(0, 10))
            var = tk.StringVar()
            show = "*" if label == "Password" else ""
            ttk.Entry(top, textvariable=var, show=show, width=30).grid(row=i, column=1, pady=4, sticky="w")
            self.vars[label] = var
        self.vars["Port"].set("443")
        self.vars["Max TCP Connections"].set("1")

        last = self.config.get("last_settings", {})
        for label in labels:
            if last.get(label):
                self.vars[label].set(last[label])

        self.encrypt = tk.BooleanVar(value=last.get("encrypt", True))
        self.compress = tk.BooleanVar(value=last.get("compress", False))
        ttk.Checkbutton(top, text="Use Encryption", variable=self.encrypt).grid(
            row=9, column=0, columnspan=2, sticky="w", pady=(10, 2)
        )
        ttk.Checkbutton(top, text="Use Compression", variable=self.compress).grid(
            row=10, column=0, columnspan=2, sticky="w", pady=2
        )

        btns = ttk.Frame(top)
        btns.grid(row=11, column=0, columnspan=2, pady=(14, 4), sticky="w")

        button_labels = [
            "Start vpnclient", "Save Settings", "Connect", "Configure Interface",
            "Disconnect", "Stop vpnclient", "Status",
        ]
        button_font = tkfont.Font(font=("Sans", 10, "bold"))
        btn_w = max(button_font.measure(t) for t in button_labels) + 18 * 2

        self.btn_start = filled_button(btns, "Start vpnclient", self.safe(self.start_vpnclient), width=btn_w)
        self.btn_start.grid(row=0, column=0, padx=(0, 6), pady=(0, 6))
        self.btn_save = tonal_button(btns, "Save Settings", self.safe(self.save), width=btn_w)
        self.btn_save.grid(row=0, column=1, padx=6, pady=(0, 6))
        self.btn_connect = filled_button(btns, "Connect", self.safe(self.connect), width=btn_w)
        self.btn_connect.grid(row=0, column=2, padx=6, pady=(0, 6))
        self.btn_configure = tonal_button(btns, "Configure Interface", self.safe(self.configure_interface), width=btn_w)
        self.btn_configure.grid(row=0, column=3, padx=(6, 0), pady=(0, 6))

        self.btn_disconnect = tonal_button(btns, "Disconnect", self.safe(self.disconnect), width=btn_w)
        self.btn_disconnect.grid(row=1, column=0, padx=(0, 6))
        self.btn_stop = tonal_button(btns, "Stop vpnclient", self.safe(self.stop_vpnclient), width=btn_w)
        self.btn_stop.grid(row=1, column=1, padx=6)
        self.btn_status = tonal_button(btns, "Status", self.safe(self.status), width=btn_w)
        self.btn_status.grid(row=1, column=2, padx=6)

        log_frame = ttk.Frame(root, padding=(16, 0, 16, 16))
        log_frame.grid(row=1, column=0, sticky="nsew")
        log_frame.grid_rowconfigure(0, weight=1)
        log_frame.grid_columnconfigure(0, weight=1)

        self.output = tk.Text(
            log_frame, bg=SURFACE_VARIANT, fg=ON_SURFACE, insertbackground=PRIMARY,
            selectbackground=PRIMARY, selectforeground=ON_PRIMARY, relief="flat",
            borderwidth=0, padx=10, pady=10, font=("monospace", 10), wrap="word",
        )
        self.output.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=self.output.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.output.configure(yscrollcommand=scrollbar.set)

    def safe(self, fn):
        """Wrap a callback so exceptions show up in the log instead of vanishing silently."""
        def wrapper():
            try:
                fn()
            except Exception as e:
                self.log(f"ERROR: {type(e).__name__}: {e}")
        return wrapper

    def locate_vpncmd(self):
        chosen = filedialog.askdirectory(title="Select the folder containing the vpncmd binary")
        if not chosen:
            return
        if not os.path.exists(os.path.join(chosen, "vpncmd")):
            messagebox.showerror(
                "Not found", "No 'vpncmd' file found in that folder. Please pick the correct one."
            )
            return
        self.vpncmd_dir = chosen
        self.config["vpncmd_dir"] = chosen
        save_config(self.config)
        self.dir_label.config(text=chosen)

    def run_privileged(self, cmd, cwd=None):
        try:
            result = subprocess.run(["pkexec"] + cmd, capture_output=True, text=True, cwd=cwd)
            self.log((result.stdout + result.stderr).strip())
            return result.returncode == 0
        except FileNotFoundError:
            messagebox.showerror(
                "pkexec not found",
                "This needs 'pkexec' (comes with Fedora/GNOME) to ask for your password.\n"
                "Try running the command manually with sudo instead.",
            )
            return False

    def start_vpnclient(self):
        if not self.vpncmd_dir:
            messagebox.showerror("vpncmd folder not set", "Click 'Locate vpncmd...' first.")
            return
        ok = self.run_privileged([os.path.join(self.vpncmd_dir, "vpnclient"), "start"], cwd=self.vpncmd_dir)
        self.btn_start.set_status("success" if ok else "error")

    def stop_vpnclient(self):
        if not self.vpncmd_dir:
            messagebox.showerror("vpncmd folder not set", "Click 'Locate vpncmd...' first.")
            return
        ok = self.run_privileged([os.path.join(self.vpncmd_dir, "vpnclient"), "stop"], cwd=self.vpncmd_dir)
        self.btn_stop.set_status("success" if ok else "error")

    def configure_interface(self):
        if not os.path.exists(IFACE_SCRIPT):
            messagebox.showerror(
                "Script not found",
                f"Expected to find:\n{IFACE_SCRIPT}\n\nKeep setup-softether-iface.sh in the same folder as this GUI.",
            )
            return
        ok = self.run_privileged([IFACE_SCRIPT])
        self.btn_configure.set_status("success" if ok else "error")

    def log(self, text):
        self.output.insert(tk.END, text + "\n")
        self.output.see(tk.END)

    def run_vpncmd(self, *args):
        if not self.vpncmd_dir:
            messagebox.showerror("vpncmd not set", "Click 'Locate vpncmd...' first.")
            return False, ""
        cmd = ["./vpncmd", "localhost", "/CLIENT", "/CMD"] + list(args)
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=self.vpncmd_dir)
        text = (result.stdout + result.stderr).strip()
        ok = result.returncode == 0 and "error" not in text.lower()
        return ok, text

    def save(self):
        self.log("Save Settings clicked...")
        user = self.vars["Username"].get()
        pw = self.vars["Password"].get()
        hub = self.vars["Hub Name"].get()
        ip = self.vars["Server IP"].get()
        port = self.vars["Port"].get()
        maxtcp = self.vars["Max TCP Connections"].get()

        if not all([user, pw, hub, ip, port, maxtcp]):
            messagebox.showerror("Missing info", "Please fill in all fields.")
            return

        if not maxtcp.isdigit() or not (1 <= int(maxtcp) <= 32):
            messagebox.showerror("Invalid value", "Max TCP Connections must be a whole number from 1 to 32.")
            return

        # Disconnect first - can't delete/recreate the account while it's connected:
        _, text = self.run_vpncmd("AccountDisconnect", ACCOUNT_NAME)
        self.log(text)

        # Best-effort prep steps - harmless if they "fail" (e.g. nothing to delete yet):
        _, text = self.run_vpncmd("NicCreate", NIC_NAME)
        self.log(text)
        _, text = self.run_vpncmd("AccountDelete", ACCOUNT_NAME)
        self.log(text)

        # These are the steps that actually matter for success/failure:
        results = []
        ok, text = self.run_vpncmd(
            "AccountCreate", ACCOUNT_NAME, f"/SERVER:{ip}:{port}", f"/HUB:{hub}",
            f"/USERNAME:{user}", f"/NICNAME:{NIC_NAME}",
        )
        self.log(text)
        results.append(ok)

        ok, text = self.run_vpncmd("AccountPasswordSet", ACCOUNT_NAME, f"/PASSWORD:{pw}", "/TYPE:standard")
        self.log(text)
        results.append(ok)

        ok, text = self.run_vpncmd(
            "AccountEncryptEnable" if self.encrypt.get() else "AccountEncryptDisable", ACCOUNT_NAME
        )
        self.log(text)
        results.append(ok)

        ok, text = self.run_vpncmd(
            "AccountCompressEnable" if self.compress.get() else "AccountCompressDisable", ACCOUNT_NAME
        )
        self.log(text)
        results.append(ok)

        ok, text = self.run_vpncmd("AccountDetailSet", ACCOUNT_NAME, f"/MAXTCP:{maxtcp}")
        self.log(text)
        results.append(ok)

        self.config["last_settings"] = {
            "Username": user, "Password": pw, "Hub Name": hub, "Server IP": ip, "Port": port,
            "Max TCP Connections": maxtcp, "encrypt": self.encrypt.get(), "compress": self.compress.get(),
        }
        save_config(self.config)
        self.log("--- Settings saved ---")
        self.btn_save.set_status("success" if all(results) else "error")

    def connect(self):
        ok, text = self.run_vpncmd("AccountConnect", ACCOUNT_NAME)
        self.log(text)
        self.btn_connect.set_status("success" if ok else "error")

    def disconnect(self):
        ok, text = self.run_vpncmd("AccountDisconnect", ACCOUNT_NAME)
        self.log(text)
        self.btn_disconnect.set_status("success" if ok else "error")

    def status(self):
        ok, text = self.run_vpncmd("AccountStatusGet", ACCOUNT_NAME)
        self.log(text)
        self.btn_status.set_status("success" if ok else "error")


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()

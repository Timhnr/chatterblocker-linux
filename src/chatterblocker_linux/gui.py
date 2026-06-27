from __future__ import annotations

import subprocess
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except ImportError as exc:  # pragma: no cover - depends on system Tk package
    raise SystemExit(
        "Tkinter is required for the GUI. On CachyOS/Arch install it with: sudo pacman -S tk"
    ) from exc

from .config import AppConfig, user_config_path
from .i18n import translate
from .service import (
    install_or_update_service,
    restart_service,
    service_status,
    start_service,
    stop_service,
)


class ChatterBlockerGui(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("ChatterBlocker Linux")
        self.minsize(680, 460)
        self.config_path = user_config_path()
        self.config_model = AppConfig.load(self.config_path)

        self.device_var = tk.StringVar(value=self.config_model.device)
        self.threshold_var = tk.DoubleVar(value=self.config_model.threshold_ms)
        self.grab_var = tk.BooleanVar(value=self.config_model.grab)
        self.verbose_var = tk.BooleanVar(value=self.config_model.verbose)
        self.language_var = tk.StringVar(value=self.config_model.language)
        self.override_code_var = tk.StringVar()
        self.override_threshold_var = tk.StringVar(value="0")
        self.status_var = tk.StringVar(value=self.tr("ready"))

        self._build()

    def tr(self, key: str, **kwargs: object) -> str:
        return translate(self.language_var.get(), key, **kwargs)

    def _build(self) -> None:
        for child in self.winfo_children():
            child.destroy()

        root = ttk.Frame(self, padding=16)
        root.pack(fill=tk.BOTH, expand=True)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(2, weight=1)

        device_frame = ttk.LabelFrame(root, text=self.tr("keyboard"), padding=12)
        device_frame.grid(row=0, column=0, sticky="ew")
        device_frame.columnconfigure(0, weight=1)

        self.device_combo = ttk.Combobox(device_frame, textvariable=self.device_var)
        self.device_combo.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ttk.Button(device_frame, text=self.tr("refresh"), command=self.refresh_devices).grid(
            row=0, column=1
        )

        settings = ttk.LabelFrame(root, text=self.tr("filter"), padding=12)
        settings.grid(row=1, column=0, sticky="ew", pady=(12, 0))
        settings.columnconfigure(1, weight=1)

        ttk.Label(settings, text=self.tr("threshold")).grid(row=0, column=0, sticky="w")
        ttk.Scale(
            settings,
            from_=10,
            to=120,
            variable=self.threshold_var,
            command=lambda _value: self._update_threshold_label(),
        ).grid(row=0, column=1, sticky="ew", padx=8)
        self.threshold_label = ttk.Label(settings, width=8)
        self.threshold_label.grid(row=0, column=2, sticky="e")

        preferences = ttk.LabelFrame(settings, text=self.tr("settings"), padding=10)
        preferences.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(12, 0))
        ttk.Label(preferences, text=self.tr("language")).grid(row=0, column=0, sticky="w")
        self.language_combo = ttk.Combobox(
            preferences,
            textvariable=self.language_var,
            values=("en", "de"),
            width=8,
            state="readonly",
        )
        self.language_combo.grid(row=0, column=1, sticky="w", padx=(8, 0))
        self.language_combo.bind("<<ComboboxSelected>>", self._change_language)

        overrides = ttk.LabelFrame(settings, text=self.tr("per_key_overrides"), padding=10)
        overrides.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(12, 0))
        overrides.columnconfigure(0, weight=1)

        self.override_tree = ttk.Treeview(
            overrides,
            columns=("threshold",),
            show="tree headings",
            height=5,
            selectmode="browse",
        )
        self.override_tree.heading("#0", text=self.tr("key_code"))
        self.override_tree.heading("threshold", text=self.tr("threshold"))
        self.override_tree.column("#0", width=120, stretch=False)
        self.override_tree.column("threshold", width=120, stretch=False)
        self.override_tree.grid(row=0, column=0, columnspan=5, sticky="ew")
        self.override_tree.bind("<<TreeviewSelect>>", self._select_override)

        ttk.Label(overrides, text=self.tr("key_code")).grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(overrides, textvariable=self.override_code_var, width=12).grid(
            row=1, column=1, sticky="w", padx=(8, 0), pady=(8, 0)
        )
        ttk.Label(overrides, text="ms").grid(row=1, column=2, sticky="w", padx=(12, 0), pady=(8, 0))
        ttk.Entry(overrides, textvariable=self.override_threshold_var, width=10).grid(
            row=1, column=3, sticky="w", padx=(8, 0), pady=(8, 0)
        )
        ttk.Button(overrides, text=self.tr("set"), command=self.add_or_update_override).grid(
            row=1, column=4, sticky="e", padx=(8, 0), pady=(8, 0)
        )
        ttk.Button(overrides, text=self.tr("remove"), command=self.remove_selected_override).grid(
            row=2, column=4, sticky="e", padx=(8, 0), pady=(8, 0)
        )

        ttk.Checkbutton(settings, text=self.tr("grab_keyboard"), variable=self.grab_var).grid(
            row=3, column=0, columnspan=3, sticky="w", pady=(10, 0)
        )
        ttk.Checkbutton(settings, text=self.tr("verbose_output"), variable=self.verbose_var).grid(
            row=4, column=0, columnspan=3, sticky="w", pady=(6, 0)
        )

        actions = ttk.LabelFrame(root, text=self.tr("background_service"), padding=12)
        actions.grid(row=2, column=0, sticky="nsew", pady=(12, 0))
        actions.columnconfigure(0, weight=1)
        actions.rowconfigure(1, weight=1)

        button_row = ttk.Frame(actions)
        button_row.grid(row=0, column=0, sticky="ew")
        ttk.Button(button_row, text=self.tr("save"), command=self.save_config).pack(side=tk.LEFT)
        ttk.Button(button_row, text=self.tr("import"), command=self.import_config).pack(
            side=tk.LEFT, padx=(8, 0)
        )
        ttk.Button(button_row, text=self.tr("export"), command=self.export_config).pack(
            side=tk.LEFT, padx=(8, 0)
        )
        ttk.Button(button_row, text=self.tr("install_autostart"), command=self.install_service).pack(
            side=tk.LEFT, padx=(8, 0)
        )
        ttk.Button(button_row, text=self.tr("start"), command=lambda: self._service_action(start_service, self.tr("service_started"))).pack(
            side=tk.LEFT, padx=(8, 0)
        )
        ttk.Button(button_row, text=self.tr("restart"), command=lambda: self._service_action(restart_service, self.tr("service_restarted"))).pack(
            side=tk.LEFT, padx=(8, 0)
        )
        ttk.Button(button_row, text=self.tr("stop"), command=lambda: self._service_action(stop_service, self.tr("service_stopped"))).pack(
            side=tk.LEFT, padx=(8, 0)
        )
        ttk.Button(button_row, text=self.tr("status"), command=self.refresh_status).pack(side=tk.LEFT, padx=(8, 0))

        self.status_text = tk.Text(actions, height=10, wrap=tk.WORD)
        self.status_text.grid(row=1, column=0, sticky="nsew", pady=(12, 0))

        footer = ttk.Label(root, textvariable=self.status_var, anchor="w")
        footer.grid(row=3, column=0, sticky="ew", pady=(10, 0))

        self.refresh_devices()
        self._refresh_overrides(self.config_model.per_key_threshold_ms)
        self._update_threshold_label()

    def refresh_devices(self) -> None:
        try:
            from .evdev_backend import list_input_devices, list_stable_input_paths, stable_device_path

            devices = list_input_devices()
            values = [f"{path}  {label}" for path, label in list_stable_input_paths()]
            seen_paths = {value.split("  ", 1)[0] for value in values}
            for device in devices:
                path = stable_device_path(device)
                if path not in seen_paths:
                    values.append(f"{path}  {device.name}")
                    seen_paths.add(path)
            self.device_combo["values"] = values
            if not self.device_var.get() and values:
                self.device_var.set(values[0])
            self.status_var.set(self.tr("devices_found", count=len(values)))
        except BaseException as exc:
            self._show_error(self.tr("devices_error"), exc)

    def save_config(self) -> AppConfig:
        config = self._config_from_form()
        config.save(self.config_path)
        self.status_var.set(self.tr("config_saved", path=self.config_path))
        return config

    def import_config(self) -> None:
        filename = filedialog.askopenfilename(
            title=self.tr("config_import_title"),
            filetypes=((self.tr("json_config"), "*.json"), (self.tr("all_files"), "*")),
        )
        if not filename:
            return

        try:
            config = AppConfig.load(Path(filename))
            self._apply_config(config)
            config.save(self.config_path)
            self.status_var.set(self.tr("config_imported", path=filename))
        except BaseException as exc:
            self._show_error(self.tr("config_import_error"), exc)

    def export_config(self) -> None:
        filename = filedialog.asksaveasfilename(
            title=self.tr("config_export_title"),
            defaultextension=".json",
            filetypes=((self.tr("json_config"), "*.json"), (self.tr("all_files"), "*")),
            initialfile="chatterblocker-linux.json",
        )
        if not filename:
            return

        try:
            config = self._config_from_form()
            config.save(Path(filename))
            self.status_var.set(self.tr("config_exported", path=filename))
        except BaseException as exc:
            self._show_error(self.tr("config_export_error"), exc)

    def install_service(self) -> None:
        try:
            config = self.save_config()
            install_or_update_service(config)
            self.status_var.set(self.tr("service_installed"))
            self.refresh_status()
        except BaseException as exc:
            self._show_error(self.tr("service_install_error"), exc)

    def refresh_status(self) -> None:
        status = service_status()
        self.status_text.delete("1.0", tk.END)
        self.status_text.insert(tk.END, status)
        self.status_var.set(self.tr("service_status_updated"))

    def _service_action(self, action: object, success: str) -> None:
        try:
            action()
            self.status_var.set(success)
            self.refresh_status()
        except BaseException as exc:
            self._show_error(self.tr("service_action_failed"), exc)

    def _config_from_form(self) -> AppConfig:
        device = self.device_var.get().strip().split("  ", 1)[0]
        return AppConfig(
            device=device,
            threshold_ms=round(float(self.threshold_var.get()), 1),
            per_key_threshold_ms=self._overrides_from_tree(),
            grab=bool(self.grab_var.get()),
            verbose=bool(self.verbose_var.get()),
            language=self.language_var.get(),
        )

    def _apply_config(self, config: AppConfig) -> None:
        self.config_model = config
        self.device_var.set(config.device)
        self.threshold_var.set(config.threshold_ms)
        self.grab_var.set(config.grab)
        self.verbose_var.set(config.verbose)
        self.language_var.set(config.language)
        self._build()

    def add_or_update_override(self) -> None:
        try:
            key_code = int(self.override_code_var.get().strip(), 0)
            threshold_ms = float(self.override_threshold_var.get().strip())
        except ValueError as exc:
            self._show_error(self.tr("override_invalid_title"), ValueError(self.tr("override_invalid_numbers")))
            return

        if threshold_ms < 0:
            self._show_error(self.tr("override_invalid_title"), ValueError(self.tr("override_invalid_negative")))
            return

        item_id = str(key_code)
        values = (f"{threshold_ms:g} ms",)
        if self.override_tree.exists(item_id):
            self.override_tree.item(item_id, text=str(key_code), values=values)
        else:
            self.override_tree.insert("", tk.END, iid=item_id, text=str(key_code), values=values)
        self.status_var.set(self.tr("override_set", key_code=key_code, threshold_ms=threshold_ms))

    def remove_selected_override(self) -> None:
        selection = self.override_tree.selection()
        if not selection:
            return
        self.override_tree.delete(selection[0])
        self.status_var.set(self.tr("override_removed"))

    def _select_override(self, _event: object) -> None:
        selection = self.override_tree.selection()
        if not selection:
            return
        item = self.override_tree.item(selection[0])
        self.override_code_var.set(str(item["text"]))
        threshold = str(item["values"][0]).replace(" ms", "")
        self.override_threshold_var.set(threshold)

    def _refresh_overrides(self, overrides: dict[int, float]) -> None:
        for item_id in self.override_tree.get_children():
            self.override_tree.delete(item_id)
        for key_code, threshold_ms in sorted(overrides.items()):
            self.override_tree.insert(
                "",
                tk.END,
                iid=str(key_code),
                text=str(key_code),
                values=(f"{threshold_ms:g} ms",),
            )

    def _overrides_from_tree(self) -> dict[int, float]:
        overrides = {}
        for item_id in self.override_tree.get_children():
            item = self.override_tree.item(item_id)
            key_code = int(str(item["text"]), 0)
            threshold = str(item["values"][0]).replace(" ms", "")
            overrides[key_code] = float(threshold)
        return overrides

    def _update_threshold_label(self) -> None:
        self.threshold_label.configure(text=f"{self.threshold_var.get():.0f} ms")

    def _show_error(self, title: str, exc: BaseException) -> None:
        message = _format_exception(exc, self.language_var.get())
        self.status_var.set(message)
        messagebox.showerror(title, message)

    def _change_language(self, _event: object) -> None:
        current_config = self._config_from_form()
        self._apply_config(current_config)
        current_config.save(self.config_path)
        self.status_var.set(self.tr("config_saved", path=self.config_path))


def _format_exception(exc: BaseException, language: str = "en") -> str:
    if isinstance(exc, subprocess.CalledProcessError):
        return translate(language, "command_failed", command=" ".join(exc.cmd))
    return str(exc)


def main() -> int:
    app = ChatterBlockerGui()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

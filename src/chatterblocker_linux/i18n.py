from __future__ import annotations

import locale


SUPPORTED_LANGUAGES = ("en", "de")


TRANSLATIONS: dict[str, dict[str, str]] = {
    "en": {
        "ready": "Ready.",
        "keyboard": "Keyboard",
        "refresh": "Refresh",
        "filter": "Filter",
        "threshold": "Threshold",
        "settings": "Settings",
        "language": "Language",
        "per_key_overrides": "Per-key overrides",
        "key_code": "Key code",
        "set": "Set",
        "remove": "Remove",
        "grab_keyboard": "Exclusively grab physical keyboard",
        "verbose_output": "Enable diagnostic output",
        "background_service": "Background service",
        "save": "Save",
        "import": "Import",
        "export": "Export",
        "install_autostart": "Install & autostart",
        "start": "Start",
        "restart": "Restart",
        "stop": "Stop",
        "status": "Status",
        "devices_found": "{count} input device(s) found.",
        "devices_error": "Devices could not be read",
        "config_saved": "Configuration saved: {path}",
        "config_import_title": "Import configuration",
        "config_imported": "Configuration imported: {path}",
        "config_import_error": "Configuration could not be imported",
        "config_export_title": "Export configuration",
        "config_exported": "Configuration exported: {path}",
        "config_export_error": "Configuration could not be exported",
        "json_config": "JSON configuration",
        "all_files": "All files",
        "service_installed": "System service installed, enabled, and started.",
        "service_install_error": "System service could not be installed",
        "service_started": "Service started.",
        "service_restarted": "Service restarted.",
        "service_stopped": "Service stopped.",
        "service_status_updated": "Service status updated.",
        "service_action_failed": "Service action failed",
        "override_invalid_title": "Invalid override",
        "override_invalid_numbers": "Key code and threshold must be numbers.",
        "override_invalid_negative": "Threshold cannot be negative.",
        "override_set": "Override set: key {key_code} = {threshold_ms:g} ms",
        "override_removed": "Override removed.",
        "command_failed": "Command failed: {command}",
    },
    "de": {
        "ready": "Bereit.",
        "keyboard": "Tastatur",
        "refresh": "Aktualisieren",
        "filter": "Filter",
        "threshold": "Schwelle",
        "settings": "Einstellungen",
        "language": "Sprache",
        "per_key_overrides": "Per-Key Overrides",
        "key_code": "Key-Code",
        "set": "Setzen",
        "remove": "Entfernen",
        "grab_keyboard": "Physische Tastatur exklusiv greifen",
        "verbose_output": "Diagnoseausgabe aktivieren",
        "background_service": "Hintergrunddienst",
        "save": "Speichern",
        "import": "Import",
        "export": "Export",
        "install_autostart": "Installieren & Autostart",
        "start": "Start",
        "restart": "Neustart",
        "stop": "Stopp",
        "status": "Status",
        "devices_found": "{count} Eingabegeraet(e) gefunden.",
        "devices_error": "Geraete konnten nicht gelesen werden",
        "config_saved": "Konfiguration gespeichert: {path}",
        "config_import_title": "Konfiguration importieren",
        "config_imported": "Konfiguration importiert: {path}",
        "config_import_error": "Konfiguration konnte nicht importiert werden",
        "config_export_title": "Konfiguration exportieren",
        "config_exported": "Konfiguration exportiert: {path}",
        "config_export_error": "Konfiguration konnte nicht exportiert werden",
        "json_config": "JSON-Konfiguration",
        "all_files": "Alle Dateien",
        "service_installed": "Systemdienst installiert, aktiviert und gestartet.",
        "service_install_error": "Systemdienst konnte nicht installiert werden",
        "service_started": "Dienst gestartet.",
        "service_restarted": "Dienst neu gestartet.",
        "service_stopped": "Dienst gestoppt.",
        "service_status_updated": "Dienststatus aktualisiert.",
        "service_action_failed": "Dienstaktion fehlgeschlagen",
        "override_invalid_title": "Override ungueltig",
        "override_invalid_numbers": "Key-Code und Schwelle muessen Zahlen sein.",
        "override_invalid_negative": "Die Schwelle darf nicht negativ sein.",
        "override_set": "Override gesetzt: Key {key_code} = {threshold_ms:g} ms",
        "override_removed": "Override entfernt.",
        "command_failed": "Befehl fehlgeschlagen: {command}",
    },
}


def default_language() -> str:
    language, _encoding = locale.getlocale()
    if language and language.lower().startswith("de"):
        return "de"
    return "en"


def normalize_language(language: str | None) -> str:
    if language in SUPPORTED_LANGUAGES:
        return language
    return default_language()


def translate(language: str, key: str, **kwargs: object) -> str:
    text = TRANSLATIONS.get(language, TRANSLATIONS["en"]).get(key, TRANSLATIONS["en"][key])
    return text.format(**kwargs)

from chatterblocker_linux.i18n import TRANSLATIONS, normalize_language, translate


def test_normalize_language_accepts_supported_languages() -> None:
    assert normalize_language("en") == "en"
    assert normalize_language("de") == "de"


def test_translate_returns_requested_language() -> None:
    assert translate("en", "save") == "Save"
    assert translate("de", "save") == "Speichern"


def test_all_languages_have_the_same_translation_keys() -> None:
    english_keys = set(TRANSLATIONS["en"])

    assert english_keys
    for language, translations in TRANSLATIONS.items():
        assert set(translations) == english_keys, language

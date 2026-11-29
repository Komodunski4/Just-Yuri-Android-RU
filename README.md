# Just Yuri — Android Port (RU)

Неофициальный порт **Just Yuri (Beta 1.10.4)** на Android с полным переводом на русский язык.

## Что внутри

- **База:** Just Yuri Beta 1.10.4 (Ren'Py `8.3.7.25031702`) поверх Doki Doki Literature Club!
- **Android:** поддержка современных версий Android (`compileSdk 35` / `targetSdk 35`, 16 КБ страницы памяти для Android 15–16), `arm64-v8a` / `armeabi-v7a` / `x86_64`, нативная библиотека Stockfish для шахмат, сенсорный оверлей тетриса, экранная кнопка клавиатуры, автоматическая распаковка игрового бандла при первом запуске и авто-бэкап сохранений в `Documents/JustYuri_RU`. Отдельный `applicationId` (`com.justyuri.androidport`) позволяет устанавливать порт рядом с Monika After Story.
- **Русификация:** база перевода `RG Smoking Room` (`Beta 1.8.6-2`) + полный перевод нового контента `1.9`–`1.10.4` (диалоги, меню, темы, подсказки, уведомления, окна ввода и мини-игры). В настройках можно переключаться между `Русский` и `English`.
- **Шрифты:** подключены 14 кириллических шрифтов для интерфейса, диалогов и тем.

## Структура

- `staged_jy/` — подготовленные файлы игры, переводы (`game/tl/russian/`) и локализационные правки (`game/aa_early/00_localization_jy_ru.rpy`).
- `android-project/` — Gradle-проект для сборки APK (`jy_bundle.zip` и `ddlc_rpas.zip` кладутся в `app/src/main/assets/`).

## Сборка APK

1. Соберите `jy_bundle.zip` из `staged_jy/` (и положите оригинальный `ddlc_rpas.zip` в `android-project/app/src/main/assets/`):
```bash
(cd staged_jy && zip -r ../android-project/app/src/main/assets/jy_bundle.zip characters game)
```

2. Соберите APK:
```bash
cd android-project
./gradlew assembleRelease
```

Готовый APK появится по пути:
`android-project/app/build/outputs/apk/release/app-release.apk`

## Кредиты

- **Портирование и русификация:** [@Q_Qmod](https://t.me/Q_Qmod)
- **Telegram-канал с портами:** [@frostbyteport](https://t.me/frostbyteport)
- **База русского перевода (Beta 1.8.6-2):** RG Smoking Room
- **Оригинальный мод:** Just Yuri Dev Team
- **Оригинальная игра:** Doki Doki Literature Club! (Team Salvato)

> Фанатский некоммерческий порт. Все права на оригинальную игру и модификацию принадлежат их авторам.

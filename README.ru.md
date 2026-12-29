![IPA Builder](docs/banner.svg)

[English](README.md) · [История версий](CHANGELOG.md) · [Участие в проекте](CONTRIBUTING.md)

# IPA Builder 1.0.0

Сборку проектов SwiftPM на Linux обеспечивает **[xtool](https://github.com/xtool-org/xtool)**. Спасибо Кабиру Обераю (Kabir Oberai) и всем участникам проекта за инструменты кросс-компиляции и поддержку Darwin SDK. [Подробнее о сторонних компонентах](THIRD_PARTY.md).

Один архив для Codex, Claude Code и агентов с терминалом. Плагин запускает Python CLI, который компилирует проект или упаковывает уже собранное приложение. Результат по умолчанию сохраняется в `dist/Имя.ipa` в текущей папке. Веб-предпросмотр SwiftUI сам по себе не даёт бинарник iOS.

**Подпись выполняется отдельно.** Для установки на обычный iPhone нужны подходящая подпись и профиль. Плагин не запрашивает Apple ID, не загружает код в сторонние сервисы и не устанавливает приложение на устройство. Сборка проекта и установка зависимостей могут обращаться к сети. Запускайте сборку только для доверенных проектов, поскольку их скрипты выполняются на вашей машине.

## Установка из GitHub

[![CI](https://github.com/vvollodinn/ipa-builder/actions/workflows/ci.yml/badge.svg)](https://github.com/vvollodinn/ipa-builder/actions/workflows/ci.yml) · [v1.0.0](https://github.com/vvollodinn/ipa-builder/releases/latest)

**Codex CLI**

```bash
codex plugin marketplace add vvollodinn/ipa-builder
codex plugin add ipa-builder@ipa-tools
```

**Claude Code**

```bash
claude plugin marketplace add vvollodinn/ipa-builder
claude plugin install ipa-builder@ipa-tools
```

## Альтернативная установка из ZIP

Распакуйте архив целиком, включая скрытые папки. В терминале откройте папку с этим README. Нужен Python 3.9 или новее. Используйте один способ установки. Для Windows используйте Linux через WSL2. Некоторые облачные агенты запрещают локальные плагины или запуск команд.

**Codex CLI** с поддержкой команды `codex plugin`

```bash
codex plugin marketplace add "$PWD"
codex plugin add ipa-builder@ipa-tools
```

**Claude Code**

```bash
claude plugin marketplace add "$PWD"
claude plugin install ipa-builder@ipa-tools
```

Оставьте каталог на месте как источник локального маркетплейса. Откройте новую сессию в папке приложения. В Claude Code доступна команда `/ipa-builder:ipa-builder`. В Codex выберите навык `ipa-builder` или попросите обычным текстом.

> Используй IPA Builder. Проверь окружение, собери мой SwiftPM-проект в dist/App.ipa и покажи SHA-256. Если сборка невозможна, укажи причину.

**Другие агенты.** Для совместимых с Agent Skills систем скопируйте всю папку [skills/ipa-builder](plugins/ipa-builder/skills/ipa-builder), содержащую SKILL.md, scripts и examples, в каталог навыков агента. Например, для Codex без маркетплейса подойдёт `~/.agents/skills/ipa-builder`, для Claude Code — `~/.claude/skills/ipa-builder`. Не затирайте ранее установленную версию. Агенту с одним лишь терминалом дайте абсолютный путь к `ipa.py` из корня архива. В чате без доступа к выполнению программ сборка невозможна.

## Быстрый старт

Все команды ниже выполняются из распакованного каталога. Из другого каталога указывайте полный путь к ipa.py. Команда `doctor` возвращает JSON. Значение `null` означает, что инструмент не найден или его версию не удалось определить.

```bash
python3 ipa.py doctor
python3 ipa.py --help
```

| Исходные данные | Что понадобится | Команда |
|---|---|---|
| Готовый IPA | Python | `python3 ipa.py inspect App.ipa` |
| Папка .app для iPhone | Python | `python3 ipa.py pack App.app -o dist/App.ipa` |
| SwiftPM на Linux | Swift, xtool, Darwin SDK | `python3 ipa.py build ./Pulse` |
| Проект Xcode | macOS и Xcode | `python3 ipa.py build MyApp.xcodeproj --scheme MyApp` |
| Workspace Xcode | macOS и Xcode | `python3 ipa.py build MyApp.xcworkspace --scheme MyApp` |
| Встроенный пример Tap на Linux | clang и ld64.lld | `python3 ipa.py demo` |

По умолчанию сборка Release. Для отладки укажите `-c debug`. Для замены существующего IPA добавьте `--force`. Если проверка не прошла, прежний файл останется на месте. Сами компиляторы могут обновлять свои каталоги сборки. Об успешном завершении говорит код выхода 0 и JSON с путём к результату. Логи сборки идут в stderr.

### SwiftUI на Linux

1. Установите [Swift](https://swift.org/install/linux/) для своего дистрибутива. В [инструкции xtool 1.27.0](https://github.com/xtool-org/xtool/blob/1.27.0/Documentation/xtool.docc/Installation-Linux.md) указаны Swift 6.4 и Xcode 27.1. Используйте совместимые версии.
2. Получите [Xcode.xip у Apple](https://developer.apple.com/download/all/?q=Xcode) с авторизацией на сайте Apple. Убедитесь, что условия лицензии допускают ваше использование. SDK, Swift, Xcode и учетные данные в комплект не входят. Понадобится свободное место для распаковки.
3. Установите xtool и SDK. Последняя команда установки меняет локальный SDK xtool. При уже настроенном SDK пропустите её.

```bash
python3 ipa.py install-xtool
python3 ipa.py sdk "/path/to/Xcode.xip"
python3 ipa.py doctor
```

Команда install-xtool загружает официальный AppImage [xtool 1.27.0](https://github.com/xtool-org/xtool/releases/tag/1.27.0) для Linux x86_64 или aarch64, сверяет SHA-256 и сохраняет файл в `~/.local/share/ipa-builder/1.27.0/xtool`. Этот путь имеет приоритет над xtool из PATH. Программа использует режим AppImage без FUSE. Команда sdk вызывает `xtool sdk install --slim`. Для сборки без подписи не требуется подключать iPhone.

4. Создайте тестовый SwiftUI-проект в новой папке и соберите его.

```bash
python3 ipa.py init Pulse --bundle-id org.example.pulse
python3 ipa.py build Pulse -o dist/Pulse.ipa
python3 ipa.py inspect dist/Pulse.ipa
```

Меняйте Swift-код в `Pulse/Sources/Pulse/Pulse.swift`. Для своего проекта укажите собственный bundle ID. В существующем проекте SwiftPM нужен Package.swift с продуктом-библиотекой, содержащей точку входа приложения. Настройки приложения задаются в xtool.yml. CLI вызывает `xtool dev build --configuration release` и упаковывает новый `xtool/*.app`. Для проекта с несколькими продуктами настройте xtool.yml по [примерам xtool](https://github.com/xtool-org/xtool/tree/1.27.0/Examples).

### Если агент выдал .xcodeproj

Для простой программы на SwiftUI можно создать проект через init и перенести исходники приложения в Sources/Pulse, заменив пример и оставив одну точку входа @main. Ресурсы, зависимости, расширения и параметры Xcode потребуют отдельной настройки. Автоматической конвертации произвольного проекта в SwiftPM нет.

Для исходного проекта Xcode есть вариант без личного Mac. В своём доверенном GitHub-репозитории сохраните папку `plugins/ipa-builder` с тем же путём от корня и скопируйте [шаблон](workflows/unsigned-ipa.yml) в `.github/workflows/unsigned-ipa.yml`. После добавления в основную ветку вручную запустите **Actions → Build unsigned iOS archive → Run workflow**. Укажите относительный путь к проекту и общую схему (Shared Scheme). Скачайте артефакт unsigned-ipa и распакуйте ZIP с App.ipa. Код будет обрабатываться на macOS в GitHub, возможна тарификация минут. Автоматического запуска при установке нет.

### Проверка без Apple SDK

В Debian или Ubuntu установите пакеты clang и lld для вашей версии ОС. Пример проверен с clang-19 и ld64.lld-19.

```bash
python3 ipa.py demo -o dist/Tap.ipa
python3 ipa.py inspect dist/Tap.ipa
```

Tap — небольшой счётчик на Objective-C с UIKit для iPhone, iOS 15+. Его собственные минимальные объявления и текстовые списки символов .tbd позволяют связать программу с системными библиотеками устройства. Этот путь работает только для встроенного примера. Для SwiftUI и произвольных приложений нужен SDK.

## Границы проверки

- Проверяются ZIP и CRC, единственное приложение в Payload, Info.plist, права запуска и заголовки Mach-O основного бинарника для ARM64 iOS. Архивы с символьными ссылками, дублирующимися путями или объёмом свыше 4 ГиБ после распаковки отклоняются.
- Наличие команды подписи и профиля показывается отдельно. `signing_verified: false` означает, что действительность подписи не проверялась. При упаковке готового .app файлы подписи сохраняются. Сборщик не добавляет подпись разработчика, но инструменты сборки могут оставить ad hoc подпись.
- Не проверяются работоспособность на устройстве, все вложенные библиотеки, разрешения приложения и пригодность для App Store. Успешная проверка не гарантирует безопасность чужого IPA.
- Для этой версии в Linux проверены установка через оба CLI, загрузка xtool x86_64, компиляция и упаковка Tap. Вызовы сборки SwiftPM и Xcode проверены тестовыми заменами инструментов. Сборка SwiftUI с SDK, запуск GitHub Actions, подпись и запуск на iPhone не проверялись.

## Тесты и распространение

```bash
python3 -m unittest discover -s tests -v
```

Тест с реальной компиляцией пропускается без LLVM. Для распространения сохраните структуру папок, включая .agents и .claude-plugin. Архив можно раздавать напрямую или загрузить исходники в свой репозиторий. Код IPA Builder доступен по MIT. Внешние инструменты и Apple SDK регулируются собственными лицензиями.

# A device build from a Linux terminal

The `cloud` command starts a macOS GitHub Actions job in **your own repository**. It builds a committed revision. It never uploads your working folder or pushes changes. Protect the workflow, restrict write access and review code before running it. Public repositories can expose build logs and artifacts. macOS runner time may be billed.

## One-time setup

1. Install [GitHub CLI](https://cli.github.com/) and authenticate with access to the selected repository and its Actions runs. The account committing the workflow must be allowed to edit workflow files.
2. Run `python3 /path/to/ipa.py workflow /path/to/app-repo`. This creates [one file](../plugins/ipa-builder/skills/ipa-builder/templates/ipa-builder.yml) and refuses to replace an existing workflow. It uses the published IPA Builder Action. No separate checkout of the plugin is needed on the runner.
3. Review the file, commit it in your app repository and push it to the default branch. The workflow must also exist in the ref you build. Keep imports, resources and dependencies in the app repository.

## Run

From the IPA Builder checkout, pick one of these commands. Replace OWNER/REPO and the project path. The path is relative to the **remote** checkout.

```bash
python3 ipa.py cloud . --repo OWNER/REPO --ref main -o dist/MySwiftPM.ipa
python3 ipa.py cloud App.xcodeproj --scheme App --repo OWNER/REPO --ref main -o dist/App.ipa
python3 ipa.py cloud "ios/App.xcworkspace" --scheme App --repo OWNER/REPO --no-wait
```

By default the command matches a unique request ID, waits up to 40 minutes, downloads the `unsigned-ipa` artifact and checks its SHA-256 and device structure. Use `--expect-id com.example.app` to check the app identity too. The run URL and exact commit appear in the report. An existing output requires `--force`. Timing out or stopping the CLI does not cancel the remote run.

For a slow queue, use `--no-wait`. Save the run ID and resume the same job with the following command, replacing 12345. You can also use a manual job from **Actions → Build iOS archive → Run workflow**.

```bash
python3 ipa.py cloud --repo OWNER/REPO --run-id 12345 -o dist/App.ipa
```

If your network blocks the Actions download redirect, download the artifact ZIP from the run page or the GitHub connector. Then run the following command. The importer reads only App.ipa and SHA256SUMS.txt. The check detects transfer corruption. It does not authenticate the publisher.

```bash
python3 ipa.py collect unsigned-ipa.zip -o dist/App.ipa
```

## Use the Action from an existing workflow

Use `permissions: {contents: read}`, a macOS runner and a trusted checkout. The default artifact includes App.ipa, SHA256SUMS.txt and report.json for seven days. The report's build path is local to the runner.

```yaml
steps:
  - uses: actions/checkout@v7
    with:
      persist-credentials: false
  - uses: vvollodinn/ipa-builder@v2.0.0
    with:
      project: ios/App.xcodeproj
      scheme: App
```

For SwiftPM, pass the app directory as `project` and omit `scheme`. Use a separate artifact name via `artifact` when running multiple builds in the same workflow. The `cloud` command expects the default artifact name and the generated workflow. There are no signing credentials in the workflow.

## По-русски

1. Установите GitHub CLI и войдите в свой аккаунт. В папке IPA Builder выполните `python3 ipa.py workflow /путь/к/репозиторию`. Проверьте и добавьте созданный файл в основную ветку проекта. Если сборка идёт из другой ветки, там тоже должен быть этот файл.
2. Используйте команду из раздела Run. Замените OWNER/REPO и путь к приложению. Компилируется версия, уже отправленная в GitHub. Несохранённые локальные изменения в сборку не попадут.
3. Для SwiftPM укажите папку с Package.swift, для Xcode — проект и общую схему. По умолчанию команда ждёт результат, скачивает архив, проверяет контрольную сумму и структуру IPA. Ручной запуск доступен в разделе Actions. Обработка выполняется на сервере GitHub с macOS и может расходовать платные минуты.
4. Для долгой очереди добавьте `--no-wait` и продолжите с `--run-id`. Если загрузка по сети заблокирована, скачайте ZIP со страницы задания и выполните `python3 ipa.py collect unsigned-ipa.zip`. Файлы хранятся семь дней. В открытом репозитории результат может быть доступен другим людям. Подпись в облаке отключена.

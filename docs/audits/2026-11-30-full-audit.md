# ECC: полный технический аудит на 2026-11-30

- **Репозиторий:** `maximnaumov20-alt/enterprise-control-core`
- **Проверенная ветка:** `main`
- **Кодовый срез, прошедший аудит:** `3843a8db66e8c62f0ed4d1b375950982a70a21c8`
- **Текущий main после отдельного merge/cleanup шага:** `cdae4d95e7d45ec3a79a054882b603444c51a9bc`
- **Метод:** read-only проверка GitHub API, дерева файлов, исходников, миграций, CI/security workflow, открытых PR и их проверок; выборочный разбор MFA PR #148.
- **Статус:** технический аудит разработки. Это не penetration test, не юридическое заключение и не production-сертификация.

## 1. Итог

ECC уже является содержательной разработческой системой, а не пустым каркасом. В `main` присутствуют:
- FastAPI backend и React/TypeScript frontend;
- PostgreSQL, SQLAlchemy и 13 миграций Alembic (до `0013_auth_sessions`);
- аутентификация, роли admin/editor/viewer, tenant-scoped API;
- учёт активов, программных лицензий, сотрудников, подразделений и заявок обслуживания;
- журнал событий, persisted login sessions и отзыв сессий;
- Docker Compose, Nginx gateway, Redis rate limiting;
- CI, dependency/container scans, SBOM, backup/restore scripts и runtime monitoring.

**Но ECC не готов к production или коммерческому внедрению с реальными чувствительными данными.** Главные блокеры: нет независимой проверки безопасности, не завершено лицензирование и происхождение сторонних компонентов, MFA и browser E2E пока не интегрированы в `main`, не подтверждён реальный disaster-recovery процесс.

**Оценка готовности к коммерческому MVP: 45–50% (ориентир около 48%).** Это экспертная качественная оценка, а не измеренная метрика или гарантия.

## 2. Состояние репозитория

На момент аудита:
- текущий `main` = `cdae4d95e7d45ec3a79a054882b603444c51a9bc` (кодовый аудит выполнялся на предшествующем срезе; после него в main интегрировано изменение безопасной очистки веток);
- `main` помечена GitHub как protected;
- осталось 11 веток: `main`, 9 heads открытых PR и одна отдельная ветка Dependabot;
- открыто 9 PR: #160, #157, #155, #154, #153, #148, #138, #137 и #136;
- PR #164 успешно объединён в main.
- корневой LICENSE отсутствует, GitHub repository metadata не указывает лицензию.

После merge PR #164 workflow очистки завершился успешно: [run #46359498027](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46359498027). Число веток после очистки PR #164 составляло 11 (удалено 18 superseded/retired refs). После переноса тестов из закрытого PR #138 в новый PR #165 осталось 12 refs: `main`, 9 heads открытых PR, отдельная ветка Dependabot и сохранённый head закрытого PR #138; последний оставлен до подтверждения успешной интеграции замены.

**Защита main проверена напрямую через GitHub Rulesets API:** ruleset `Protect main` (ID `28054326`) имеет enforcement `active` и нацелен только на `refs/heads/main`, без исключений. Обязателен PR; требуется 0 approving reviews (одиночный владелец, AI-комментарии не являются одобрением); stale approvals сбрасываются после новых commits; требуется разрешение review threads; включено дополнительное одобрение для unattributed changes. Включены блокировка удаления ветки и force-push. Обязательны 7 checks со строгим требованием актуальности ветки: `test`, `frontend-build`, `docker-build`, `shell-validation`, `Python dependency audit`, `Frontend dependency audit`, `Container image vulnerability scan`. Bypass actors отсутствуют, текущий пользователь не может обходить правила. Browser E2E и MFA PostgreSQL concurrency пока не входят в эти 7 required checks.

## 3. CI и Security Scan

Текущий main commit `cdae4d95e7d45ec3a79a054882b603444c51a9bc` имеет успешные результаты:
- [ECC CI #46359498006](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46359498006) — Success;
- [ECC Security Scan #46359498110](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46359498110) — Success;
- [Safe merged branch cleanup #46359498027](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46359498027) — Success.

CI workflow включает Python compile/tests, backup/restore regression tests, API tests, миграции, frontend build, Docker build, Compose/PostgreSQL smoke checks и shell validation. Security workflow выполняет `pip-audit`, `npm audit`, Trivy и генерирует CycloneDX SBOM для контейнерных образов.

Ограничение: Trivy gate в `main` блокирует только **unfixed CRITICAL** уязвимости. HIGH severity не блокирует workflow. В PR #148 подготовлено расширение до `HIGH,CRITICAL`, но оно пока не в main.

Успешный CI подтверждает прохождение автоматизированных сценариев на конкретном SHA. Он не подтверждает полную безопасность, корректность всех пользовательских сценариев или готовность production-инфраструктуры.

## 4. Аутентификация, авторизация и tenant isolation

В main подтверждены JWT HS256 с проверками issuer/audience/expiry, Argon2 password hashing, token-version invalidation, роли admin/editor/viewer, tenant-scoped запросы, persisted sessions и проверка session ownership, organization, expiry и revoked state. Login throttling использует Redis в Compose и fail-closed поведение при отказе Redis.

В исходниках и тестах присутствуют проверки RBAC, tenant boundaries, ownership сессий и отзыва. В просмотренных участках очевидного обхода tenant isolation не обнаружено. Это не заменяет проверку каждого endpoint и каждого межтабличного отношения.

### Подтверждённая проблема

В main локальный fallback `LoginRateLimiter` хранит IP buckets в памяти. При появлении большого количества уникальных ключей просроченные записи не удаляются глобально и могут накапливаться. В production Compose используется Redis, поэтому основной production path не зависит от этого словаря, но fallback не следует использовать на доступном извне сервисе. Исправление очистки подготовлено в открытом PR #153 и ещё не находится в main.

### MFA

MFA в main отсутствует. PR #148 содержит реализацию TOTP, AES-GCM шифрование секретов, replay prevention, recovery codes, rate limiting, отзыв сессий, frontend flow, E2E и PostgreSQL concurrency tests. На последнем head PR #148 `372ba49111568d75442d60e3604104f89a75ea80` все четыре workflow завершились успешно: [ECC CI](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46360118822), [Security Scan](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46360118685), [browser E2E](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46360118781) и [PostgreSQL concurrency](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46360118717). PR остаётся открытым и не слит.

PR #148 большой: 45 файлов, около 3,980 добавлений; сравнение с текущим main показывает 143 commits ahead и 3 behind. Перед merge требуется внимательное ревью всего итогового diff и проверка интеграционной истории, а не только доверие зелёным workflow.

**Замечание по PR #148, устранено в его ветке:** README теперь содержит генерацию отдельного 32-байтового ключа в base64url для macOS/Linux и PowerShell, а также предупреждение о резервировании ключа. Отдельная инструкция [MFA key management](../security/mfa-encryption-key-management.md) описывает ротацию и восстановление. Реальная проверка key recovery в целевой инфраструктуре всё ещё не выполнена.

## 5. Открытые PR и интеграция

До последнего обновления ветки последние обнаруженные проверки большинства PR завершились успешно на их собственных SHA. PR #148 на head `372ba49111568d75442d60e3604104f89a75ea80` прошёл ECC CI, Security Scan, browser E2E и PostgreSQL concurrency; PR остаётся 3 commits behind main.

| PR | Назначение | Статус |
|---|---|---|
| [#160](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/160) | Согласованные обновления React/Vite/Node/Nginx | CI/Security success; открыт |
| [#157](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/157) | Python dependency minima | CI/Security success; открыт |
| [#155](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/155) | GitHub Actions и lockfile verification | CI/Security/lock verification success; открыт |
| [#154](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/154) | Получение recovery evidence из S3 | CI/Security success; открыт |
| [#153](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/153) | Очистка просроченных in-memory rate-limit buckets | CI/Security success; открыт |
| [#148](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/148) | MFA, auth hardening и audit stack | Latest head ECC CI/Security/E2E/PostgreSQL concurrency: success; 3 commits behind main |
| [#165](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/165) | Session ownership/revocation tests, перенесены на актуальный main | CI/Security выполняются; открыт |
| [#137](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/137) | CSP и browser response headers | CI/Security success; открыт |
| [#136](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/136) | Governance, roadmap и аудит-документация | Latest head ECC CI/Security success; 39 commits ahead, 3 behind main |

Текущий head PR #136 `fd1e04fa920c470eb6bc9ecd386a8d8cc8e077ba` прошёл ECC CI и Security Scan: [ECC CI #46361396255](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46361396255), [Security Scan #46361396260](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46361396260). Восемь прежних PR-веток отстают от `main` на 3 коммита; новый PR #165 создан непосредственно от текущего `main` и не имеет этого отставания. Правила требуют актуальности ветки перед merge. PR #136 содержит 39 commits ahead, PR #148 — 143 commits ahead относительно main; оба требуют контролируемой интеграции.

## 6. Frontend и пользовательские сценарии

В main есть React/TypeScript интерфейс, а frontend build проходит CI. Основной компонент `frontend/src/App.tsx` содержит около 821 строки и объединяет много экранов и состояний.

В main CI нет полноценного browser E2E набора. PR #148 добавляет Playwright сценарии MFA/login, основные workflow, session security и viewer restrictions. До merge эти проверки нельзя считать частью защищённой основной ветки.

Риски: регрессии при истёкшей сессии, смене ролей, сетевых ошибках, импорте/экспорте CSV и конкурентном редактировании могут остаться незамеченными, если проверять только сборку и API tests.

## 7. Архитектура и данные

Основной backend сосредоточен в `backend/app/main.py` (около 2,100 строк), где находятся модели, auth, middleware, маршруты и значительная часть бизнес-логики. Это не найденная уязвимость, но существенный риск сопровождения и ревью. Следующий архитектурный этап — постепенное разделение моделей, схем, routers и service layer по доменам с сохранением API-контрактов.

В main 13 миграций Alembic, последняя — `0013_auth_sessions`. Миграция MFA `0014_mfa_lifecycle` находится в PR #148. CI проверяет upgrade миграций на SQLite и PostgreSQL smoke scenarios, однако upgrade/restore на реальных старых установках и больших объёмах данных не проводился.

## 8. Журнал аудита

Бизнес-операции записывают audit events; для части операций предусмотрена транзакционная связь с изменением данных. Но журнал хранится в той же базе и не является криптографически неизменяемым. Администратор БД с достаточными правами может изменить или удалить записи.

До коммерческого использования нужны ограничение DB permissions, отдельное архивное хранилище, контроль целостности (например, цепочка хешей/подписи), экспорт в независимый контур и проверенная процедура расследования.

## 9. Backup, restore и эксплуатация

В репозитории есть PostgreSQL backup/restore scripts, проверка целостности, S3 upload/download tooling, systemd scheduling и CI regression tests. Это полезная основа, но она не доказывает восстановление в реальной инфраструктуре.

Не подтверждены:
- live upload/download с реальным S3 provider и минимальными IAM permissions;
- изолированное восстановление БД из off-host backup;
- восстановление age identity и MFA encryption keys;
- immutable retention и защита от удаления;
- измеренные RPO/RTO;
- регулярный запуск systemd timer на целевом сервере и оповещения о пропущенных копиях;
- реальный upgrade/rollback на чистом сервере.

## 10. Supply chain, лицензия и юридические вопросы

Python lockfiles и npm lockfile присутствуют; автоматические vulnerability scans и image SBOM работают. Но SBOM артефакты CI хранятся ограниченное время и не являются завершённым release SBOM с проверенными notices.

Корневого LICENSE нет, GitHub не показывает выбранную лицензию. Документы licensing strategy и commercial agreement являются проектами, а не юридическими разрешениями. Не завершены:
- проверка юридического правообладателя и прав на весь исходный код;
- лицензии прямых и транзитивных зависимостей;
- происхождение шрифтов, иконок, изображений и скопированных фрагментов;
- release SBOM и THIRD-PARTY-NOTICES;
- Community/Commercial licence, contributor terms и юридическая экспертиза.

Пока это не завершено, нельзя рекламировать ECC как Open Source или обещать покупателю чистую цепочку прав.

## 11. Подтверждённые проблемы, риски и непроверенные области

### Подтверждённые проблемы
1. MFA ещё не включена в main; реализация находится в открытом PR #148.
2. В main Trivy gate проверяет только unfixed CRITICAL, а HIGH не блокирует сборку.
3. In-memory rate-limit fallback не очищает все просроченные ключи; исправление в PR #153.
4. Корневой LICENSE отсутствует; юридическая модель не финализирована.
5. Frontend browser E2E не входит в main CI.
6. В PR #148 README не содержит обязательную переменную `ECC_MFA_ENCRYPTION_KEY` в ручной инструкции запуска; комментарий оставлен в PR.

### Существенные риски
1. Нет независимого penetration test или независимого security review.
2. Audit log можно изменить на уровне БД.
3. Большие backend/frontend entrypoints затрудняют сопровождение.
4. Ключи MFA требуют отдельного резервирования и ротации; автоматического массового re-encryption нет.
5. Успешные CI scans не подтверждают отсутствие всех уязвимостей.
6. Cleanup workflow использует явный allowlist для закрытых unmerged refs; SHA и PR provenance проверяются, но корректность эквивалентности кода заменяющим PR остаётся предметом ревью.

### Не проверено
- динамическое тестирование всех endpoint и полный penetration test;
- нагрузка, отказоустойчивость и масштабирование;
- production TLS, firewall, secrets manager и мониторинг;
- реальный S3/IAM restore drill и измерение RPO/RTO;
- восстановление ключей после потери инфраструктуры;
- полный скан Git history на случайно закоммиченные секреты;
- юридическая проверка авторства и всех сторонних компонентов.

## 12. Приоритетный план

1. **P1:** завершить независимый security review auth, tenant isolation, MFA, audit log и deployment boundary.
2. **P1:** провести code review и безопасно интегрировать PR #148; устранить замечание по локальной настройке MFA encryption key.
3. **P1:** завершить юридическую проверку лицензии и provenance, затем опубликовать корректные LICENSE и third-party notices.
4. **P1:** выполнить реальный off-host backup/restore и key recovery drill, измерить RPO/RTO.
5. **P2:** включить HIGH,CRITICAL container scan и merge rate-limit bucket cleanup после обновления веток и повторных checks.
6. **P2:** включить Playwright E2E в main CI и расширить сценарии CSV, expired sessions, network failures и role boundaries.
7. **P2:** постепенно разделить backend monolith и frontend feature state.
8. **P2:** подтвердить private vulnerability reporting, secret scanning/push protection и operational ownership.

## Заключение

Техническая база и CI стали значительно сильнее. Однако ECC пока следует считать **развивающимся продуктом для тестовой и ограниченной пилотной среды с синтетическими/нечувствительными данными**, а не production-ready коммерческой системой. Следующий этап должен быть направлен на интеграцию уже подготовленных security PR и закрытие юридических и эксплуатационных блокеров, а не на бесконтрольное добавление новых функций.

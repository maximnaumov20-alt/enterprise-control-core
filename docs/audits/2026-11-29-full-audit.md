# Enterprise Control Center: полный аудит репозитория

- **Дата аудита:** 2026-11-29
- **Проверенная ветка:** main
- **Проверенный commit main:** 16bf045de4142df0c9c65d086c07798edb4a3874
- **Предыдущая контрольная точка:** 3e1ccdf8df22341ea026e6a340df98c907865adc (аудит 2026-11-25)
- **Репозиторий:** maximnaumov20-alt/enterprise-control-core
- **Статус:** read-only аудит main плюс ограниченные безопасные изменения в отдельной ветке PR #148. main не изменялся, PR не сливались.

## Краткий вывод

ECC заметно продвинулся с прошлого аудита: в main появились persisted authentication sessions с индивидуальным и массовым отзывом, миграция 0013, тесты управления сессиями, runtime monitoring, документация по сессиям и активный ruleset для защиты main. Последний CI и Security Scan main успешны.

При этом продукт всё ещё не готов к production и не должен использоваться с чувствительными или производственными данными. MFA реализована в открытом PR #148, но ещё не находится в main. Не завершены независимая проверка безопасности, юридическое лицензирование, реальный disaster-recovery drill, проверка live S3/IAM и полноценные frontend browser tests в main.

**Оценка готовности к коммерческому MVP: 45–50%.** Это экспертная оценка по проверенным областям, а не измеренная метрика или гарантия безопасности.

## 1. Метод, охват и ограничения

Проверены:
- GitHub metadata и текущий commit main;
- полный список открытых PR, их base/head, состояние и доступные workflow runs;
- сравнение main с предыдущим проверенным commit;
- активный ruleset Protect main и его правила;
- последние CI и Security Scan для main;
- доступные CI/security результаты основных открытых PR и Dependabot PR;
- README, roadmap, security policy, production deployment checklist, database и licensing docs;
- backend API, auth-session model и endpoints, тесты API/RBAC, миграции;
- frontend package manifest и дерево файлов;
- Docker/Compose, workflows, backup/restore scripts и systemd units;
- отдельный security stack PR #148 и связанные PR #149–#151.

Метод: чтение файлов и GitHub API, сравнение commits, просмотр patches и workflow job summaries/logs. Для main не повторялись успешные проверки, пока SHA main не изменился. После изменения PR #148 запущенные GitHub Actions проверялись на новом head commit.

**Не выполнялись:** локальный запуск полного проекта в отдельной среде, динамический fuzzing всех endpoint, независимый penetration test, нагрузочные тесты, проверка production инфраструктуры, live S3/IAM upload/download/restore, реальное восстановление ключей, юридическая экспертиза. Секреты и реальные пользовательские данные не запрашивались и не публиковались. Выводы об исходниках ограничены просмотренными участками и тестами.

## 2. Состояние main и прогресс относительно прошлого аудита

Текущий main: 16bf045de4142df0c9c65d086c07798edb4a3874.

Сравнение с предыдущим проверенным main 3e1ccdf8df22341ea026e6a340df98c907865adc:
- main опережает прежний commit на 12 commits;
- число элементов Git tree выросло со 102 до 112 (включая каталоги); число файловых blob выросло с 86 до 94; прежняя цифра 102 в отчёте 25 ноября была числом всех tree entries, а не числом файловых blob;
- число Alembic migrations выросло с 12 до 13;
- добавлена модель AuthSession и миграция 0013_auth_sessions.py;
- добавлены endpoints для списка сессий, отзыва одной сессии, logout текущей сессии и logout-all;
- добавлены тесты создания, изоляции и отзыва сессий;
- добавлены документы auth-session-management и runtime monitoring;
- добавлены runtime monitoring scripts и тесты;
- полный аудит 2026-11-25 теперь находится непосредственно в main: docs/audits/2026-11-25-full-audit.md. Его SHA файла в main: 0c44a053d78ab3103b928c7860ce121dad55b94c.

Главный подтверждённый прогресс: управление сессиями больше не является только планом. Новые login-сессии сохраняются в БД, session ID включается в access token, а сервер проверяет принадлежность сессии пользователю и организации, срок действия и revoked_at. Отзыв одной сессии и logout-all покрыты backend tests.

## 3. Защита main и governance

В репозитории существует активный ruleset **Protect main**, ID 28054326. Он явно нацелен на refs/heads/main и имеет enforcement active.

Проверенные правила:
- запрет удаления ветки;
- запрет non-fast-forward updates / force push;
- обязательный pull request;
- минимум 1 approving review;
- автоматическое снятие устаревших approvals после новых изменений;
- обязательное разрешение review threads;
- strict required status checks, ветка должна быть актуальной относительно base;
- 7 обязательных checks: test, frontend-build, docker-build, shell-validation, Python dependency audit, Frontend dependency audit, Container image vulnerability scan;
- bypass actors отсутствуют.

Это означает, что прошлое замечание о выключенной защите main больше не актуально: активный ruleset подтверждён прямым чтением GitHub Rulesets API. Classic branch-protection subobject отдельно показывает checks enforcement off, но активный repository ruleset является действующим механизмом защиты.

**Операционный риск:** при единственном разработчике обязательное одобрение другим пользователем может заблокировать merge собственных PR. Наличие независимого второго reviewer не подтверждено. Если второго reviewer нет, следует осознанно решить вопрос с требованием approval, не отключая обязательные CI/security checks.

## 4. CI и Security Scan основной ветки

Последние проверенные runs относятся к текущему SHA main:

- [ECC CI #45559302379](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/45559302379) — Success.
- [ECC Security Scan #45559302309](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/45559302309) — Success.

В ECC CI успешны jobs:
- test;
- frontend-build;
- docker-build;
- shell-validation.

В Security Scan успешны:
- Python dependency audit;
- Frontend dependency audit;
- Container image vulnerability scan.

Job archive-recovery-evidence завершился как skipped; его optional S3 credential/upload steps не выполнялись. Это не ошибка основного CI, но и не доказательство работы реального S3 архива. Повторный запуск тех же успешных main checks не требовался, поскольку SHA main не изменился.

Main security workflow выполняет pip-audit, npm audit, Trivy и генерирует CycloneDX image SBOM. В main Trivy gate ограничен unfixed CRITICAL vulnerabilities; расширение до HIGH,CRITICAL подготовлено в PR #148/#149, но ещё не merged.

## 5. Открытые pull request

На момент проверки обнаружено 26 открытых PR:
- 17 Dependabot PR;
- PR #101;
- PR #136, #137, #138;
- PR #143;
- PR #148, #149, #150, #151.

Важные зависимости и ограничения:
- PR #148 направлен в main и содержит большой сводный MFA/security stack.
- PR #136, #137 и #138 направлены в main; последние доступные ECC CI и Security Scan на их head успешны.
- PR #143 является stacked documentation PR с base branch chore/repository-governance-hardening (ветка PR #136); на его текущем head workflow runs не обнаружены.
- PR #149, #150 и #151 основаны на test/mfa-e2e-cleanup-hardening, а не на main. Их нельзя считать независимыми PR для прямого merge в main.
- PR #151 имеет успешный PostgreSQL security regression run на текущем head, но полный стандартный CI и Security Scan на этом head не обнаружены.
- PR #150 не имеет обнаруженных workflow runs на текущем head.
- PR #149 имеет успешные ECC CI и Security Scan, но остаётся stacked PR.
- PR #101 с S3 recovery evidence имеет успешные CI и Security Scan на проверенном head; реальный AWS/S3 сценарий всё равно не подтверждён.

Dependabot:
- 3 PR имеют подтверждённый провал установки frontend dependencies из-за несовместимых peer dependencies:
  - #20: @types/react 19 конфликтует с @types/react-dom 18;
  - #14: @types/react-dom 19 требует @types/react 19, тогда как PR оставляет @types/react 18;
  - #18: @vitejs/plugin-react 6 требует Vite 8, а PR отдельно проверяется с Vite 7.
- Для остальных проверенных Dependabot heads (#7, #8, #10–#13, #15–#17, #19, #21–#24) доступные CI/Security runs завершились success.
- Эти Dependabot checks датированы 23–24 ноября. При strict up-to-date policy их всё равно нужно обновить относительно текущего main перед merge.

Не следует объединять несовместимые обновления React types или Vite plugin по одному. Их нужно координировать в согласованной группе и проверить совместную установку, build и security scan.

## 6. Архитектура и API

Факты:
- FastAPI/Python backend, SQLAlchemy, PostgreSQL и Alembic;
- React/TypeScript frontend;
- Docker Compose и Nginx gateway;
- основная API реализация по-прежнему сосредоточена в крупном backend/app/main.py (около 81 KB);
- frontend App.tsx также крупный (около 68 KB).

Риск сопровождения: монолитные main.py и App.tsx усложняют независимый review, изоляцию доменов и тестирование. Рекомендуется постепенно разделять API routers, schemas, services, persistence и frontend features, сохраняя API compatibility.

Полный динамический контракт каждого endpoint не проверялся. Нужна актуальная матрица endpoint → role → tenant scope → input validation → audit event → negative tests.

## 7. Аутентификация, авторизация и tenant isolation

В main подтверждены:
- JWT HS256 с issuer/audience/expiry;
- Argon2 password hashing;
- token_version для инвалидирования старых access tokens;
- login rate limiting через Redis с fail-closed поведением при отказе общего хранилища;
- роли admin/editor/viewer;
- persisted per-login AuthSession с expiry и revoked_at;
- session-scoped access token и проверка session ownership/organization;
- индивидуальный отзыв сессии и logout-all;
- composite foreign key AuthSession к паре organization_id/user_id.

В backend tests есть проверки:
- создание persisted session после login;
- отзыв текущей сессии;
- logout одной сессии без завершения другой;
- logout-all;
- невозможность отозвать чужую сессию;
- tenant-scoped API и RBAC.

Ограничения:
- старые access tokens без sid временно принимаются по прежнему token_version механизму до expiry; это rollout compatibility, но требуется контролировать срок жизни и окончание переходного периода;
- refresh-token rotation отсутствует;
- MFA в main не реализована;
- независимая проверка auth/session/tenant isolation не проводилась;
- retention/cleanup policy для expired/revoked session rows не завершена.

Расширенное покрытие cross-tenant API и MFA/session isolation подготовлено в PR #151 и связанных ветках, но не полностью включено в main.

## 8. MFA и безопасность открытого PR #148

PR #148 содержит:
- TOTP primitives;
- AES-256-GCM encrypted secret storage с AAD, привязанным к organization/user;
- MFA enrollment и challenge login;
- replay protection через условное обновление accepted counter;
- одноразовые recovery codes;
- rate limiting и Redis fail-closed;
- MFA lifecycle cleanup;
- frontend enrollment/login flow;
- browser E2E;
- PostgreSQL concurrency tests;
- расширенный container scan HIGH,CRITICAL.

MFA пока не включена в main. PR #148 остаётся открытым draft. Его нельзя объявлять production-ready только по успешным CI.

### Выполненное безопасное исправление в PR #148

При review обнаружено, что recovery codes генерировались через token_hex(5), то есть имели 40 бит случайности. Это слабее разумного запаса для recovery credential.

В ветке PR #148 генерация изменена на token_hex(16), что даёт 128 бит случайности и 32 hex-символа. В test_mfa_lifecycle.py добавлены assertions для recovery codes при первичном выпуске и регенерации: длина 32 символа и только uppercase hex.

Изменены:
- backend/app/mfa_routes.py
- backend/tests/test_mfa_lifecycle.py

Коммиты:
- c78e83185f608fcd7dacd64229dcdcd39c24fb1e
- 1c67651fa336054e5b65ee790aaabec4560873e8

PR: [#148](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/148).

На текущем head 1c67651fa336054e5b65ee790aaabec4560873e8 все четыре workflow успешны:
- [ECC CI #46213423407](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46213423407) — success;
- [ECC Security Scan #46213423908](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46213423908) — success;
- [Frontend browser E2E #46213423419](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46213423419) — success;
- [MFA PostgreSQL concurrency #46213423396](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46213423396) — success.

В ECC CI успешны backend tests, migrations, frontend build, Docker build и shell validation. Archive recovery evidence job skipped, как и ожидается без optional credentials. Все security jobs успешны. Это подтверждает проверки на PR head, но не меняет main.

При повторном review PR #148 обнаружена устаревшая версия docs/security/mfa-lifecycle.md. Исправление внесено отдельным коммитом c77fc7768f29f57f78e7b187e8cb29197b4304b3: документ теперь отражает frontend flow, PostgreSQL concurrency, cleanup, browser E2E и реальные эксплуатационные ограничения. CI/security/E2E повторно запущены на новом head; результат ожидается.

## 9. Обработка ошибок, транзакции и аудит действий

Проверены:
- транзакционные commit/rollback patterns в API;
- audit event writes для критичных auth/session и бизнес-операций;
- optimistic version columns для ряда сущностей;
- тесты, в которых ошибка audit write приводит к отказу операции/rollback, а не к молчаливому изменению состояния.

Подтверждённого обхода audit transaction в просмотренных сценариях не найдено.

Архитектурный риск остаётся: audit events хранятся в той же базе и не являются криптографически неизменяемыми. Администратор БД с достаточными правами может изменить или удалить записи. Нужны отдельный контур хранения, ограничение прав, tamper-evident механизм и регулярная проверка целостности.

## 10. Миграции и целостность данных

В main обнаружено 13 последовательных Alembic migrations, включая 0013_auth_sessions.py.

CI выполняет migration test с переходом от начальной миграции к head и проверкой сохранения legacy asset record после upgrade. В моделях используются tenant-scoped constraints, composite foreign keys и optimistic locking для ряда сущностей.

Не проверено:
- upgrade на всех поддерживаемых старых production-like версиях;
- downgrade для всех миграций;
- миграции на больших объёмах;
- восстановление после прерванной миграции;
- реальные PostgreSQL upgrade drills для каждой версии.

## 11. Frontend и тестовое покрытие

Main:
- package.json и package-lock.json присутствуют;
- npm ci и production build проходят;
- в текущем дереве main не обнаружены frontend unit/e2e test/spec файлы;
- отдельный coverage report или измеренный процент покрытия не найден.

Это подтверждает компиляцию, но не полное поведение UI.

PR #148 добавляет Playwright browser E2E, включая auth/workflow сценарии; его текущий E2E run успешен. До merge это не является покрытием main.

Рекомендуется сохранить E2E в main после review и добавить тесты role-aware UI, сетевых ошибок, истёкшей сессии, CSV import/export, MFA и основных CRUD workflows.

## 12. Зависимости, лицензии и supply chain

Подтверждено наличие hash-pinned:
- backend/requirements-runtime.lock;
- backend/requirements-dev.lock;
- frontend/package-lock.json.

Main security workflow выполняет pip-audit, npm audit, Trivy и CycloneDX SBOM generation. SBOM artifacts хранятся ограниченное время (30 дней), поэтому release-specific archival остаётся отдельной задачей.

**Подтверждённый release blocker:** GitHub repository metadata показывает license=null; корневой LICENSE в main отсутствует. docs/licensing/LICENSING-STRATEGY.md и docs/licensing/DEPENDENCY-AUDIT.md являются planning/audit documents, а не опубликованной лицензией или юридическим разрешением на коммерческое распространение.

Не завершены:
- legal review Community/Commercial terms;
- contributor rights/CLA;
- dependency и bundled asset licence/provenance inventory;
- release-specific SBOM и THIRD-PARTY-NOTICES;
- проверка лицензий транзитивных Python/npm и OS packages.

## 13. Docker, конфигурация и секреты

Проверены Dockerfiles, docker-compose.yml, .env.example и CI configuration.

Положительные признаки:
- API, PostgreSQL и Redis не публикуются напрямую на host ports в стандартном Compose setup;
- frontend bind по умолчанию ограничен loopback;
- API container использует non-root runtime;
- CI проверяет Compose config и container builds;
- trusted proxy configuration opt-in и требует явных CIDRs.

Непроверенные области:
- реальная production network segmentation и TLS;
- secret manager integration и rotation;
- runtime image provenance;
- проверка всех образов по immutable digests;
- полное сканирование Git history на секреты.

В main tree не обнаружен отдельный gitleaks/trufflehog secret-scanning workflow. Это не доказывает наличие опубликованных секретов, но означает, что отсутствие секретов нельзя считать подтверждённым этим аудитом.

docs/SECURITY.md указывает, что private vulnerability reporting channel ещё не настроен. Это нужно исправить до привлечения внешних пользователей.

## 14. Backup, restore и эксплуатационная готовность

В main присутствуют:
- PostgreSQL backup/restore scripts;
- age encryption;
- S3 upload/download logic с read-back/checksum verification;
- SHA-256 и size checks;
- backup health/freshness monitoring;
- systemd service/timer;
- restore runbook;
- CI backup/restore regression tests.

Фактическое доказательство: main CI run #45559302379 успешен; PR #148 также повторно прошёл backup/restore-related CI. Однако optional archive-recovery-evidence S3 steps были skipped. Fake AWS/offline tests не подтверждают реальную IAM policy, доступность облака, долговечность объектов или восстановление в целевой инфраструктуре.

Не подтверждены:
- реальный S3 upload/download/restore с production-like IAM;
- ключевой escrow и восстановление age/MFA encryption keys;
- immutable retention/object lock;
- регулярный isolated restore drill;
- измеренные RPO/RTO;
- мониторинг пропущенных backup jobs на реальном сервере;
- реальная установка systemd units и проверка расписания.

## 15. Документация и подтверждённые несоответствия

Main содержит roadmap, security policy, production deployment checklist, database docs и исторический full audit.

Подтверждённое несоответствие в README main: он по-прежнему перечисляет selective token revocation как outstanding, хотя persisted session management и индивидуальный/account-wide session revocation уже реализованы и отмечены в roadmap/security docs.

Исправление подготовлено в PR #143, вместе с repository-wide audit addendum. PR #143 остаётся open и направлен в base branch chore/repository-governance-hardening, а не непосредственно в main.

В PR #148 обнаружена отдельная устаревшая фраза в docs/security/mfa-lifecycle.md о том, что frontend/cleanup/E2E/PostgreSQL tests отсутствуют; текущая ветка уже содержит эти компоненты.

## 16. Подтверждённые дефекты, риски и непроверенные области

### Подтверждённые дефекты / несоответствия
1. Нет LICENSE в корне main; repository license metadata null.
2. README main не синхронизирован с реализованным session revocation.
3. Устаревшее описание MFA lifecycle в PR #148 исправлено в коммите c77fc7768f29f57f78e7b187e8cb29197b4304b3; новый head ещё проходит проверки.
4. Dependabot PR #14, #18 и #20 имеют реальные peer dependency resolution failures.
5. В main отсутствует frontend unit/e2e test suite в проверенном дереве.

### Существенные риски
1. Нет независимого penetration test или formal security review.
2. MFA остаётся в открытом PR, не в main.
3. Audit log не является tamper-evident.
4. Live S3/restore/key recovery не подтверждены.
5. Нет измеренных RPO/RTO.
6. Нет secret scanning workflow в просмотренном дереве main.
7. Нет опубликованной лицензии и завершённого third-party provenance audit.
8. Монолитные backend/app/main.py и frontend/src/App.tsx усложняют сопровождение.
9. Правило одного approving review может быть неудобно при единственном maintainer.

### Непроверенные области
- динамическая проверка каждого API endpoint;
- fuzzing и нагрузка;
- полная проверка Git history на секреты;
- реальная production deployment/upgrade;
- live cloud storage and restore;
- независимый audit tenant isolation;
- юридическая чистота кода и assets;
- реальные эксплуатационные RPO/RTO и incident response.

## 17. Приоритетный план

**P1**
1. Провести review PR #148 как единого MFA stack, устранить устаревшую документацию и не включать MFA в production до независимой проверки.
2. Опубликовать юридически проверенную Community/Commercial licence и contributor terms.
3. Настроить private vulnerability reporting и secret scanning/push protection, где доступно.
4. Организовать независимый security review, включая MFA, tenant isolation, session lifecycle и audit storage.
5. Провести реальный isolated backup/restore и key-recovery drill.

**P2**
1. Включить Playwright E2E и tenant-isolation/PostgreSQL regressions в main после review.
2. Согласовать React types и Vite plugin Dependabot updates, закрыть peer conflicts.
3. Добавить frontend unit tests и измерение coverage.
4. Установить retention/cleanup policy для sessions, challenges и audit data.
5. Разделить backend/frontend monolith по доменам.
6. Обновить README и audit docs после merge PR #143.
7. Подтвердить upgrade path на чистой инфраструктуре и задокументировать RPO/RTO.

## 18. Оценка готовности к коммерческому MVP

Экспертная ориентировочная оценка:
- функциональность: 70–75%;
- backend/API: 75%;
- автоматизированные проверки: 80%;
- эксплуатация и восстановление: 60%;
- безопасность: 45%;
- лицензирование и release governance: 15–20%;
- общая готовность к коммерческому MVP: **45–50%**.

Оценка выросла умеренно относительно 40–45% в прошлом аудите из-за persisted session management, migration 0013, дополнительного тестового покрытия, runtime monitoring и активного ruleset для main. MFA и дополнительные E2E/security checks пока не вошли в main, поэтому их вклад ограничен проверенным PR head.

**Итог:** ECC уже является развитой pre-MVP основой, но не production-ready продуктом. Допустимы дальнейшая разработка и демонстрация на синтетических данных. До коммерческого внедрения необходимо закрыть лицензирование, независимую безопасность, MFA/session hardening, frontend tests и реальное восстановление инфраструктуры.


---

## 13. Follow-up status update (2026-11-29, after initial audit snapshot)

This addendum records changes made after the audit snapshot above. It does not rewrite the historical findings or imply that any PR has been merged.

### PR and CI status
- PR #148 is no longer a draft. Its current head is `c2e4e417395d6091d0c711273899ca4cdc8f8c6a`. ECC CI #46225669002, Security Scan #46225668998, browser E2E #46225669019 and MFA PostgreSQL concurrency #46225668995 all completed successfully on that head.
- PR #153 is no longer a draft; its CI and Security Scan passed on `18e85ca86e780056b7dd5d5f86527ccbfda3207c`.
- PR #136 is no longer a draft; ECC CI #46225235468 and Security Scan #46225235430 passed on `bec39ab80f3d632fbc1e7ea5d5127646a83a3e63`.
- PR #137 and #138 are no longer drafts. Their ECC CI and Security Scan runs passed on their respective current heads.
- PR #154 replaces the divergent PR #101 recovery-evidence branch. Its clean branch is based on current main; ECC CI #46225613355 and Security Scan #46225613358 passed on `43b9ce831d7809214fff6f08465ee5971cb2d65c`. PR #154 is ready for independent review.
- PR #101 was closed as superseded by #154 after verifying the unique implementation was ported and the replacement checks passed.
- PRs #149, #150 and #151 were closed as superseded after verifying their unique changes/tests were incorporated into PR #148.
- PR #143 remains a documentation PR stacked on PR #136. It must be integrated only after its base PR is merged and its final diff is reviewed.

### Documentation and issue tracking
- README and roadmap in PR #148 now point to the consolidated MFA implementation in #148 rather than superseded PR numbers.
- Issue #139 now distinguishes implemented MFA code from remaining independent review and operational rollout gates.
- Issue #142 now records the verified main ruleset, completed MFA consolidation, and outstanding operational/review blockers.
- PR #154's offline tests verify checksums, sizes, corrupted downloads, unsafe names and no-overwrite behavior. They do not validate live AWS IAM, retention or durability.

### Current integration blockers
- No PR has been merged into main in this follow-up.
- The active main ruleset still requires an independent approval; self-approval is not a substitute.
- The repository has no published binding software licence. The source-available/commercial licence drafts still require rightsholder verification, third-party licence audit and qualified legal review.
- Real-host scheduling, live S3/IAM retrieval, immutable retention, measured RPO/RTO, key custody and independent security review remain unverified.

The earlier sections remain valid as a dated snapshot of main and the PR inventory at the time they were inspected. Use this follow-up section for the subsequent PR/CI status only.


---

## 14. Repository hygiene update (2026-11-29, follow-up)

The initial audit inventory reported 24 open pull requests. The follow-up cleanup consolidated compatible Dependabot changes and closed superseded PRs only after their replacement branches passed current checks.

### Dependency PR consolidation
- [PR #155](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/155) combines GitHub Actions updates from #10, #11, #12, #13 and #15, and adds Dependabot grouping for GitHub Actions, Docker, and compatible pip/npm minor/patch updates. ECC CI #46226050023 and Security Scan #46226050026 passed on head `feea79acb5123d891c31a3656a64926cdaad6feb`. Superseded PRs #10, #11, #12, #13 and #15 were closed.
- [PR #156](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/156) combines frontend Node and Nginx image updates from #7 and #8. ECC CI #46226074003 and Security Scan #46226073941 passed on head `e18f82ef7054f8ef9aaadf8b0404558f9f374c52`. Superseded PRs #7 and #8 were closed.
- [PR #157](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/157) combines Python minimum-version updates from #16, #19, #21, #23 and #24. Existing hash-pinned runtime/dev lockfiles were checked and already contain the exact proposed versions. ECC CI #46226249716 and Security Scan #46226249742 passed on head `a75e5ffd016f570d3ce32bcc0d3db9888e82c732`. Superseded PRs #16, #19, #21, #23 and #24 were closed.
- [PR #158](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/158) combines React and React DOM 19 updates from #14 and #20, aligning runtime packages and type packages. ECC CI #46226294161 and Security Scan #46226294117 passed on head `c1414458e2252a4c3ef5522c8c89c33eaf1b85a1`. Superseded PRs #14 and #20 were closed.
- [PR #159](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/159) combines Vite 8 and React plugin 6 from #17 and #18 because plugin 6 requires Vite 8. Security Scan #46226338600 passed on head `29f80de749d7de92de6eb899053840a5412d6a76`; ECC CI #46226338577 was still running when this addendum was written. PRs #17 and #18 remain open until final CI success.

### Current inventory and limits
- Open PR count is now 15, down from the initial 24 in this audit snapshot. This includes the five consolidated dependency PRs #155–#159 and the core security/recovery/governance PRs.
- The remaining standalone TypeScript 7 major upgrade (#22) is intentionally not combined with other major upgrades; it needs separate compatibility review.
- The repository currently has 142 branches. No historical branch was manually deleted. Superseded Dependabot head refs are no longer present in the branch listing after their PRs were closed. The current integration has no direct branch-deletion operation, so remaining historical branches require ancestry and PR-dependency review.
- Review records for the active core and consolidation PRs still show no independent submitted approval. The active `Protect main` ruleset remains the final integration gate.

This update does not imply that any PR has been merged. All changes remain on review branches; `main` is unchanged.


---

## 15. Dependency consolidation completion (2026-11-29)

The Vite/React-plugin combination is now validated:
- [PR #159](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/159), head `29f80de749d7de92de6eb899053840a5412d6a76`: ECC CI #46226338577 **success** and Security Scan #46226338600 **success**. The frontend build, Docker build, backend tests, shell validation, dependency audits and container vulnerability scan passed.
- Superseded Dependabot PRs #17 and #18 were closed after the replacement passed both workflows.

The dependency consolidation PRs #155–#159 all have successful ECC CI and Security Scan on their recorded heads. Superseded Dependabot PRs #7, #8, #10–#21 (except #22) and #23–#24 were closed only after their replacements passed. The remaining standalone TypeScript 7 PR #22 is retained for separate major-version compatibility review; its old checks passed on its old head, but the branch is behind current main and is not considered ready to merge.

The open PR count is now **13**, down from 24 in the initial snapshot. This count includes PR #143 stacked on #136. No PR has been merged; main remains unchanged. The branch inventory remains 154 because branch deletion is not available through the current integration.


---

## 16. Frontend stack consolidation candidate (2026-11-29)

[PR #160](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/160) combines the individually validated frontend upgrades into one release candidate: React/React DOM 19, matching React types, Vite 8, React plugin 6, TypeScript 7, Node 26 build image and Nginx 1.31 runtime image.

On head `9f23d220a8d5fa44d7e2f83a6311131b629c18e8`:
- Frontend build passed.
- Shell validation passed.
- Frontend dependency audit passed.
- Python dependency audit passed.
- Backend tests, Docker build and container vulnerability scan were still running at the time of this update.

PRs #156, #158, #159 and #22 remain open until the combined PR passes all required checks. No dependency PR was closed based solely on individual component tests.

Current repository inventory after opening #160: 14 open PRs and 143 branches. Main remains at `16bf045de4142df0c9c65d086c07798edb4a3874`; no merges were performed.

---

## 17. Verified repository state (2026-11-29, 11:53 UTC+07:00)

This section supersedes the provisional counts and pending-check statements in sections 14–16 where they conflict. Earlier sections remain historical snapshots.

### Dependency consolidation result
- PR #160 consolidates React/React DOM 19, matching React type packages, Vite 8, `@vitejs/plugin-react` 6, TypeScript 7, Node 26 and Nginx 1.31.
- On head `9f23d220a8d5fa44d7e2f83a6311131b629c18e8`, ECC CI run [#46226605633](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46226605633) completed successfully: backend tests, frontend build, Docker build and shell validation passed. The main-push-only archive job was skipped as expected for a pull request.
- Security Scan run [#46226605572](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46226605572) completed successfully: Python dependency audit, frontend dependency audit and container image vulnerability scan passed.
- PRs #156, #158, #159 and #22 were closed as superseded by #160 only after the combined stack passed both workflows. Their individual changes are represented in #160.
- PR #155 (GitHub Actions/dependabot grouping) passed ECC CI #46226050023 and Security Scan #46226050026.
- PR #157 (compatible Python dependency minimums) passed ECC CI #46226249716 and Security Scan #46226249742.

### Current inventory
- 10 open pull requests: #160, #157, #155, #154, #153, #148, #143, #138, #137 and #136.
- 142 branch refs were returned by the GitHub branches API (100 on page 1 and 42 on page 2). This includes historical and closed-PR branches; it is not a count of active workstreams.
- PR #143 remains stacked on #136 and is not independently integrated into main.
- The default branch remains at `16bf045de4142df0c9c65d086c07798edb4a3874`. No PR was merged and no direct change was made to main.
- The current connector supports branch listing but does not expose branch deletion. No branch was deleted; historical refs need a safe ancestry/PR dependency review before cleanup.

### Remaining work and release gates
- Obtain independent review for the security, recovery and governance changes; do not bypass the active main ruleset.
- Retarget and validate PR #143 only after #136 is integrated, then review its final diff and checks.
- Keep #155 and #157 separate from the frontend major-version stack; each has its own successful CI/security evidence.
- Complete live AWS IAM/retrieval/retention and restore drills, document measured RPO/RTO, verify secret/key custody and obtain an independent security review.
- Select and legally review a binding software licence before any commercial distribution.

The repository is more orderly than at the initial audit snapshot, but successful CI on pull requests is not equivalent to a merged release or production readiness.

---

## 18. Branch inventory review (2026-11-29, follow-up)

A fresh GitHub API inventory returned 142 branch refs, including `main`. Cross-referencing branch names against 158 pull requests (open and closed) produced this classification for non-main refs:

- 10 refs belong to currently open PRs.
- 97 refs belong to branches whose PRs were merged.
- 33 refs belong to closed, unmerged PRs.
- 1 ref (`ci/verify-python-lockfile-drift`) has no matching PR in the retrieved PR history.

This is a provenance classification, not a deletion recommendation. A merged PR does not by itself prove that deleting its source ref is operationally harmless; closed unmerged branches may contain commits not present in main.

### Specific findings
- The unassociated branch `ci/verify-python-lockfile-drift` is 27 commits behind main, with no ahead commits in the GitHub compare result. It has no unique commits relative to main and is a candidate for deletion after confirming no external automation depends on the ref. The current integration cannot delete branches.
- Several closed/unmerged refs are stale or superseded. Examples include #156/#158/#159 and #22, now replaced by validated #160; #152 replaced by #153; and the original MFA component PRs #134/#141/#144/#145/#146, consolidated into #148. Their branch refs remain present.
- Some older closed/unmerged branches have small unique diffs against current main (for example, old no-op audit, transaction rollback, frontend expired-session and API no-store branches). Do not delete these solely because their PRs are closed; confirm that their intended behavior was merged by a later PR first.
- The available GitHub integration has no branch deletion action. No refs were deleted or force-updated.

### Cleanup policy
1. Keep all 10 open-PR refs.
2. For 97 merged-PR refs, consider routine deletion only after checking no workflow/release automation references the branch.
3. For 33 closed/unmerged refs, compare their unique commits and changed files against main and replacement PRs; preserve any unported behavior.
4. Review the one unassociated dependency-workflow branch before deciding whether to open a PR or retire it.

No changes to `main` were made during this inventory review.


---

## 19. Closed-branch salvage verification (2026-11-29, follow-up)

The seven previously flagged closed/unmerged PR branches were compared with the current `main` and their original PR diffs were inspected. Their intended behavior is already represented in current `main`; none needs a new recovery PR.

| Closed PR | Intended change | Verification against current `main` |
|---|---|---|
| [#105](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/105) | Preserve department/employee deletion audit snapshots | Both delete handlers persist entity details; API tests assert the snapshots and failed-delete audit behavior. |
| [#131](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/131) | Display expired authentication sessions accurately | Frontend derives expired/revoked/active status from `expires_at` and `revoked_at`, and suppresses revoke actions for expired/revoked sessions. |
| [#45](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/45) | Avoid audit events for unchanged employee updates | Employee update filters unchanged values; `test_noop_employee_update_does_not_create_audit_event` is present in main tests. |
| [#49](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/49) | Avoid audit events for unchanged user updates | User update filters unchanged values and returns without writing an audit event when no effective changes remain. |
| [#69](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/69) | Roll back password changes if audit persistence fails | Password hash and token version update are in the same transaction as the audit write; integrity failure triggers rollback and HTTP 409. |
| [#52](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/52) | Return a conflict when deleting a referenced asset | Main checks maintenance references before deletion and returns HTTP 409; a regression test confirms the asset remains and no delete audit event is written. |
| [#106](https://github.com/maximnaumov20-alt/enterprise-control-core/pull/106) | Prevent API response caching | Middleware sets `Cache-Control: no-store` and `Pragma: no-cache` for `/api/`; tests cover successful, unauthorized, not-found and validation responses while leaving `/health` unchanged. |

The old branches still show small unique commit counts relative to current `main` because they diverged from older base commits. That does not mean their features are missing: the current source and regression tests provide direct evidence that the behavior was subsequently implemented. No cherry-pick or replacement PR was created.

### Branch cleanup decision

These seven branch refs are now **verified as functionally superseded** by current `main`. They can be included in a future stale-branch cleanup batch after checking workflow/release references. No branch deletion was performed because the available GitHub integration exposes no branch-delete operation. The unassociated `ci/verify-python-lockfile-drift` ref remains a separate candidate (27 commits behind, zero ahead) and was not deleted.

This verification was source-and-test inspection only. The existing CI evidence for current `main` was not rerun because its commit did not change.


---

## 20. Additional closed-branch review (2026-11-29, follow-up)

A second batch of closed/unmerged PRs was checked against the current `main` source, regression tests, workflows and documentation.

### Verified as superseded by current main

- **PR #85 — PostgreSQL optimistic concurrency:** the current `.github/workflows/ci.yml` contains the PostgreSQL stale-write integration scenario for all six versioned entities. PR #85 itself records that it was closed as a duplicate of merged PR #87.
- **PRs #75 and #76 — asset optimistic locking:** current `main` has the asset version column, expected-version API contract, conditional versioned writes, stale-update conflict handling and corresponding API tests. This behavior is present in the current application and migration history.
- **PR #71 — asset deletion/audit transaction:** current asset deletion keeps the audit write, deletion and commit in one transaction boundary; API tests cover audit-integrity failure and rollback.
- **PRs #56 and #58 — software-license create/update transaction safety:** current API tests cover create and update integrity conflicts, rollback and absence of a partial audit event.
- **PR #47 — no-op maintenance/software-license updates:** current tests cover unchanged maintenance updates, repeated resolution without timestamp/audit churn, and unchanged software-license updates.
- **PR #32 — relationship/tenant boundaries:** current API tests include rejection of foreign-organization department assignments and inactive maintenance assignees, while checking that rejected changes leave records unchanged.
- **PR #26 — trusted-proxy documentation:** current `docs/SECURITY.md` and `docs/PRODUCTION-DEPLOYMENT.md` document that the bundled gateway overwrites `X-Real-IP`, does not resolve arbitrary `X-Forwarded-For`, and requires edge throttling for upstream-proxy deployments.
- **PR #135 — cryptography runtime dependency:** the consolidated MFA implementation in PR #148 declares `cryptography` in `backend/requirements-runtime.in` and updates the hash-locked runtime/development dependency files. This dependency is not yet in main because MFA remains unmerged; the old standalone dependency branch is superseded by the consolidated MFA PR.

No additional PRs or branches were created. The existing successful main CI evidence was not rerun because main did not change.

### Preserve for further review: PR #140

PR #140 (`chore/verify-python-lockfiles`) contains a Python lockfile drift-verification workflow that is **not present in current main**. The main branch has the lockfile generation workflow, but the separate workflow from #140 that regenerates hashed lockfiles and rejects drift is absent from the current workflow tree.

PR #140 was closed with a note that its changes were consolidated into #148. The #148 diff contains the cryptography dependency and regenerated lockfiles, but does not contain `.github/workflows/python-lockfiles.yml`. Therefore the workflow portion of #140 is not proven to have been ported. Preserve its source branch as a candidate for a narrowly scoped CI improvement; do not classify it as safe to delete yet.

This is a source/diff inspection result, not a claim that the lockfile verifier has been tested on current main.


---

## 21. Python lockfile verification recovery (2026-11-29, follow-up)

The previously preserved workflow from closed PR #140 has now been ported into the existing open PR #155 rather than creating another branch or PR.

Changes on PR #155 head `75028f036b2151ed8625c768b705f6c147db8fce`:

- Added `.github/workflows/python-lockfiles.yml`, which recompiles runtime and development hash locks from their declared inputs, normalizes generated command metadata, rejects lock drift, and verifies a clean hash-locked development install.
- Updated `.github/workflows/python-dependency-locks.yml` to pin the compiler pair to `pip==24.3.1` and `pip-tools==7.5.1`. The verifier checks that the generator and verifier use the same versions.
- Reused the existing Dependabot/GitHub Actions consolidation PR #155; no new branch or PR was created.
- The old PR #140 branch remains available as historical source. It is no longer needed as a separate active recovery candidate once the port is validated.

Fresh checks on PR #155 head `75028f036b2151ed8625c768b705f6c147db8fce` were started:
- Python dependency lock verification: run [46227448146](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46227448146), in progress at audit time. Runtime lock regeneration had passed; development lock regeneration was still running.
- ECC CI: run [46227448106](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46227448106), in progress.
- ECC Security Scan: run [46227448105](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46227448105), in progress.

Previous successful checks on PR #155's earlier head do not validate this new revision. No result is claimed until the fresh runs complete.

### Deferred dependency candidate: PR #9

Closed PR #9 only changes the API image base from `python:3.12-slim` to `python:3.15-slim`. This update was not included in the validated dependency consolidation. It remains deferred: a newer interpreter base must not be adopted solely because Dependabot proposed it; runtime compatibility, image availability and the full backend/database test matrix need explicit validation first. Keep the current Python base unchanged for now.

The first verifier run on `75028f036b2151ed8625c768b705f6c147db8fce` failed at the drift check because the tracked lockfile command headers still contained `--no-index`, while the generator command did not. Both lockfile headers have now been aligned with the generator, and the redundant normalization step was removed.

The corrected PR #155 head is `25dbb73d78fd4ef468d78c562b1df82a8f0c2b69`. Fresh runs were started for this exact SHA:
- ECC CI: [46227536872](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46227536872)
- Python dependency lock verification: [46227536873](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46227536873)
- ECC Security Scan: [46227536878](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46227536874)

These corrected runs were still in progress at the time of this audit update. The earlier failed verifier run is retained as evidence of the defect and is not being hidden or treated as a pass.

No changes to `main` were made. No branches were deleted and no PRs were merged.


### Lockfile verifier follow-up: root cause narrowed (2026-11-29)

The failed verifier run [46227536873](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46227536873) was inspected at job-log level. Both lock regeneration steps succeeded. The drift check failed only because regenerated lock headers included `--no-index`, while the tracked headers did not.

The workflow configuration has now been made explicit and consistent:
- `.github/workflows/python-dependency-locks.yml`: both generator commands now pass `--no-index`.
- `.github/workflows/python-lockfiles.yml`: both verifier commands now pass `--no-index`.
- Both lockfile command headers record the same `--no-index` option.

This preserves the existing no-index behavior rather than deleting generated metadata. The four changes were committed to PR #155; latest PR head at this update: `2103712599e52560b1c39f01682328955022cc9f`.

New workflow attempts appeared for intermediate commit `d02d833e1e76c2290a4c871d0351a91b5bff7ffa`:
- ECC CI: [46228051419](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46228051419), queued at audit time.
- Python lock verification: [46228051260](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46228051260), in progress.
- Security Scan: [46228051282](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46228051282), in progress.

These attempts predate the final lockfile-header commits in the PR head and therefore do not validate the latest SHA. A fresh run against the exact latest head is still required. Earlier green CI/security results on older SHAs remain historical only.



### Lockfile verifier follow-up: preserve package-index resolution (2026-11-29)

The next verifier attempt [46228057256](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46228057256) exposed a second issue: explicitly passing `--no-index` prevented pip-tools from resolving declared FastAPI requirements from the package index. This was a workflow configuration mistake, not an application dependency conflict.

Corrective changes are now on PR #155:
- Removed explicit `--no-index` from both the dependency-lock generator and verifier commands so package resolution can use the configured index.
- Kept a narrowly scoped normalization step in the verifier to remove the unexpected `--no-index` token from pip-tools' generated command-comment header only. It does not alter dependency versions or hashes.
- Restored both tracked lockfile headers to the generator's non-`--no-index` command form.

Latest PR #155 head at this update: `d6cbace26ddcb33d6b8d5b4058c6b6dd267f1043`.

A verifier run [46228111116](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46228111116) was in progress on the immediately preceding commit `9f1babcd3de91a9a9adbb35bdb3946345b9d0b14`; it is not evidence for the final PR head. ECC CI and Security Scan were also running on that intermediate SHA. The exact final head still requires fresh validation. Do not merge #155 until all required checks pass on the same head SHA.



### Lockfile verifier: successful corrected run (2026-11-29)

The corrected Python dependency lock verification completed successfully on PR #155 commit `d6cbace26ddcb33d6b8d5b4058c6b6dd267f1043`: [run 46228117866](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46228117866).

The successful run confirms:
- runtime lock regeneration passed;
- development lock regeneration passed;
- generated command metadata normalization passed;
- `git diff --check` and exact lockfile drift check passed;
- clean hash-locked development dependency installation and `pip check` passed.

PR #155 was subsequently advanced to `6d789f6cd8ca0f3e3be3d13f0895b336931a7e07` by a comment-only clarification in the verifier workflow. The successful lock check is therefore on the immediately preceding content SHA, not the final current PR head. ECC CI [46228117874](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46228117874) and Security Scan [46228117895](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46228117895) were still running on `d6cbace26ddcb33d6b8d5b4058c6b6dd267f1043` at the time of this update. Do not treat them as checks on the final head.



### Follow-up verification: PR #155 current head (2026-11-29)

The current PR #155 head is `6d789f6cd8ca0f3e3be3d13f0895b336931a7e07`. All required workflows have now completed successfully on that exact SHA:
- [Python dependency lock verification](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46228163608) passed.
- [ECC Security Scan](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46228163613) passed: Python dependency audit, frontend dependency audit, and container image vulnerability scan.
- [ECC CI](https://github.com/maximnaumov20-alt/enterprise-control-core/actions/runs/46228163658) passed: backend tests, frontend build, Docker build, and shell validation. The main-push-only archive job was skipped as expected.

The PR description was corrected to replace stale SHA/run references with the exact-head evidence above. PR #155 remains open and unmerged pending independent review required by the main ruleset.


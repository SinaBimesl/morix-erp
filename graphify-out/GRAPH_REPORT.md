> Project freshness: run `bash tools/graphify/run status`; commit equality alone does not establish freshness. Source, OpenAPI and approved docs are authoritative.

# Graph Report - morix-erp  (2026-12-18)

## Corpus Check
- 270 files · ~156,209 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: .mako 1, (none) 1)

## Summary
- 2363 nodes · 7151 edges · 116 communities (85 shown, 31 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 351 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `6fb56ba2`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- sqlalchemy
- conflict
- package.json
- routes_org.py
- routes_auth.py
- client_ip
- create_item
- test_users.py
- session.tsx
- finance/api.py
- test_readiness.py
- test_org.py
- page_params
- conflict
- catalog/api.py
- Settings
- production/api.py
- WriteModel
- unprocessable
- documents/api.py
- Role
- devDependencies
- utcnow
- Staff
- production/models.py
- pytest
- RepairOrder
- migrate
- tasks/api.py
- test_proxy_headers.py
- invoice-builder.tsx
- get_or_404
- workspace.tsx
- router.tsx
- rehearse-release.py
- Base
- test_seed.py
- test_org_seed.py
- test_permissions.py
- healthcheck
- test_lists.py
- snapshot
- routes_users.py
- Security review — implemented backend
- claims_api.py
- MorixERP V1 frontend roadmap
- ProductionOrder
- i18n.ts
- AuditEvent
- Capture
- Base
- inventory/service.py
- run_migrations_offline
- test_cli_prunes_old_sessions
- customers/api.py
- test_app.py
- _authenticate
- V1.1 workshop workflows
- test_health.py
- V1 frontend verification and handoff
- create_order
- test_route_protection.py
- test_offline_sql_creates_every_table
- test_reference_api.py
- .__call__
- inventory/links.py
- MorixERP
- test_commit_failure_returns_500_with_request_id_and_rolls_back
- record
- workflows.spec.ts
- test_every_mutating_operation_records_a_safe_audit_event
- test_streaming_failure_preserves_the_started_status_and_request_id
- test_request_log.py
- users/permissions.py
- Persistent local V1 workshop review
- Session
- Implemented backend integration coverage
- compilerOptions
- Security review — implemented backend
- test_postgres.py
- Business Requirements
- catalog/conftest.py
- BACKEND_ROADMAP.md
- scripts
- Operations
- MorixERP — Agent Instructions
- users/service.py
- Ubuntu backend deployment
- Backend boundaries and design assumptions
- Workflows
- RequestLogMiddleware
- Domain Model
- health_db
- Owner decisions for backend rollout
- frontend/AGENTS.md
- merp-backend

## God Nodes (most connected - your core abstractions)
1. `Account` - 130 edges
2. `get_or_404()` - 104 edges
3. `client_ip()` - 83 edges
4. `Base` - 80 edges
5. `WriteModel` - 78 edges
6. `record()` - 75 edges
7. `post()` - 68 edges
8. `conflict()` - 61 edges
9. `ReadModel` - 56 edges
10. `unprocessable()` - 48 edges

## Surprising Connections (you probably didn't know these)
- `Configuration and secrets` --references--> `Settings`  [INFERRED]
  CLAUDE.md → backend/app/core/config.py
- `Implemented (Core)` --references--> `Base`  [INFERRED]
  CLAUDE.md → backend/app/core/db.py
- `Phase 0: Foundation (existing code)` --references--> `AuditEvent`  [INFERRED]
  BACKEND_ROADMAP.md → backend/app/core/audit.py
- `Phase 0: Foundation (existing code)` --references--> `record()`  [INFERRED]
  BACKEND_ROADMAP.md → backend/app/core/audit.py
- `Phase 0: Foundation (existing code)` --references--> `UTCDateTime`  [INFERRED]
  BACKEND_ROADMAP.md → backend/app/core/db.py

## Import Cycles
- None detected.

## Communities (116 total, 31 thin omitted)

### Community 0 - "sqlalchemy"
Cohesion: 0.05
Nodes (22): downgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade() (+14 more)

### Community 1 - "conflict"
Cohesion: 0.11
Nodes (22): get_or_404(), not_found(), unprocessable(), require_maintenance_task(), create_equipment(), create_schedule(), get_equipment(), list_due() (+14 more)

### Community 2 - "package.json"
Cohesion: 0.07
Nodes (33): dependencies, class-variance-authority@^0.7.1, clsx@^2.1.1, lucide-react@^1.94.0, openapi-fetch@^0.17.0, @radix-ui/react-dialog@^1.3.6, @radix-ui/react-direction@^1.2.2, @radix-ui/react-slot@^1.5.4 (+25 more)

### Community 3 - "routes_org.py"
Cohesion: 0.11
Nodes (23): Team, TeamMember, _check_team_department(), _check_team_name(), create_department(), create_team(), delete_department(), delete_team() (+15 more)

### Community 4 - "routes_auth.py"
Cohesion: 0.11
Nodes (17): change_password(), login(), logout(), me(), me_read(), update_me(), ChangePasswordRequest, LoginRequest (+9 more)

### Community 5 - "client_ip"
Cohesion: 0.11
Nodes (17): client_ip(), cancel_request(), create_order(), create_request(), get_order(), get_request(), list_orders(), list_requests() (+9 more)

### Community 6 - "create_item"
Cohesion: 0.10
Nodes (11): create_item(), create_movement(), get_item(), list_items(), list_movements(), set_item_state(), MovementCreate, MovementRead (+3 more)

### Community 7 - "test_users.py"
Cohesion: 0.11
Nodes (27): Account, test_customer_directory_and_historical_channel(), test_parts_can_use_purchasing_and_production_with_one_stock_item(), test_purchase_request_can_only_be_ordered_once(), test_sales_progress_retains_customer_and_catalog_history(), test_deleting_role_removes_its_permissions(), test_permission_catalog(), test_role_crud() (+19 more)

### Community 8 - "session.tsx"
Cohesion: 0.14
Nodes (17): ApiError, authFailure(), client, onAuthFailure(), onError(), onResponse(), setToken(), components (+9 more)

### Community 9 - "finance/api.py"
Cohesion: 0.09
Nodes (30): conversion(), create_record(), get_record(), list_payments(), list_records(), _prior_payment(), record_payment(), reverse_payment() (+22 more)

### Community 10 - "test_readiness.py"
Cohesion: 0.12
Nodes (19): post(), test_explicit_currencies_conversion_and_mixed_payment_rejection(), test_invoice_lifecycle_and_payment_reversal(), test_catalog_patch_returns_the_committed_applicability(), test_concurrent_stock_replay_commits_one_movement_and_audit_event(), test_purchase_order_issuance_excludes_concurrent_request_cancellation(), test_receiving_producing_and_shipping_require_explicit_stock_transactions(), move() (+11 more)

### Community 11 - "test_org.py"
Cohesion: 0.33
Nodes (8): _dept(), _team(), test_department_cycles_are_rejected(), test_department_delete_and_deactivate(), test_department_hierarchy(), test_department_with_users_cannot_be_deleted(), test_org_permissions(), test_team_crud_and_members()

### Community 12 - "page_params"
Cohesion: 0.08
Nodes (15): Page, page_params(), PageParams, paginate(), Auth, require(), list_audit_events(), AuditEventRead (+7 more)

### Community 13 - "conflict"
Cohesion: 0.15
Nodes (11): check_parent(), count(), flush_or_conflict(), conflict(), reference_router(), create_row(), delete_row(), get_row() (+3 more)

### Community 14 - "catalog/api.py"
Cohesion: 0.08
Nodes (21): bearer_error(), DetailError, error_response(), unprocessable_response(), UnprocessableError, ValidationIssue, _check_equipment_type(), _check_maintenance_task() (+13 more)

### Community 15 - "Settings"
Cohesion: 0.15
Nodes (13): get_settings(), Settings, Phase 0: Foundation (existing code), test_database_url_uses_psycopg_and_escapes_password(), test_defaults_when_optional_vars_missing(), test_get_settings_is_cached(), test_invalid_environment_fails(), test_invalid_timeouts_fail() (+5 more)

### Community 16 - "production/api.py"
Cohesion: 0.16
Nodes (11): create_order(), get_order(), list_history(), list_orders(), update_order(), ProductionStageEvent, ProductionStatus, ProductionCreate (+3 more)

### Community 17 - "WriteModel"
Cohesion: 0.11
Nodes (16): _normalize_utc(), ReadModel, WriteModel, LineRead, LineRead, LineCreate, LineRead, TaskCreate (+8 more)

### Community 18 - "unprocessable"
Cohesion: 0.12
Nodes (16): _active(), active_product_classification(), CatalogKind, require_active(), require_repair_services(), create_order(), get_order(), list_history() (+8 more)

### Community 19 - "documents/api.py"
Cohesion: 0.12
Nodes (19): create_template(), get_presentation(), get_template(), list_templates(), read_template(), record(), save_presentation(), update_template() (+11 more)

### Community 20 - "Role"
Cohesion: 0.11
Nodes (12): admin(), app(), _clear_caches(), client(), login(), do(), sm(), test_env() (+4 more)

### Community 21 - "devDependencies"
Cohesion: 0.06
Nodes (47): @hookform/resolvers@^7.0.22, @radix-ui/react-dropdown-menu@^2.3.1, devDependencies, @axe-core/playwright@^4.14.1, eslint@^10.17.0, @eslint/js@^10.0.1, eslint-plugin-react-hooks@^7.1.1, eslint-plugin-react-refresh@^0.5.8 (+39 more)

### Community 22 - "utcnow"
Cohesion: 0.08
Nodes (16): get_session(), get_sessionmaker(), utcnow(), transaction_lock(), create_superuser(), main(), prune_audit(), prune_sessions() (+8 more)

### Community 23 - "Staff"
Cohesion: 0.10
Nodes (13): staff(), Staff, test_catalog_audit_survives_deletion_and_filters_and_paginates(), test_returned_login_failure_commits_only_failure_state_and_safe_audit(), Mutation, mutation(), test_business_changes_and_audit_are_atomic(), broken_commit() (+5 more)

### Community 24 - "production/models.py"
Cohesion: 0.09
Nodes (9): grouped_status_counts(), order_counts(), PurchaseOrder, order_counts(), order_counts(), workload(), WorkloadRead, SaleOrder (+1 more)

### Community 25 - "pytest"
Cohesion: 0.12
Nodes (15): _at_head(), clean_engine(), empty_engine(), migrated_engine(), postgres_url(), run_alembic(), test_currency_upgrade_rejects_unsupported_history(), test_populated_finance_downgrade_is_guarded() (+7 more)

### Community 26 - "RepairOrder"
Cohesion: 0.16
Nodes (5): RepairOrder, lock_order(), test_legacy_repair_lifecycle_survives_upgrade(), test_repair_keeps_prior_services_when_catalog_availability_changes(), test_repair_lifecycle_and_catalog_reference_history()

### Community 27 - "migrate"
Cohesion: 0.06
Nodes (39): build, depends_on, env_file, environment, ports, restart, context, target (+31 more)

### Community 28 - "tasks/api.py"
Cohesion: 0.07
Nodes (31): validate_link(), accessible(), add_note(), create_task(), get_task(), list_notes(), list_tasks(), listing() (+23 more)

### Community 29 - "test_proxy_headers.py"
Cohesion: 0.30
Nodes (5): _login_ip(), staff(), test_client_cannot_prepend_a_fake_address(), test_forwarded_address_is_used_when_the_proxy_is_trusted(), test_forwarded_header_is_ignored_from_an_untrusted_peer()

### Community 30 - "invoice-builder.tsx"
Cohesion: 0.16
Nodes (27): execute(), rows(), Dashboard, DataTable(), Loading(), Dashboard(), Block, BlockKind (+19 more)

### Community 31 - "get_or_404"
Cohesion: 0.13
Nodes (4): require_record(), require_record(), require_record(), require_record()

### Community 32 - "workspace.tsx"
Cohesion: 0.13
Nodes (46): operations, contract, nonnull(), Operation, operation(), Row, RuntimeOperation, Schema (+38 more)

### Community 33 - "router.tsx"
Cohesion: 0.22
Nodes (22): account, Conversion, detail, list, Root(), root, shell, @tanstack/react-router (+14 more)

### Community 34 - "rehearse-release.py"
Cohesion: 0.10
Nodes (4): test_real_server_keeps_exception_secrets_out_of_both_logs(), silent_server(), test_app_engine_connect_times_out(), test_migration_connect_times_out()

### Community 35 - "Base"
Cohesion: 0.07
Nodes (21): ContactChannel, EquipmentType, MaintenanceTask, ProductCategory, ReferenceMixin, RepairItemType, RepairService, RepairServiceItemType (+13 more)

### Community 36 - "test_seed.py"
Cohesion: 0.12
Nodes (12): main(), leaf(), seeded(), test_every_service_applies_to_the_four_guitar_types(), test_seed_audits_service_applicability_once(), test_seed_is_idempotent_and_never_changes_existing_rows(), test_seeded_list_matches_the_business_requirements(), test_seeded_maintenance_tasks_match_per_equipment_type() (+4 more)

### Community 37 - "test_org_seed.py"
Cohesion: 0.40
Nodes (5): Department, _departments(), test_seed_creates_the_confirmed_structure(), test_seed_is_idempotent(), test_seed_never_changes_existing_departments()

### Community 38 - "test_permissions.py"
Cohesion: 0.27
Nodes (3): test_each_permission_is_independent_across_all_modules(), test_matrix_covers_every_documented_operation(), test_password_change_gate_covers_every_permission_route()

### Community 39 - "healthcheck"
Cohesion: 0.07
Nodes (29): context, target, build, condition, environment, healthcheck, networks, tmpfs (+21 more)

### Community 40 - "test_lists.py"
Cohesion: 0.26
Nodes (8): _set_item_types(), test_equipment_type_in_use_cannot_be_deleted(), test_item_type_used_by_a_service_cannot_be_deleted_until_the_service_is(), test_maintenance_task_needs_a_known_equipment_type(), test_repair_service_item_types_are_validated(), test_repair_service_item_types_can_be_set_and_replaced(), test_sub_task_must_share_its_parents_equipment_type(), test_supply_can_link_to_and_unlink_from_an_equipment_type()

### Community 41 - "snapshot"
Cohesion: 0.14
Nodes (7): snapshot(), layout(), test_template_audit_rollback_and_independent_permissions(), test_template_versions_and_financial_integrity(), test_readiness_uses_postgresql_without_changing_business_data(), test_rejected_catalog_mutations_preserve_all_data_and_audit(), test_task_audit_failure_rolls_back()

### Community 42 - "routes_users.py"
Cohesion: 0.08
Nodes (21): forbidden(), normalize(), _check_department(), _check_unique(), create_user(), get_user(), list_users(), reset_password() (+13 more)

### Community 43 - "Security review — implemented backend"
Cohesion: 0.15
Nodes (13): Audit completeness, Authentication, authorization and input review, Dependency evidence and reproduction, Development milestone security review, 2026-12-18, Historical verification, 2026-12-10, Locking contract, Owner rollout verification, Phase 3 extension, 2026-12-14 (+5 more)

### Community 44 - "claims_api.py"
Cohesion: 0.07
Nodes (20): changes(), require_active_customer(), create_inquiry(), get_inquiry(), list_inquiries(), update_inquiry(), advance_claim(), archive_claim() (+12 more)

### Community 45 - "MorixERP V1 frontend roadmap"
Cohesion: 0.29
Nodes (7): Assumptions and decisions, Final development result, Implementation decisions and fixes, MorixERP V1 frontend roadmap, Persistent workshop review environment, 2026-12-18, V1.1 owner feedback, Verification and release acceptance

### Community 46 - "ProductionOrder"
Cohesion: 0.27
Nodes (3): require_record(), ProductionOrder, lock_order()

### Community 47 - "i18n.ts"
Cohesion: 0.22
Nodes (13): decimal.js@^10.6.0, @internationalized/date@^3.12.4, zod@^4.6.7, schema(), validator(), asciiDigits(), dateInput(), labels (+5 more)

### Community 48 - "AuditEvent"
Cohesion: 0.41
Nodes (7): AuditEvent, _count(), test_failed_commit_is_not_reported_as_success(), test_handler_failure_rolls_back_flushed_writes(), test_session_commits_on_success(), _write_app(), create_item()

### Community 49 - "Capture"
Cohesion: 0.10
Nodes (12): JsonFormatter, Capture, test_a_valid_incoming_request_id_is_kept(), test_an_unsafe_incoming_request_id_is_replaced(), test_custom_error_handler_keeps_body_and_headers_with_one_matching_request_id(), test_debug_error_response_keeps_its_body_and_gets_a_request_id(), test_errors_are_logged_with_their_status(), test_every_response_gets_a_request_id_and_one_log_line() (+4 more)

### Community 50 - "Base"
Cohesion: 0.11
Nodes (16): Base, TimestampMixin, Customer, StockItem, Equipment, MaintenanceEntry, MaintenanceSchedule, PurchaseLine (+8 more)

### Community 52 - "run_migrations_offline"
Cohesion: 0.33
Nodes (4): render_item(), run_migrations_offline(), run_migrations_online(), _run_on()

### Community 53 - "test_cli_prunes_old_sessions"
Cohesion: 0.27
Nodes (6): test_audit_filters_need_timezone_and_permission(), test_cli_creates_superuser(), test_cli_prune_audit_needs_an_explicit_positive_age(), test_cli_prunes_old_sessions(), test_cli_refuses_duplicate(), test_cli_rejects_invalid_input()

### Community 54 - "customers/api.py"
Cohesion: 0.15
Nodes (7): create_customer(), get_customer(), list_customers(), update_customer(), CustomerCreate, CustomerRead, CustomerUpdate

### Community 55 - "test_app.py"
Cohesion: 0.36
Nodes (5): test_create_app_returns_configured_app(), test_create_app_returns_independent_instances(), test_health_routes_registered(), test_openapi_documents_both_422_payloads(), test_openapi_pagination_matches_response_shapes()

### Community 56 - "_authenticate"
Cohesion: 0.29
Nodes (4): _authenticate(), get_auth(), get_security_auth(), _unauthorized()

### Community 57 - "V1.1 workshop workflows"
Cohesion: 0.25
Nodes (8): Changed implementation areas and remaining acceptance, Inline configurable options, Persian copy and staff attribution, Routine technical assumptions, Safe removal matrix, V1.1 workshop workflows, Verification, 2026-12-18, Workflow operation

### Community 58 - "test_health.py"
Cohesion: 0.18
Nodes (6): test_explicit_postgresql_test_target_is_required(), test_invalid_database_targets_are_rejected_before_connection(), _override_session(), test_health_db_ok(), test_health_db_unavailable(), test_health_ok()

### Community 59 - "V1 frontend verification and handoff"
Cohesion: 0.33
Nodes (6): Architecture and assumptions, Evidence, 2026-12-18, Interface inventory, Limits and production gates, V1.1 verification extension, 2026-12-18, V1 frontend verification and handoff

### Community 60 - "create_order"
Cohesion: 0.15
Nodes (8): create_order(), get_order(), list_orders(), update_order(), SaleStatus, SaleCreate, SaleRead, SaleUpdate

### Community 61 - "test_route_protection.py"
Cohesion: 0.15
Nodes (11): create_app(), api_routes(), _concrete(), registered_routes(), test_every_non_public_route_requires_authentication(), test_guard_detects_an_unprotected_route(), test_guard_detects_hidden_nested_and_mounted_routes(), test_guard_sees_the_api() (+3 more)

### Community 63 - "test_reference_api.py"
Cohesion: 0.21
Nodes (14): _audit_actions(), CatalogList, test_a_row_with_children_cannot_be_deleted(), test_code_never_changes_and_required_fields_cannot_be_cleared(), test_create_read_update_deactivate_delete(), test_duplicate_code_is_a_conflict(), test_inactive_ancestors_do_not_hide_or_reparent_active_descendants(), test_invalid_create_bodies_are_rejected() (+6 more)

### Community 66 - "MorixERP"
Cohesion: 0.10
Nodes (15): UTCDateTime, Architecture, Business documentation, Catalog (implemented), Configuration and secrets, Current limitations, Database sessions and transactions, Implemented (Core) (+7 more)

### Community 71 - "record"
Cohesion: 0.09
Nodes (14): record(), localized_permission(), reject(), delete_role(), get_role(), list_permissions(), list_roles(), update_role() (+6 more)

### Community 72 - "workflows.spec.ts"
Cohesion: 0.07
Nodes (27): prettier@^3.10.3, @tailwindcss/vite@^4.3.5, @vitejs/plugin-react@^6.3.1, assetRoot, assets, checkAssets(), fontCandidates, fontFile (+19 more)

### Community 75 - "test_streaming_failure_preserves_the_started_status_and_request_id"
Cohesion: 1.00
Nodes (3): test_streaming_failure_preserves_the_started_status_and_request_id(), chunks(), stream()

### Community 76 - "test_request_log.py"
Cohesion: 0.15
Nodes (4): configure_logging(), SafeServerErrorFilter, logs(), test_uvicorn_error_logger_does_not_repeat_sensitive_exception_text()

### Community 77 - "users/permissions.py"
Cohesion: 0.13
Nodes (14): define(), _login(), _reload(), test_account_locks_after_repeated_failures(), test_change_password_revokes_other_sessions(), test_change_password_validation(), test_deactivated_user_token_stops_working(), test_expired_session_is_rejected() (+6 more)

### Community 78 - "Persistent local V1 workshop review"
Cohesion: 0.25
Nodes (8): Daily commands, Explicitly confirmed reset, Isolation and supported setup, Login and staff permissions, Persistent local V1 workshop review, Review data and walkthrough, V1.1 review extension, 2026-12-18, Verification and limits

### Community 81 - "Implemented backend integration coverage"
Cohesion: 0.67
Nodes (3): Development milestone, 2026-12-18, Implemented backend integration coverage, Remaining work outside this integration scope

### Community 89 - "compilerOptions"
Cohesion: 0.11
Nodes (17): compilerOptions, allowImportingTsExtensions, baseUrl, esModuleInterop, jsx, lib, module, moduleResolution (+9 more)

### Community 95 - "Security review — implemented backend"
Cohesion: 0.13
Nodes (12): test_competing_payments_cannot_overpay(), test_equipment_history_retains_catalog_links(), test_periodic_maintenance_and_backdated_history(), test_capture_and_archive_an_inquiry(), test_claim_decision_workflow_and_conflict(), test_configure_manual_coverage_and_link_claim(), overlapping(), test_authorization_and_login_wait_for_security_changes() (+4 more)

### Community 96 - "test_postgres.py"
Cohesion: 0.15
Nodes (9): get_engine(), app_settings_env(), _concurrent_wrong_logins(), _failure_reasons(), test_app_connections_cancel_long_queries(), test_concurrent_failures_are_all_counted(), test_concurrent_failures_lock_the_account_exactly_once(), test_migration_connections_have_lock_timeout_and_no_statement_timeout() (+1 more)

### Community 97 - "Business Requirements"
Cohesion: 0.12
Nodes (17): 1.1 Repair and Service (تعمیر و سرویس), 1.2 Paint Department (بخش رنگ), 1.3 Customer Communication (ارتباط با مشتری), 1.4 Production (تولید), 1.5 Warranty (گارانتی), 1. What the PDF contains, 2. Owner-confirmed clarifications, 3. Departments and areas (+9 more)

### Community 115 - "catalog/conftest.py"
Cohesion: 0.23
Nodes (4): create(), equipment_type(), manager(), reader()

### Community 126 - "scripts"
Cohesion: 0.15
Nodes (13): scripts, api:check, api:generate, assets:check, build, dev, format, format:check (+5 more)

### Community 142 - "Operations"
Cohesion: 0.18
Nodes (11): Approved Ubuntu release, Backup, Client IPs behind a reverse proxy, Database runtime credentials, Login rate limit, Logs, Operations, Restore (+3 more)

### Community 143 - "MorixERP — Agent Instructions"
Cohesion: 0.12
Nodes (15): Architecture, Frontend, graphify, MorixERP — Agent Instructions, Product scope, Session report, Start here, Task execution (+7 more)

### Community 155 - "users/service.py"
Cohesion: 0.15
Nodes (14): check(), AuthSession, Role, RolePermission, User, UserRole, seed_roles(), create_role() (+6 more)

### Community 156 - "Ubuntu backend deployment"
Cohesion: 0.20
Nodes (10): Authorized frontend integration, 2026-12-18, Build, initialize and upgrade, Daily encrypted backups and retention, Development milestone update, 2026-12-18, Host preparation, Nginx, TLS and client identity, Release acceptance, Restore drill (+2 more)

### Community 159 - "Backend boundaries and design assumptions"
Cohesion: 0.20
Nodes (10): Backend boundaries and design assumptions, Customers and repairs, Deployment and recovery, Execution scope, Finance, Management reporting, Staff roles and visibility, V1.1 workshop usability boundaries (+2 more)

### Community 160 - "Workflows"
Cohesion: 0.22
Nodes (9): 1. Paint equipment maintenance, 2. Paint shop supply, 3. Repair and service, 4. Production, 5. Warranty, 6. Customer communication, 7. Management, Accounting, Sales, CNC, Purchasing, Carpentry, Summary (+1 more)

### Community 166 - "RequestLogMiddleware"
Cohesion: 0.09
Nodes (17): RequestLogMiddleware, _RequestLoggedFastAPI, Authorized frontend integration evidence, 2026-12-18, Current audit and next work (2026-12-18), Decisions and assumptions, Developer tooling: project-scoped Graphify (2026-12-18), How to use this file, MorixERP Backend Roadmap (+9 more)

### Community 174 - "Domain Model"
Cohesion: 0.29
Nodes (7): 1. Glossary, 2. Concepts shown in the PDF, 3. Relationships, 4. System users, 5. Fit with what is already implemented, 6. Modelling constraints, Domain Model

### Community 196 - "Owner decisions for backend rollout"
Cohesion: 0.50
Nodes (4): 1. Decisions for production use, 2. Decisions for workflow expansion, 3. Deployment and sign-off gates, Owner decisions for backend rollout

## Knowledge Gaps
- **1 isolated node(s):** `merp-backend`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 797 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **31 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MorixERP Backend Roadmap` connect `RequestLogMiddleware` to `conflict`, `Settings`, `Base`, `BACKEND_ROADMAP.md`?**
  _High betweenness centrality (0.069) - this node is a cross-community bridge._
- **Are the 96 inferred relationships involving `Account` (e.g. with `create()` and `manager()`) actually correct?**
  _`Account` has 96 INFERRED edges - model-reasoned connections that need verification._
- **What connects `merp-backend` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `sqlalchemy` be split into smaller, more focused modules?**
  _Cohesion score 0.04596273291925466 - nodes in this community are weakly interconnected._
- **Why does `Account` connect `test_users.py` to `test_readiness.py`, `test_org.py`, `Role`, `utcnow`, `Staff`, `pytest`, `RepairOrder`, `test_seed.py`, `test_lists.py`, `snapshot`, `Base`, `test_cli_prunes_old_sessions`, `test_reference_api.py`, `test_commit_failure_returns_500_with_request_id_and_rolls_back`, `test_every_mutating_operation_records_a_safe_audit_event`, `test_request_log.py`, `Security review — implemented backend`, `catalog/conftest.py`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `client_ip()` (e.g. with `Phase 1: Platform hardening and real-database verification` and `Phase 5: Operational readiness`) actually correct?**
  _`client_ip()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `conflict` be split into smaller, more focused modules?**
  _Cohesion score 0.11378353376503238 - nodes in this community are weakly interconnected._
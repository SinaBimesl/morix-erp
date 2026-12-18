> Project freshness: run `bash tools/graphify/run status`; commit equality alone does not establish freshness. Source, OpenAPI and approved docs are authoritative.

# Graph Report - morix-erp  (2026-12-18)

## Corpus Check
- 229 files · ~131,429 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: .mako 1, (none) 1)

## Summary
- 2101 nodes · 6363 edges · 104 communities (79 shown, 25 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 618 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `807f5262`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- sqlalchemy
- configure_coverage
- package.json
- get_or_404
- tests/conftest.py
- client_ip
- test_seed.py
- test_timeouts.py
- routes_users.py
- finance/api.py
- post
- Account
- db.py
- ReadModel
- UTCDateTime
- pytest
- list_orders
- warranty/api.py
- env.py
- test_timeouts.py
- maintenance/api.py
- record
- get_or_404
- forms.tsx
- make_user
- test_schema.py
- dashboard.tsx
- migrate
- claims_api.py
- AuditEvent
- MorixERP
- list_users
- modules.ts
- router.tsx
- MorixERP Backend Roadmap
- test_commit_failure_returns_500_with_request_id_and_rolls_back
- Base
- session.tsx
- UserCreate
- healthcheck
- test_org_seed.py
- test_unhandled_500_has_a_request_id_matching_its_single_log_entry
- MorixERP V1 frontend roadmap
- login
- AuditEvent
- Capture
- catalog/cli.py
- repairs/api.py
- customers/api.py
- TimestampMixin
- test_route_protection.py
- list_movements
- test_reference_api.py
- set_repair_service_item_types
- update_role
- workflows.spec.ts
- test_request_log.py
- test_auth.py
- compilerOptions
- test_security_concurrency.py
- test_concurrent_failures_lock_the_account_exactly_once
- Business Requirements
- test_lists.py
- users/permissions.py
- BACKEND_ROADMAP.md
- scripts
- test_proxy_headers.py
- V1 frontend verification and handoff
- Security review — implemented backend
- Operations
- MorixERP — Agent Instructions
- ProductCategory
- _authenticate
- Ubuntu backend deployment
- Backend boundaries and design assumptions
- Workflows
- RequestLogMiddleware
- test_app.py
- test_health.py
- Domain Model
- health_db
- Base
- test_permissions.py
- Owner decisions for backend rollout
- test_streaming_failure_preserves_the_started_status_and_request_id
- Implemented backend integration coverage
- frontend/AGENTS.md
- merp-backend

## God Nodes (most connected - your core abstractions)
1. `Account` - 131 edges
2. `get_or_404()` - 80 edges
3. `client_ip()` - 74 edges
4. `record()` - 70 edges
5. `Base` - 68 edges
6. `WriteModel` - 64 edges
7. `post()` - 55 edges
8. `User` - 48 edges
9. `AuditEvent` - 47 edges
10. `conflict()` - 45 edges

## Surprising Connections (you probably didn't know these)
- `Configuration and secrets` --references--> `Settings`  [INFERRED]
  CLAUDE.md → backend/app/core/config.py
- `Implemented (Core)` --references--> `Base`  [INFERRED]
  CLAUDE.md → backend/app/core/db.py
- `Phase 1: Platform hardening and real-database verification` --references--> `ReadModel`  [INFERRED]
  BACKEND_ROADMAP.md → backend/app/core/schemas.py
- `Conventions for modules` --references--> `ReadModel`  [INFERRED]
  CLAUDE.md → backend/app/core/schemas.py
- `Phase 0: Foundation (existing code)` --references--> `UTCDateTime`  [INFERRED]
  BACKEND_ROADMAP.md → backend/app/core/db.py

## Import Cycles
- None detected.

## Communities (104 total, 25 thin omitted)

### Community 0 - "sqlalchemy"
Cohesion: 0.05
Nodes (18): downgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade() (+10 more)

### Community 1 - "configure_coverage"
Cohesion: 0.17
Nodes (8): archive_coverage(), configure_coverage(), get_coverage(), list_coverages(), WarrantyCoverage, CoverageArchive, CoverageCreate, CoverageRead

### Community 2 - "package.json"
Cohesion: 0.04
Nodes (75): dependencies, class-variance-authority@^0.7.1, clsx@^2.1.1, decimal.js@^10.6.0, @hookform/resolvers@^7.0.22, @internationalized/date@^3.12.4, lucide-react@^1.94.0, openapi-fetch@^0.17.0 (+67 more)

### Community 3 - "get_or_404"
Cohesion: 0.09
Nodes (31): client_ip(), not_found(), normalize(), WriteModel, Department, Team, TeamMember, _check_team_department() (+23 more)

### Community 4 - "tests/conftest.py"
Cohesion: 0.06
Nodes (18): Unit, snapshot(), staff(), Staff, test_catalog_audit_survives_deletion_and_filters_and_paginates(), test_returned_login_failure_commits_only_failure_state_and_safe_audit(), test_readiness_uses_postgresql_without_changing_business_data(), test_rejected_catalog_mutations_preserve_all_data_and_audit() (+10 more)

### Community 5 - "client_ip"
Cohesion: 0.11
Nodes (15): cancel_request(), create_order(), create_request(), get_order(), get_request(), _require_purchasable(), update_order(), PurchaseRequest (+7 more)

### Community 6 - "test_seed.py"
Cohesion: 0.20
Nodes (6): leaf(), test_every_service_applies_to_the_four_guitar_types(), test_seeded_list_matches_the_business_requirements(), test_seeded_maintenance_tasks_match_per_equipment_type(), Tree, _tree()

### Community 7 - "test_timeouts.py"
Cohesion: 0.19
Nodes (4): get_engine(), silent_server(), test_app_engine_connect_times_out(), test_migration_connect_times_out()

### Community 8 - "routes_users.py"
Cohesion: 0.14
Nodes (20): forbidden(), User, UserRole, _check_department(), _check_unique(), create_user(), reset_password(), set_user_roles() (+12 more)

### Community 9 - "finance/api.py"
Cohesion: 0.09
Nodes (30): conversion(), create_record(), get_record(), list_payments(), list_records(), _prior_payment(), record_payment(), reverse_payment() (+22 more)

### Community 10 - "post"
Cohesion: 0.09
Nodes (23): StockMovement, PurchaseLine, run_alembic(), post(), test_competing_payments_cannot_overpay(), test_currency_upgrade_rejects_unsupported_history(), test_explicit_currencies_conversion_and_mixed_payment_rejection(), test_invoice_lifecycle_and_payment_reversal() (+15 more)

### Community 11 - "Account"
Cohesion: 0.08
Nodes (36): Account, test_customer_directory_and_historical_channel(), test_parts_can_use_purchasing_and_production_with_one_stock_item(), test_purchase_request_can_only_be_ordered_once(), test_reporting_grant_exposes_aggregate_counts_only(), test_sales_progress_retains_customer_and_catalog_history(), _dept(), _team() (+28 more)

### Community 12 - "db.py"
Cohesion: 0.07
Nodes (24): count(), unprocessable(), bearer_error(), DetailError, error_response(), unprocessable_response(), UnprocessableError, ValidationIssue (+16 more)

### Community 13 - "ReadModel"
Cohesion: 0.25
Nodes (6): ReadModel, LineRead, LineRead, AuditEventRead, RoleSummary, TeamMemberRead

### Community 15 - "pytest"
Cohesion: 0.19
Nodes (11): Settings, Phase 0: Foundation (existing code), test_database_url_uses_psycopg_and_escapes_password(), test_defaults_when_optional_vars_missing(), test_invalid_environment_fails(), test_invalid_timeouts_fail(), test_missing_required_var_fails(), test_password_not_exposed() (+3 more)

### Community 16 - "list_orders"
Cohesion: 0.06
Nodes (17): grouped_status_counts(), create_order(), get_order(), list_orders(), update_order(), ProductionOrder, ProductionStatus, order_counts() (+9 more)

### Community 17 - "warranty/api.py"
Cohesion: 0.11
Nodes (11): TimestampMixin, require_active_customer(), Customer, create_inquiry(), get_inquiry(), list_inquiries(), update_inquiry(), WarrantyInquiry (+3 more)

### Community 18 - "env.py"
Cohesion: 0.23
Nodes (6): get_settings(), render_item(), run_migrations_offline(), run_migrations_online(), _run_on(), test_get_settings_is_cached()

### Community 19 - "test_timeouts.py"
Cohesion: 0.12
Nodes (3): test_alembic_runs_from_any_directory(), test_offline_sql_creates_every_table(), test_real_server_keeps_exception_secrets_out_of_both_logs()

### Community 20 - "maintenance/api.py"
Cohesion: 0.13
Nodes (22): require_maintenance_task(), create_equipment(), create_schedule(), get_equipment(), list_due(), list_equipment(), list_maintenance(), list_schedules() (+14 more)

### Community 21 - "record"
Cohesion: 0.11
Nodes (8): record(), seed_org(), change_password(), logout(), me(), me_read(), update_me(), MeRead

### Community 22 - "get_or_404"
Cohesion: 0.15
Nodes (14): changes(), check_parent(), flush_or_conflict(), get_or_404(), conflict(), transaction_lock(), reference_router(), create_row() (+6 more)

### Community 23 - "forms.tsx"
Cohesion: 0.20
Nodes (23): execute(), nonnull(), Operation, Row, RuntimeOperation, Schema, schema(), ArrayFields() (+15 more)

### Community 24 - "make_user"
Cohesion: 0.20
Nodes (10): admin(), app(), _clear_caches(), client(), login(), do(), make_user(), sm() (+2 more)

### Community 25 - "test_schema.py"
Cohesion: 0.12
Nodes (12): _at_head(), clean_engine(), empty_engine(), migrated_engine(), postgres_url(), engine(), test_business_revisions_round_trip_from_each_predecessor(), test_downgrade_removes_all_tables_and_upgrade_restores_them() (+4 more)

### Community 26 - "dashboard.tsx"
Cohesion: 0.31
Nodes (11): features, helper, Dashboard(), Value(), displayDate(), exactNumber(), labels, money() (+3 more)

### Community 27 - "migrate"
Cohesion: 0.06
Nodes (39): build, depends_on, env_file, environment, ports, restart, context, target (+31 more)

### Community 28 - "claims_api.py"
Cohesion: 0.16
Nodes (10): advance_claim(), get_claim(), list_claims(), submit_claim(), ClaimStatus, WarrantyClaim, ClaimAdvance, ClaimCreate (+2 more)

### Community 29 - "AuditEvent"
Cohesion: 0.08
Nodes (23): AuditEvent, get_session(), get_sessionmaker(), utcnow(), create_superuser(), main(), prune_audit(), prune_sessions() (+15 more)

### Community 30 - "MorixERP"
Cohesion: 0.15
Nodes (13): Architecture, Business documentation, Catalog (implemented), Configuration and secrets, Current limitations, Database sessions and transactions, Implemented (Core), Layout (+5 more)

### Community 32 - "modules.ts"
Cohesion: 0.25
Nodes (14): contract, operation(), icons, Navigation(), Shell(), actionLabels, apiPath(), canEnter() (+6 more)

### Community 33 - "router.tsx"
Cohesion: 0.16
Nodes (36): rows(), total(), account, Conversion, Dashboard, detail, list, Root() (+28 more)

### Community 34 - "MorixERP Backend Roadmap"
Cohesion: 0.17
Nodes (12): Authorized frontend integration evidence, 2026-12-18, Current audit and next work (2026-12-18), Decisions and assumptions, Developer tooling: project-scoped Graphify (2026-12-18), How to use this file, MorixERP Backend Roadmap, New business questions raised by this roadmap, Phase 3: Business modules (+4 more)

### Community 36 - "Base"
Cohesion: 0.15
Nodes (10): EquipmentType, RepairItemType, RepairServiceItemType, _ids(), Seed, seed_catalog(), seed_tree(), add() (+2 more)

### Community 37 - "session.tsx"
Cohesion: 0.07
Nodes (29): @radix-ui/react-direction@^1.2.2, react-dom@^19.3.1, @tanstack/react-query@^5.108.8, @tanstack/react-router@^1.171.0, ApiError, authFailure(), client, onAuthFailure() (+21 more)

### Community 39 - "healthcheck"
Cohesion: 0.07
Nodes (29): context, target, build, condition, environment, healthcheck, networks, tmpfs (+21 more)

### Community 42 - "test_org_seed.py"
Cohesion: 0.50
Nodes (4): _departments(), test_seed_creates_the_confirmed_structure(), test_seed_is_idempotent(), test_seed_never_changes_existing_departments()

### Community 44 - "MorixERP V1 frontend roadmap"
Cohesion: 0.40
Nodes (5): Assumptions and decisions, Final development result, Implementation decisions and fixes, MorixERP V1 frontend roadmap, Verification and release acceptance

### Community 46 - "login"
Cohesion: 0.15
Nodes (10): login(), reject(), LoginResponse, PermissionRead, burn_verify_time(), hash_password(), hash_token(), needs_rehash() (+2 more)

### Community 48 - "AuditEvent"
Cohesion: 0.42
Nodes (6): _count(), test_failed_commit_is_not_reported_as_success(), test_handler_failure_rolls_back_flushed_writes(), test_session_commits_on_success(), _write_app(), create_item()

### Community 49 - "Capture"
Cohesion: 0.13
Nodes (11): JsonFormatter, Capture, test_a_valid_incoming_request_id_is_kept(), test_an_unsafe_incoming_request_id_is_replaced(), test_custom_error_handler_keeps_body_and_headers_with_one_matching_request_id(), test_debug_error_response_keeps_its_body_and_gets_a_request_id(), test_errors_are_logged_with_their_status(), test_every_response_gets_a_request_id_and_one_log_line() (+3 more)

### Community 50 - "catalog/cli.py"
Cohesion: 0.24
Nodes (6): main(), seeded(), test_seed_audits_service_applicability_once(), test_seed_is_idempotent_and_never_changes_existing_rows(), test_spray_gun_supply_is_the_spray_gun_equipment_type(), test_production_scope_and_progress()

### Community 51 - "repairs/api.py"
Cohesion: 0.13
Nodes (13): create_order(), get_order(), list_history(), list_orders(), update_order(), RepairOrder, RepairOrderService, RepairStageEvent (+5 more)

### Community 54 - "customers/api.py"
Cohesion: 0.12
Nodes (12): _active(), active_product_classification(), CatalogKind, require_active(), require_repair_services(), create_customer(), get_customer(), list_customers() (+4 more)

### Community 60 - "TimestampMixin"
Cohesion: 0.12
Nodes (12): create_order(), get_order(), list_orders(), update_order(), SaleLine, SaleOrder, SaleStatus, LineCreate (+4 more)

### Community 61 - "test_route_protection.py"
Cohesion: 0.15
Nodes (11): create_app(), api_routes(), _concrete(), registered_routes(), test_every_non_public_route_requires_authentication(), test_guard_detects_an_unprotected_route(), test_guard_detects_hidden_nested_and_mounted_routes(), test_guard_sees_the_api() (+3 more)

### Community 62 - "list_movements"
Cohesion: 0.08
Nodes (17): Page, page_params(), PageParams, paginate(), create_item(), create_movement(), get_item(), list_items() (+9 more)

### Community 63 - "test_reference_api.py"
Cohesion: 0.21
Nodes (14): _audit_actions(), CatalogList, test_a_row_with_children_cannot_be_deleted(), test_code_never_changes_and_required_fields_cannot_be_cleared(), test_create_read_update_deactivate_delete(), test_duplicate_code_is_a_conflict(), test_inactive_ancestors_do_not_hide_or_reparent_active_descendants(), test_invalid_create_bodies_are_rejected() (+6 more)

### Community 67 - "set_repair_service_item_types"
Cohesion: 0.18
Nodes (4): _check_equipment_type(), _check_maintenance_task(), _check_supply(), set_repair_service_item_types()

### Community 71 - "update_role"
Cohesion: 0.11
Nodes (15): check(), Role, RolePermission, seed_roles(), create_role(), delete_role(), get_role(), list_permissions() (+7 more)

### Community 72 - "workflows.spec.ts"
Cohesion: 0.06
Nodes (27): @playwright/test@^1.66.1, prettier@^3.10.3, @tailwindcss/vite@^4.3.5, @vitejs/plugin-react@^6.3.1, assetRoot, assets, checkAssets(), fontCandidates (+19 more)

### Community 76 - "test_request_log.py"
Cohesion: 0.15
Nodes (4): configure_logging(), SafeServerErrorFilter, logs(), test_uvicorn_error_logger_does_not_repeat_sensitive_exception_text()

### Community 77 - "test_auth.py"
Cohesion: 0.37
Nodes (13): _login(), _reload(), test_account_locks_after_repeated_failures(), test_change_password_revokes_other_sessions(), test_change_password_validation(), test_deactivated_user_token_stops_working(), test_expired_session_is_rejected(), test_inactive_user_cannot_login() (+5 more)

### Community 89 - "compilerOptions"
Cohesion: 0.11
Nodes (17): compilerOptions, allowImportingTsExtensions, baseUrl, esModuleInterop, jsx, lib, module, moduleResolution (+9 more)

### Community 95 - "test_security_concurrency.py"
Cohesion: 0.15
Nodes (11): test_equipment_history_retains_catalog_links(), test_periodic_maintenance_and_backdated_history(), test_capture_and_archive_an_inquiry(), test_claim_decision_workflow_and_conflict(), test_configure_manual_coverage_and_link_claim(), overlapping(), test_authorization_and_login_wait_for_security_changes(), test_last_active_superuser_survives_overlapping_changes() (+3 more)

### Community 96 - "test_concurrent_failures_lock_the_account_exactly_once"
Cohesion: 0.16
Nodes (8): app_settings_env(), _concurrent_wrong_logins(), _failure_reasons(), test_app_connections_cancel_long_queries(), test_concurrent_failures_are_all_counted(), test_concurrent_failures_lock_the_account_exactly_once(), test_migration_connections_have_lock_timeout_and_no_statement_timeout(), test_migration_fails_instead_of_waiting_for_a_lock()

### Community 97 - "Business Requirements"
Cohesion: 0.12
Nodes (16): 1.1 Repair and Service (تعمیر و سرویس), 1.2 Paint Department (بخش رنگ), 1.3 Customer Communication (ارتباط با مشتری), 1.4 Production (تولید), 1.5 Warranty (گارانتی), 1. What the PDF contains, 2. Owner-confirmed clarifications, 3. Departments and areas (+8 more)

### Community 115 - "test_lists.py"
Cohesion: 0.26
Nodes (8): _set_item_types(), test_equipment_type_in_use_cannot_be_deleted(), test_item_type_used_by_a_service_cannot_be_deleted_until_the_service_is(), test_maintenance_task_needs_a_known_equipment_type(), test_repair_service_item_types_are_validated(), test_repair_service_item_types_can_be_set_and_replaced(), test_sub_task_must_share_its_parents_equipment_type(), test_supply_can_link_to_and_unlink_from_an_equipment_type()

### Community 123 - "users/permissions.py"
Cohesion: 0.13
Nodes (5): define(), create(), equipment_type(), manager(), reader()

### Community 126 - "scripts"
Cohesion: 0.15
Nodes (13): scripts, api:check, api:generate, assets:check, build, dev, format, format:check (+5 more)

### Community 132 - "test_proxy_headers.py"
Cohesion: 0.30
Nodes (5): _login_ip(), staff(), test_client_cannot_prepend_a_fake_address(), test_forwarded_address_is_used_when_the_proxy_is_trusted(), test_forwarded_header_is_ignored_from_an_untrusted_peer()

### Community 134 - "V1 frontend verification and handoff"
Cohesion: 0.33
Nodes (5): Architecture and assumptions, Evidence, 2026-12-18, Interface inventory, Limits and production gates, V1 frontend verification and handoff

### Community 135 - "Security review — implemented backend"
Cohesion: 0.17
Nodes (12): Audit completeness, Authentication, authorization and input review, Dependency evidence and reproduction, Development milestone security review, 2026-12-18, Historical verification, 2026-12-10, Locking contract, Owner rollout verification, Phase 3 extension, 2026-12-14 (+4 more)

### Community 142 - "Operations"
Cohesion: 0.18
Nodes (11): Approved Ubuntu release, Backup, Client IPs behind a reverse proxy, Database runtime credentials, Login rate limit, Logs, Operations, Restore (+3 more)

### Community 143 - "MorixERP — Agent Instructions"
Cohesion: 0.12
Nodes (15): Architecture, Frontend, graphify, MorixERP — Agent Instructions, Product scope, Session report, Start here, Task execution (+7 more)

### Community 154 - "ProductCategory"
Cohesion: 0.24
Nodes (6): ProductCategory, list_rows(), _tree_order(), Phase 2: Organisation and master data, test_deep_tree_does_not_depend_on_python_recursion_limit(), test_inconsistent_component_does_not_drop_or_duplicate_rows()

### Community 155 - "_authenticate"
Cohesion: 0.38
Nodes (4): _authenticate(), get_auth(), get_security_auth(), _unauthorized()

### Community 156 - "Ubuntu backend deployment"
Cohesion: 0.20
Nodes (10): Authorized frontend integration, 2026-12-18, Build, initialize and upgrade, Daily encrypted backups and retention, Development milestone update, 2026-12-18, Host preparation, Nginx, TLS and client identity, Release acceptance, Restore drill (+2 more)

### Community 159 - "Backend boundaries and design assumptions"
Cohesion: 0.22
Nodes (9): Backend boundaries and design assumptions, Customers and repairs, Deployment and recovery, Execution scope, Finance, Management reporting, Staff roles and visibility, Warranty taxonomy (+1 more)

### Community 160 - "Workflows"
Cohesion: 0.22
Nodes (9): 1. Paint equipment maintenance, 2. Paint shop supply, 3. Repair and service, 4. Production, 5. Warranty, 6. Customer communication, 7. Management, Accounting, Sales, CNC, Purchasing, Carpentry, Summary (+1 more)

### Community 166 - "RequestLogMiddleware"
Cohesion: 0.15
Nodes (4): _request_id(), RequestLogMiddleware, _RequestLoggedFastAPI, Phase 5: Operational readiness

### Community 167 - "test_app.py"
Cohesion: 0.36
Nodes (5): test_create_app_returns_configured_app(), test_create_app_returns_independent_instances(), test_health_routes_registered(), test_openapi_documents_both_422_payloads(), test_openapi_pagination_matches_response_shapes()

### Community 168 - "test_health.py"
Cohesion: 0.18
Nodes (6): test_explicit_postgresql_test_target_is_required(), test_invalid_database_targets_are_rejected_before_connection(), _override_session(), test_health_db_ok(), test_health_db_unavailable(), test_health_ok()

### Community 174 - "Domain Model"
Cohesion: 0.29
Nodes (7): 1. Glossary, 2. Concepts shown in the PDF, 3. Relationships, 4. System users, 5. Fit with what is already implemented, 6. Modelling constraints, Domain Model

### Community 189 - "Base"
Cohesion: 0.14
Nodes (7): Base, ContactChannel, MaintenanceTask, ReferenceMixin, RepairService, Supply, WarrantyCategory

### Community 190 - "test_permissions.py"
Cohesion: 0.27
Nodes (3): test_each_permission_is_independent_across_all_modules(), test_matrix_covers_every_documented_operation(), test_password_change_gate_covers_every_permission_route()

### Community 196 - "Owner decisions for backend rollout"
Cohesion: 0.50
Nodes (4): 1. Decisions for production use, 2. Decisions for workflow expansion, 3. Deployment and sign-off gates, Owner decisions for backend rollout

### Community 209 - "test_streaming_failure_preserves_the_started_status_and_request_id"
Cohesion: 1.00
Nodes (3): test_streaming_failure_preserves_the_started_status_and_request_id(), chunks(), stream()

### Community 210 - "Implemented backend integration coverage"
Cohesion: 0.67
Nodes (3): Development milestone, 2026-12-18, Implemented backend integration coverage, Remaining work outside this integration scope

## Knowledge Gaps
- **1 isolated node(s):** `merp-backend`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 713 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **25 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Account` connect `Account` to `tests/conftest.py`, `test_seed.py`, `routes_users.py`, `post`, `make_user`, `AuditEvent`, `test_commit_failure_returns_500_with_request_id_and_rolls_back`, `catalog/cli.py`, `test_reference_api.py`, `test_request_log.py`, `test_security_concurrency.py`, `test_lists.py`, `users/permissions.py`?**
  _High betweenness centrality (0.075) - this node is a cross-community bridge._
- **Are the 100 inferred relationships involving `Account` (e.g. with `create()` and `manager()`) actually correct?**
  _`Account` has 100 INFERRED edges - model-reasoned connections that need verification._
- **What connects `merp-backend` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `sqlalchemy` be split into smaller, more focused modules?**
  _Cohesion score 0.05081967213114754 - nodes in this community are weakly interconnected._
- **Why does `MorixERP Backend Roadmap` connect `MorixERP Backend Roadmap` to `pytest`, `get_or_404`, `BACKEND_ROADMAP.md`, `ProductCategory`, `RequestLogMiddleware`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `get_or_404()` (e.g. with `Base` and `Phase 1: Platform hardening and real-database verification`) actually correct?**
  _`get_or_404()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.03667640376501136 - nodes in this community are weakly interconnected._
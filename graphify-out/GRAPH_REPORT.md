# Graph Report - morix-erp  (2026-12-18)

## Corpus Check
- 357 files · ~381,626 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 72 file(s) not represented in the graph (top: .csv 53, (none) 8, .conf 3)

## Summary
- 4432 nodes · 9568 edges · 234 communities (180 shown, 54 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 743 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c1715e64`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- sqlalchemy
- claims_api.py
- package.json
- get_or_404
- tests/conftest.py
- purchasing/api.py
- validate_data.py
- scripts/core.py
- routes_users.py
- finance/api.py
- post
- Account
- routes_auth.py
- WriteModel
- sys
- Settings
- gray
- DesignSystemGenerator
- design_system.py
- icon/generate.py
- maintenance/api.py
- slide_search_core.py
- Tailwind CSS Utility Reference
- forms.tsx
- test_design_system_mode.py
- test_schema.py
- csv
- migrate
- Brand Guidelines v1.0
- test_audit_and_cli.py
- Design
- Canvas Design System
- workspace.tsx
- router.tsx
- Form & Input Components
- Tailwind CSS Responsive Design
- Base
- session.tsx
- Typography Specifications
- healthcheck
- Logo Usage Rules
- json
- Component Specifications
- html-token-validator.py
- shadcn/ui Accessibility Patterns
- list_orders
- record
- test_core.py
- AuditEvent
- Capture
- test_seed.py
- repairs/api.py
- Asset Approval Checklist
- Logo AI Prompt Engineering
- customers/api.py
- Color Palette Management
- CIP Deliverable Guide
- States and Variants
- UI Styling Skill
- Workflow
- TimestampMixin
- test_route_protection.py
- list_movements
- test_reference_api.py
- subprocess
- Design System
- Tailwind CSS Customization
- catalog/api.py
- generate-slide.py
- spacing
- TestTailwindConfigGenerator
- update_role
- assets.mjs
- Routing by Task Type
- shadcn/ui Theming & Customization
- TestShadcnInstaller
- main.py
- test_auth.py
- Asset Organization Guide
- Primary Color Meanings
- Core Logo Types
- color
- test_relevance_evaluator.py
- 3. Logo Usage
- Brand Consistency Checklist
- CIP Mockup Prompt Engineering
- Color Semantics
- components.json
- workflows.spec.ts
- compilerOptions
- Design Principles
- Design Principles
- fontSize
- CatalogRefreshTest
- test_concurrent_failures_lock_the_account_exactly_once
- Business Requirements
- extract-colors.cjs
- CIP Design Reference
- Icon Design Reference
- Copywriting Formulas
- Copywriting Formulas
- ShadcnInstaller
- test_tailwind_config_gen.py
- Banner Design - Multi-Format Creative Banner System
- Messaging Framework
- Brand Voice Framework
- validate-asset.cjs
- Layout Patterns
- Tailwind Integration
- radius
- Layout Patterns
- TailwindConfigGenerator
- TestWebStackFreshness
- test_lists.py
- update.md
- Logo Design Reference
- Token Architecture
- design-tokens-starter.json
- TestDomainDetection
- TestSearchDomains
- test_style_taxonomy.py
- users/permissions.py
- BACKEND_ROADMAP.md
- catalog/conftest.py
- scripts
- Primitive Tokens
- embed-tokens.cjs
- validate-tokens.cjs
- card
- test_proxy_headers.py
- test_request_log.py
- V1 frontend verification and handoff
- Security review — implemented backend
- Core Visual Elements
- inject-brand-context.cjs
- CIP Design Style Guide
- main
- TestNativeDesktopStackFreshness
- Quick Reference
- Operations
- MorixERP — Agent Instructions
- sync-brand-to-tokens.cjs
- Brand
- Slide Strategies
- Component Tokens
- generate-tokens.cjs
- button
- duration
- Slide Strategies
- catalog/lookups.py
- ProductCategory
- _authenticate
- Ubuntu backend deployment
- BM25
- BM25
- Backend boundaries and design assumptions
- Workflows
- MERP
- input
- ui-ux-pro-max
- .__call__
- test_app.py
- test_health.py
- Slides Reference
- HTML Slide Template
- HTML Slide Template
- Query Contract
- Domain Model
- Slides
- Pre-Delivery Checklist
- Prerequisites
- health_db
- _check_equipment_type
- MorixERP staff frontend
- $type
- radius
- lg
- sm
- Common Rules for Professional UI
- Example Workflow
- test_each_permission_is_independent_across_all_modules
- padding-y
- xl
- none
- Tips for Better Results
- test_commit_failure_returns_500_with_request_id_and_rolls_back
- Owner decisions for backend rollout
- .prettierrc.json
- 16
- 1
- 3
- 8
- destructive
- destructive-foreground
- muted
- primary-foreground
- ring
- secondary-foreground
- test_streaming_failure_preserves_the_started_status_and_request_id
- Implemented backend integration coverage
- slides-create.md
- create.md
- debian-security-upgrade.sh
- backup.sh
- frontend/AGENTS.md
- DESIGN_SYSTEM.md
- merp-backend

## God Nodes (most connected - your core abstractions)
1. `Account` - 131 edges
2. `get_or_404()` - 80 edges
3. `client_ip()` - 74 edges
4. `record()` - 70 edges
5. `Base` - 69 edges
6. `WriteModel` - 64 edges
7. `TailwindConfigGenerator` - 58 edges
8. `post()` - 55 edges
9. `User` - 48 edges
10. `AuditEvent` - 47 edges

## Surprising Connections (you probably didn't know these)
- `Implemented (Core)` --references--> `Base`  [INFERRED]
  CLAUDE.md → backend/app/core/db.py
- `Phase 0: Foundation (existing code)` --references--> `AuditEvent`  [INFERRED]
  BACKEND_ROADMAP.md → backend/app/core/audit.py
- `Phase 0: Foundation (existing code)` --references--> `record()`  [INFERRED]
  BACKEND_ROADMAP.md → backend/app/core/audit.py
- `Conventions for modules` --references--> `record()`  [INFERRED]
  CLAUDE.md → backend/app/core/audit.py
- `Boundaries and use cases` --references--> `record()`  [INFERRED]
  docs/INTEGRATION_TEST_MATRIX.md → backend/app/core/audit.py

## Import Cycles
- None detected.

## Communities (234 total, 54 thin omitted)

### Community 0 - "sqlalchemy"
Cohesion: 0.03
Nodes (33): get_settings(), get_engine(), utcnow(), prune_audit(), _read_password(), Unit, render_item(), run_migrations_offline() (+25 more)

### Community 1 - "claims_api.py"
Cohesion: 0.06
Nodes (31): Page, PageParams, paginate(), CatalogKind, require_active(), require_active_customer(), create_inquiry(), get_inquiry() (+23 more)

### Community 2 - "package.json"
Cohesion: 0.03
Nodes (82): dependencies, class-variance-authority@^0.7.1, clsx@^2.1.1, decimal.js@^10.6.0, @hookform/resolvers@^7.0.22, @internationalized/date@^3.12.4, lucide-react@^1.94.0, openapi-fetch@^0.17.0 (+74 more)

### Community 3 - "get_or_404"
Cohesion: 0.08
Nodes (36): changes(), check_parent(), client_ip(), count(), flush_or_conflict(), get_or_404(), conflict(), not_found() (+28 more)

### Community 4 - "tests/conftest.py"
Cohesion: 0.05
Nodes (27): admin(), app(), _clear_caches(), client(), login(), do(), make_user(), sm() (+19 more)

### Community 5 - "purchasing/api.py"
Cohesion: 0.06
Nodes (27): grouped_status_counts(), cancel_request(), create_order(), create_request(), get_order(), get_request(), list_orders(), list_requests() (+19 more)

### Community 6 - "validate_data.py"
Cohesion: 0.06
Nodes (43): read_rows(), TestAccessibilityGuidance, TestChartsTypographyAndIcons, TestCurrentReactGuidance, TestSemanticColors, TestGeneratedCatalogContract, _catalog_date(), _check_app_interface_contract() (+35 more)

### Community 7 - "scripts/core.py"
Cohesion: 0.06
Nodes (31): BM25, _contains_phrase(), detect_domain(), _domain_keywords(), _exact_match_diagnostic(), _exact_row_identity(), _exact_stack_identifier(), _file_signature() (+23 more)

### Community 8 - "routes_users.py"
Cohesion: 0.08
Nodes (29): forbidden(), unprocessable(), create_superuser(), check(), Role, RolePermission, User, UserRole (+21 more)

### Community 9 - "finance/api.py"
Cohesion: 0.09
Nodes (31): conversion(), create_record(), get_record(), list_payments(), list_records(), _prior_payment(), record_payment(), reverse_payment() (+23 more)

### Community 10 - "post"
Cohesion: 0.08
Nodes (25): seed_org(), post(), test_competing_payments_cannot_overpay(), test_currency_upgrade_rejects_unsupported_history(), test_explicit_currencies_conversion_and_mixed_payment_rejection(), test_invoice_lifecycle_and_payment_reversal(), test_populated_finance_downgrade_is_guarded(), test_stock_replay_and_concurrent_withdrawals() (+17 more)

### Community 11 - "Account"
Cohesion: 0.07
Nodes (41): Account, test_customer_directory_and_historical_channel(), test_equipment_history_retains_catalog_links(), test_periodic_maintenance_and_backdated_history(), test_parts_can_use_purchasing_and_production_with_one_stock_item(), test_purchase_request_can_only_be_ordered_once(), test_reporting_grant_exposes_aggregate_counts_only(), test_sales_progress_retains_customer_and_catalog_history() (+33 more)

### Community 12 - "routes_auth.py"
Cohesion: 0.10
Nodes (14): bearer_error(), DetailError, error_response(), unprocessable_response(), UnprocessableError, ValidationIssue, Auth, permission_responses() (+6 more)

### Community 13 - "WriteModel"
Cohesion: 0.06
Nodes (31): normalize(), _normalize_utc(), ReadModel, WriteModel, MovementCreate, MovementRead, StockItemCreate, StockItemRead (+23 more)

### Community 14 - "sys"
Cohesion: 0.06
Nodes (15): build_cip_prompt(), check_logo_required(), generate_cip_set(), generate_with_nano_banana(), load_env(), load_logo_image(), main(), generate_html() (+7 more)

### Community 15 - "Settings"
Cohesion: 0.05
Nodes (38): Settings, UTCDateTime, Authorized frontend integration evidence, 2026-12-18, Current audit and next work (2026-12-18), Decisions and assumptions, How to use this file, MorixERP Backend Roadmap, New business questions raised by this roadmap (+30 more)

### Community 16 - "gray"
Cohesion: 0.05
Nodes (53): $type, $value, $type, $value, $type, $value, $type, $value (+45 more)

### Community 17 - "DesignSystemGenerator"
Cohesion: 0.08
Nodes (6): DesignSystemGenerator, TestReasoningMatch, read_rows(), TestLandingAndStackContract, TestReasoningContract, TestEndToEndCoherence

### Community 18 - "design_system.py"
Cohesion: 0.06
Nodes (21): ansi_ljust(), _detect_page_type(), format_ascii_box(), format_master_md(), format_page_override_md(), _generate_intelligent_overrides(), hex_to_ansi(), persist_design_system() (+13 more)

### Community 19 - "icon/generate.py"
Cohesion: 0.07
Nodes (15): apply_color(), apply_viewbox_size(), extract_svgs(), generate_batch(), generate_icon(), generate_sizes(), load_env(), main() (+7 more)

### Community 20 - "maintenance/api.py"
Cohesion: 0.12
Nodes (23): page_params(), require_maintenance_task(), create_equipment(), create_schedule(), get_equipment(), list_due(), list_equipment(), list_maintenance() (+15 more)

### Community 21 - "slide_search_core.py"
Cohesion: 0.08
Nodes (17): format_context(), format_result(), main(), BM25, calculate_pattern_break(), detect_domain(), get_background_config(), get_color_for_emotion() (+9 more)

### Community 22 - "Tailwind CSS Utility Reference"
Cohesion: 0.05
Nodes (43): Arbitrary Values, Aspect Ratio, Background Colors, Border Color, Border Radius, Border Style, Border Width, Borders (+35 more)

### Community 23 - "forms.tsx"
Cohesion: 0.17
Nodes (35): execute(), nonnull(), Row, Schema, schema(), useSession(), Conversion(), Dashboard() (+27 more)

### Community 24 - "test_design_system_mode.py"
Cohesion: 0.08
Nodes (13): _contrast_ratio(), _derive_dark_palette(), _filter_anti_patterns_for_mode(), _palette_is_dark(), _query_wants_dark(), _relative_luminance(), _resolve_color_mode(), _select_palette_for_mode() (+5 more)

### Community 25 - "test_schema.py"
Cohesion: 0.08
Nodes (18): _at_head(), clean_engine(), empty_engine(), migrated_engine(), postgres_url(), run_alembic(), test_legacy_repair_lifecycle_survives_upgrade(), test_repair_keeps_prior_services_when_catalog_availability_changes() (+10 more)

### Community 26 - "csv"
Cohesion: 0.07
Nodes (14): detect_domain(), get_cip_brief(), _load_csv(), search(), search_all(), _search_csv(), detect_domain(), _load_csv() (+6 more)

### Community 27 - "migrate"
Cohesion: 0.06
Nodes (39): build, depends_on, env_file, environment, ports, restart, context, target (+31 more)

### Community 28 - "Brand Guidelines v1.0"
Cohesion: 0.05
Nodes (37): 1. Color Palette, 2. Typography, 3. Logo Usage, 4. Voice & Tone, 5. Imagery Guidelines, 6. Design Components, Accessibility, AI Image Generation (+29 more)

### Community 29 - "test_audit_and_cli.py"
Cohesion: 0.12
Nodes (17): get_session(), get_sessionmaker(), main(), prune_sessions(), test_actions_are_audited(), test_audit_filters_need_timezone_and_permission(), test_cli_creates_superuser(), test_cli_prune_audit_deletes_only_older_events_and_records_itself() (+9 more)

### Community 30 - "Design"
Cohesion: 0.06
Nodes (35): Banner Design (Built-in), Banner: Design Rules, Banner: Quick Size Reference, Banner: Top Art Styles, Banner: Workflow, CIP Design (Built-in), CIP: Generate Brief, CIP: Generate Mockups (+27 more)

### Community 31 - "Canvas Design System"
Cohesion: 0.06
Nodes (35): 1. Visual Communication First, 2. Minimal Text Integration, 3. Expert Craftsmanship, 4. Systematic Patterns, Analog Meditation, Approach, Canvas Boundaries, Canvas Design System (+27 more)

### Community 32 - "workspace.tsx"
Cohesion: 0.17
Nodes (30): operations, contract, Operation, operation(), rows(), RuntimeOperation, total(), DataTable() (+22 more)

### Community 33 - "router.tsx"
Cohesion: 0.13
Nodes (27): @radix-ui/react-dialog@^1.3.6, @tanstack/react-router@^1.171.0, account, Conversion, Dashboard, detail, list, Root() (+19 more)

### Community 34 - "Form & Input Components"
Cohesion: 0.06
Nodes (32): Accordion, Alert, Alert Dialog, Avatar, Badge, Button, Card, Checkbox (+24 more)

### Community 35 - "Tailwind CSS Responsive Design"
Cohesion: 0.06
Nodes (32): 1. Mobile-First Design, 2. Consistent Breakpoint Usage, 3. Test at Breakpoint Boundaries, 4. Use Container for Content Width, 5. Progressive Enhancement, 6. Avoid Too Many Breakpoints, Best Practices, Breakpoint System (+24 more)

### Community 36 - "Base"
Cohesion: 0.13
Nodes (15): Base, ContactChannel, EquipmentType, MaintenanceTask, ReferenceMixin, RepairItemType, RepairServiceItemType, Supply (+7 more)

### Community 37 - "session.tsx"
Cohesion: 0.10
Nodes (20): ApiError, authFailure(), client, onAuthFailure(), onError(), onResponse(), setToken(), components (+12 more)

### Community 38 - "Typography Specifications"
Cohesion: 0.06
Nodes (30): Accessibility, Base System, Best Practices, Clean & Modern, Common Font Pairings, Contrast Requirements, CSS Implementation, Editorial (+22 more)

### Community 39 - "healthcheck"
Cohesion: 0.07
Nodes (29): context, target, build, condition, environment, healthcheck, networks, tmpfs (+21 more)

### Community 40 - "Logo Usage Rules"
Cohesion: 0.07
Nodes (28): Absolute Don'ts, Approved Backgrounds, Before Using Logo, Clear Space, Co-branding, Color Rules, Color Usage, Color Variants (+20 more)

### Community 41 - "json"
Cohesion: 0.10
Nodes (11): format_output(), generate_design_brief(), generate_css_for_background(), get_background_image(), get_curated_images(), get_overlay_css(), get_pexels_search_url(), load_backgrounds_config() (+3 more)

### Community 42 - "Component Specifications"
Cohesion: 0.07
Nodes (28): Alert, Anatomy, Anatomy, Anatomy, Anatomy, Anatomy, Badge, Button (+20 more)

### Community 43 - "html-token-validator.py"
Cohesion: 0.13
Nodes (12): get_context(), is_allowed_exception(), is_allowed_rgba(), is_inside_block(), load_css_variables(), main(), print_result(), print_summary() (+4 more)

### Community 44 - "shadcn/ui Accessibility Patterns"
Cohesion: 0.07
Nodes (28): Accordion, Alert, ARIA Labels, Checkbox and Radio, Color Contrast, Command Palette Navigation, Component-Specific Patterns, Dialog/Modal Navigation (+20 more)

### Community 45 - "list_orders"
Cohesion: 0.12
Nodes (10): create_order(), get_order(), list_orders(), update_order(), ProductionOrder, ProductionStatus, order_counts(), ProductionCreate (+2 more)

### Community 46 - "record"
Cohesion: 0.11
Nodes (12): record(), change_password(), login(), reject(), logout(), me(), me_read(), update_me() (+4 more)

### Community 47 - "test_core.py"
Cohesion: 0.08
Nodes (6): format_markdown(), generate_design_system(), TestBm25CoreBehavior, TestDiagnosticsContracts, TestPersistence, TestTokenizer

### Community 48 - "AuditEvent"
Cohesion: 0.13
Nodes (11): AuditEvent, _count(), test_failed_commit_is_not_reported_as_success(), test_handler_failure_rolls_back_flushed_writes(), test_session_commits_on_success(), _write_app(), create_item(), test_every_mutating_operation_records_a_safe_audit_event() (+3 more)

### Community 49 - "Capture"
Cohesion: 0.12
Nodes (11): JsonFormatter, Capture, test_a_valid_incoming_request_id_is_kept(), test_an_unsafe_incoming_request_id_is_replaced(), test_debug_error_response_keeps_its_body_and_gets_a_request_id(), test_errors_are_logged_with_their_status(), test_every_response_gets_a_request_id_and_one_log_line(), test_exception_messages_and_database_parameters_cannot_leak_into_request_logs() (+3 more)

### Community 50 - "test_seed.py"
Cohesion: 0.13
Nodes (12): main(), leaf(), seeded(), test_every_service_applies_to_the_four_guitar_types(), test_seed_audits_service_applicability_once(), test_seed_is_idempotent_and_never_changes_existing_rows(), test_seeded_list_matches_the_business_requirements(), test_seeded_maintenance_tasks_match_per_equipment_type() (+4 more)

### Community 51 - "repairs/api.py"
Cohesion: 0.18
Nodes (11): create_order(), get_order(), list_history(), list_orders(), update_order(), RepairStageEvent, RepairStatus, RepairCreate (+3 more)

### Community 52 - "Asset Approval Checklist"
Cohesion: 0.08
Nodes (25): Accessibility, Archival, Asset Approval Checklist, Automation Support, Color Compliance, Common Issues & Fixes, Content Accessibility, Content Quality (+17 more)

### Community 53 - "Logo AI Prompt Engineering"
Cohesion: 0.08
Nodes (25): Common Pitfalls, Core Prompt Structure, Detailed Brief, Eco/Sustainable, Effective Keywords by Style, Fashion Brand, Healthcare, Industry-Specific Prompts (+17 more)

### Community 54 - "customers/api.py"
Cohesion: 0.15
Nodes (8): create_customer(), get_customer(), list_customers(), update_customer(), Customer, CustomerCreate, CustomerRead, CustomerUpdate

### Community 55 - "Color Palette Management"
Cohesion: 0.08
Nodes (24): Accessibility Requirements, Brand Compliance Validation, Checking Contrast, Color Documentation Format, Color Extraction, Color Palette Examples, Color Palette Management, Color System Structure (+16 more)

### Community 56 - "CIP Deliverable Guide"
Cohesion: 0.08
Nodes (24): Apparel, Business Card, Car/Sedan, CIP Deliverable Guide, Core Identity, Digital Assets, Email Signature, Envelope (+16 more)

### Community 57 - "States and Variants"
Cohesion: 0.08
Nodes (24): Accessibility, Accessibility Requirements, ARIA States, Color Contrast, Color Variants, Disabled States, Error Messages, Error States (+16 more)

### Community 58 - "UI Styling Skill"
Cohesion: 0.08
Nodes (24): Accessibility Patterns, Alternative: Tailwind-Only Setup, Best Practices, Common Patterns, Component Layer: shadcn/ui, Component Library Guide, Component + Styling Setup, Core Stack (+16 more)

### Community 59 - "Workflow"
Cohesion: 0.08
Nodes (23): Art Direction Styles (Reuse from Banner), Color & Contrast, Design Best Practices, HTML Design Rules, HTML Template Structure, Option A: Chrome Headless CLI (Recommended — zero dependencies), Option B: chrome-devtools skill, Option C: Playwright script (+15 more)

### Community 60 - "TimestampMixin"
Cohesion: 0.13
Nodes (8): TimestampMixin, create_order(), get_order(), list_orders(), update_order(), SaleLine, SaleOrder, order_counts()

### Community 61 - "test_route_protection.py"
Cohesion: 0.15
Nodes (11): create_app(), api_routes(), _concrete(), registered_routes(), test_every_non_public_route_requires_authentication(), test_guard_detects_an_unprotected_route(), test_guard_detects_hidden_nested_and_mounted_routes(), test_guard_sees_the_api() (+3 more)

### Community 62 - "list_movements"
Cohesion: 0.15
Nodes (8): create_item(), create_movement(), get_item(), list_items(), list_movements(), StockItem, StockMovement, post_movement()

### Community 63 - "test_reference_api.py"
Cohesion: 0.21
Nodes (14): _audit_actions(), CatalogList, test_a_row_with_children_cannot_be_deleted(), test_code_never_changes_and_required_fields_cannot_be_cleared(), test_create_read_update_deactivate_delete(), test_duplicate_code_is_a_conflict(), test_inactive_ancestors_do_not_hide_or_reparent_active_descendants(), test_invalid_create_bodies_are_rejected() (+6 more)

### Community 64 - "subprocess"
Cohesion: 0.12
Nodes (7): test_sync_parses_bundled_starter_template(), main(), _run(), test_flags_hardcoded_hex_sharing_line_with_token(), test_token_only_line_reports_no_violation(), test_alembic_runs_from_any_directory(), test_offline_sql_creates_every_table()

### Community 65 - "Design System"
Cohesion: 0.09
Nodes (22): Best Practices, Chart.js Integration, Command, Component Spec Pattern, Contextual Decision Flow, Decision System CSVs, Design System, Integration (+14 more)

### Community 66 - "Tailwind CSS Customization"
Cohesion: 0.09
Nodes (22): @apply Directive, Best Practices, Color Customization, Complete Tailwind Config, Configuration Examples, Content Configuration, Custom Color Palette, Custom Font Sizes (+14 more)

### Community 67 - "catalog/api.py"
Cohesion: 0.16
Nodes (11): set_repair_service_item_types(), ReferenceCreate, ReferenceRead, ReferenceUpdate, MaintenanceTaskCreate, MaintenanceTaskRead, RepairServiceItemTypesSet, RepairServiceRead (+3 more)

### Community 68 - "generate-slide.py"
Cohesion: 0.13
Nodes (11): _e(), generate_chart_slide(), generate_cta_slide(), generate_deck(), generate_metrics_slide(), generate_problem_slide(), generate_solution_slide(), generate_testimonial_slide() (+3 more)

### Community 69 - "spacing"
Cohesion: 0.09
Nodes (22): $type, $value, $type, $value, $type, $value, $type, $value (+14 more)

### Community 71 - "update_role"
Cohesion: 0.14
Nodes (8): create_role(), delete_role(), get_role(), list_permissions(), list_roles(), update_role(), RoleRead, RoleSummary

### Community 72 - "assets.mjs"
Cohesion: 0.13
Nodes (13): assetRoot, assets, checkAssets(), fontCandidates, fontFile, ownerAssets(), root, temp (+5 more)

### Community 73 - "Routing by Task Type"
Cohesion: 0.10
Nodes (19): Banner Design Tasks, Brand Identity Tasks, Component Creation, Corporate Identity Program Tasks, Design Routing Guide, Design System Migration, Icon Design Tasks, Implementation Tasks (+11 more)

### Community 74 - "shadcn/ui Theming & Customization"
Cohesion: 0.10
Nodes (19): Base Color Presets, Best Practices, Color Customization, Color Format, Component Customization, CSS Variable System, Customize Styles, Customize Variants (+11 more)

### Community 76 - "main.py"
Cohesion: 0.14
Nodes (5): configure_logging(), RequestLogMiddleware, SafeServerErrorFilter, _RequestLoggedFastAPI, Phase 5: Operational readiness

### Community 77 - "test_auth.py"
Cohesion: 0.32
Nodes (14): AuthSession, _login(), _reload(), test_account_locks_after_repeated_failures(), test_change_password_revokes_other_sessions(), test_change_password_validation(), test_deactivated_user_token_stops_working(), test_expired_session_is_rejected() (+6 more)

### Community 78 - "Asset Organization Guide"
Cohesion: 0.11
Nodes (18): Asset Entry (manifest.json), Asset Organization Guide, By Campaign, By Status, By Type, Cleanup Workflow, Components, Directory Structure (+10 more)

### Community 79 - "Primary Color Meanings"
Cohesion: 0.11
Nodes (18): Accessibility Considerations, Analogous, Black, Blue, Color Combinations by Industry, Color Harmony Types, Complementary, Green (+10 more)

### Community 80 - "Core Logo Types"
Cohesion: 0.11
Nodes (18): 1. Wordmark (Logotype), 2. Lettermark (Monogram), 3. Pictorial Mark (Brand Mark), 4. Abstract Mark, 5. Mascot, 6. Emblem, 7. Combination Mark, Aesthetic Styles (+10 more)

### Community 81 - "color"
Cohesion: 0.11
Nodes (19): $type, $value, background, foreground, muted-foreground, primary, primary-hover, secondary (+11 more)

### Community 82 - "test_relevance_evaluator.py"
Cohesion: 0.12
Nodes (3): TestFixtureValidation, TestMetricMath, TestThresholdGate

### Community 83 - "3. Logo Usage"
Cohesion: 0.11
Nodes (17): 3. Logo Usage, 4. Voice & Tone, 5. Imagery Guidelines, Brand Guidelines Template, Brand Personality, Clear Space, Document Structure, Don'ts (+9 more)

### Community 84 - "Brand Consistency Checklist"
Cohesion: 0.11
Nodes (17): Audit Frequency, Brand Consistency Checklist, Channel Audit, Collateral, Colors, Common Issues, Email, Imagery (+9 more)

### Community 85 - "CIP Mockup Prompt Engineering"
Cohesion: 0.11
Nodes (17): Apparel (Polo/T-Shirt), Base Prompt Structure, Business Card, CIP Mockup Prompt Engineering, Context Modifiers, Corporate Minimal, Deliverable-Specific Modifiers, Letterhead (+9 more)

### Community 86 - "Color Semantics"
Cohesion: 0.11
Nodes (17): Accent, Applying Semantic Tokens, Background & Foreground, Border & Ring, Color Semantics, Dark Mode Overrides, Destructive, Interactive States (+9 more)

### Community 87 - "components.json"
Cohesion: 0.11
Nodes (17): aliases, components, hooks, lib, ui, utils, iconLibrary, rsc (+9 more)

### Community 88 - "workflows.spec.ts"
Cohesion: 0.20
Nodes (8): apiLogin(), credentials(), login(), selectFirst(), submit(), editStatus(), @axe-core/playwright, @playwright/test

### Community 89 - "compilerOptions"
Cohesion: 0.11
Nodes (17): compilerOptions, allowImportingTsExtensions, baseUrl, esModuleInterop, jsx, lib, module, moduleResolution (+9 more)

### Community 90 - "Design Principles"
Cohesion: 0.12
Nodes (15): 22 Art Direction Styles, Banner Sizes & Art Direction Styles Reference, Complete Banner Sizes, CTA Rules, Design Principles, Pinterest Research Queries, Print, Print Specs (+7 more)

### Community 91 - "Design Principles"
Cohesion: 0.12
Nodes (15): 22 Art Direction Styles, Banner Sizes & Art Direction Styles Reference, Complete Banner Sizes, CTA Rules, Design Principles, Pinterest Research Queries, Print, Print Specs (+7 more)

### Community 92 - "fontSize"
Cohesion: 0.12
Nodes (16): $type, $value, $type, $value, $type, $value, $type, $value (+8 more)

### Community 96 - "test_concurrent_failures_lock_the_account_exactly_once"
Cohesion: 0.19
Nodes (6): app_settings_env(), _concurrent_wrong_logins(), _failure_reasons(), test_concurrent_failures_are_all_counted(), test_concurrent_failures_lock_the_account_exactly_once(), test_migration_fails_instead_of_waiting_for_a_lock()

### Community 97 - "Business Requirements"
Cohesion: 0.12
Nodes (16): 1.1 Repair and Service (تعمیر و سرویس), 1.2 Paint Department (بخش رنگ), 1.3 Customer Communication (ارتباط با مشتری), 1.4 Production (تولید), 1.5 Warranty (گارانتی), 1. What the PDF contains, 2. Owner-confirmed clarifications, 3. Departments and areas (+8 more)

### Community 98 - "extract-colors.cjs"
Cohesion: 0.20
Nodes (11): calculateCompliance(), colorDistance(), displayPalette(), extractHexColors(), findNearestBrandColor(), fs, generateImageMagickCommand(), hexToRgb() (+3 more)

### Community 99 - "CIP Design Reference"
Cohesion: 0.13
Nodes (14): CIP Brief (Start Here), CIP Design Reference, Commands, Deliverable Categories, Design Styles, Detailed References, Generate Mockups, HTML Presentation Features (+6 more)

### Community 100 - "Icon Design Reference"
Cohesion: 0.13
Nodes (14): Available Styles, CLI Options, Commands, Generate Batch Variations, Generate Multiple Sizes, Generate Single Icon, Icon Categories, Icon Design Reference (+6 more)

### Community 101 - "Copywriting Formulas"
Cohesion: 0.13
Nodes (14): AIDA (Attention-Interest-Desire-Action), Before-After-Bridge, Contrast Patterns, Copywriting Formulas, Core Formulas, Cost of Inaction, FAB (Features-Advantages-Benefits), Formula-to-Slide Mapping (+6 more)

### Community 102 - "Copywriting Formulas"
Cohesion: 0.13
Nodes (14): AIDA (Attention-Interest-Desire-Action), Before-After-Bridge, Contrast Patterns, Copywriting Formulas, Core Formulas, Cost of Inaction, FAB (Features-Advantages-Benefits), Formula-to-Slide Mapping (+6 more)

### Community 105 - "Banner Design - Multi-Format Creative Banner System"
Cohesion: 0.14
Nodes (13): Art Direction Styles (Top 10), Banner Design - Multi-Format Creative Banner System, Banner Size Quick Reference, Design Rules, Prerequisites, Security, Step 1: Gather Requirements (AskUserQuestion), Step 2: Research & Art Direction (+5 more)

### Community 106 - "Messaging Framework"
Cohesion: 0.14
Nodes (13): Core Statements, Elevator Pitches, Framework Structure, Message Architecture, Message by Audience, Message Testing, Messaging Framework, Mission Statement (+5 more)

### Community 107 - "Brand Voice Framework"
Cohesion: 0.14
Nodes (13): Brand Voice Framework, Character Spectrum, Emotion Spectrum, Language Spectrum, Step 1: Define Personality Traits, Step 2: Create Voice Chart, Step 3: Context Adaptation, Tone Spectrum (+5 more)

### Community 108 - "validate-asset.cjs"
Cohesion: 0.25
Nodes (13): checkManifest(), formatBytes(), formatOutput(), fs, main(), parseFilename(), path, RULES (+5 more)

### Community 109 - "Layout Patterns"
Cohesion: 0.14
Nodes (13): Card Styles, Component Variants, CSS Structures, Feature Grid (3 columns), Layout Decision Flow, Layout Patterns, Layout Selection by Use Case, Metric Styles (+5 more)

### Community 110 - "Tailwind Integration"
Cohesion: 0.14
Nodes (13): Animation Tokens, Base Layer, Button Example, Component Classes, CSS Variables Setup, Dark Mode Toggle, HSL Format Benefits, shadcn/ui Alignment (+5 more)

### Community 111 - "radius"
Cohesion: 0.19
Nodes (14): $type, $value, $type, $value, $type, $value, primitive, radius (+6 more)

### Community 112 - "Layout Patterns"
Cohesion: 0.14
Nodes (13): Card Styles, Component Variants, CSS Structures, Feature Grid (3 columns), Layout Decision Flow, Layout Patterns, Layout Selection by Use Case, Metric Styles (+5 more)

### Community 115 - "test_lists.py"
Cohesion: 0.26
Nodes (8): _set_item_types(), test_equipment_type_in_use_cannot_be_deleted(), test_item_type_used_by_a_service_cannot_be_deleted_until_the_service_is(), test_maintenance_task_needs_a_known_equipment_type(), test_repair_service_item_types_are_validated(), test_repair_service_item_types_can_be_set_and_replaced(), test_sub_task_must_share_its_parents_equipment_type(), test_supply_can_link_to_and_unlink_from_an_equipment_type()

### Community 116 - "update.md"
Cohesion: 0.15
Nodes (12): Color Presets, Examples, Files Modified, Important, Overview, Skills Used, Step 1: Gather Brand Input, Step 2: Update Brand Guidelines (+4 more)

### Community 117 - "Logo Design Reference"
Cohesion: 0.15
Nodes (12): Available Styles, Color Psychology, Commands, Design Brief (Start Here), Detailed References, Generate Logo, Industry Defaults, Logo Design Reference (+4 more)

### Community 118 - "Token Architecture"
Cohesion: 0.15
Nodes (12): Categories, Dark Mode, File Organization, Layer 1: Primitive Tokens, Layer 2: Semantic Tokens, Layer 3: Component Tokens, Layer Overview, Migration from Flat Tokens (+4 more)

### Community 119 - "design-tokens-starter.json"
Cohesion: 0.15
Nodes (12): component, $type, $value, dark, semantic, $schema, $type, $value (+4 more)

### Community 125 - "catalog/conftest.py"
Cohesion: 0.23
Nodes (4): create(), equipment_type(), manager(), reader()

### Community 126 - "scripts"
Cohesion: 0.15
Nodes (13): scripts, api:check, api:generate, assets:check, build, dev, format, format:check (+5 more)

### Community 127 - "Primitive Tokens"
Cohesion: 0.17
Nodes (11): Border Radius, Color Scales, Gray Scale, Motion / Duration, Primary Colors (Blue), Primitive Tokens, Shadows, Spacing Scale (+3 more)

### Community 128 - "embed-tokens.cjs"
Cohesion: 0.17
Nodes (8): args, fs, minimal, MINIMAL_TOKENS, path, projectRoot, tokensPath, wrapStyle

### Community 129 - "validate-tokens.cjs"
Cohesion: 0.24
Nodes (11): extensions, formatReport(), fs, getFiles(), main(), parseArgs(), path, patterns (+3 more)

### Community 130 - "card"
Cohesion: 0.20
Nodes (12): $type, $value, bg, bg, padding, shadow, card, bg (+4 more)

### Community 132 - "test_proxy_headers.py"
Cohesion: 0.30
Nodes (5): _login_ip(), staff(), test_client_cannot_prepend_a_fake_address(), test_forwarded_address_is_used_when_the_proxy_is_trusted(), test_forwarded_header_is_ignored_from_an_untrusted_peer()

### Community 133 - "test_request_log.py"
Cohesion: 0.21
Nodes (3): logs(), test_custom_error_handler_keeps_body_and_headers_with_one_matching_request_id(), test_uvicorn_error_logger_does_not_repeat_sensitive_exception_text()

### Community 134 - "V1 frontend verification and handoff"
Cohesion: 0.17
Nodes (10): Architecture and assumptions, Evidence, 2026-12-18, Interface inventory, Limits and production gates, V1 frontend verification and handoff, Assumptions and decisions, Final development result, Implementation decisions and fixes (+2 more)

### Community 135 - "Security review — implemented backend"
Cohesion: 0.17
Nodes (12): Audit completeness, Authentication, authorization and input review, Dependency evidence and reproduction, Development milestone security review, 2026-12-18, Historical verification, 2026-12-10, Locking contract, Owner rollout verification, Phase 3 extension, 2026-12-14 (+4 more)

### Community 136 - "Core Visual Elements"
Cohesion: 0.18
Nodes (10): Color Palette, Colors, Core Visual Elements, Logo, Logo, Quick Checks, Typography, Typography (+2 more)

### Community 137 - "inject-brand-context.cjs"
Cohesion: 0.31
Nodes (10): extractColorsFromTable(), extractCoreAttributes(), extractHexColors(), extractImageStyle(), extractTypography(), extractVoice(), fs, generatePromptAddition() (+2 more)

### Community 138 - "CIP Design Style Guide"
Cohesion: 0.18
Nodes (10): Bold Dynamic, CIP Design Style Guide, Classic Traditional, Color Psychology, Corporate Minimal, Fresh Modern, Luxury Premium, Modern Tech (+2 more)

### Community 141 - "Quick Reference"
Cohesion: 0.18
Nodes (11): 10. Charts & Data (LOW), 1. Accessibility (CRITICAL), 2. Touch & Interaction (CRITICAL), 3. Performance (HIGH), 4. Style Selection (HIGH), 5. Layout & Responsive (HIGH), 6. Typography & Color (MEDIUM), 7. Animation (MEDIUM) (+3 more)

### Community 142 - "Operations"
Cohesion: 0.18
Nodes (11): Approved Ubuntu release, Backup, Client IPs behind a reverse proxy, Database runtime credentials, Login rate limit, Logs, Operations, Restore (+3 more)

### Community 143 - "MorixERP — Agent Instructions"
Cohesion: 0.20
Nodes (9): Architecture, Frontend, graphify, MorixERP — Agent Instructions, Product scope, Session report, Start here, Task execution (+1 more)

### Community 144 - "sync-brand-to-tokens.cjs"
Cohesion: 0.29
Nodes (8): adjustBrightness(), { execFileSync }, extractColorsFromMarkdown(), fs, generateColorScale(), main(), path, updateDesignTokens()

### Community 145 - "Brand"
Cohesion: 0.20
Nodes (9): Brand, Brand Sync Workflow, Quick Start, References, Routing, Scripts, Subcommands, Templates (+1 more)

### Community 146 - "Slide Strategies"
Cohesion: 0.20
Nodes (9): Common Structures, Duarte Sparkline Pattern, Matching Strategy to Context, Product Demo (6 slides), Sales Pitch (9 slides), Search Commands, Slide Strategies, Strategy Selection (+1 more)

### Community 147 - "Component Tokens"
Cohesion: 0.20
Nodes (9): Alert Tokens, Badge Tokens, Button Tokens, Card Tokens, Component Tokens, Dialog/Modal Tokens, Input Tokens, Table Tokens (+1 more)

### Community 148 - "generate-tokens.cjs"
Cohesion: 0.36
Nodes (9): flattenTokens(), fs, generateCSS(), generateTailwind(), main(), parseArgs(), path, resolveReference() (+1 more)

### Community 149 - "button"
Cohesion: 0.20
Nodes (10): fg, font-size, hover-bg, button, $type, $value, $type, $value (+2 more)

### Community 150 - "duration"
Cohesion: 0.20
Nodes (10): fast, normal, slow, $type, $value, $type, $value, duration (+2 more)

### Community 151 - "Slide Strategies"
Cohesion: 0.20
Nodes (9): Common Structures, Duarte Sparkline Pattern, Matching Strategy to Context, Product Demo (6 slides), Sales Pitch (9 slides), Search Commands, Slide Strategies, Strategy Selection (+1 more)

### Community 153 - "catalog/lookups.py"
Cohesion: 0.36
Nodes (4): _active(), active_product_classification(), require_repair_services(), RepairService

### Community 154 - "ProductCategory"
Cohesion: 0.29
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

### Community 161 - "MERP"
Cohesion: 0.22
Nodes (8): Dependencies, Layout, MERP, Migrations, Production deploy, Run, Setup, Test

### Community 162 - "input"
Cohesion: 0.29
Nodes (8): padding-x, input, $type, $value, focus-ring, padding-x, $type, $value

### Community 165 - "ui-ux-pro-max"
Cohesion: 0.25
Nodes (7): How to Use, Primary Use Cases, Recommended, Rule Categories by Priority, Skip, ui-ux-pro-max, When to Apply

### Community 167 - "test_app.py"
Cohesion: 0.36
Nodes (5): test_create_app_returns_configured_app(), test_create_app_returns_independent_instances(), test_health_routes_registered(), test_openapi_documents_both_422_payloads(), test_openapi_pagination_matches_response_shapes()

### Community 168 - "test_health.py"
Cohesion: 0.50
Nodes (4): _override_session(), test_health_db_ok(), test_health_db_unavailable(), test_health_ok()

### Community 169 - "Slides Reference"
Cohesion: 0.29
Nodes (6): Key Features, Knowledge Base, Slides Reference, Usage, When to Use, Workflow

### Community 170 - "HTML Slide Template"
Cohesion: 0.29
Nodes (6): Animation Classes, Background Images, Base Structure, Chart.js Integration, CSS Variables Reference, HTML Slide Template

### Community 171 - "HTML Slide Template"
Cohesion: 0.29
Nodes (6): Animation Classes, Background Images, Base Structure, Chart.js Integration, CSS Variables Reference, HTML Slide Template

### Community 173 - "Query Contract"
Cohesion: 0.29
Nodes (7): Query Contract, Step 1: Analyze User Requirements, Step 2: Generate Design System (new projects/pages), Step 2b: Persist Design System (Master + Overrides Pattern), Step 2c: Design Dials (optional), Step 3: Supplement with Detailed Searches (as needed), Step 4: Stack Guidelines

### Community 174 - "Domain Model"
Cohesion: 0.29
Nodes (7): 1. Glossary, 2. Concepts shown in the PDF, 3. Relationships, 4. System users, 5. Fit with what is already implemented, 6. Modelling constraints, Domain Model

### Community 175 - "Slides"
Cohesion: 0.33
Nodes (5): References (Knowledge Base), Routing, Slides, Subcommands, When to Use

### Community 178 - "Pre-Delivery Checklist"
Cohesion: 0.33
Nodes (6): Accessibility, Interaction, Layout, Light/Dark Mode, Pre-Delivery Checklist, Visual Quality

### Community 179 - "Prerequisites"
Cohesion: 0.33
Nodes (6): Available Domains, Available Stacks, How to Use This Skill, Output Formats, Prerequisites, Search Reference

### Community 181 - "_check_equipment_type"
Cohesion: 0.53
Nodes (3): _check_equipment_type(), _check_maintenance_task(), _check_supply()

### Community 182 - "MorixERP staff frontend"
Cohesion: 0.33
Nodes (5): Architecture and data semantics, MorixERP staff frontend, Owner assets, Ubuntu deployment, Verification

### Community 183 - "$type"
Cohesion: 0.60
Nodes (5): $type, $value, border, border, border

### Community 184 - "radius"
Cohesion: 0.60
Nodes (5): radius, radius, radius, $type, $value

### Community 185 - "lg"
Cohesion: 0.60
Nodes (5): lg, $type, $value, lg, lg

### Community 186 - "sm"
Cohesion: 0.60
Nodes (5): sm, sm, sm, $type, $value

### Community 187 - "Common Rules for Professional UI"
Cohesion: 0.40
Nodes (5): Common Rules for Professional UI, Icons & Visual Elements, Interaction (App), Layout & Spacing, Light/Dark Mode Contrast

### Community 188 - "Example Workflow"
Cohesion: 0.40
Nodes (5): Example Workflow, Step 1: Analyze Requirements, Step 2: Generate Design System, Step 3: Supplement with Detailed Searches (as needed), Step 4: Stack Guidelines

### Community 191 - "padding-y"
Cohesion: 0.67
Nodes (4): padding-y, padding-y, $type, $value

### Community 192 - "xl"
Cohesion: 0.67
Nodes (4): xl, xl, $type, $value

### Community 193 - "none"
Cohesion: 0.67
Nodes (4): $type, $value, none, none

### Community 194 - "Tips for Better Results"
Cohesion: 0.50
Nodes (4): Common Sticking Points, Pre-Delivery Checklist, Query Strategy, Tips for Better Results

### Community 196 - "Owner decisions for backend rollout"
Cohesion: 0.50
Nodes (4): 1. Decisions for production use, 2. Decisions for workflow expansion, 3. Deployment and sign-off gates, Owner decisions for backend rollout

### Community 197 - ".prettierrc.json"
Cohesion: 0.50
Nodes (3): printWidth, singleQuote, trailingComma

### Community 198 - "16"
Cohesion: 0.67
Nodes (3): $type, $value, 16

### Community 199 - "1"
Cohesion: 0.67
Nodes (3): $type, $value, 1

### Community 200 - "3"
Cohesion: 0.67
Nodes (3): $type, $value, 3

### Community 201 - "8"
Cohesion: 0.67
Nodes (3): $type, $value, 8

### Community 202 - "destructive"
Cohesion: 0.67
Nodes (3): destructive, $type, $value

### Community 203 - "destructive-foreground"
Cohesion: 0.67
Nodes (3): destructive-foreground, $type, $value

### Community 204 - "muted"
Cohesion: 0.67
Nodes (3): muted, $type, $value

### Community 205 - "primary-foreground"
Cohesion: 0.67
Nodes (3): primary-foreground, $type, $value

### Community 206 - "ring"
Cohesion: 0.67
Nodes (3): ring, $type, $value

### Community 207 - "secondary-foreground"
Cohesion: 0.67
Nodes (3): secondary-foreground, $type, $value

### Community 209 - "test_streaming_failure_preserves_the_started_status_and_request_id"
Cohesion: 1.00
Nodes (3): test_streaming_failure_preserves_the_started_status_and_request_id(), chunks(), stream()

### Community 210 - "Implemented backend integration coverage"
Cohesion: 0.67
Nodes (3): Development milestone, 2026-12-18, Implemented backend integration coverage, Remaining work outside this integration scope

## Knowledge Gaps
- **1 isolated node(s):** `merp-backend`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 2118 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **54 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Account` connect `Account` to `sqlalchemy`, `tests/conftest.py`, `routes_users.py`, `post`, `test_schema.py`, `test_audit_and_cli.py`, `AuditEvent`, `test_seed.py`, `test_reference_api.py`, `test_lists.py`, `catalog/conftest.py`, `test_request_log.py`, `test_commit_failure_returns_500_with_request_id_and_rolls_back`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._
- **Are the 100 inferred relationships involving `Account` (e.g. with `create()` and `manager()`) actually correct?**
  _`Account` has 100 INFERRED edges - model-reasoned connections that need verification._
- **What connects `merp-backend` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `sqlalchemy` be split into smaller, more focused modules?**
  _Cohesion score 0.032253765160602424 - nodes in this community are weakly interconnected._
- **Why does `TailwindConfigGenerator` connect `TailwindConfigGenerator` to `sys`, `TestTailwindConfigGenerator`, `.generate_config_string`, `.add_colors`, `test_tailwind_config_gen.py`, `main`, `._base_config`, `.add_plugins`, `.recommend_plugins`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `get_or_404()` (e.g. with `Base` and `Phase 1: Platform hardening and real-database verification`) actually correct?**
  _`get_or_404()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `claims_api.py` be split into smaller, more focused modules?**
  _Cohesion score 0.056669339748730285 - nodes in this community are weakly interconnected._
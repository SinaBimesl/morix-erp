# MorixERP design system

Use the local UI UX Pro Max skill's verified minimal enterprise guidance.
The generated landing-page pattern and Latin fonts are excluded from the
internal Persian ERP design. Product search returned no verified enterprise
match, so the operational layout follows the owner workflow requirements.

Use a charcoal right sidebar, warm neutral workspace, white surfaces and
Morix red accents sampled from the supplied logo. Status colors have visible
Persian labels. Main text and muted text require 4.5:1 contrast, focus rings
and meaningful boundaries require 3:1. Body text starts at 16px with 1.7 line
height. Use supplied Vazir and prefer local Vazirmatn when provisioned.

Use logical CSS properties, document lang=fa and dir=rtl, Radix direction
context, bidi isolation for identifiers and exact amounts, predictable tab
order and a skip link. Dialogs trap focus, restore the trigger, close with
Escape and expose an accessible title. Forms keep visible labels, inline
errors and a linked error summary. Row actions and primary controls have
44px targets. Respect reduced motion.

Desktop has persistent navigation. Mobile has an accessible navigation
drawer. Tables scroll within their container and retain headers. Local search
is explicitly page-scoped, pagination remains server-driven. Page changes,
loading, empty, retry, denied, expired-session and conflict states remain
usable with a keyboard. Actions depend on current API grants.

Owner assets stay in their original directories. Vite reads an exact allowlist
in development and emits copies only into dist during build. Builds fail when
required assets are missing. Provision ignored assets before development and
deployment. Keep this inventory and the frontend roadmap current.

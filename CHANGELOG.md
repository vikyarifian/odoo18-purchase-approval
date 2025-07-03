# Changelog

All notable changes to `odoo18-purchase-approval` module will be documented in this file.

## [1.2.0] - 2025-02-18

### Added
- Department budget ceiling validation check prior to purchase order submission.
- Surat pengajuan approval printout template for physical audit compliance.
- Workaround for Odoo 18 web client wizard auto-commit limitation when opening rejection wizard modals.

### Changed
- Updated approval matrix field domain evaluation for compatibility with PostgreSQL 17 query optimizer updates.
- Refactored pending approval dashboard widget view for faster loading times.

## [1.1.0] - 2025-01-12

### Added
- Temporary approver delegation feature for managers on annual leave.
- Audit log tab on purchase order form view tracking state transitions and approver notes.
- Email notifications triggered upon state changes to designated approver tiers.

## [1.0.0] - 2024-11-20

### Added
- Initial release for Odoo 18 Community edition.
- Basic purchase order multi-tier threshold approval matrix rules.
- Mandatory rejection reason wizard when returning purchase order to draft.

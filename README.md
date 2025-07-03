# Odoo 18 Purchase Approval Module (`odoo18-purchase-approval`)

Custom Odoo 18 Community module extending the standard Purchase (`purchase`) app with multi-tier approval matrix workflows, department budget ceiling validation, temporary approval delegation, rejection logs, and physical audit printouts (`Surat Pengajuan Approval`).

Designed for corporate IT internal deployments in Indonesia (Asia/Jakarta timezone).

## Features

- **Configurable Approval Matrix Tiers**: Route purchase orders (PO) to specific manager levels based on total amount thresholds.
- **Department Budget Validation**: Pre-checks PO total against department budget ceiling before allowed submission.
- **Approver Delegation**: Temporary delegation rules when division heads or finance managers are on leave.
- **Mandatory Rejection Log**: Rejection modal requiring reason before reverting order back to draft status.
- **Audit Log Tab**: Real-time tracking of approval transitions, timestamps, and reviewer notes directly on PO view.
- **Finance Pending Approvals Widget**: Custom dashboard card for finance managers highlighting pending approvals.
- **Surat Pengajuan Approval**: PDF report layout formatted for internal corporate physical audit trail.

## Requirements & Stack

- Odoo 18.0 Community Edition
- Python 3.12+
- PostgreSQL 17
- Standard dependencies: `purchase`, `hr`, `mail` modules

## Installation & Setup

1. Clone or copy this directory into your Odoo custom addons path:
   ```bash package
   /var/lib/odoo/custom-addons/odoo18-purchase-approval
   ```
2. Update your Odoo configuration file (`odoo.conf`):
   ```ini
   addons_path = /usr/lib/python3/dist-packages/odoo/addons,/var/lib/odoo/custom-addons
   ```
3. Restart Odoo server service or container:
   ```bash
   docker restart odoo18-app
   ```
4. Activate **Developer Mode** in Odoo Settings, navigate to **Apps** -> **Update Apps List**, search for `Odoo 18 Purchase Approval` (`purchase_approval_matrix`), and click **Activate**.

## Configuration

1. **Approval Matrix Setup**: Go to **Purchase** -> **Configuration** -> **Approval Matrices** and define minimum/maximum PO limits along with designated approvers.
2. **Department Budget Ceiling**: Set the budget ceiling per fiscal period under **Settings / HR / Departments** or purchase settings.
3. **Delegation Rules**: Managers can set temporary delegate approvers via **Purchase** -> **Configuration** -> **Approval Delegations**.

## Screenshot Placeholder

<!-- Placeholder: Approval Matrix Config & Surat Pengajuan PDF Preview -->
![Approval Matrix Setup Placeholder](https://via.placeholder.com/800x400.png?text=Approval+Matrix+Workflow+and+Surat+Pengajuan+Preview)

## Testing

Run the unit tests using the standard Odoo test CLI runner:

```bash
odoo -c /etc/odoo/odoo.conf -d test_db -i purchase_approval_matrix --test-enable --stop-after-init
```

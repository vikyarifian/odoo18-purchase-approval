# -*- coding: utf-8 -*-
{
    'name': 'Odoo 18 Purchase Approval',
    'version': '18.0.1.0.0',
    'summary': 'Multi-tier approval matrix, department budget control, delegation, and physical audit templates for Purchase Orders.',
    'description': """
        This module implements an advanced purchase approval workflow for Odoo 18 Community:
        - Multi-tier approval matrices based on department and threshold amount (e.g. 50M IDR limits).
        - Department budget ceiling real-time validation and enforcement prior to PO submission.
        - Manager temporary delegation mappings for managers on annual leave (rerouting approvals).
        - Mandatory rejection reason input via wizard capturing logs.
        - Local compliance physical audit document template 'Surat Pengajuan Approval' (QWeb printout).
        - Immutable audit logs tracking approval transitions, timestamps, and notes.
        - Pending approvals dashboard widget customized for finance managers.
    """,
    'category': 'Inventory/Purchase',
    'author': 'Corporate IT Developer',
    'website': 'https://www.example.com',
    'depends': [
        'purchase',
        'hr',
        'mail',
        'web',
    ],
    # Workaround for Odoo 18 limitation: Report actions and template definitions must be loaded
    # before the views referencing them in the manifest 'data' list to prevent action resolution
    # failures (KeyError) during fresh module installation or database upgrades.
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/mail_templates.xml',
        'report/purchase_approval_report.xml',
        'wizard/purchase_rejection_wizard_views.xml',
        'views/purchase_approval_matrix_views.xml',
        'views/purchase_approval_delegation_views.xml',
        'views/department_budget_views.xml',
        'views/purchase_order_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'odoo18_purchase_approval/static/src/js/pending_approvals_dashboard.js',
            'odoo18_purchase_approval/static/src/scss/dashboard.scss',
            'odoo18_purchase_approval/static/src/xml/pending_approvals_dashboard.xml',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}

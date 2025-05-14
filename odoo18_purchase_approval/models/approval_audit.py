# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError

class PurchaseApprovalAudit(models.Model):
    _name = 'purchase.approval.audit'
    _description = 'Purchase Approval Audit Ledger'
    _order = 'timestamp desc, id desc'

    purchase_id = fields.Many2one('purchase.order', string='Purchase Order', ondelete='cascade', required=True)
    user_id = fields.Many2one('res.users', string='Approver / Action By', required=True)
    action = fields.Selection([
        ('submit', 'Submitted'),
        ('approve', 'Approved'),
        ('reject', 'Rejected')
    ], string='Action', required=True)
    timestamp = fields.Datetime(string='Timestamp', default=fields.Datetime.now, required=True)
    notes = fields.Text(string='Notes / Reason')
    from_state = fields.Char(string='From State')
    to_state = fields.Char(string='To State')

    # Workaround for Odoo 18 limitation: Setting fields as readonly=True on the Python model
    # level still allows modifications through direct RPC write/unlink calls under certain
    # administrative contexts, so we must explicitly block write and unlink overrides.
    def write(self, vals):
        raise UserError(_("Log audit tidak dapat diubah setelah dibuat."))

    def unlink(self):
        raise UserError(_("Log audit tidak dapat dihapus demi kepatuhan audit."))

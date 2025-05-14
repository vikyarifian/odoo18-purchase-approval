# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class PurchaseApprovalDelegation(models.Model):
    _name = 'purchase.approval.delegation'
    _description = 'Purchase Approval Delegation'

    delegator_id = fields.Many2one('res.users', string='Delegator', required=True, ondelete='cascade')
    delegate_id = fields.Many2one('res.users', string='Delegate', required=True, ondelete='cascade')
    start_date = fields.Date(string='Start Date', required=True)
    end_date = fields.Date(string='End Date', required=True)
    is_active = fields.Boolean(string='Is Active', default=True)

    @api.constrains('start_date', 'end_date', 'delegator_id', 'delegate_id')
    def _check_dates_and_users(self):
        for reg in self:
            if reg.start_date and reg.end_date and reg.start_date > reg.end_date:
                raise ValidationError(_("Tanggal mulai tidak boleh melebihi tanggal akhir."))
            if reg.delegator_id and reg.delegate_id and reg.delegator_id == reg.delegate_id:
                raise ValidationError(_("Delegator dan penerima delegasi tidak boleh orang yang sama."))

    @api.model
    def get_active_approver(self, user_id):
        # Resolve delegate-delegator paths dynamically to support multi-level forwarding
        today = fields.Date.context_today(self)
        visited = set()
        current_user_id = user_id
        while current_user_id not in visited:
            visited.add(current_user_id)
            delegation = self.search([
                ('delegator_id', '=', current_user_id),
                ('start_date', '<=', today),
                ('end_date', '>=', today),
                ('is_active', '=', True)
            ], limit=1)
            if delegation and delegation.delegate_id:
                current_user_id = delegation.delegate_id.id
            else:
                break
        return current_user_id

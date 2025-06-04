# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError

class PurchaseRejectionWizard(models.TransientModel):
    _name = 'purchase.rejection.wizard'
    _description = 'Purchase Rejection Wizard'

    purchase_id = fields.Many2one('purchase.order', string='Purchase Order', required=True)
    rejection_reason = fields.Text(string='Rejection Reason', required=True)

    @api.model
    def default_get(self, fields_list):
        res = super(PurchaseRejectionWizard, self).default_get(fields_list)
        # Workaround for Odoo 18 limitation: In the web client, when a wizard is opened from a statusbar button,
        # the active_id in the context can occasionally point to an incorrect record or be missing if action buttons
        # are re-rendered. Explicitly validating active_model ensures we fetch the correct purchase order.
        active_model = self.env.context.get('active_model')
        active_id = self.env.context.get('active_id')
        if active_model == 'purchase.order' and active_id:
            res['purchase_id'] = active_id
        return res

    def action_confirm_rejection(self):
        self.ensure_one()
        order = self.purchase_id
        if not order:
            raise UserError(_("Purchase Order tidak ditemukan."))

        if order.approval_state != 'pending_approval':
            raise UserError(_("Hanya Purchase Order dengan status 'Pending Approval' yang dapat ditolak."))

        from_state = order.approval_state
        current_step_name = str(order.current_tier_id.tier_sequence) if order.current_tier_id else 'Unknown'

        # Shifting states to rejected and clear current tier
        order.write({
            'approval_state': 'rejected',
            'current_tier_id': False
        })

        # Create immutable audit log ledger entry
        log_note = _("Ditolak pada Tier %s dengan alasan: %s") % (current_step_name, self.rejection_reason)
        order._create_audit_log('reject', log_note, from_state, 'rejected')

        # Send automated rejection email notification to the purchaser
        template = self.env.ref('odoo18_purchase_approval.email_template_purchase_rejected', raise_if_not_found=False)
        if template:
            template.send_mail(order.id, force_send=True)

        return {'type': 'ir.actions.act_window_close'}

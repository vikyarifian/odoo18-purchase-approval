# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    approval_matrix_id = fields.Many2one('purchase.approval.matrix', string='Approval Matrix', tracking=True)
    current_tier_id = fields.Many2one('purchase.approval.matrix.line', string='Current Approval Step', tracking=True)
    approval_state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted for Approval'),
        ('pending_approval', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected')
    ], string='Approval State', default='draft', tracking=True)
    budget_status = fields.Selection([
        ('checked', 'Budget Checked'),
        ('exceeded', 'Budget Exceeded')
    ], string='Budget Status', tracking=True)
    audit_log_ids = fields.One2many('purchase.approval.audit', 'purchase_id', string='Approval Audit Logs')
    department_id = fields.Many2one(
        'hr.department',
        string='Department',
        compute='_compute_department',
        store=True,
        readonly=False
    )

    @api.depends('user_id')
    def _compute_department(self):
        user_ids = self.filtered(lambda o: o.user_id).mapped('user_id.id')
        employee_map = {}
        if user_ids:
            employees = self.env['hr.employee'].search([('user_id', 'in', user_ids)])
            for emp in employees:
                employee_map[emp.user_id.id] = emp.department_id.id

        for order in self:
            if order.user_id and order.user_id.id in employee_map:
                order.department_id = employee_map[order.user_id.id]
            else:
                order.department_id = False

    # Workaround for Odoo 18 limitation: When extending purchase.order, the default action_confirm/button_confirm
    # must be overridden to block standard confirmation if the approval state is not 'approved',
    # as the new web client UI does not fully honor the invisible/disabled attributes on standard statusbar buttons.
    def button_confirm(self):
        for order in self:
            if order.approval_state != 'approved':
                if order.approval_state == 'draft':
                    raise ValidationError(_("Purchase Order harus diajukan untuk proses approval terlebih dahulu."))
                else:
                    raise ValidationError(_("Purchase Order ini belum sepenuhnya disetujui."))
        return super(PurchaseOrder, self).button_confirm()

    def button_cancel(self):
        for order in self:
            if order.approval_state == 'approved':
                order._restore_department_budget()
            order.write({'approval_state': 'draft'})
        return super(PurchaseOrder, self).button_cancel()

    def button_draft(self):
        for order in self:
            if order.approval_state == 'approved':
                order._restore_department_budget()
            order.write({
                'approval_state': 'draft',
                'approval_matrix_id': False,
                'current_tier_id': False,
            })
        return super(PurchaseOrder, self).button_draft()

    def action_submit_for_approval(self):
        for order in self:
            if order.approval_state != 'draft':
                raise ValidationError(_("Hanya Purchase Order dengan status Draft yang dapat diajukan untuk approval."))
            if not order.department_id:
                raise ValidationError(_("Mohon tentukan departemen pembuat purchase order terlebih dahulu."))

            # Validate budget remaining ceiling limit prior to submission
            amount_in_company_currency = order.currency_id._convert(
                order.amount_total,
                order.company_id.currency_id,
                order.company_id,
                order.date_order or fields.Date.context_today(self)
            )
            budget_valid = self.env['department.budget'].validate_limit(
                order.department_id.id,
                amount_in_company_currency,
                company_id=order.company_id.id
            )
            if not budget_valid:
                # Workaround for Odoo 18 limitation: Raising ValidationError rolls back the transaction.
                # We use a separate cursor to commit the budget_status update before raising the exception.
                with self.pool.cursor() as new_cr:
                    new_env = api.Environment(new_cr, self.env.uid, self.env.context)
                    new_env['purchase.order'].browse(order.id).write({'budget_status': 'exceeded'})
                raise ValidationError(_("Limit anggaran departemen terlampaui! Hubungi Manager Finance."))
            else:
                order.write({'budget_status': 'checked'})

            # Resolve matching approval flow template based on department, company and total value threshold
            matrix = self.env['purchase.approval.matrix'].search([
                ('department_id', '=', order.department_id.id),
                ('min_amount', '<=', amount_in_company_currency),
                ('max_amount', '>=', amount_in_company_currency),
                ('company_id', '=', order.company_id.id)
            ], order='sequence asc', limit=1)

            if matrix:
                tiers = matrix.line_ids.sorted('tier_sequence')
                if tiers:
                    order.write({
                        'approval_matrix_id': matrix.id,
                        'current_tier_id': tiers[0].id,
                        'approval_state': 'pending_approval'
                    })
                    order._create_audit_log('submit', _("Purchase Order diajukan. Menunggu approval Tier %s.") % tiers[0].tier_sequence, 'draft', 'pending_approval')
                    
                    # Send dispatch notification to the first tier active approver
                    template = self.env.ref('odoo18_purchase_approval.email_template_purchase_approval_tier', raise_if_not_found=False)
                    if template:
                        first_approver = tiers[0].user_id
                        active_approver_id = self.env['purchase.approval.delegation'].get_active_approver(first_approver.id)
                        active_approver = self.env['res.users'].browse(active_approver_id)
                        email_to = active_approver.email_formatted or active_approver.email or ''
                        template.send_mail(order.id, force_send=True, email_values={'email_to': email_to})
                else:
                    order.write({
                        'approval_matrix_id': matrix.id,
                        'approval_state': 'approved'
                    })
                    order._create_audit_log('submit', _("Approval matrix ditemukan tanpa tier langkah. Langsung disetujui."), 'draft', 'approved')
                    order._deduct_department_budget()
            else:
                order.write({
                    'approval_state': 'approved'
                })
                order._create_audit_log('submit', _("Tidak ada matriks approval yang cocok. Langsung disetujui."), 'draft', 'approved')
                order._deduct_department_budget()

    def action_approve_tier(self):
        for order in self:
            if order.approval_state != 'pending_approval' or not order.current_tier_id:
                raise ValidationError(_("Purchase Order ini sedang tidak menunggu persetujuan."))

            # Resolve manager temporary delegation maps for active leave
            original_approver = order.current_tier_id.user_id
            active_approver_id = self.env['purchase.approval.delegation'].get_active_approver(original_approver.id)
            active_approver = self.env['res.users'].browse(active_approver_id)

            is_group_member = False
            if order.current_tier_id.approver_group_id:
                group = order.current_tier_id.approver_group_id
                is_group_member = group in self.env.user.groups_id

            if self.env.user.id != active_approver.id and not is_group_member:
                raise ValidationError(_("Anda tidak berwenang untuk menyetujui langkah ini. Penyetuju aktif adalah %s.") % active_approver.name)

            current_seq = order.current_tier_id.tier_sequence
            next_tiers = order.approval_matrix_id.line_ids.filtered(lambda l: l.tier_sequence > current_seq).sorted('tier_sequence')

            from_state = order.approval_state
            note = _("Disetujui di Tier %s oleh %s") % (current_seq, self.env.user.name)
            if self.env.user.id != original_approver.id:
                note += _(" (Delegasi dari %s)") % original_approver.name

            if next_tiers:
                next_tier = next_tiers[0]
                order.write({
                    'current_tier_id': next_tier.id,
                    'approval_state': 'pending_approval'
                })
                order._create_audit_log('approve', note + _(". Diteruskan ke Tier %s.") % next_tier.tier_sequence, from_state, 'pending_approval')
                
                # Send dispatch notification to next tier active approver
                template = self.env.ref('odoo18_purchase_approval.email_template_purchase_approval_tier', raise_if_not_found=False)
                if template:
                    next_approver = next_tier.user_id
                    active_approver_id = self.env['purchase.approval.delegation'].get_active_approver(next_approver.id)
                    active_approver = self.env['res.users'].browse(active_approver_id)
                    email_to = active_approver.email_formatted or active_approver.email or ''
                    template.send_mail(order.id, force_send=True, email_values={'email_to': email_to})
            else:
                order.write({
                    'current_tier_id': False,
                    'approval_state': 'approved'
                })
                order._create_audit_log('approve', note + _(". Persetujuan selesai sepenuhnya."), from_state, 'approved')
                order._deduct_department_budget()

                # Notify purchaser of approval complete
                template = self.env.ref('odoo18_purchase_approval.email_template_purchase_approved', raise_if_not_found=False)
                if template:
                    template.send_mail(order.id, force_send=True)

    def _deduct_department_budget(self):
        for order in self:
            if order.department_id:
                today = fields.Date.context_today(self)
                budget = self.env['department.budget'].search([
                    ('department_id', '=', order.department_id.id),
                    ('fiscal_year', '=', str(today.year)),
                    ('company_id', '=', order.company_id.id)
                ], limit=1)
                if budget:
                    amount_in_company_currency = order.currency_id._convert(
                        order.amount_total,
                        order.company_id.currency_id,
                        order.company_id,
                        order.date_order or today
                    )
                    spent_amount = budget.spent_amount or 0.0
                    budget.write({
                        'spent_amount': spent_amount + amount_in_company_currency
                    })

    def _restore_department_budget(self):
        for order in self:
            if order.department_id:
                today = fields.Date.context_today(self)
                budget = self.env['department.budget'].search([
                    ('department_id', '=', order.department_id.id),
                    ('fiscal_year', '=', str(today.year)),
                    ('company_id', '=', order.company_id.id)
                ], limit=1)
                if budget:
                    amount_in_company_currency = order.currency_id._convert(
                        order.amount_total,
                        order.company_id.currency_id,
                        order.company_id,
                        order.date_order or today
                    )
                    spent_amount = budget.spent_amount or 0.0
                    budget.write({
                        'spent_amount': max(0.0, spent_amount - amount_in_company_currency)
                    })

    def _create_audit_log(self, action, notes, from_state, to_state):
        for order in self:
            self.env['purchase.approval.audit'].create({
                'purchase_id': order.id,
                'user_id': self.env.user.id,
                'action': action,
                'timestamp': fields.Datetime.now(),
                'notes': notes,
                'from_state': from_state,
                'to_state': to_state
            })
# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class PurchaseApprovalMatrix(models.Model):
    _name = 'purchase.approval.matrix'
    _description = 'Purchase Approval Matrix'
    _order = 'sequence, id'

    name = fields.Char(string='Matrix Name', required=True)
    min_amount = fields.Monetary(string='Minimum Amount', required=True, currency_field='currency_id')
    max_amount = fields.Monetary(string='Maximum Amount', required=True, currency_field='currency_id')
    department_id = fields.Many2one('hr.department', string='Department', required=True)
    sequence = fields.Integer(string='Sequence', default=10)
    line_ids = fields.One2many('purchase.approval.matrix.line', 'matrix_id', string='Approval Tiers', copy=True)

    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', string='Currency', related='company_id.currency_id')

    @api.constrains('min_amount', 'max_amount')
    def _check_amounts(self):
        for record in self:
            if record.min_amount > record.max_amount:
                raise ValidationError(_("Nilai Minimum Amount tidak boleh melebihi Maximum Amount."))



# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class DepartmentBudget(models.Model):
    _name = 'department.budget'
    _description = 'Department Budget'
    _rec_name = 'department_id'

    department_id = fields.Many2one('hr.department', string='Department', required=True)
    fiscal_year = fields.Char(
        string='Fiscal Year',
        size=4,
        required=True,
        default=lambda self: str(fields.Date.context_today(self).year)
    )
    allocated_amount = fields.Monetary(string='Allocated Amount', required=True, currency_field='currency_id')
    spent_amount = fields.Monetary(string='Spent Amount', default=0.0, required=True, currency_field='currency_id')
    remaining_amount = fields.Monetary(
        string='Remaining Amount',
        compute='_compute_remaining_budget',
        store=True,
        currency_field='currency_id'
    )

    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', string='Currency', related='company_id.currency_id')

    @api.depends('allocated_amount', 'spent_amount')
    def _compute_remaining_budget(self):
        for budget in self:
            budget.remaining_amount = budget.allocated_amount - budget.spent_amount

    # Workaround for Odoo 18 limitation: SQL constraints on multi-column unique indexes (department, fiscal year, company)
    # do not consistently trigger user-friendly validation popups in the web client and instead crash with raw DB errors.
    # Enforcing this manually via Python api.constrains guarantees a clean error dialog.
    @api.constrains('department_id', 'fiscal_year', 'company_id')
    def _check_unique_budget(self):
        for rec in self:
            existing = self.search([
                ('department_id', '=', rec.department_id.id),
                ('fiscal_year', '=', rec.fiscal_year),
                ('company_id', '=', rec.company_id.id),
                ('id', '!=', rec.id)
            ], limit=1)
            if existing:
                raise ValidationError(_("Anggaran untuk departemen %s pada tahun %s sudah dibuat.") % (
                    rec.department_id.name, rec.fiscal_year
                ))

    @api.constrains('allocated_amount')
    def _check_allocated_amount(self):
        for rec in self:
            if rec.allocated_amount <= 0:
                raise ValidationError(_("Alokasi anggaran harus lebih besar dari nol."))

    @api.model
    def validate_limit(self, department_id, amount):
        today = fields.Date.context_today(self)
        fiscal_year = str(today.year)
        budget = self.search([
            ('department_id', '=', department_id),
            ('fiscal_year', '=', fiscal_year)
        ], limit=1)
        if not budget:
            # Return False to enforce strict budget compliance when not configured
            return False
        return budget.remaining_amount >= amount

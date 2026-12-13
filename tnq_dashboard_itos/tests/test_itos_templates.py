from odoo.tests import TransactionCase, new_test_user, tagged

TEMPLATES = ('template_itos_delivery_leader', 'template_itos_bu_manager',
             'template_itos_cto_board', 'template_itos_people_skills')


@tagged('post_install', '-at_install')
class TestItosTemplates(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        extra = ',project.group_project_user,hr_timesheet.group_hr_timesheet_user'
        cls.users = {
            level: new_test_user(cls.env, login='itos_%s' % level, groups='tnq_base.group_%s%s' % (level, extra))
            for level in ('leader', 'manager', 'executive')
        }

    def test_templates_render_for_every_level(self):
        for xmlid in TEMPLATES:
            template = self.env.ref('tnq_dashboard_itos.%s' % xmlid)
            self.assertEqual(template.industry, 'it_outsourcing')
            for level, user in self.users.items():
                for item in template.item_ids:
                    if not item.source_id._tnq_user_allowed(user):
                        continue
                    for range_key in ('this_month', 'last_month', 'this_year'):
                        payload = item.with_user(user).get_item_data({'date_range': range_key})
                        self.assertNotEqual(payload['type'], 'error',
                                            '%s / %s / %s: %s' % (xmlid, level, item.source_id.code, payload))

    def test_create_from_template_respects_rights(self):
        template = self.env.ref('tnq_dashboard_itos.template_itos_cto_board')
        exec_copy = self.env['tnq.dashboard'].browse(
            template.with_user(self.users['executive']).action_create_from_template())
        self.assertEqual(len(exec_copy.item_ids), len(template.item_ids))
        lead_copy = self.env['tnq.dashboard'].browse(
            template.with_user(self.users['leader']).action_create_from_template())
        self.assertLess(len(lead_copy.item_ids), len(template.item_ids),
                        "executive-only gadgets (top/bottom performers, engagement mix) are skipped for a leader")
        gallery = self.env['tnq.dashboard'].with_user(self.users['manager']).get_templates()
        itos = next(g for g in gallery if g['industry'] == 'it_outsourcing')
        self.assertEqual(len(itos['templates']), 4)

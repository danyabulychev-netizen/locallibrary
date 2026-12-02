import datetime
from django.test import TestCase
from django.utils import timezone
from catalog.forms import RenewBookForm

class RenewBookFormTest(TestCase):
    def test_form_field_metadata(self):
        form = RenewBookForm()
        field = form.fields['renewal_date']
        self.assertIn(field.label, (None, 'renewal date'))
        self.assertEqual(field.help_text, 'Enter a date between now and 4 weeks (default 3).')

    def test_form_date_validation(self):
        today = datetime.date.today()
        invalid_dates = [
            today - datetime.timedelta(days=1),
            today + datetime.timedelta(weeks=4, days=1),
        ]
        valid_dates = [
            today,
            timezone.localtime() + datetime.timedelta(weeks=4),
        ]

        for date in invalid_dates:
            self.assertFalse(RenewBookForm(data={'renewal_date': date}).is_valid())

        for date in valid_dates:
            self.assertTrue(RenewBookForm(data={'renewal_date': date}).is_valid())

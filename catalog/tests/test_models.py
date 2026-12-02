from django.test import TestCase
from catalog.models import Author

class AuthorModelTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = Author.objects.create(first_name='Big', last_name='Bob')

    def test_labels_and_max_length(self):
        labels = {
            'first_name': 'first name',
            'last_name': 'last name',
            'date_of_birth': 'date of birth',
            'date_of_death': 'Died',
        }
        for field, expected_label in labels.items():
            self.assertEqual(self.author._meta.get_field(field).verbose_name, expected_label)

        self.assertEqual(self.author._meta.get_field('first_name').max_length, 100)
        self.assertEqual(self.author._meta.get_field('last_name').max_length, 100)

    def test_str_and_absolute_url(self):
        self.assertEqual(str(self.author), 'Bob, Big')
        self.assertEqual(self.author.get_absolute_url(), '/catalog/author/1')

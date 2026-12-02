import datetime
import uuid
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User, Permission
from catalog.models import Author, Book, BookInstance, Genre


class BaseViewTest(TestCase):
    def create_users(self, permission_name=None):
        self.user1 = User.objects.create_user(username='testuser1', password='password123')
        self.user2 = User.objects.create_user(username='testuser2', password='password123')
        if permission_name:
            perm = Permission.objects.get(name=permission_name)
            self.user2.user_permissions.add(perm)


class AuthorListViewTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        for i in range(13):
            Author.objects.create(first_name=f'Christian {i}', last_name=f'Surname {i}')

    def test_url_and_template(self):
        self.assertEqual(self.client.get('/catalog/authors/').status_code, 200)
        response = self.client.get(reverse('authors'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'catalog/author_list.html')

    def test_pagination(self):
        response_p1 = self.client.get(reverse('authors'))
        self.assertTrue(response_p1.context['is_paginated'])
        self.assertEqual(len(response_p1.context['author_list']), 10)

        response_p2 = self.client.get(reverse('authors') + '?page=2')
        self.assertEqual(len(response_p2.context['author_list']), 3)


class LoanedBooksUserViewTest(BaseViewTest):
    def setUp(self):
        self.create_users()
        author = Author.objects.create(first_name='John', last_name='Smith')
        genre = Genre.objects.create(name='Fantasy')
        book = Book.objects.create(title='Book Title', summary='Summary', isbn='1234567', author=author)
        book.genre.add(genre)

        for i in range(10):
            BookInstance.objects.create(
                book=book,
                imprint='Imprint',
                due_back=datetime.date.today() + datetime.timedelta(days=i),
                borrower=self.user1 if i % 2 else self.user2,
                status='o' if i < 6 else 'm',
            )

    def test_access_and_filtered_list(self):
        response = self.client.get(reverse('my-borrowed'))
        self.assertRedirects(response, '/accounts/login/?next=/catalog/mybooks/')

        self.client.login(username='testuser1', password='password123')
        response = self.client.get(reverse('my-borrowed'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'catalog/bookinstance_list_borrowed_user.html')
        self.assertEqual(len(response.context['bookinstance_list']), 3)


class RenewBookViewTest(BaseViewTest):
    def setUp(self):
        self.create_users(permission_name='Set book as returned')
        author = Author.objects.create(first_name='John', last_name='Smith')
        book = Book.objects.create(title='Book Title', summary='Summary', isbn='1234567', author=author)
        self.instance = BookInstance.objects.create(
            book=book,
            imprint='Imprint',
            due_back=datetime.date.today() + datetime.timedelta(days=5),
            borrower=self.user1,
            status='o',
        )
        self.url = reverse('renew-book-librarian', kwargs={'pk': self.instance.pk})

    def test_permissions_and_404(self):
        self.assertRedirects(self.client.get(self.url), f'/accounts/login/?next={self.url}')

        self.client.login(username='testuser1', password='password123')
        self.assertEqual(self.client.get(self.url).status_code, 403)

        self.client.login(username='testuser2', password='password123')
        self.assertEqual(self.client.get(reverse('renew-book-librarian', kwargs={'pk': uuid.uuid4()})).status_code, 404)

    def test_renewal_form_submission(self):
        self.client.login(username='testuser2', password='password123')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['form'].initial['renewal_date'], datetime.date.today() + datetime.timedelta(weeks=3))

        past_date = datetime.date.today() - datetime.timedelta(weeks=1)
        self.assertFormError(self.client.post(self.url, {'renewal_date': past_date}).context['form'], 'renewal_date', 'Invalid date - renewal in past')

        future_date = datetime.date.today() + datetime.timedelta(weeks=5)
        self.assertFormError(self.client.post(self.url, {'renewal_date': future_date}).context['form'], 'renewal_date', 'Invalid date - renewal more than 4 weeks ahead')

        valid_date = datetime.date.today() + datetime.timedelta(weeks=2)
        self.assertRedirects(self.client.post(self.url, {'renewal_date': valid_date}), reverse('all-borrowed'))


class AuthorCreateViewTest(BaseViewTest):
    def setUp(self):
        self.create_users(permission_name='Can add author')
        self.url = reverse('author-create')

    def test_permissions_and_create(self):
        self.assertRedirects(self.client.get(self.url), '/accounts/login/?next=/catalog/author/create/')

        self.client.login(username='testuser1', password='password123')
        self.assertEqual(self.client.get(self.url).status_code, 403)

        self.client.login(username='testuser2', password='password123')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['form'].initial['date_of_death'], '11/11/2023')

        post_data = {'first_name': 'Christian', 'last_name': 'Surname', 'date_of_birth': '2000-11-08', 'date_of_death': '2023-11-11'}
        self.assertRedirects(self.client.post(self.url, post_data), reverse('author-detail', kwargs={'pk': 1}))

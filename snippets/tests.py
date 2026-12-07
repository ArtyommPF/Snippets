from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from snippets.models import Snippet


class SnippetsAPITests(APITestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username='alice', password='password123')
        self.user2 = User.objects.create_user(username='bob', password='password123')
        self.snippet = Snippet.objects.create(
            title='Hello',
            code='print("hello world")',
            language='python',
            owner=self.user1,
        )

    def test_api_root(self):
        response = self.client.get(reverse('api-root'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('snippets', response.data)
        self.assertIn('users', response.data)

    def test_list_snippets_unauthenticated(self):
        response = self.client.get(reverse('snippet-list'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_create_snippet_requires_auth(self):
        response = self.client.post(
            reverse('snippet-list'),
            {'code': 'x = 1', 'language': 'python'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_and_highlight_snippet(self):
        self.client.force_authenticate(user=self.user1)
        response = self.client.post(
            reverse('snippet-list'),
            {'title': 'Test', 'code': 'x = 42', 'language': 'python'},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        snippet_id = response.data['id']

        highlight_response = self.client.get(
            reverse('snippet-highlight', kwargs={'pk': snippet_id})
        )
        self.assertEqual(highlight_response.status_code, status.HTTP_200_OK)
        self.assertIn('<!DOCTYPE html', highlight_response.content.decode('utf-8'))

    def test_only_owner_can_edit_or_delete(self):
        url = reverse('snippet-detail', kwargs={'pk': self.snippet.pk})
        self.client.force_authenticate(user=self.user2)
        response = self.client.patch(url, {'title': 'Hacked'})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.user1)
        response = self.client.patch(url, {'title': 'Updated'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Updated')

    def test_list_users(self):
        response = self.client.get(reverse('user-list'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from careers.forms import CareerApplicationForm
from accounts.models import CompanyReview

class Phase23Tests(TestCase):
    def test_privacy_pages(self):
        for path in ('/privacy/', '/cookies/'):
            self.assertContains(self.client.get(path), 'Reject Optional')
    def test_private_cv_anonymous(self):
        self.assertEqual(self.client.get('/career/private-cv/1/').status_code, 403)
    def test_legacy_cv_blocked(self):
        self.assertEqual(self.client.get('/media/career_cvs/test.pdf').status_code, 404)
    def test_invalid_cv(self):
        form = CareerApplicationForm(data={'name':'Test','email':'test@example.com','phone':'123','address':'Test'}, files={'cv':SimpleUploadedFile('fake.pdf', b'not a pdf')})
        self.assertFalse(form.is_valid())
        self.assertIn('cv', form.errors)
    def test_review_ownership(self):
        User = get_user_model()
        a = User.objects.create_user('customer_a')
        b = User.objects.create_user('customer_b')
        review = CompanyReview.objects.create(user=a, rating=4)
        self.client.force_login(b)
        self.assertEqual(self.client.post(f'/account/review/{review.pk}/delete/').status_code, 404)
        self.assertTrue(CompanyReview.objects.filter(pk=review.pk).exists())
    def test_rate_limit(self):
        cache.clear()
        try:
            for i in range(9):
                response = self.client.post('/contact/', {})
            self.assertEqual(response.status_code, 429)
        finally:
            cache.clear()

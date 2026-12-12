import json
from unittest.mock import Mock, patch
from decimal import Decimal

from django.test import TestCase, override_settings
from django.urls import reverse
from requests import HTTPError

from .models import Course, FeePayment, Student, StudentFee

from datetime import date


class AdministratorLoginTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.admin = User.objects.create_user(
            username='dashboard-admin',
            password='Test-Password-123',
            is_staff=True,
            is_superuser=True,
        )

    def test_login_status_logout_flow(self):
        status = self.client.get(reverse('auth-status'))
        self.assertFalse(status.json()['authenticated'])

        response = self.client.post(
            reverse('auth-login'),
            data=json.dumps({
                'username': 'dashboard-admin',
                'password': 'Test-Password-123',
            }),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['authenticated'])

        status = self.client.get(reverse('auth-status'))
        self.assertTrue(status.json()['authenticated'])

        response = self.client.post(reverse('auth-logout'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['authenticated'])

    def test_invalid_credentials_are_rejected(self):
        response = self.client.post(
            reverse('auth-login'),
            data=json.dumps({
                'username': 'dashboard-admin',
                'password': 'wrong-password',
            }),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 401)


class DashboardTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.admin = User.objects.create_user(
            username='dashboard-test-admin',
            password='Test-Password-123',
            is_staff=True,
            is_superuser=True,
        )
        self.client.force_login(self.admin)

    def test_dashboard_renders_totals(self):
        student = Student.objects.create(
            registration_number='TEST-DASH-001',
            first_name='Dashboard',
            last_name='Student',
            email='dashboard-student@example.com',
            phone_number='0000000000',
            course='Testing',
            year_of_study=1,
        )
        Course.objects.create(
            course_code='TEST',
            course_name='Testing',
            department='Computer Science',
        )
        StudentFee.objects.create(
            student=student,
            academic_year='2026/2027',
            semester='Semester 1',
            amount_due='1000.00',
            due_date=date(2026, 12, 31),
            is_paid=True,
        )
        FeePayment.objects.create(
            student=student,
            amount='400.00',
            status='SUCCESS',
        )

        response = self.client.get(reverse('student-dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'students/dashboard.html')
        self.assertEqual(response.context['total_students'], 1)
        self.assertEqual(response.context['total_courses'], 1)
        self.assertEqual(response.context['total_fees_paid'], 1000)
        self.assertEqual(response.context['total_paid'], 400)
        self.assertEqual(response.context['outstanding_fees'], 600)


class StudentBrowserCrudTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.admin = User.objects.create_user(
            username='browser-test-admin',
            password='Test-Password-123',
            is_staff=True,
            is_superuser=True,
        )
        self.client.force_login(self.admin)

    def test_create_read_update_delete_student_from_browser(self):
        registration_data = {
            'registration_number': 'TEST-CRUD-001',
            'first_name': 'Taylor',
            'last_name': 'Example',
            'email': 'taylor-example@example.com',
            'phone_number': '0000000000',
            'course': 'Testing',
            'year_of_study': '1',
        }

        response = self.client.post(
            reverse('student-register'),
            registration_data,
        )
        self.assertRedirects(response, reverse('student-list-page'))

        student = Student.objects.get(
            registration_number=registration_data['registration_number'],
        )
        response = self.client.get(reverse('student-list-page'))
        self.assertContains(response, student.registration_number)
        self.assertContains(response, student.email)

        updated_data = {
            **registration_data,
            'first_name': 'Updated',
            'phone_number': '1111111111',
        }
        edit_url = reverse('student-edit', kwargs={'pk': student.pk})
        response = self.client.post(edit_url, updated_data)
        self.assertRedirects(response, reverse('student-list-page'))

        student.refresh_from_db()
        self.assertEqual(student.first_name, 'Updated')
        self.assertEqual(student.phone_number, '1111111111')

        delete_url = reverse('student-delete', kwargs={'pk': student.pk})
        response = self.client.get(delete_url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Student.objects.filter(pk=student.pk).exists())

        response = self.client.post(delete_url)
        self.assertRedirects(response, reverse('student-list-page'))
        self.assertFalse(Student.objects.filter(pk=student.pk).exists())


class StudentApiCrudTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.admin = User.objects.create_user(
            username='api-test-admin',
            password='Test-Password-123',
            is_staff=True,
            is_superuser=True,
        )
        self.client.force_login(self.admin)

    def test_fee_api_uses_trailing_slash_route(self):
        response = self.client.get(reverse('fee-api'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_list_renders_in_browser(self):
        response = self.client.get(
            reverse('students-api'),
            HTTP_ACCEPT='text/html',
        )

        self.assertEqual(response.status_code, 200)

    def test_create_read_update_delete_student_through_api(self):
        registration_data = {
            'registration_number': 'TEST-API-001',
            'first_name': 'Alex',
            'last_name': 'Example',
            'email': 'alex-example@example.com',
            'phone_number': '0000000000',
            'course': 'Testing',
            'year_of_study': 1,
        }

        response = self.client.post(
            reverse('students-api'),
            data=json.dumps(registration_data),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 201)
        student_id = response.json()['id']
        detail_url = reverse('student-detail', kwargs={'pk': student_id})

        response = self.client.get(reverse('students-api'))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            any(student['id'] == student_id for student in response.json()),
        )

        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['first_name'], 'Alex')

        response = self.client.patch(
            detail_url,
            data=json.dumps({'first_name': 'Updated'}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['first_name'], 'Updated')

        response = self.client.delete(detail_url)
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Student.objects.filter(pk=student_id).exists())


@override_settings(DARAJA_CALLBACK_TOKEN='test-callback-secret')
class MpesaInitiationTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.admin = User.objects.create_user(
            username='mpesa-test-admin',
            password='Test-Password-123',
            is_staff=True,
            is_superuser=True,
        )
        self.client.force_login(self.admin)
        self.student = Student.objects.create(
            registration_number='TEST-MPESA-001',
            first_name='Mpesa',
            last_name='Student',
            email='mpesa-student@example.com',
            phone_number='254700000000',
            course='Testing',
            year_of_study=1,
        )
        self.fee = StudentFee.objects.create(
            student=self.student,
            academic_year='2026/2027',
            semester='Semester 1',
            amount_due='1000.00',
            due_date=date(2026, 12, 31),
        )

    @override_settings(
        DARAJA_CALLBACK_URL='https://callback.example/students/mpesa/callback/',
    )
    @patch('students.views.initiate_stk_push')
    def test_postman_style_json_initiates_payment(self, mock_initiate):
        mock_initiate.return_value = {
            'CheckoutRequestID': 'checkout-test-123',
            'MerchantRequestID': 'merchant-test-123',
        }

        response = self.client.post(
            reverse('initiate-payment', kwargs={'fee_id': self.fee.pk}),
            data=json.dumps({'phone_number': '254711111111'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['CheckoutRequestID'], 'checkout-test-123')
        mock_initiate.assert_called_once()
        self.assertEqual(
            mock_initiate.call_args.kwargs['callback_url'],
            'https://callback.example/students/mpesa/callback/'
            '?token=test-callback-secret',
        )

        self.fee.refresh_from_db()
        self.assertEqual(self.fee.checkout_request_id, 'checkout-test-123')
        self.assertEqual(self.fee.phone_number, '254711111111')
        payment = FeePayment.objects.get(
            checkout_request_id='checkout-test-123',
        )
        self.assertEqual(payment.student, self.student)
        self.assertEqual(payment.student_fee, self.fee)
        self.assertEqual(payment.amount, Decimal('1000.00'))
        self.assertEqual(payment.phone_number, '254711111111')
        self.assertEqual(payment.status, 'PENDING')

    @override_settings(
        DARAJA_CALLBACK_URL='https://callback.example/students/mpesa/callback/',
    )
    @patch('students.views.initiate_stk_push')
    def test_partial_payment_amount_is_used_for_stk_push(self, mock_initiate):
        mock_initiate.return_value = {
            'CheckoutRequestID': 'checkout-partial-123',
            'MerchantRequestID': 'merchant-partial-123',
        }

        response = self.client.post(
            reverse('initiate-payment', kwargs={'fee_id': self.fee.pk}),
            data=json.dumps({
                'phone_number': '254711111111',
                'amount': '250.00',
            }),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            mock_initiate.call_args.kwargs['amount'],
            Decimal('250.00'),
        )
        payment = FeePayment.objects.get(
            checkout_request_id='checkout-partial-123',
        )
        self.assertEqual(payment.amount, Decimal('250.00'))

    @override_settings(
        DARAJA_CALLBACK_URL='https://callback.example/students/mpesa/callback/',
    )
    @patch('students.views.initiate_stk_push')
    def test_pending_payment_prevents_duplicate_stk_push(self, mock_initiate):
        FeePayment.objects.create(
            student=self.student,
            student_fee=self.fee,
            amount='1000.00',
            phone_number='254711111111',
            checkout_request_id='checkout-existing-pending',
            status='PENDING',
        )

        response = self.client.post(
            reverse('initiate-payment', kwargs={'fee_id': self.fee.pk}),
            data=json.dumps({
                'phone_number': '254711111111',
                'amount': '1000.00',
            }),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 409)
        self.assertIn('already pending', response.json()['error'])
        mock_initiate.assert_not_called()

    @override_settings(
        DARAJA_CALLBACK_URL=None,
        DARAJA_CALLBACK_TOKEN='test-callback-secret',
    )
    @patch('students.views.initiate_stk_push')
    def test_missing_callback_url_returns_configuration_error(self, mock_initiate):
        response = self.client.post(
            reverse('initiate-payment', kwargs={'fee_id': self.fee.pk}),
            data=json.dumps({'phone_number': '254711111111'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 503)
        self.assertIn('DARAJA_CALLBACK_URL', response.json()['error'])
        mock_initiate.assert_not_called()

    @override_settings(
        DARAJA_CALLBACK_URL='https://callback.example/students/mpesa/callback/',
    )
    @patch('students.views.initiate_stk_push')
    def test_daraja_http_error_is_returned_for_debugging(self, mock_initiate):
        provider_response = Mock()
        provider_response.status_code = 401
        provider_response.json.return_value = {
            'errorCode': 'InvalidAuthentication',
            'errorMessage': 'Invalid credentials',
        }
        mock_initiate.side_effect = HTTPError(response=provider_response)

        response = self.client.post(
            reverse('initiate-payment', kwargs={'fee_id': self.fee.pk}),
            data=json.dumps({'phone_number': '254711111111'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()['provider_status'], 401)
        self.assertEqual(
            response.json()['provider_error']['errorCode'],
            'InvalidAuthentication',
        )

    def test_callback_records_successful_payment(self):
        self.fee.checkout_request_id = 'checkout-test-456'
        self.fee.phone_number = '254711111111'
        self.fee.save(update_fields=['checkout_request_id'])
        payment = FeePayment.objects.create(
            student=self.student,
            student_fee=self.fee,
            amount=self.fee.amount_due,
            phone_number='254711111111',
            checkout_request_id='checkout-test-456',
        )

        callback = {
            'Body': {
                'stkCallback': {
                    'CheckoutRequestID': 'checkout-test-456',
                    'ResultCode': 0,
                    'CallbackMetadata': {
                        'Item': [
                            {'Name': 'MpesaReceiptNumber', 'Value': 'QWE123456'},
                            {'Name': 'Amount', 'Value': 1000},
                            {'Name': 'PhoneNumber', 'Value': 254700000000},
                        ],
                    },
                },
            },
        }

        response = self.client.post(
            f"{reverse('mpesa-callback')}?token=test-callback-secret",
            data=json.dumps(callback),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.fee.refresh_from_db()
        self.assertTrue(self.fee.is_paid)
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'SUCCESS')
        self.assertEqual(payment.amount, Decimal('1000.00'))
        self.assertEqual(payment.transaction_code, 'QWE123456')
        self.assertEqual(
            FeePayment.objects.filter(checkout_request_id='checkout-test-456').count(),
            1,
        )

    def test_callback_rejects_amount_mismatch(self):
        payment = FeePayment.objects.create(
            student=self.student,
            student_fee=self.fee,
            amount='500.00',
            phone_number='254711111111',
            checkout_request_id='checkout-mismatch',
        )
        callback = {
            'Body': {
                'stkCallback': {
                    'CheckoutRequestID': 'checkout-mismatch',
                    'ResultCode': 0,
                    'CallbackMetadata': {
                        'Item': [
                            {'Name': 'MpesaReceiptNumber', 'Value': 'MISMATCH123'},
                            {'Name': 'Amount', 'Value': 1000},
                            {'Name': 'PhoneNumber', 'Value': 254700000000},
                        ],
                    },
                },
            },
        }

        response = self.client.post(
            f"{reverse('mpesa-callback')}?token=test-callback-secret",
            data=json.dumps(callback),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'PENDING')

    def test_duplicate_success_callback_is_idempotent(self):
        payment = FeePayment.objects.create(
            student=self.student,
            student_fee=self.fee,
            amount='1000.00',
            phone_number='254711111111',
            checkout_request_id='checkout-idempotent',
            transaction_code='DUPLICATE123',
            status='SUCCESS',
        )
        callback = {
            'Body': {
                'stkCallback': {
                    'CheckoutRequestID': 'checkout-idempotent',
                    'ResultCode': 0,
                    'CallbackMetadata': {
                        'Item': [
                            {'Name': 'MpesaReceiptNumber', 'Value': 'DUPLICATE123'},
                            {'Name': 'Amount', 'Value': 1000},
                            {'Name': 'PhoneNumber', 'Value': 254700000000},
                        ],
                    },
                },
            },
        }

        response = self.client.post(
            f"{reverse('mpesa-callback')}?token=test-callback-secret",
            data=json.dumps(callback),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['ResultDesc'], 'Already processed')
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'SUCCESS')

    def test_payment_status_returns_confirmation_details(self):
        payment = FeePayment.objects.create(
            student=self.student,
            student_fee=self.fee,
            amount='1000.00',
            phone_number='254711111111',
            checkout_request_id='checkout-confirmation-123',
            transaction_code='QWE987654',
            status='SUCCESS',
        )

        response = self.client.get(
            reverse(
                'payment-status',
                kwargs={'checkout_request_id': 'checkout-confirmation-123'},
            ),
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'SUCCESS')
        self.assertEqual(data['amount'], '1000.00')
        self.assertEqual(data['transaction_code'], 'QWE987654')
        self.assertEqual(data['phone_number'], '254711111111')
        self.assertEqual(data['outstanding_balance'], '0.00')

    def test_callback_marks_existing_payment_failed(self):
        payment = FeePayment.objects.create(
            student=self.student,
            student_fee=self.fee,
            amount=self.fee.amount_due,
            phone_number='254711111111',
            checkout_request_id='checkout-test-failed',
        )
        callback = {
            'Body': {
                'stkCallback': {
                    'CheckoutRequestID': 'checkout-test-failed',
                    'ResultCode': 1032,
                    'ResultDesc': 'Request cancelled by user',
                },
            },
        }

        response = self.client.post(
            f"{reverse('mpesa-callback')}?token=test-callback-secret",
            data=json.dumps(callback),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'FAILED')
        self.assertEqual(
            FeePayment.objects.filter(checkout_request_id='checkout-test-failed').count(),
            1,
        )

    def test_callback_rejects_missing_authorization_token(self):
        response = self.client.post(
            reverse('mpesa-callback'),
            data=json.dumps({}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 403)

    @override_settings(
        NGROK_HOST='foothill-creamed-washable.ngrok-free.dev',
        ALLOWED_HOSTS=['foothill-creamed-washable.ngrok-free.dev'],
    )
    def test_ngrok_host_exposes_only_callback_route(self):
        host = 'foothill-creamed-washable.ngrok-free.dev'

        response = self.client.get('/', HTTP_HOST=host)

        self.assertEqual(response.status_code, 404)

        response = self.client.get(
            reverse('mpesa-callback'),
            HTTP_HOST=host,
        )
        self.assertEqual(response.status_code, 405)


class StudentDeleteViewTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.admin = User.objects.create_user(
            username='delete-test-admin',
            password='Test-Password-123',
            is_staff=True,
            is_superuser=True,
        )
        self.client.force_login(self.admin)
        self.student = Student.objects.create(
            registration_number='TEST-DELETE-001',
            first_name='Delete',
            last_name='Test',
            email='delete-test@example.com',
            phone_number='0000000000',
            course='Testing',
            year_of_study=1,
        )
        self.delete_url = reverse(
            'student-delete',
            kwargs={'pk': self.student.pk},
        )

    def test_confirmation_page_does_not_delete_student(self):
        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'students/student_confirm_delete.html')
        self.assertTrue(Student.objects.filter(pk=self.student.pk).exists())

    def test_post_deletes_student_and_redirects_to_list(self):
        response = self.client.post(self.delete_url)

        self.assertRedirects(response, reverse('student-list-page'))
        self.assertFalse(Student.objects.filter(pk=self.student.pk).exists())

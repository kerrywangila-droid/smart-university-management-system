from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.conf import settings
from django.contrib.auth.decorators import login_required, user_passes_test
from rest_framework.permissions import IsAdminUser
from .models import StudentFee, FeePayment
from .mpesa import initiate_stk_push
import logging
import json
import requests
import secrets
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from decimal import Decimal

from django.shortcuts import get_object_or_404, redirect, render
from rest_framework import generics
from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.db import IntegrityError, transaction
from urllib.parse import urlencode

from .forms import StudentForm
from .models import Student, Course
from .serializers import StudentSerializer


logger = logging.getLogger(__name__)


class StudentListCreateView(generics.ListCreateAPIView):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    permission_classes = [IsAdminUser]


class StudentDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    permission_classes = [IsAdminUser]


@user_passes_test(lambda user: user.is_staff)
def home(request):
    return redirect('student-dashboard')


@user_passes_test(lambda user: user.is_staff)
def student_list(request):
    students = Student.objects.all()
    return render(request, 'students/student_list.html', {'students': students})


@user_passes_test(lambda user: user.is_staff)
def student_register(request):
    form = StudentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('student-list-page')
    return render(request, 'students/student_form.html', {'form': form})


@user_passes_test(lambda user: user.is_staff)
def student_edit(request, pk):
    student = get_object_or_404(Student, pk=pk)
    form = StudentForm(request.POST or None, instance=student)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('student-list-page')
    return render(
        request,
        'students/student_edit.html',
        {'form': form, 'student': student},
    )
@user_passes_test(lambda user: user.is_staff)
def student_delete(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        student.delete()
        return redirect('student-list-page')
    return render(request, 'students/student_confirm_delete.html', {'student': student})
from django.db.models import Q
from .models import Student

@user_passes_test(lambda user: user.is_staff)
def search_students(request):
    query = request.GET.get('q', '')
    if query:
        students = Student.objects.filter(
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(registration_number__icontains=query) |
            Q(email__icontains=query) |
            Q(phone_number__icontains=query) |
            Q(course__icontains=query)
        )
    else:
        students = Student.objects.all()
    return render(request, 'search.html', {'students': students, 'query': query})
@user_passes_test(lambda user: user.is_staff)
def dashboard(request):
    total_students = Student.objects.count()
    total_courses = Course.objects.count()

    total_fees_due = StudentFee.objects.aggregate(
        total_due=Coalesce(Sum('amount_due'), Decimal('0.00'))
    )['total_due']

    total_fees_paid = StudentFee.objects.filter(is_paid=True).aggregate(
        total_paid=Coalesce(Sum('amount_due'), Decimal('0.00'))
    )['total_paid']
    total_fees =StudentFee.objects.aggregate(
        total_fees=Coalesce(Sum('amount_due'), Decimal('0.00'))
    )['total_fees']

    total_paid = FeePayment.objects.filter(status='SUCCESS').aggregate(
        total_paid=Coalesce(Sum('amount'), Decimal('0.00'))
    )['total_paid']
    outstanding_fees = max(total_fees_due - total_paid, 0)

    context = {
        'total_students': total_students,
        'total_courses': total_courses,
        'total_fees_due': total_fees_due,
        'total_fees_paid': total_fees_paid,
        'total_fees': total_fees,
        'total_paid': total_paid,
        'outstanding_fees': outstanding_fees,
    }
    return render(request, 'students/dashboard.html', context)


@user_passes_test(lambda user: user.is_staff)
def dashboard_api(request):
    total_students = Student.objects.count()
    total_fees_due = StudentFee.objects.aggregate(
        total_due=Coalesce(Sum('amount_due'), Decimal('0.00'))
    )['total_due']
    total_paid = FeePayment.objects.filter(status='SUCCESS').aggregate(
        total_paid=Coalesce(Sum('amount'), Decimal('0.00'))
    )['total_paid']

    recent_payments = FeePayment.objects.select_related(
        'student'
    ).order_by('-created_at')[:5]

    return JsonResponse({
        'total_students': total_students,
        'total_paid': str(total_paid),
        'outstanding_fees': str(max(total_fees_due - total_paid, 0)),
        'recent_payments': [
            {
                'id': payment.id,
                'student_name': str(payment.student),
                'amount': str(payment.amount),
                'status': payment.status,
                'created_at': payment.created_at.isoformat(),
            }
            for payment in recent_payments
        ],
    })


@user_passes_test(lambda user: user.is_staff)
def fee_management(request):
    fees = StudentFee.objects.select_related('student').all()
    for fee in fees:
        fee.total_paid = FeePayment.objects.filter(student=fee.student, status='SUCCESS').aggregate(
            total_paid=Coalesce(Sum('amount'), Decimal('0.00'))
        )['total_paid']
    for fee in fees:
        fee.balance = fee.amount_due - fee.total_paid
    context = {
        'fees': fees,
    }
    return render(request, 'students/fee_management.html', context)


@user_passes_test(lambda user: user.is_staff)
def initiate_payment(request, fee_id):
    if request.method != "POST":
        return JsonResponse(
            {"error": "POST request required"},
            status=405,
        )

    try:
        if request.content_type == "application/json":
            data = json.loads(request.body or b"{}")
        else:
            data = request.POST
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"error": "Invalid JSON request body"},
            status=400,
        )

    required_settings = (
        "DARAJA_CONSUMER_KEY",
        "DARAJA_CONSUMER_SECRET",
        "DARAJA_SHORTCODE",
        "DARAJA_PASSKEY",
    )
    missing_settings = [
        setting_name
        for setting_name in required_settings
        if not getattr(settings, setting_name, None)
    ]
    if missing_settings:
        return JsonResponse(
            {
                "error": "Missing M-PESA configuration",
                "missing_settings": missing_settings,
            },
            status=503,
        )

    callback_url = getattr(settings, "DARAJA_CALLBACK_URL", None)
    callback_token = getattr(settings, "DARAJA_CALLBACK_TOKEN", None)
    if not callback_url or not callback_token:
        return JsonResponse(
            {
                "error": (
                    "DARAJA_CALLBACK_URL and DARAJA_CALLBACK_TOKEN must be "
                    "configured for a public M-PESA callback"
                ),
            },
            status=503,
        )
    callback_url = (
        f"{callback_url}?{urlencode({'token': callback_token})}"
    )

    try:
        with transaction.atomic():
            fee = StudentFee.objects.select_related("student").select_for_update().get(pk=fee_id)
            if fee.is_paid:
                return JsonResponse(
                    {"error": "This fee record is already paid"},
                    status=400,
                )

            phone_number = data.get("phone_number") or fee.student.phone_number
            phone_number = str(phone_number).strip().replace("+", "")
            if phone_number.startswith("0"):
                phone_number = "254" + phone_number[1:]
            if not phone_number.isdigit() or len(phone_number) != 12:
                return JsonResponse(
                    {"error": "phone_number must be a valid 12-digit Kenyan number"},
                    status=400,
                )

            existing_pending = FeePayment.objects.filter(
                student_fee=fee,
                status="PENDING",
            ).exists()
            if existing_pending:
                return JsonResponse(
                    {"error": "A payment is already pending for this fee record"},
                    status=409,
                )

            total_paid = FeePayment.objects.filter(
                student_fee=fee,
                status="SUCCESS",
            ).aggregate(total=Coalesce(Sum("amount"), Decimal("0.00")))["total"]
            balance = fee.amount_due - total_paid
            try:
                amount = Decimal(str(
                    data.get("amount")
                    if data.get("amount") not in (None, "")
                    else balance
                ))
            except (ValueError, ArithmeticError):
                return JsonResponse(
                    {"error": "Payment amount must be a valid number"},
                    status=400,
                )
            if amount <= 0:
                return JsonResponse(
                    {"error": "Payment amount must be greater than zero"},
                    status=400,
                )
            if amount > balance:
                return JsonResponse(
                    {"error": f"Payment amount cannot exceed the outstanding balance of {balance}"},
                    status=400,
                )

            response = initiate_stk_push(
                phone_number=phone_number,
                amount=amount,
                account_reference=str(fee.pk),
                callback_url=callback_url,
            )

            checkout_request_id = response.get("CheckoutRequestID")
            if not checkout_request_id:
                return JsonResponse(
                    {
                        "error": "M-PESA did not return a CheckoutRequestID",
                        "response": response,
                    },
                    status=502,
                )

            fee.phone_number = phone_number
            fee.checkout_request_id = checkout_request_id
            fee.merchant_request_id = response.get("MerchantRequestID", "")
            fee.save(
                update_fields=[
                    "phone_number",
                    "checkout_request_id",
                    "merchant_request_id",
                ]
            )
            FeePayment.objects.create(
                student=fee.student,
                student_fee=fee,
                amount=amount,
                phone_number=phone_number,
                checkout_request_id=checkout_request_id,
                payment_method="MPESA",
                status="PENDING",
            )
    except StudentFee.DoesNotExist:
        return JsonResponse(
            {"error": "Fee record not found"},
            status=404,
        )
    except requests.HTTPError as error:
        provider_error = {}
        if error.response is not None:
            try:
                body = error.response.json()
            except ValueError:
                body = {}
            if isinstance(body, dict):
                provider_error = {
                    key: body[key]
                    for key in (
                        "errorCode",
                        "errorMessage",
                        "ResponseCode",
                        "ResponseDescription",
                    )
                    if key in body
                }

        logger.warning(
            "M-PESA rejected the STK push with HTTP %s: %s",
            error.response.status_code if error.response is not None else None,
            provider_error,
        )
        response_data = {"error": "M-PESA rejected the STK push"}
        if error.response is not None:
            response_data["provider_status"] = error.response.status_code
        if provider_error:
            response_data["provider_error"] = provider_error
        return JsonResponse(response_data, status=502)
    except requests.RequestException:
        logger.exception("Could not complete the M-PESA STK push request")
        return JsonResponse(
            {"error": "Could not connect to M-PESA Daraja"},
            status=502,
        )

    return JsonResponse(response)


@user_passes_test(lambda user: user.is_staff)
def payment_status(request, checkout_request_id):
    payment = get_object_or_404(
        FeePayment.objects.select_related("student", "student_fee"),
        checkout_request_id=checkout_request_id,
    )
    balance = None
    if payment.student_fee:
        total_paid = FeePayment.objects.filter(
            student_fee=payment.student_fee,
            status="SUCCESS",
        ).aggregate(
            total=Coalesce(Sum("amount"), Decimal("0.00")),
        )["total"]
        balance = max(payment.student_fee.amount_due - total_paid, Decimal("0.00"))

    return JsonResponse({
        "id": payment.id,
        "status": payment.status,
        "amount": str(payment.amount),
        "phone_number": payment.phone_number,
        "transaction_code": payment.transaction_code,
        "fee_id": payment.student_fee_id,
        "student_name": str(payment.student),
        "outstanding_balance": str(balance) if balance is not None else None,
        "created_at": payment.created_at.isoformat(),
    })


@csrf_exempt
def mpesa_callback(request):
    if request.method != "POST":
        return JsonResponse(
            {"error": "POST request required"},
            status=405,
        )

    callback_token = getattr(settings, "DARAJA_CALLBACK_TOKEN", None)
    provided_token = request.GET.get("token", "")
    if not callback_token or not secrets.compare_digest(
        provided_token,
        callback_token,
    ):
        return JsonResponse(
            {"error": "Invalid M-PESA callback authorization"},
            status=403,
        )

    try:
        data = json.loads(request.body)
        callback = data["Body"]["stkCallback"]
        checkout_id = callback["CheckoutRequestID"]
        result_code = callback["ResultCode"]
        with transaction.atomic():
            payment = FeePayment.objects.select_for_update().get(
                checkout_request_id=checkout_id,
            )
            fee = (
                StudentFee.objects.select_for_update().get(pk=payment.student_fee_id)
                if payment.student_fee_id
                else None
            )
            if fee is None:
                return JsonResponse(
                    {"error": "Fee record not found for this payment"},
                    status=404,
                )

            if payment.status in ("SUCCESS", "FAILED"):
                return JsonResponse({
                    "ResultCode": 0,
                    "ResultDesc": "Already processed",
                })

            if result_code == 0:
                items = callback.get("CallbackMetadata", {}).get("Item", [])
                metadata = {
                    item["Name"]: item.get("Value")
                    for item in items
                }
                receipt = metadata.get("MpesaReceiptNumber")
                callback_amount = metadata.get("Amount")
                phone = metadata.get("PhoneNumber")

                if not receipt or callback_amount is None:
                    return JsonResponse(
                        {"error": "Incomplete payment details"},
                        status=400,
                    )

                callback_amount = Decimal(str(callback_amount))
                if callback_amount != payment.amount:
                    logger.warning(
                        "M-PESA callback amount mismatch for checkout %s",
                        checkout_id,
                    )
                    return JsonResponse(
                        {"error": "Callback amount does not match the initiated payment"},
                        status=400,
                    )
                if FeePayment.objects.filter(
                    transaction_code=str(receipt),
                ).exclude(pk=payment.pk).exists():
                    return JsonResponse(
                        {"error": "Duplicate M-PESA receipt number"},
                        status=409,
                    )

                payment.status = "SUCCESS"
                payment.transaction_code = str(receipt)
                if phone:
                    payment.phone_number = str(phone)
                payment.save(
                    update_fields=[
                        "status",
                        "transaction_code",
                        "phone_number",
                    ]
                )

                total_paid = FeePayment.objects.filter(
                    student_fee=fee,
                    status="SUCCESS",
                ).aggregate(total=Coalesce(Sum("amount"), Decimal("0.00")))["total"]
                fee.is_paid = total_paid >= fee.amount_due
                if phone:
                    fee.phone_number = str(phone)
                fee.save(update_fields=["is_paid", "phone_number"])
            else:
                payment.status = "FAILED"
                payment.save(update_fields=["status"])
                fee.is_paid = fee.is_paid
                fee.save(update_fields=["is_paid"])

        return JsonResponse({
            "ResultCode": 0,
            "ResultDesc": "Accepted",
        })
    except FeePayment.DoesNotExist:
        return JsonResponse(
            {"error": "Payment record not found"},
            status=404,
        )
    except IntegrityError:
        return JsonResponse(
            {"error": "Duplicate or conflicting payment record"},
            status=409,
        )
    except (KeyError, ValueError, TypeError, json.JSONDecodeError):
        return JsonResponse(
            {"error": "Invalid callback data"},
            status=400,
        )


@login_required
@user_passes_test(lambda user: user.is_staff)
def fee_api(request):
    fees = StudentFee.objects.select_related('student').all()

    fee_data = []

    for fee in fees:
        payments = FeePayment.objects.filter(student_fee=fee)
        total_paid = payments.filter(
            status='SUCCESS'
        ).aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0.00')

        latest_payment = payments.order_by('-created_at').first()

        if fee.is_paid:
            payment_status = 'paid'
        elif latest_payment:
            payment_status = latest_payment.get_status_display()
        else:
            payment_status = 'Unpaid'

        balance = fee.amount_due - total_paid
        fee_data.append({
            'id': fee.id,
            'student_name': (
                f"{fee.student.first_name} "
                f"{fee.student.last_name}"
            ),
            'registration_number': fee.student.registration_number,
            'academic_year': fee.academic_year,
            'semester': fee.semester,
            'total_fees': str(fee.amount_due),
            'amount_paid': str(total_paid),
            'outstanding_balance': str(balance),
            'status': payment_status,
        })

    return JsonResponse(fee_data, safe=False)

    
    


    
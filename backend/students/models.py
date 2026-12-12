from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator


class Student(models.Model):

    registration_number = models.CharField(
        max_length=30,
        unique=True
    )

    first_name = models.CharField(max_length=100)

    last_name = models.CharField(max_length=100)

    email = models.EmailField(unique=True)

    phone_number = models.CharField(max_length=20)

    course = models.CharField(max_length=150)

    year_of_study = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(6)
        ]
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.registration_number} - {self.first_name} {self.last_name}"

class Course(models.Model):
    course_code = models.CharField(max_length=10, unique=True)
    course_name = models.CharField(max_length=100)  
    department = models.CharField(max_length=100)
    duration_years = models.PositiveSmallIntegerField(default = 4)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"{self.course_code} - {self.course_name}"
class FeePayment(models.Model):

    PAYMENT_METHOD = [
        ('MPESA', 'M-PESA'),
        ('BANK_TRANSFER', 'Bank Transfer'),
        ('CASH', 'Cash'),
    ]
    PAYMENT_STATUS = [
        ('PENDING', 'Pending'),
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
    ]
    student = models.ForeignKey(Student, on_delete=models.CASCADE,related_name='payments')
    student_fee = models.ForeignKey(
        'StudentFee',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='fee_payments',
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    phone_number = models.CharField(max_length=15, blank=True)
    checkout_request_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
    )
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD, default='MPESA')
    transaction_code = models.CharField(max_length=100, unique=True, null=True, blank=True)
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student} - KES{self.amount}"
class StudentFee(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='fee_records')
    academic_year = models.CharField(max_length=9)  # e.g., "2023/2024"

    semester = models.CharField(max_length=10)  # e.g., "Semester 1" or "Semester 2"
    amount_due = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField()
    is_paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student} - {self.academic_year} - {self.semester} - {'Paid' if self.is_paid else 'Unpaid'}"
    student_fee = models.ForeignKey(
        'StudentFee',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payments'

    )
    phone_number = models.CharField(max_length=15,blank=True)

    checkout_request_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True
    )

    merchant_request_id = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )
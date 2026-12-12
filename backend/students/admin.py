from django.contrib import admin
from .models import Student, Course, FeePayment, StudentFee

admin.site.register(Course)

@admin.register(FeePayment)
class FeePaymentAdmin(admin.ModelAdmin):
    list_display = [
        'student',
        'student_fee',
        'amount',
        'phone_number',
        'checkout_request_id',
        'payment_method',
        'transaction_code',
        'status',
        'created_at',
    ]
    list_filter = ['status', 'payment_method']
    search_fields = ['student__first_name', 'student__last_name', 'transaction_code']

@admin.register(StudentFee)
class StudentFeeAdmin(admin.ModelAdmin):
    list_display = [
        'student',
        'academic_year',
        'semester',
        'amount_due',
        'due_date',
        'is_paid',
        'created_at',
    ]
    list_filter = ['is_paid', 'academic_year', 'semester']
    search_fields = ['student__first_name', 'student__last_name']

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = [
        'registration_number',
        'first_name',
        'last_name',
        'email',
        'course',
        'year_of_study',
    ]

    search_fields = [
        'registration_number',
        'first_name',
        'last_name',
        'email',
    ]

    list_filter = [
        'course',
        'year_of_study',
    ]




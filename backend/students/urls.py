
from django.urls import path
from .views import (
    StudentDetailView,
    StudentListCreateView,
    dashboard,
    dashboard_api,
    fee_api,
    fee_management,
    initiate_payment,
    mpesa_callback,
    payment_status,
    search_students,
    student_delete,
    student_edit,
    student_list,
    student_register,
)

urlpatterns = [
    path('',
         StudentListCreateView.as_view(),
         name='students-api'),
    path('page/', student_list, name='student-list-page'),
    path('register/', student_register, name='student-register'),
    path('edit/<int:pk>/', student_edit, name='student-edit'),
    path('delete/<int:pk>/', student_delete, name='student-delete'),
    path('search/', search_students, name='student-search'),
    path('mpesa/callback/', mpesa_callback, name='mpesa-callback'),
    path(
        'mpesa/status/<str:checkout_request_id>/',
        payment_status,
        name='payment-status',
    ),
    path('pay/<int:fee_id>/', initiate_payment, name='initiate-payment'),
    path('<int:pk>/',
         StudentDetailView.as_view(),
         name='student-detail'),
    path('dashboard/', dashboard, name='student-dashboard'),
    path('dashboard/api/', dashboard_api, name='student-dashboard-api'),
    path('fees/', fee_management, name='fee-management'),
    path('fees/api/', fee_api, name='fee-api'),
]
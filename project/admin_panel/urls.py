from django.urls import path

from . import views

app_name = 'admin_panel'

urlpatterns = [
    path('staff-requests/', views.staff_requests_view, name='staff_requests'),                      # UC-40
    path('staff-requests/<int:pk>/decide/', views.staff_request_decide_view, name='staff_request_decide'),
]

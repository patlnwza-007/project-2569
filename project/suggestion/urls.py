from django.urls import path

from . import views

app_name = 'suggestion'

urlpatterns = [
    path('', views.suggestion_create_view, name='create'),        # UC-12 เสนอแนะสิ่งของ (ฟอร์ม + ประวัติของฉัน)
    path('review/', views.suggestion_review_view, name='review'),  # UC-28 เจ้าหน้าที่ดูคำเสนอแนะ
]

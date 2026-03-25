from django.urls import path
from . import views

urlpatterns = [
    path('', views.accueil, name='accueil'),
    path('inscription/', views.inscription_etape1, name='inscription_etape1'),
    path('inscription/paiement/', views.inscription_etape2, name='inscription_etape2'),
    path('recu/<int:pk>/', views.recu, name='recu'),
    path('recu/<int:pk>/pdf/', views.telecharger_recu_pdf, name='telecharger_recu'),
    path('admin-login/', views.admin_login, name='admin_login'),
    path('admin-logout/', views.admin_logout, name='admin_logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/config-paiement/', views.config_paiement, name='config_paiement'),
    path('dashboard/paiement/<int:pk>/valider/', views.valider_paiement, name='valider_paiement'),
    path('dashboard/paiement/<int:pk>/rejeter/', views.rejeter_paiement, name='rejeter_paiement'),
    path('dashboard/participant/<int:pk>/', views.participant_detail, name='participant_detail'),
    path('dashboard/export/pdf/', views.export_pdf, name='export_pdf'),
    path('dashboard/export/excel/', views.export_excel, name='export_excel'),
    path('dashboard/api/stats/', views.stats_api, name='stats_api'),
]

from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),

    path('deployments/', views.deployment_list, name='deployment_list'),
    path('deployments/new/', views.deployment_create, name='deployment_create'),
    path('deployments/export/', views.export_deployments_csv, name='export_deployments_csv'),
    path('deployments/<int:deployment_id>/', views.deployment_detail, name='deployment_detail'),

    path('templates/', views.template_list, name='template_list'),
    path('templates/export/', views.export_templates_csv, name='export_templates_csv'),

    path('steps/<int:step_id>/update/', views.update_step, name='update_step'),
]
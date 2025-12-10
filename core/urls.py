from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('signup/', views.SignUpView.as_view(), name='signup'),
    path('connectors/', views.connectors_page, name='connectors'),
    path('transfer/', views.transfer_page, name='transfer'),
    path('query/', views.query_page, name='query'),
    path('test-connection/', views.test_connection, name='test_connection'),
    path('connections/<int:id>/edit/', views.edit_connection, name='edit_connection'),
    path('connections/<int:id>/delete/', views.delete_connection, name='delete_connection'),
    path('accounts/', include('django.contrib.auth.urls')),
    path("api/connection/<int:id>/tables/", views.get_tables, name="get_tables"),

]

from django.urls import path
from chat import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', views.chat_list, name='chat-list'),
    path('rooms/', views.chat_list, name='room_list'),
    path('dashboard/user/<int:user_id>/', views.admin_user_details, name='admin-user-details'),
           path('dashboard/admin/login/', views.admin_login, name='admin-login'),
     path('dashboard/', views.admin_dashboard, name='admin-dashboard'),
    path('profile/settings', views.profile_settings, name='profile-settings'),
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),  # ✅ this fixes the error
    path('logout/', views.logout_view, name='logout'),
    path('room/<str:room_name>/', views.MessageView, name='room'),
    path('chat/<str:username>/', views.start_chat, name='start-chat'),
    path('profile/<str:username>/', views.profile_view, name='profile-view'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
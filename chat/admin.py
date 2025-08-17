from django.contrib import admin
from .models import*

admin.site.register(Room)
admin.site.register(Message)
from django.contrib import admin
from .models import Profile

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    """
    Admin interface for Profile model
    """
    list_display = ['user', 'user_email', 'location']
    list_filter = ['location', 'birth_date']
    search_fields = ['user__username', 'user__email', 'location']
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'Email'
# Register your models here.

from django.apps import AppConfig



class YourAppConfig(AppConfig):  # Replace 'YourApp' with your actual app name
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'chat'  # Replace with your actual app name

    def ready(self):
        # Import here to avoid circular imports
        from .views import initialize_admin_system
        
        # Initialize the single admin system when the app is ready
        try:
            initialize_admin_system()
        except Exception as e:
            # Don't raise error during migrations or initial setup
            print(f"Admin system initialization: {e}")
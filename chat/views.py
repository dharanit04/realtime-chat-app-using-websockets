from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from .models import Room, Message
from django.shortcuts import get_object_or_404
from .models import Profile
from django.contrib.auth import update_session_auth_hash
from django.http import HttpResponse
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.contrib.auth.forms import UserCreationForm
from django.conf import settings

# ================================
# ADMIN CONFIGURATION
# ================================

# Define the single admin username - change this to your desired admin username
ADMIN_USERNAME = 'admin'  # Change this to your preferred admin username

def is_single_admin(user):
    """Check if user is the designated single admin"""
    return user.username == ADMIN_USERNAME and user.is_staff

def ensure_single_admin():
    """Ensure only one admin exists in the system"""
    # Make sure the designated admin user exists and is staff
    try:
        admin_user = User.objects.get(username=ADMIN_USERNAME)
        if not admin_user.is_staff:
            admin_user.is_staff = True
            admin_user.is_superuser = True
            admin_user.save()
    except User.DoesNotExist:
        # Create the admin user if it doesn't exist
        admin_user = User.objects.create_user(
            username=ADMIN_USERNAME,
            email='admin@chatapp.com',  # Change this to your admin email
            password='admin123',  # Change this to a secure password
            is_staff=True,
            is_superuser=True
        )
        print(f"Admin user '{ADMIN_USERNAME}' created with password 'admin123'")
    
    # Remove staff privileges from all other users
    User.objects.exclude(username=ADMIN_USERNAME).update(is_staff=False, is_superuser=False)

# ================================
# USER VIEWS
# ================================

def profile_view(request, username):
    user_profile = get_object_or_404(User, username=username)
    
    # Prevent non-admin users from accessing admin profile
    if user_profile.username == ADMIN_USERNAME and not is_single_admin(request.user):
        messages.error(request, "You don't have permission to view this profile.")
        return redirect('chat-list')

    # generate room name (make sure the logic matches your chat system)
    room_name = f"{username}_{request.user.username}"

    return render(request, 'user_profile.html', {
        'user_profile': user_profile,
        'room_name': room_name,
    })


@login_required
def profile_settings(request):
    # Prevent admin from using regular profile settings
    if is_single_admin(request.user):
        messages.info(request, "Please use the admin panel to manage your profile.")
        return redirect('admin-dashboard')
    
    try:
        profile = request.user.profile
    except:
        from .models import Profile
        Profile.objects.create(user=request.user)
        profile = request.user.profile
    
    if request.method == 'POST':
        try:
            if 'image' in request.FILES:
                request.user.profile.image = request.FILES['image']
                request.user.profile.save()
                messages.success(request, 'Profile picture updated successfully!')

            if 'email' in request.POST:
                email = request.POST.get('email')
                if email != request.user.email:
                    request.user.email = email
                    request.user.save()
                    messages.success(request, 'Email updated successfully!')

            password1 = request.POST.get('password1')
            password2 = request.POST.get('password2')
            
            if password1 and password2:
                if password1 == password2:
                    if len(password1) >= 8:
                        request.user.set_password(password1)
                        request.user.save()
                        update_session_auth_hash(request, request.user)
                        messages.success(request, 'Password updated successfully!')
                    else:
                        messages.error(request, 'Password must be at least 8 characters long.')
                else:
                    messages.error(request, 'Passwords do not match.')
                    
        except Exception as e:
            messages.error(request, f'An error occurred: {str(e)}')
            
        return redirect('profile-settings')

    return render(request, 'profile_settings.html', {
        'user': request.user,
    })


def signup_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Ensure new users are NEVER staff/admin
            user.is_staff = False
            user.is_superuser = False
            user.save()
            
            # Double-check admin constraint
            ensure_single_admin()
            
            messages.success(request, 'Account created successfully! Please login.')
            return redirect('login')
    else:
        form = UserCreationForm()
    
    return render(request, 'signup.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password) 
        if user is not None:
            login(request, user)
            messages.success(request, "Successfully logged in!")
            
            # Redirect based on user type
            if is_single_admin(user):
                return redirect('admin-dashboard')
            else:
                return redirect('chat-list')
        else:
            messages.error(request, "Invalid username or password.")
    return render(request, 'login.html') 


def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect('login')


@login_required
def chat_list(request):
    # Prevent admin from accessing regular chat
    if is_single_admin(request.user):
        messages.info(request, "Admin users should use the admin dashboard.")
        return redirect('admin-dashboard')
    
    rooms = request.user.rooms.all()
    q = request.GET.get('q', '')
    if q:
        # Exclude admin user from search results
        other_users = User.objects.exclude(username=request.user.username).exclude(
            username=ADMIN_USERNAME
        ).filter(username__icontains=q)
    else:
        # Exclude admin user from user list
        other_users = User.objects.exclude(username=request.user.username).exclude(
            username=ADMIN_USERNAME
        )
    
    return render(request, 'chat_list.html', {
        'rooms': rooms,
        'other_users': other_users,
    })


def get_or_create_private_room(user1, user2):
    # Prevent chat rooms with admin user
    if user1.username == ADMIN_USERNAME or user2.username == ADMIN_USERNAME:
        raise PermissionDenied("Cannot create chat with admin user.")
    
    usernames = sorted([user1.username, user2.username])
    room_name = f"{usernames[0]}_{usernames[1]}"
    room = Room.objects.get_or_create(room_name=room_name)[0]
    room.participants.add(user1, user2)
    return room


@login_required
def start_chat(request, username):
    if is_single_admin(request.user):
        messages.error(request, "Admin users cannot start chats.")
        return redirect('admin-dashboard')
    
    if username == request.user.username:
        return redirect('chat-list')

    # Prevent chat with admin user
    if username == ADMIN_USERNAME:
        messages.error(request, "You cannot start a chat with the admin.")
        return redirect('chat-list')

    other_user = get_object_or_404(User, username=username)
    
    try:
        room = get_or_create_private_room(request.user, other_user)
        return redirect('room', room_name=room.room_name)
    except PermissionDenied:
        messages.error(request, "You don't have permission to create this chat.")
        return redirect('chat-list')


@login_required(login_url='login')
def MessageView(request, room_name):
    if is_single_admin(request.user):
        messages.error(request, "Admin users cannot access chat rooms.")
        return redirect('admin-dashboard')
    
    room, created = Room.objects.get_or_create(room_name=room_name)
    other_username = room_name.replace(request.user.username, "").replace("_", "")
    
    # Prevent access to rooms with admin user
    if other_username == ADMIN_USERNAME:
        messages.error(request, "You cannot access chats with the admin.")
        return redirect('chat-list')
    
    try:
        other_user = User.objects.get(username=other_username)
    except User.DoesNotExist:
        messages.error(request, "User not found.")
        return redirect('chat-list')
    
    if request.user not in room.participants.all():
        return redirect('chat-list')
    
    get_messages = Message.objects.filter(room=room)
    context = {
        'messages': get_messages,
        'user': request.user.username,
        'room_name': room_name,
        'other_user': other_user,
    }
    return render(request, '_message.html', context)


@login_required(login_url='login')
def CreateRoom(request):
    if is_single_admin(request.user):
        messages.error(request, "Admin users cannot create chat rooms.")
        return redirect('admin-dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        try:
            # Check if the target user exists and is not admin
            if username == ADMIN_USERNAME:
                messages.error(request, 'Cannot create chat with admin user.')
                return redirect('create-room')
            
            target_user = User.objects.get(username=username)
            return redirect('start-chat', username=username)
        except User.DoesNotExist:
            messages.error(request, 'Username not found')
            return redirect('create-room')
    
    return render(request, 'index.html')


# ================================
# ADMIN VIEWS
# ================================

def admin_required(view_func):
    """Custom decorator to ensure only the single admin can access admin views"""
    def wrapper(request, *args, **kwargs):
        if not is_single_admin(request.user):
            messages.error(request, "You don't have permission to access this page.")
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper


@login_required
@admin_required
def admin_dashboard(request):
    # Get current date and time for active user calculation
    now = timezone.now()
    last_24_hours = now - timedelta(hours=24)
    last_7_days = now - timedelta(days=7)
    last_30_days = now - timedelta(days=30)
    
    # Total users registered (excluding admin)
    total_users = User.objects.exclude(username=ADMIN_USERNAME).count()
    
    # Active users (excluding admin)
    active_users_24h = User.objects.exclude(username=ADMIN_USERNAME).filter(
        id__in=Message.objects.filter(timestamp__gte=last_24_hours).values_list('sender', flat=True)
    ).distinct().count()

    active_users_7d = User.objects.exclude(username=ADMIN_USERNAME).filter(
        id__in=Message.objects.filter(timestamp__gte=last_7_days).values_list('sender', flat=True)
    ).distinct().count()

    active_users_30d = User.objects.exclude(username=ADMIN_USERNAME).filter(
        id__in=Message.objects.filter(timestamp__gte=last_30_days).values_list('sender', flat=True)
    ).distinct().count()

    # Total messages sent (excluding admin messages)
    total_messages = Message.objects.exclude(sender__username=ADMIN_USERNAME).count()
    
    # Messages sent in different time periods (excluding admin messages)
    messages_24h = Message.objects.exclude(sender__username=ADMIN_USERNAME).filter(
        timestamp__gte=last_24_hours
    ).count()
    
    messages_7d = Message.objects.exclude(sender__username=ADMIN_USERNAME).filter(
        timestamp__gte=last_7_days
    ).count()
    
    messages_30d = Message.objects.exclude(sender__username=ADMIN_USERNAME).filter(
        timestamp__gte=last_30_days
    ).count()
    
    # Top users by message count (excluding admin)
    top_users = User.objects.exclude(username=ADMIN_USERNAME).annotate(
        message_count=Count('sender')
    ).filter(message_count__gt=0).order_by('-message_count')[:10]
    
    # Recent registrations (last 10 non-admin users)
    recent_users = User.objects.exclude(username=ADMIN_USERNAME).order_by('-date_joined')[:10]
    
    # Total rooms created (excluding admin rooms)
    total_rooms = Room.objects.exclude(participants__username=ADMIN_USERNAME).distinct().count()
    
    # Rooms created in last 7 days (excluding admin rooms)
    if hasattr(Room, 'created_at'):
        rooms_7d = Room.objects.filter(created_at__gte=last_7_days).exclude(
            participants__username=ADMIN_USERNAME
        ).distinct().count()
    else:
        rooms_7d = 0
    
    # Daily message stats for the last 7 days (excluding admin messages)
    daily_messages = []
    for i in range(7):
        date = (now - timedelta(days=i)).date()
        count = Message.objects.exclude(sender__username=ADMIN_USERNAME).filter(
            timestamp__date=date
        ).count()
        daily_messages.append({
            'date': date.strftime('%Y-%m-%d'),
            'count': count
        })
    daily_messages.reverse()  # Show oldest first
    
    # Admin info
    admin_info = {
        'username': ADMIN_USERNAME,
        'total_admins': 1,  # Always 1 in this system
        'admin_status': 'Active'
    }
    
    context = {
        'total_users': total_users,
        'active_users_24h': active_users_24h,
        'active_users_7d': active_users_7d,
        'active_users_30d': active_users_30d,
        'total_messages': total_messages,
        'messages_24h': messages_24h,
        'messages_7d': messages_7d,
        'messages_30d': messages_30d,
        'top_users': top_users,
        'recent_users': recent_users,
        'total_rooms': total_rooms,
        'rooms_7d': rooms_7d,
        'daily_messages': daily_messages,
        'admin_info': admin_info,
    }
    
    return render(request, 'admin_dashboard.html', context)


@login_required
@admin_required
def admin_user_details(request, user_id):
    user = get_object_or_404(User, id=user_id)
    
    # Prevent viewing admin user details
    if user.username == ADMIN_USERNAME:
        messages.error(request, "Cannot view admin user details.")
        return redirect('admin-dashboard')
    
    # Get user's message statistics
    user_messages = Message.objects.filter(sender=user)
    total_user_messages = user_messages.count()
    
    # Get user's rooms
    user_rooms = Room.objects.filter(participants=user)
    
    # Get recent messages from this user
    recent_messages = user_messages.order_by('-timestamp')[:20]
    
    # Get user's activity over last 30 days
    now = timezone.now()
    activity_data = []
    for i in range(30):
        date = (now - timedelta(days=i)).date()
        count = user_messages.filter(timestamp__date=date).count()
        activity_data.append({
            'date': date.strftime('%Y-%m-%d'),
            'count': count
        })
    activity_data.reverse()
    
    context = {
        'selected_user': user,
        'total_user_messages': total_user_messages,
        'user_rooms': user_rooms,
        'recent_messages': recent_messages,
        'activity_data': activity_data,
    }
    
    return render(request, 'admin_user_details.html', context)


def admin_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        
        # Only allow the designated admin to login
        if username != ADMIN_USERNAME:
            messages.error(request, "Invalid admin credentials.")
            return render(request, 'admin_login.html')
        
        user = authenticate(request, username=username, password=password)
        if user is not None and is_single_admin(user):
            login(request, user)
            return redirect('admin-dashboard')
        else:
            messages.error(request, "Invalid admin credentials.")
    return render(request, 'admin_login.html')


@login_required
@admin_required
def admin_logout(request):
    logout(request)
    messages.success(request, "Admin logged out successfully.")
    return redirect('admin-login')


# ================================
# SYSTEM INITIALIZATION
# ================================

def initialize_admin_system():
    """Call this function to initialize the single admin system"""
    ensure_single_admin()
    print(f"Single admin system initialized. Admin username: {ADMIN_USERNAME}")

# You can call this in your Django management command or in the app's ready() method
# initialize_admin_system()
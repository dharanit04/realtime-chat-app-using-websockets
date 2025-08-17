from django.db import models
from django.contrib.auth.models import User 
from PIL import Image  

import os

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    image = models.ImageField(upload_to='profile_images/', default='default.png/')  # ✅ default file

    bio = models.TextField(max_length=500, blank=True)  # Optional bio field
    birth_date = models.DateField(null=True, blank=True)  # Optional birth date
    location = models.CharField(max_length=100, blank=True)  # Optional location
    
    def __str__(self):
        return f"{self.user.username}'s Profile"
    
    def save(self, *args, **kwargs):
       
        super().save(*args, **kwargs)
        
        if self.image:
            img = Image.open(self.image.path)
            
            # Resize image if it's too large
            if img.height > 300 or img.width > 300:
                output_size = (300, 300)
                img.thumbnail(output_size)
                img.save(self.image.path)

class Room(models.Model):
    participants = models.ManyToManyField(User, related_name='rooms')  # allow 2 users per room
    room_name = models.CharField(max_length=255, unique=True)  # generate from usernames

    def __str__(self):
        return self.room_name


class Message(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE)
    sender = models.ForeignKey(User, on_delete=models.CASCADE,related_name='sender')  # 🔄 change from CharField to FK
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)  # <-- Add this line


    def __str__(self):
        return f'{self.sender.username} in {self.room.room_name}'
    # models.py
from django.contrib.auth.models import User
from django.db import models



    
from django.db import models
from django.templatetags.static import static

from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    name = models.CharField(max_length=200, null=False, blank=False)
    email = models.EmailField(unique=True, null=False, blank=False)
    bio = models.TextField(null=True, blank=True)

    avatar = models.ImageField(null=True, blank=True, default="avatar.svg")

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    @property
    def avatar_url(self):
        # The default avatar is a static file, not an uploaded file in media
        # storage (which may be Cloudinary), so it must not go through .url.
        if not self.avatar or self.avatar.name == 'avatar.svg':
            return static('images/avatar.svg')
        try:
            return self.avatar.url
        except Exception:
            return static('images/avatar.svg')

class Topic(models.Model):
    name = models.CharField(max_length=200)

    def __str__(self):
        return self.name


class Room(models.Model):
    host = models.ForeignKey(User, on_delete=models.SET_NULL, related_name="rooms", null=True)
    topic = models.ForeignKey(Topic, on_delete=models.SET_NULL, null=True)
    name = models.CharField(max_length = 200)   
    description = models.TextField(null = True, blank = True)
    participants = models.ManyToManyField(User, related_name="participants", blank=True)    
    created = models.DateTimeField(auto_now_add = True)
    updated = models.DateTimeField(auto_now = True)

    class Meta:
        ordering = ['-updated', '-created']
    
    def __str__(self):      
        return self.name


class Message(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_messages")
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="room_messages")
    body = models.TextField()
    created = models.DateTimeField(auto_now_add = True)
    updated = models.DateTimeField(auto_now = True)

    class Meta:
        ordering = ['-updated', '-created']

    def __str__(self):      
        return self.body[0:50]
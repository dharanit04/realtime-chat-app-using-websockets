import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from chat.models import Room, Message
from django.contrib.auth.models import User
from channels.auth import login, logout

class ChatConsumer(AsyncWebsocketConsumer):
  
     async def connect(self):
      user = self.scope["user"]
      if  not user.is_authenticated:
        await self.close()  # 🛑 kick non-authenticated users
        return

      self.room_name = f"{self.scope['url_route']['kwargs']['room_name']}"
      await self.channel_layer.group_add(self.room_name, self.channel_name)
      await self.accept()
      print(f"{user.username} connected to room: {self.room_name}")
      print("connected")
     async def disconnect(self, close_code):
            await self.channel_layer.group_discard(self.room_name, self.channel_name)
     
     async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        message = text_data_json

        event= {
             'type': 'send_message',
              'message': message,
        }
        await self.channel_layer.group_send(self.room_name, event)

     async def send_message(self, event):
        data= event['message']
        await self.create_message(data=data)
        response_data= {
            'sender': data['sender'],
            'message': data['message'],
        }
        await self.send(text_data=json.dumps({'message': response_data}))  
       
     
     
     @database_sync_to_async
     def create_message(self, data):
         room = Room.objects.get(room_name=data['room_name'])
         user = User.objects.get(username=data['sender'])  # or use self.scope['user']

         message = Message(room=room, sender=user, message=data['message'])
         message.save()

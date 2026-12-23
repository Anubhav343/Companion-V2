import json
from asgiref.sync import async_to_sync
from channels.generic.websocket import WebsocketConsumer
from .models import Room, Message

MAX_MESSAGE_LENGTH = 2000


class ChatConsumer(WebsocketConsumer):
    def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group_name = f'chat_room_{self.room_id}'

        # Refuse the connection if the room does not exist.
        if not Room.objects.filter(id=self.room_id).exists():
            self.close(code=4404)
            return

        async_to_sync(self.channel_layer.group_add)(
            self.room_group_name,
            self.channel_name
        )
        self.accept()

    def disconnect(self, close_code):
        async_to_sync(self.channel_layer.group_discard)(
            self.room_group_name,
            self.channel_name
        )

    def receive(self, text_data=None, bytes_data=None):
        user = self.scope['user']

        # Anonymous visitors may read the live feed but cannot send anything.
        if not user.is_authenticated:
            return

        # Ignore malformed input instead of crashing the connection.
        try:
            payload = json.loads(text_data or '')
        except json.JSONDecodeError:
            return
        if not isinstance(payload, dict):
            return

        action = payload.get('action')

        if action == 'typing':
            async_to_sync(self.channel_layer.group_send)(
                self.room_group_name,
                {
                    'type': 'user_typing_broadcast',
                    'user_id': user.id,
                    'username': user.username,
                    'is_typing': bool(payload.get('is_typing', False))
                }
            )
            return

        message_body = payload.get('message')
        if not isinstance(message_body, str):
            return
        message_body = message_body.strip()
        if not message_body or len(message_body) > MAX_MESSAGE_LENGTH:
            return

        # The room may have been deleted after the socket connected.
        room = Room.objects.filter(id=self.room_id).first()
        if room is None:
            self.close(code=4404)
            return

        new_msg = Message.objects.create(
            user=user,
            room=room,
            body=message_body
        )
        room.participants.add(user)

        async_to_sync(self.channel_layer.group_send)(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message': message_body,
                'username': user.username,
                'user_id': user.id,
                'avatar_url': user.avatar_url,
                'message_id': new_msg.id,
                'created_time': new_msg.created.isoformat()
            }
        )

    def chat_message(self, event):
        self.send(text_data=json.dumps({
            'action': 'create',
            'message': event['message'],
            'username': event['username'],
            'user_id': event['user_id'],
            'avatar_url': event['avatar_url'],
            'message_id': event.get('message_id'),
            'created_time': event['created_time']
        }))

    def message_deleted_broadcast(self, event):
        self.send(text_data=json.dumps({
            'action': 'delete',
            'message_id': event['message_id']
        }))

    def user_typing_broadcast(self, event):
        self.send(text_data=json.dumps({
            'action': 'typing',
            'user_id': event['user_id'],
            'username': event['username'],
            'is_typing': event['is_typing']
        }))

from requests import sessions
from pprint import pprint
from rocketchat_API.rocketchat import RocketChat
from rocketchat_API.APIExceptions.RocketExceptions import RocketConnectionException, RocketAuthenticationException
from time import sleep
from random import choice
from datetime import datetime
import apiai
import json
import settings
from taiga_check import not_closed_taiga_stories


class Bot:
    def __init__(self):
        print(settings.START_MESSAGE)
        self.notified = False
        self.notified_taiga = False
        self.connected = False
        self.session = None
        self.rocket = None
        self.run()

    @staticmethod
    def new_session():
        return sessions.Session()

    def rocket_connection(self):
        return RocketChat(settings.BOT_NAME,
                          settings.BOT_PASSWORD,
                          server_url=settings.CHAT_URL,
                          session=self.session)

    def connection(self):
        try:
            if self.session:
                self.session.close()
            self.session = self.new_session()
            self.rocket = self.rocket_connection()
            self.connected = True
        except RocketConnectionException:
            print(f'Connection failed in {self.get_date()["time"]}. Network problem.')
            self.connected = False
        except RocketAuthenticationException:
            print(f'Authentication failed in {self.get_date()["time"]}. Wrong bot credentials.')
            self.connected = False
        except Exception as e:
            print(str(e))
            self.connected = False

    def last_message(self):
        """
        Возвращает последнее сообщение канала.
        """
        try:
            resp = self.rocket.channels_history(settings.CHANNEL, count=1).json()
            if resp.get('success'):
                return resp['messages'][0]
            else:
                self.connected = False
                raise RocketConnectionException(
                    f'Connection failed in {self.get_date()["time"]}.')
        except Exception as e:
            print(str(e))
            return {}

    def send_message(self, text, alias='Bot'):
        pprint(self.rocket.chat_post_message(text, channel=settings.CHANNEL, alias=alias).json())

    def agent_answer(self, input_text):
        if settings.AGENT_ANSWER:
            request = apiai.ApiAI(settings.AGENT_TOKEN).text_request()
            request.lang = settings.AGENT_LANG
            request.session_id = settings.AGENT_SESSION_ID
            request._time_zone = 'utc'
            request.query = input_text
            resp = json.loads(request.getresponse().read().decode('utf-8'))
            response = resp['result']['fulfillment']['speech']
            if response:
                self.send_message(response)

    @staticmethod
    def get_date():
        date = datetime.now()
        return {'weekday': date.weekday(),
                'time': date.strftime(settings.TIME_FORMAT)}

    def notification(self):
        """daily meeting reminder"""
        date = self.get_date()
        if date['weekday'] in range(5):
            if date['time'] == settings.NOTIFICATION_TIME:
                if not self.notified:
                    self.send_message(choice(settings.NOTIFICATIONS), alias='Reminder')
                    self.notified = True
            else:
                if self.notified:
                    self.notified = False

    def taiga_notification(self):
        """taiga reminder"""
        date = self.get_date()
        if (date['weekday'] == 3 and date['time'] == settings.TAIGA_THURSDAY_NOTIFICATION_TIME) or \
                (date['weekday'] == 4 and date['time'] == settings.TAIGA_FRIDAY_NOTIFICATION_TIME):
            if not self.notified_taiga:
                taiga_data = not_closed_taiga_stories()
                if taiga_data.get('error'):
                    taiga_data['time'] = self.get_date()['time']
                    pprint(json.dumps(taiga_data, indent=4, ensure_ascii=False))
                else:
                    self.send_message(
                        settings.TAIGA_NOTIFICATION_TITLE.format(
                            json_data=json.dumps(taiga_data, indent=4, ensure_ascii=False)),
                        alias='Reminder')
                    self.notified_taiga = True
        else:
            if self.notified_taiga:
                self.notified_taiga = False

    def run(self):
        while True:
            try:
                if not self.connected:
                    self.connection()
                else:
                    last_message = self.last_message()
                    if last_message:
                        if last_message['u']['username'] != settings.BOT_NAME:
                            if f'@{settings.BOT_NAME}' in last_message['msg']:
                                self.agent_answer(last_message['msg'])
                            else:
                                for t in settings.TRIGGERS.keys():
                                    if t in last_message['msg']:
                                        self.send_message(choice(settings.TRIGGERS[t]))
                        self.notification()
                        self.taiga_notification()
                sleep(settings.FREQUENCY)
            except KeyboardInterrupt:
                print(settings.STOP_MESSAGE)
                break
            except Exception as e:
                print(str(e))


if __name__ == '__main__':
    Bot()

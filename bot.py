from requests import sessions
from pprint import pprint
from rocketchat_API.rocketchat import RocketChat
from rocketchat_API.APIExceptions.RocketExceptions import RocketConnectionException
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
        self.number_of_attempts = 0
        self.session = self.new_session()
        self.rocket = self.connect()
        self.run()

    @staticmethod
    def new_session():
        return sessions.Session()

    def connect(self):
        return RocketChat(settings.BOT_NAME,
                          settings.BOT_PASSWORD,
                          server_url=settings.CHAT_URL,
                          session=self.session)

    def history(self):
        """
        Возвращает последнее сообщение канала.
        """
        try:
            resp = self.rocket.channels_history(settings.CHANNEL, count=1).json()
            if resp.get('success'):
                if self.number_of_attempts:
                    self.number_of_attempts = 0
                return resp
            else:
                if self.number_of_attempts >= settings.NUMBER_OF_ATTEMPTS:
                    raise RocketConnectionException('Connection failed.')
                else:
                    sleep(settings.FREQUENCY)
                    self.number_of_attempts += 1
                    self.session = self.new_session()
                    self.rocket = self.connect()
                    return self.history()
        except Exception as e:
            print(str(e))
            return {'messages': []}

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
        return date, date.strftime(settings.TIME_FORMAT)

    def notification(self):
        """daily meeting reminder"""
        date, time = self.get_date()
        if date.weekday() in range(5):
            if time == settings.NOTIFICATION_TIME:
                if not self.notified:
                    self.send_message(choice(settings.NOTIFICATIONS), alias='Reminder')
                    self.notified = True
            else:
                if self.notified:
                    self.notified = False

    def taiga_notification(self):
        """taiga reminder"""
        date, time = self.get_date()
        if (date.weekday() == 3 and time == settings.TAIGA_THURSDAY_NOTIFICATION_TIME) or \
                (date.weekday() == 4 and time == settings.TAIGA_FRIDAY_NOTIFICATION_TIME):
            if not self.notified_taiga:
                self.send_message(
                    settings.TAIGA_NOTIFICATION_TITLE.format(
                        json_data=json.dumps(not_closed_taiga_stories(), indent=4, ensure_ascii=False)),
                    alias='Reminder')
                self.notified_taiga = True
        else:
            if self.notified_taiga:
                self.notified_taiga = False

    def run(self):
        while True:
            for i in self.history()['messages']:
                if i['u']['username'] != settings.BOT_NAME:
                    if f'@{settings.BOT_NAME}' in i['msg']:
                        self.agent_answer(i['msg'])
                    else:
                        for t in settings.TRIGGERS.keys():
                            if t in i['msg']:
                                self.send_message(choice(settings.TRIGGERS[t]))
            self.notification()
            self.taiga_notification()
            sleep(settings.FREQUENCY)


if __name__ == '__main__':
    Bot()

import os
import sys
import time
import json
import atexit
import signal
import apiai
import subprocess
import urllib.request
import schedule

from pathlib import Path
from requests import sessions
from requests.exceptions import ConnectionError, ReadTimeout
from pprint import pprint
from random import choice
from datetime import datetime, timedelta

from rocketchat_API.rocketchat import RocketChat
from rocketchat_API.APIExceptions.RocketExceptions import RocketConnectionException, \
    RocketAuthenticationException

import settings
from taiga_check import not_closed_taiga_stories, TAIGA_DATE_FORMAT, taiga_pprint

from gitlab_check import gitlab_data, git_pprint


SUPPORT_CHANNELS = ['support', 'sale', 'partner']


class Bot(object):
    notified = False
    notified_taiga = False
    connected = False
    session = None
    rocket = None

    def __init__(self, pid_file, stdout, stderr):
        self.pid_file = pid_file
        self.stdout = stdout
        self.stderr = stderr
        weekdays = [
            'monday',
            'tuesday',
            'wednesday',
            'thursday',
            'friday',
        ]
        schedule.clear()
        # Meeting
        for weekday in weekdays:
            getattr(schedule.every(), weekday).at(settings.NOTIFICATION_TIME).do(
                self.meeting_notification)
        # Taiga
        schedule.every().day.at(settings.TAIGA_EVE_NOTIFICATION_TIME).do(
            self.taiga_notification, today=False)
        schedule.every().day.at(settings.TAIGA_TODAY_NOTIFICATION_TIME).do(
            self.taiga_notification)
        # Git
        schedule.every().friday.at(settings.GIT_NOTIFICATION_TIME).do(
            self.git_notification)

    def del_pid(self):
        os.remove(self.pid_file)

    def demonization(self):
        if os.fork():
            sys.exit()
        os.chdir("/")
        os.setsid()
        os.umask(0)
        if os.fork():
            sys.exit()
        with open('/dev/null', 'r') as dev_null:
            os.dup2(dev_null.fileno(), sys.stdin.fileno())
        sys.stderr.flush()
        with open(self.stderr, 'a+') as stderr:
            os.dup2(stderr.fileno(), sys.stderr.fileno())
        sys.stdout.flush()
        with open(self.stdout, 'a+') as stdout:
            os.dup2(stdout.fileno(), sys.stdout.fileno())
        atexit.register(self.del_pid)
        pid = str(os.getpid())
        with open(self.pid_file, 'w+') as pid_file:
            pid_file.write('{0}'.format(pid))

    def get_pid_by_file(self):
        try:
            with open(self.pid_file, 'r') as pid_file:
                pid = int(pid_file.read().strip())
            return pid
        except IOError:
            return

    def status(self):
        pid = self.get_pid_by_file()
        if not pid:
            print('\033[91mDisabled\033[0m')
            return
        output = subprocess.getoutput(f'ps -o cmd= -p {pid}')
        print('\033[92mEnabled\033[0m') if output else print('\033[91mDisabled\033[0m')

    def start(self):
        print(settings.START_MESSAGE)
        if self.get_pid_by_file():
            print('PID file {0} exists. Is the deamon already running?'.format(self.pid_file))
            sys.exit(1)
        self.demonization()
        self.run()

    def stop(self):
        print(settings.STOP_MESSAGE)
        pid = self.get_pid_by_file()
        if not pid:
            print("PID file {0} doesn't exist. Is the daemon not running?".format(self.pid_file))
            return
        try:
            while 1:
                os.kill(pid, signal.SIGTERM)
                time.sleep(0.1)
        except OSError as err:
            if 'No such process' in err.strerror and os.path.exists(self.pid_file):
                os.remove(self.pid_file)
            else:
                print(err)
                sys.exit(1)

    def restart(self):
        self.stop()
        self.start()

    def new_session(self):
        if self.session:
            self.session.close()
        self.session = sessions.Session()

    def rocket_connection(self):
        self.rocket = RocketChat(settings.BOT_NAME,
                                 settings.BOT_PASSWORD,
                                 server_url=settings.CHAT_URL,
                                 session=self.session,
                                 timeout=120)

    def get_channels(self):
        self.new_session()
        self.rocket_connection()
        pprint(self.rocket.channels_list().json())

    def connection(self):
        self.new_session()
        self.rocket_connection()
        self.connected = True

    def last_message(self) -> dict:
        """Возвращает последнее сообщение канала"""
        resp = self.rocket.channels_history(settings.CHANNEL, count=1).json()
        if resp.get('success'):
            return resp['messages'][0]
        else:
            self.connected = False
            return {}

    def send_message(self, text: str, alias='Bot', channel=settings.CHANNEL):
        pprint(self.rocket.chat_post_message(text, channel=channel, alias=alias).json())

    def agent_answer(self, input_message: str, username: str):
        if settings.AGENT_ANSWER:
            request = apiai.ApiAI(settings.AGENT_TOKEN).text_request()
            request.lang = settings.AGENT_LANG
            request.session_id = settings.AGENT_SESSION_ID
            request._time_zone = 'utc'
            request.query = input_message
            response = json.loads(request.getresponse().read().decode('utf-8'))
            answer = response['result']['fulfillment']['speech']
            self.send_message(f'@{username} {answer if answer else choice(["нет", "да", "хз"])}')

    @staticmethod
    def get_date():
        date = datetime.now()
        return {
            'datetime': date,
            'date': date.strftime(TAIGA_DATE_FORMAT),
            'weekday': date.weekday(),
            'time': date.strftime(settings.TIME_FORMAT)
        }

    @staticmethod
    def yesterday(date: str) -> str:
        return datetime.strftime(datetime.strptime(date, TAIGA_DATE_FORMAT) - timedelta(days=1), TAIGA_DATE_FORMAT)

    def meeting_notification(self):
        """ weekdays meeting reminder """
        self.send_message(choice(settings.NOTIFICATIONS), alias='Reminder')

    def taiga_notification(self, today=True, anything_open=False):
        """taiga reminder"""
        date = self.get_date()
        taiga_data = not_closed_taiga_stories()
        if taiga_data.get('error'):
            taiga_data['time'] = date['time']
            pprint(json.dumps(taiga_data, indent=4, ensure_ascii=False))
        else:
            actual_taiga_data = {}
            _title = ''
            for sprint_name, sprint_data in taiga_data.items():
                if not anything_open:
                    if today:
                        _title = '@all *Спринт сегодня заканчивается!*'
                        if sprint_data['FINISH'] == date['date']:
                            actual_taiga_data[sprint_name] = sprint_data
                    else:
                        _title = '@all *Спринт завтра заканчивается!*'
                        if self.yesterday(sprint_data['FINISH']) == date['date']:
                            actual_taiga_data[sprint_name] = sprint_data
                else:
                    _title = 'Все незакрытые задачи:'
                    actual_taiga_data[sprint_name] = sprint_data
            if actual_taiga_data:
                self.send_message(
                    settings.TAIGA_NOTIFICATION_TITLE.format(
                        title=_title,
                        data=taiga_pprint(actual_taiga_data)),
                    alias='Reminder')

    def site_messages(self):
        """Ретрансляция сообщений с mashtab.org"""
        resp = urllib.request.urlopen(settings.SITE_MESSAGES_URL)
        site_messages = json.loads(resp.read())
        for message in site_messages:
            channel = message.get('chat_type')
            if not channel or channel not in SUPPORT_CHANNELS:
                channel = SUPPORT_CHANNELS[0]
            self.send_message(
                f"{message.get('user', 'Nameless')} to "
                f"{message.get('recipient', '@all')}: "
                f"{message.get('text', 'No message.')}\n"
                f"{message.get('attachments', '')}",
                alias=settings.SITE_BOT_NAME,
                channel=channel)

    def git_notification(self):
        self.send_message(git_pprint(gitlab_data()), alias='GitLab')

    def last_message_handler(self):
        last_message = self.last_message()
        if last_message:
            if last_message['u']['username'] != settings.BOT_NAME:
                if f'@{settings.BOT_NAME}' in last_message['msg']:
                    if 'git' in last_message['msg']:
                        self.git_notification()
                    elif 'taiga' in last_message['msg']:
                        self.taiga_notification(anything_open=True)
                    else:
                        self.agent_answer(last_message['msg'], last_message['u']['username'])
                else:
                    for t in settings.TRIGGERS.keys():
                        if t in last_message['msg'].lower():
                            self.send_message(
                                choice(settings.TRIGGERS[t]).format(user=last_message['u']['username']))

    def run(self):
        while True:
            try:
                if not self.connected:
                    self.connection()
                schedule.run_pending()
                self.last_message_handler()
                self.site_messages()
                time.sleep(settings.FREQUENCY)
            except KeyboardInterrupt:
                print(settings.STOP_MESSAGE)
                break
            except (RocketConnectionException,
                    ConnectionError,
                    ReadTimeout) as e:
                print(f'Connection failed at {self.get_date()["time"]}, {self.get_date()["weekday"]}.\n'
                      f'\t{str(e)}')
                self.connected = False
                time.sleep(settings.RECONNECT_FREQUENCY)
            except RocketAuthenticationException as e:
                print(f'Authentication failed at {self.get_date()["time"]}, {self.get_date()["weekday"]}.\n'
                      f'\t{str(e)}')
                self.connected = False
                time.sleep(settings.RECONNECT_FREQUENCY)
            except Exception as e:
                print(f'Unknown error at {self.get_date()["time"]}, {self.get_date()["weekday"]}.\n'
                      f'\t{str(e)}')
                self.connected = False
                time.sleep(settings.RECONNECT_FREQUENCY)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: {0} start|stop|restart|status".format(sys.argv[0]))
        sys.exit(2)
    home = str(Path.home())
    daemon = Bot('/tmp/rocket_chat_bot.pid',
                 stdout=f'{home}/rocket_chat_bot_out.log',
                 stderr=f'{home}/rocket_chat_bot_err.log')
    # daemon.get_channels()
    if 'start' == sys.argv[1]:
        daemon.start()
    elif 'stop' == sys.argv[1]:
        daemon.stop()
    elif 'restart' == sys.argv[1]:
        daemon.restart()
    elif 'status' == sys.argv[1]:
        daemon.status()
    else:
        print("Unknown command '{0}'".format(sys.argv[1]))
        sys.exit(2)

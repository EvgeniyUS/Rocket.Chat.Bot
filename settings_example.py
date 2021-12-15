START_MESSAGE = 'Chat.Bot is running.\n<Ctrl-C> to stop.'
STOP_MESSAGE = 'Chat.Bot stopped.'
CHAT_URL = 'https://chat.example/'
CHANNEL = 'CHANNEL'
BOT_NAME = 'bot_name'
BOT_PASSWORD = 'bot_password'
ANSWER_LIST_1 = [
    'massege_1',
    'message_2',
]
ANSWER_LIST_2 = [
    'message_1',
    'message_2',
]
TRIGGERS = {
    'trigger_1': ANSWER_LIST_1,
    'trigger_2': ANSWER_LIST_2,
}
TIME_FORMAT = '%H:%M'
NOTIFICATION_TIME = '12:00'
NOTIFICATIONS = [
    '@all Daily stand-up meeting.',
    '@all Meeting!',
]
FREQUENCY = 5  # read frequency of the last channel message
RECONNECT_FREQUENCY = 300

# dialogflow.cloud.google.com
AGENT_ANSWER = False
AGENT_TOKEN = '<token>'
AGENT_LANG = 'en'
AGENT_SESSION_ID = 'your_chat_name'

# taiga
TAIGA_HOST = 'http://taiga.host/'
TAIGA_USER = 'taiga_user'
TAIGA_PASSWORD = 'taiga_password'
TAIGA_TODAY_NOTIFICATION_TIME = '11:00'
TAIGA_EVE_NOTIFICATION_TIME = '15:00'
GIT_NOTIFICATION_TIME = '15:00'
TAIGA_THURSDAY_NOTIFICATION_TIME = '15:00'
TAIGA_FRIDAY_NOTIFICATION_TIME = '10:00'
TAIGA_NOTIFICATION_TITLE = '@all Sprint is ending soon. Unclosed stories:\n ```{json_data}```'

# site messages
SITE_MESSAGES_URL = 'https://qa.site.org/messages/'
SITE_BOT_NAME = 'qa.site.org'

# GitLab
GITLAB_URL = 'http://gitlab.example.test/'
GITLAB_READ_TOKEN = 'token'
PROJECT_ID = 11
WEEKS_TO_BECOME_OLD = 2

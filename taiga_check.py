from taiga import TaigaAPI
from settings import TAIGA_HOST, TAIGA_USER, TAIGA_PASSWORD

TAIGA_DATE_FORMAT = '%Y-%m-%d'


def taiga_pprint(json_taiga_data):
    _output = ''
    for sprint_name, sprint_data in json_taiga_data.items():
        _output += f'`{sprint_name}'
        _output += f" ({sprint_data['START']} | {sprint_data['FINISH']})`\n\n"
        for _type, data in sprint_data.items():
            if isinstance(data, dict) and data:
                _output += f'`{_type}:`\n'
                for user, stories in data.items():
                    _output += f'*{user}*:\n'
                    for story in stories:
                        if story[-1] == '.':
                            _output += f'\t- _{story}_\n'
                        else:
                            _output += f'\t- _{story}._\n'
                _output += '\n'
        _output += '\n'
    return _output


def not_closed_taiga_stories():
    try:
        api = TaigaAPI(host=TAIGA_HOST)
        api.auth(username=TAIGA_USER,
                 password=TAIGA_PASSWORD)
        not_closed_milestone_data = {}
        for milestone in api.milestones.list(closed=False):
            m_name = milestone.name
            not_closed_milestone_data[m_name] = {}
            not_closed_milestone_data[m_name]['START'] = milestone.estimated_start
            not_closed_milestone_data[m_name]['FINISH'] = milestone.estimated_finish
            not_closed_milestone_data[m_name]['STORIES'] = {}
            not_closed_milestone_data[m_name]['STORYLESS_TASKS'] = {}
            not_closed_milestone_data[m_name]['ISSUES'] = {}
            for story in milestone.user_stories:
                if not story.is_closed:
                    assigned_user = api.users.get(story.assigned_to).full_name if story.assigned_to else 'NOT ASSIGNED'
                    if assigned_user in not_closed_milestone_data[m_name]['STORIES'].keys():
                        not_closed_milestone_data[m_name]['STORIES'][assigned_user].append(story.subject)
                    else:
                        not_closed_milestone_data[m_name]['STORIES'][assigned_user] = [story.subject]
            for task in api.tasks.list(milestone=milestone.id):
                if not task.user_story and not task.is_closed:
                    assigned_user = api.users.get(task.assigned_to).full_name if task.assigned_to else 'NOT ASSIGNED'

                    if assigned_user in not_closed_milestone_data[m_name]['STORYLESS_TASKS'].keys():
                        not_closed_milestone_data[m_name]['STORYLESS_TASKS'][assigned_user].append(task.subject)
                    else:
                        not_closed_milestone_data[m_name]['STORYLESS_TASKS'][assigned_user] = [task.subject]
            for issue in api.issues.list(milestone=milestone.id):
                if not issue.is_closed:
                    assigned_user = api.users.get(issue.assigned_to).full_name if issue.assigned_to else 'NOT ASSIGNED'
                    if assigned_user in not_closed_milestone_data[m_name]['ISSUES'].keys():
                        not_closed_milestone_data[m_name]['ISSUES'][assigned_user].append(issue.subject)
                    else:
                        not_closed_milestone_data[m_name]['ISSUES'][assigned_user] = [issue.subject]
        return not_closed_milestone_data
    except Exception as e:
        return {'error': str(e)}


if __name__ == '__main__':
    # from pprint import pprint
    # pprint(not_closed_taiga_stories())
    from settings import TAIGA_NOTIFICATION_TITLE
    print(TAIGA_NOTIFICATION_TITLE.format(
        title='*test*', data=taiga_pprint(not_closed_taiga_stories())))

from taiga import TaigaAPI
from settings import TAIGA_HOST, TAIGA_USER, TAIGA_PASSWORD

TAIGA_DATE_FORMAT = '%Y-%m-%d'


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
            not_closed_milestone_data[m_name]['OPEN_STORIES'] = {}
            not_closed_milestone_data[m_name]['OPEN_ISSUES'] = {}
            for story in milestone.user_stories:
                if not story.is_closed:
                    assigned_user = api.users.get(story.assigned_to).full_name if story.assigned_to else 'NOT ASSIGNED'
                    if assigned_user in not_closed_milestone_data[m_name]['OPEN_STORIES'].keys():
                        not_closed_milestone_data[m_name]['OPEN_STORIES'][assigned_user].append(story.subject)
                    else:
                        not_closed_milestone_data[m_name]['OPEN_STORIES'][assigned_user] = [story.subject]
            for issue in api.issues.list(milestone=milestone.id):
                if not issue.is_closed:
                    assigned_user = api.users.get(issue.assigned_to).full_name if issue.assigned_to else 'NOT ASSIGNED'
                    if assigned_user in not_closed_milestone_data[m_name]['OPEN_ISSUES'].keys():
                        not_closed_milestone_data[m_name]['OPEN_ISSUES'][assigned_user].append(issue.subject)
                    else:
                        not_closed_milestone_data[m_name]['OPEN_ISSUES'][assigned_user] = [issue.subject]
        return not_closed_milestone_data
    except Exception as e:
        return {'error': str(e)}


if __name__ == '__main__':
    from pprint import pprint
    pprint(not_closed_taiga_stories())

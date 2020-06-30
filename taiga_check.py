from taiga import TaigaAPI
from settings import TAIGA_HOST, TAIGA_USER, TAIGA_PASSWORD


def not_closed_taiga_stories():
    try:
        api = TaigaAPI(host=TAIGA_HOST)
        api.auth(username=TAIGA_USER,
                 password=TAIGA_PASSWORD)
        not_closed_milestone_data = {}
        for milestone in api.milestones.list(closed=False):
            m_name = milestone.name
            not_closed_milestone_data[m_name] = {}
            for story in milestone.user_stories:
                if not story.is_closed:
                    assigned_user = 'NOT ASSIGNED'
                    if story.assigned_to:
                        assigned_user = api.users.get(story.assigned_to).full_name
                    if assigned_user in not_closed_milestone_data[m_name].keys():
                        not_closed_milestone_data[m_name][assigned_user].append(story.subject)
                    else:
                        not_closed_milestone_data[m_name][assigned_user] = [story.subject]
        return not_closed_milestone_data
    except Exception as e:
        return {'error': str(e)}


if __name__ == '__main__':
    print(not_closed_taiga_stories())

import gitlab
import datetime
from settings import GITLAB_URL, GITLAB_READ_TOKEN, PROJECT_ID, WEEKS_TO_BECOME_OLD

TIME_FORMAT = '%Y-%m-%dT%H:%M:%S'
WEEKS_TO_BECOME_OLD = datetime.timedelta(weeks=WEEKS_TO_BECOME_OLD)


def gitlab_connect():
    connection = gitlab.Gitlab(GITLAB_URL, private_token=GITLAB_READ_TOKEN)
    connection.auth()
    return connection


def gitlab_data():
    gl = gitlab_connect()
    project = gl.projects.get(id=PROJECT_ID)
    now = datetime.datetime.now()
    data = {}
    for branch in project.branches.list(all=True):
        if not branch.name.startswith('prod') and \
                not branch.name.startswith('stage') and \
                not branch.name.startswith('test'):
            committed_date = branch.attributes['commit']['committed_date']
            com_date = datetime.datetime.strptime(committed_date.split('.')[0], TIME_FORMAT)
            delta = now - com_date
            if delta > WEEKS_TO_BECOME_OLD:
                author = branch.attributes['commit']['committer_name']
                branch_data = {
                    'branch_name': branch.name,
                    'oldness': delta.days,
                    'merged': branch.merged,
                }
                if author in data.keys():
                    data[author].append(branch_data)
                else:
                    data[author] = [branch_data]
    return data


def git_pprint(git_data):
    output = ''
    for author_name, branches in git_data.items():
        output += f'*{author_name}:*\n'
        for branch in branches:
            output += f'\t- {branch["branch_name"]} (*{branch["oldness"]}*) {"[*merged*]" if branch["merged"] else ""}\n'
        output += '\n'
    return output


if __name__ == '__main__':
    # from pprint import pprint
    # pprint(gitlab_data())
    print(git_pprint(gitlab_data()))

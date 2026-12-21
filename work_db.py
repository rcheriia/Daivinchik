from db_sqlite import Table

col = {"caption": "TEXT", "media": "TEXT"}
users = Table("users", "Daivinchik.db", columns=col)
users.create_table()

def add_user(caption, media):
    med = '|'.join(media)
    users.add_value(["caption", "media"], (caption, med))

lst = []

def send_user():
    ls = users.get_all_rows('')
    for i in ls:
        if i[0] not in lst:
            caption, media = i
            media = list(map(lambda x: x.split('{'), media.split('|')))
            lst.append(caption)
            return caption, media
    return ['', []]

send_user()
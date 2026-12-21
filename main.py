import threading
import telebot
from telebot import types, apihelper
from telebot.types import InputMediaPhoto, InputMediaVideo
from work_db import send_user, add_user

API_TOKEN = 'token'

apihelper.SESSION_TIME_TO_LIVE = 5 * 60
bot = telebot.TeleBot(API_TOKEN, num_threads=8)

MEDIA_GROUP_DELAY = 0.6
media_groups = {}
global_lock = threading.Lock()

def get_main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(
        types.KeyboardButton("Добавить анкеты"),
        types.KeyboardButton("Смотреть анкеты")
    )
    return markup


def get_rating_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    buttons = [types.KeyboardButton(emoji) for emoji in ["❤️⭐", "❤️", "💌📹🎤", "👎", "💤"]]
    markup.add(*buttons)
    return markup


def get_after_add_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("Смотреть анкеты"))
    return markup


@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.send_message(message.chat.id, 'Бла бла', reply_markup=get_main_menu())


@bot.message_handler(content_types=['text'])
def handle_text(message):
    text = message.text
    chat_id = message.chat.id

    if text == "Добавить анкеты":
        bot.send_message(chat_id, 'Жду анкеты', reply_markup=get_after_add_menu())

    elif text in ["Смотреть анкеты", "❤️", "👎", "❤️⭐", "💌📹🎤"]:
        if text == "Смотреть анкеты":
            bot.send_message(chat_id, "🔍", reply_markup=get_rating_menu())

        caption, media = send_user()
        if not media:
            bot.send_message(chat_id, "Анкеты закончились", reply_markup=get_main_menu())
            return

        if len(media) > 1:
            album = []
            for i, (m_type, file_id) in enumerate(media):
                cap = caption if i == 0 else None
                if m_type == "photo":
                    album.append(InputMediaPhoto(file_id, caption=cap))
                else:
                    album.append(InputMediaVideo(file_id, caption=cap))

            bot.send_media_group(chat_id, album)
        else:
            m_type, file_id = media[0]
            if m_type == 'photo':
                bot.send_photo(chat_id, file_id, caption=caption)
            else:
                bot.send_video(chat_id, file_id, caption=caption)

    elif text == "💤":
        bot.send_message(chat_id, 'Вернёмся в меню', reply_markup=get_main_menu())


def process_media_group(group_id: str):
    with global_lock:
        data = media_groups.pop(group_id, None)

    if not data or not data["messages"]:
        return

    messages = sorted(data["messages"], key=lambda m: m.message_id)
    caption = next((m.caption for m in messages if m.caption), None)

    items = []
    for m in messages:
        if m.content_type == "photo":
            items.append(f"photo{{{m.photo[-1].file_id}")
        elif m.content_type == "video":
            items.append(f"video{{{m.video.file_id}")

    add_user(caption, items)
    chat_id = messages[0].chat.id
    bot.send_message(chat_id, "Анкета записана", reply_markup=get_after_add_menu())


@bot.message_handler(content_types=["photo", "video"])
def handle_media(message):
    group_id = message.media_group_id

    if not group_id:
        if message.content_type == "photo":
            item = f"photo{{{message.photo[-1].file_id}"
        else:
            item = f"video{{{message.video.file_id}"

        add_user(message.caption, [item])
        bot.send_message(message.chat.id, "Анкета записана", reply_markup=get_after_add_menu())
        return

    with global_lock:
        entry = media_groups.get(group_id)
        if entry is None:
            entry = {"messages": [], "timer": None}
            media_groups[group_id] = entry

        entry["messages"].append(message)

        if entry["timer"]:
            entry["timer"].cancel()

        timer = threading.Timer(MEDIA_GROUP_DELAY, process_media_group, args=(group_id,))
        timer.daemon = True
        entry["timer"] = timer
        timer.start()


if __name__ == '__main__':
    bot.infinity_polling(skip_pending=True)

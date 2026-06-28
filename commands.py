import asyncio
import datetime
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
import logging
from config import ADMIN_PASSWORD, USER_PASSWORD
from utils.admin_utils import get_admin_rank, is_admin, is_owner, set_rank, add_admin, save_admins, load_admins
from utils.user_utils import (
    add_user, remove_user, load_users, get_users_count,
    get_users_by_role, get_role_stats, get_role_names,
    update_user_role, get_user_role
)
from utils.file_utils import days_since_creation
from utils.requests_utils import (
    add_request, get_pending_requests, approve_request, reject_request,
    get_pending_count, get_request_by_user_id, load_requests
)
from .keyboards import get_main_keyboard

logger = logging.getLogger(__name__)
router = Router()
closed_mode = False

# Индексы ролей
ROLE_NAMES = {
    '0': 'Участник',
    '1': 'Небезопасный клиент',
    '2': 'Неприемлемый ник',
    '3': 'Временный статус (рест/нью)',
    '4': 'Администрация',
    '5': 'Администрация в ресте'
}

# Список ботов (добавлены вручную для красоты)
BOTS = [
    {'username': 'iris_cm_bot', 'full_name': 'Iris'},
    {'username': 'MafiososBot', 'full_name': 'Мафия'},
    {'username': 'igra_v_slovo_bot', 'full_name': 'Игра в слова'},
    {'username': 'ZazyvalaTag4Bot', 'full_name': 'Зазывала'}
]


# ============================================================
# 👥 КОМАНДЫ ДЛЯ ВСЕХ ПОЛЬЗОВАТЕЛЕЙ
# ============================================================

@router.message(Command('start'))
async def cmd_start(message: Message):
    user_id = message.from_user.id
    logger.info(f"👤 {message.from_user.full_name} (@{message.from_user.username}) нажал /start")

    request = get_request_by_user_id(user_id)
    status_text = ""
    if request:
        if request['status'] == 'pending':
            status_text = "\n\n📌 Ваша заявка рассматривается администрацией."
        elif request['status'] == 'approved':
            status_text = "\n\n✅ Ваша заявка одобрена!"
        elif request['status'] == 'rejected':
            status_text = "\n\n❌ Ваша заявка отклонена. Попробуйте подать новую."

    await message.answer(
        f"👋 Добро пожаловать!\n"
        f"Я единый бот для регистрации и управления.\n\n"
        f"Используйте кнопки внизу или команды /help{status_text}",
        reply_markup=get_main_keyboard(user_id)
    )


@router.message(Command('help'))
async def cmd_help(message: Message):
    user_id = message.from_user.id
    rank = get_admin_rank(user_id)
    is_admin_user = is_admin(user_id)

    help_text = (
        "📚 Доступные команды:\n\n"
        "/start – приветствие\n"
        "/help – эта справка\n"
        "/about – информация о флуд-чате\n"
        "/aboutme – ваши данные\n"
        "/members – список участников\n\n"
        "📝 Заявки:\n"
        "/apply [роль] [должность] – подать заявку\n\n"
        "🔐 Регистрация:\n"
        "/register_admin <пароль> – стать администратором\n"
        "/register_user <пароль> – стать участником\n"
    )

    if is_admin_user:
        help_text += (
            "\n🔐 Административные команды:\n"
            "/admins – список администраторов\n"
            "/users – список участников (полный)\n"
            "/adduser <id> – добавить участника по ID\n"
            "/removeuser <id> – удалить участника по ID\n"
            "/refresh – обновить список участников из файла\n"
            "/broadcast <текст> – рассылка всем участникам\n"
            "/unregister_admin – удалить себя из админов\n"
            "/unregister_user – удалить себя из участников\n"
            "/requests – список заявок (с кнопками)\n"
            "/approve <id> – одобрить заявку\n"
            "/reject <id> – отклонить заявку\n"
            "/roster – полный список с индексами\n"
            "/stats – статистика по ролям\n"
        )

    await message.answer(help_text, reply_markup=get_main_keyboard(user_id))

    import datetime  # Убедитесь, что импорт есть в начале файла

    @router.message(Command('about'))
    async def cmd_about(message: Message):
        user_id = message.from_user.id
        users_count = get_users_count()
        pending_count = get_pending_count()

        # ФИКСИРОВАННАЯ дата создания флуда
        flood_creation = datetime.date(2026, 5, 12)  # 12 мая 2026
        today = datetime.date.today()
        days = (today - flood_creation).days  # Считаем дни от фиксированной даты

        await message.answer(
            f"💬 <b>Информация о флуде (чате)</b>\n\n"
            f"👥 Участников: {users_count}\n"
            f"📅 Чату: {days} дн. (создан 12 мая 2026 года)\n"
            f"📝 Заявок в ожидании: {pending_count}\n\n"
        f"🔗 <b>Ссылка для просмотра инфо:</b>\n"
        f"👉 <a href='https://t.me/+p7g_-IQv-v5kYjgy'>Нажмите для просмотра</a>\n\n"
        f"📝 <b>Хотите вступить?</b>\n"
        f"Подайте заявку через /apply [роль] [должность]",
        parse_mode="HTML",
        reply_markup=get_main_keyboard(user_id),
        disable_web_page_preview=False
    )


@router.message(Command('aboutme'))
async def cmd_aboutme(message: Message):
    user = message.from_user
    rank = get_admin_rank(user.id)
    rank_name = {1: "👑 Владелец", 2: "🔐 Админ", 3: "🛡️ Модератор"}.get(rank, "👤 Нет")

    user_role = get_user_role(user.id)
    role_name = ROLE_NAMES.get(user_role, "Не определена") if user_role else "Не определена"

    request = get_request_by_user_id(user.id)
    status_text = ""
    if request:
        status_map = {
            'pending': '⏳ Ожидает рассмотрения',
            'approved': '✅ Одобрена',
            'rejected': '❌ Отклонена'
        }
        status_text = f"\n📝 Статус заявки: {status_map.get(request['status'], 'Неизвестно')}"
        if request['status'] == 'pending':
            status_text += f"\n📌 Роль: {request.get('role', 'Не указана')}"
            status_text += f"\n📌 Должность: {request.get('position', 'Не указана')}"

    await message.answer(
        f"📝 <b>Ваши данные</b>\n\n"
        f"👤 Имя: {user.full_name}\n"
        f"🔖 Юзернейм: @{user.username if user.username else 'не указан'}\n"
        f"🆔 ID: <code>{user.id}</code>\n"
        f"⭐ Ранг: {rank_name}\n"
        f"📌 Индекс: {role_name}{status_text}",
        parse_mode="HTML",
        reply_markup=get_main_keyboard(user.id)
    )


@router.message(Command('members'))
async def cmd_members(message: Message):
    user_id = message.from_user.id
    is_admin_user = is_admin(user_id)
    users = load_users()

    if not users:
        await message.answer("📭 В списке пока нет участников.")
        return

    if is_admin_user:
        text = f"👥 <b>Список участников (полный)</b>\n"
        text += f"📅 {datetime.date.today().strftime('%d.%m.%Y')}\n"
        text += f"👥 Всего: {len(users) + len(BOTS)}\n\n"

        text += "<b>Пользователи:</b>\n"
        for u in users:
            role_name = ROLE_NAMES.get(u.get('role', '0'), 'Неизвестно')
            username = f"@{u['username']}" if u['username'] else "без юзернейма"
            text += f"ID: <code>{u['id']}</code> | {username} | {u['full_name']} | {role_name}\n"

        text += f"\n<b>Боты:</b>\n"
        for bot in BOTS:
            text += f"@{bot['username']} | {bot['full_name']}\n"

        await message.answer(text, parse_mode="HTML", reply_markup=get_main_keyboard(user_id))
    else:
        names = get_role_names()
        bot_names = [bot['full_name'] for bot in BOTS]
        all_names = names + bot_names

        text = f"👥 <b>Занятые роли ({len(all_names)})</b>\n\n"
        for name in sorted(all_names):
            text += f"• {name}\n"

        await message.answer(text, parse_mode="HTML", reply_markup=get_main_keyboard(user_id))


@router.message(Command('roster'))
async def cmd_roster(message: Message):
    user_id = message.from_user.id

    if not is_admin(user_id):
        await message.answer("⛔ Доступ запрещён. Только для администраторов.")
        return

    users = load_users()

    if not users:
        await message.answer("📭 В списке пока нет участников.")
        return

    role_order = ['2', '4', '0', '1', '3', '5']

    roles = {}
    for u in users:
        role = u.get('role', '0')
        if role not in roles:
            roles[role] = []
        roles[role].append(u)

    text = f"📋 <b>Список на {datetime.date.today().strftime('%d.%m.%Y')}</b>\n"
    text += f"Версия 5.4.0.0 (отсортирован: 2→4→0→1→3→5)\n\n"

    counter = 1
    for role_key in role_order:
        if role_key in roles:
            for u in roles[role_key]:
                username = f"@{u['username']}" if u['username'] else "без юзернейма"
                extra = f" ({u.get('extra', '')})" if u.get('extra') else ""
                text += f"{counter}. (ind:{role_key}) {username} {u['full_name']}{extra}\n"
                counter += 1

    text += f"\n{counter}. Боты\n"
    text += f"{counter + 1}. Боты\n"
    text += f"{counter + 2}. Боты\n"
    text += f"{counter + 3}. Боты"

    await message.answer(text, parse_mode="HTML", reply_markup=get_main_keyboard(user_id))


@router.message(Command('stats'))
async def cmd_stats(message: Message):
    user_id = message.from_user.id

    if not is_admin(user_id):
        await message.answer("⛔ Доступ запрещён. Только для администраторов.")
        return

    stats = get_role_stats()
    total = get_users_count()

    text = f"📊 <b>Статистика по ролям</b>\n"
    text += f"📅 {datetime.date.today().strftime('%d.%m.%Y')}\n"
    text += f"👥 Всего: {total + len(BOTS)}\n\n"

    role_order = ['4', '2', '0', '1', '3', '5']
    for role_key in role_order:
        if role_key in stats:
            role_name = ROLE_NAMES.get(role_key, role_key)
            text += f"• {role_name}: {stats[role_key]}\n"

    text += f"\n🤖 Боты: {len(BOTS)}"

    await message.answer(text, parse_mode="HTML", reply_markup=get_main_keyboard(user_id))


# ============================================================
# 📝 ЗАЯВКИ
# ============================================================

@router.message(Command('apply'))
async def cmd_apply(message: Message):
    user = message.from_user

    if is_admin(user.id):
        await message.answer("ℹ️ Вы уже администратор! Заявка не требуется.")
        return

    parts = message.text.split(maxsplit=2)
    if len(parts) < 3:
        await message.answer(
            "❌ Используйте: /apply [роль] [должность]\n\n"
            "📌 Пример: /apply Джон Участник\n"
            "📌 Пример: /apply Лололошка Модер\n"
            "📌 Пример: /apply Джон Админ\n\n"
            "🏷️ Должности: Участник, Модер, Админ"
        )
        return

    role = parts[1]
    position = parts[2]

    valid_positions = ['Участник', 'Модер', 'Админ']
    if position not in valid_positions:
        await message.answer(
            f"❌ Неверная должность!\n\n"
            f"Доступные должности: {', '.join(valid_positions)}\n"
            f"📌 Пример: /apply Джон Участник"
        )
        return

    existing = get_request_by_user_id(user.id)
    if existing and existing['status'] == 'pending':
        await message.answer("⏳ У вас уже есть активная заявка! Ожидайте ответа администрации.")
        return
    if existing and existing['status'] == 'approved':
        await message.answer("✅ Ваша заявка уже одобрена!")
        return

    success = add_request(user.id, user.username, user.full_name, role, position)
    if success:
        await message.answer(
            f"✅ <b>Ваша заявка подана!</b>\n\n"
            f"📌 Роль: <b>{role}</b>\n"
            f"📌 Должность: <b>{position}</b>\n\n"
            f"Ожидайте ответа администрации.\n"
            f"Статус заявки можно проверить через /aboutme\n\n"
            f"💬 Информацию о чате можно посмотреть через /about",
            parse_mode="HTML",
            reply_markup=get_main_keyboard(user.id)
        )
        logger.info(f"📝 Новая заявка от {user.full_name} (@{user.username}) | Роль: {role} | Должность: {position}")

        if ADMIN_GROUP_ID and ADMIN_GROUP_ID != -1001234567890:
            try:
                pending_count = get_pending_count()
                await message.bot.send_message(
                    chat_id=ADMIN_GROUP_ID,
                    text=f"📝 <b>НОВАЯ ЗАЯВКА!</b>\n\n"
                         f"👤 Пользователь: {user.full_name}\n"
                         f"🔖 Юзернейм: @{user.username if user.username else 'не указан'}\n"
                         f"🆔 ID: <code>{user.id}</code>\n"
                         f"📌 Роль: <b>{role}</b>\n"
                         f"📌 Должность: <b>{position}</b>\n\n"
                         f"📊 Всего заявок в ожидании: {pending_count}\n"
                         f"💡 Используйте /requests для просмотра всех заявок.\n"
                         f"💡 /approve {user.id} — одобрить\n"
                         f"💡 /reject {user.id} — отклонить",
                    parse_mode="HTML"
                )
            except Exception as e:
                logger.error(f"❌ Ошибка уведомления в группе: {e}")
    else:
        await message.answer("❌ Ошибка при подаче заявки. Попробуйте позже.")


# ============================================================
# 🔐 РЕГИСТРАЦИЯ АДМИНИСТРАТОРОВ И УЧАСТНИКОВ
# ============================================================

@router.message(Command('register_admin'))
async def cmd_register_admin(message: Message):
    user = message.from_user
    parts = message.text.split(maxsplit=1)

    if len(parts) < 2:
        await message.answer("❌ Используйте: /register_admin <пароль>")
        return

    password = parts[1]

    if password != ADMIN_PASSWORD:
        await message.answer("❌ Неверный пароль для регистрации администратора.")
        logger.warning(f"⚠️ Неудачная попытка регистрации админа от {user.full_name}")
        return

    if is_admin(user.id):
        await message.answer("ℹ️ Вы уже администратор.")
        return

    success = add_admin(user.id, user.username, user.full_name)
    if success:
        rank = get_admin_rank(user.id)
        rank_name = "Владелец" if rank == 1 else "Админ"
        await message.answer(
            f"✅ Вы стали администратором!\n"
            f"Ваш ранг: {rank_name}\n"
            "Теперь вам доступны админ-команды.",
            reply_markup=get_main_keyboard(user.id)
        )
        logger.info(f"✅ НОВЫЙ АДМИН: {user.full_name} (@{user.username}) ID: {user.id}")
    else:
        await message.answer("❌ Ошибка регистрации. Попробуйте позже.")


@router.message(Command('register_user'))
async def cmd_register_user(message: Message):
    user = message.from_user
    parts = message.text.split(maxsplit=1)

    if len(parts) < 2:
        await message.answer("❌ Используйте: /register_user <пароль>")
        return

    password = parts[1]

    if password != USER_PASSWORD:
        await message.answer("❌ Неверный пароль для регистрации участника.")
        logger.warning(f"⚠️ Неудачная попытка регистрации участника от {user.full_name}")
        return

    if user.id in [u['id'] for u in load_users()]:
        await message.answer("ℹ️ Вы уже зарегистрированы как участник.")
        return

    success = add_user(user.id, user.username, user.full_name)
    if success:
        await message.answer(
            "✅ Вы успешно зарегистрированы как участник!",
            reply_markup=get_main_keyboard(user.id)
        )
        logger.info(f"✅ НОВЫЙ УЧАСТНИК: {user.full_name} (@{user.username}) ID: {user.id}")
    else:
        await message.answer("❌ Ошибка регистрации. Попробуйте позже.")


@router.message(Command('unregister_admin'))
async def cmd_unregister_admin(message: Message):
    user = message.from_user

    if not is_admin(user.id):
        await message.answer("⛔ Вы не администратор.")
        return

    if is_owner(user.id):
        await message.answer("⛔ Владелец не может удалить себя. Передайте права другому.")
        return

    admins = load_admins()
    new_admins = [a for a in admins if a['id'] != user.id]
    save_admins(new_admins)
    await message.answer(
        "✅ Вы удалены из списка администраторов.",
        reply_markup=get_main_keyboard(user.id)
    )
    logger.info(f"🔄 АДМИН {user.full_name} удалил себя")


@router.message(Command('unregister_user'))
async def cmd_unregister_user(message: Message):
    user = message.from_user

    if not remove_user(user.id):
        await message.answer("⛔ Вы не зарегистрированы как участник.")
        return

    await message.answer(
        "✅ Вы удалены из списка участников.",
        reply_markup=get_main_keyboard(user.id)
    )
    logger.info(f"🔄 УЧАСТНИК {user.full_name} удалил себя")


# ============================================================
# 📋 АДМИНИСТРАТИВНЫЕ КОМАНДЫ
# ============================================================

@router.message(Command('admins'))
async def cmd_admins(message: Message):
    user_id = message.from_user.id

    if not is_admin(user_id):
        await message.answer("⛔ Доступ запрещён.")
        return

    admins = load_admins()
    if not admins:
        await message.answer("📭 Нет администраторов.")
        return

    text = "👥 <b>Список администраторов:</b>\n\n"
    for a in admins:
        rank_name = {1: "👑 Владелец", 2: "🔐 Админ", 3: "🛡️ Модератор"}.get(a['rank'], "Неизвестно")
        username = f"@{a['username']}" if a['username'] else "без юзернейма"
        text += f"• {a['full_name']} ({username}) – {rank_name} (ID: <code>{a['id']}</code>)\n"

    await message.answer(text, parse_mode="HTML", reply_markup=get_main_keyboard(user_id))


@router.message(Command('users'))
async def cmd_users(message: Message):
    user_id = message.from_user.id

    if not is_admin(user_id):
        await message.answer("⛔ Доступ запрещён.")
        return

    users = load_users()
    if not users:
        await message.answer("📭 Нет участников.")
        return

    text = "👥 <b>Список участников (полный):</b>\n\n"
    for u in users:
        username = f"@{u['username']}" if u['username'] else "без юзернейма"
        role_name = ROLE_NAMES.get(u.get('role', '0'), 'Неизвестно')
        text += f"• {u['full_name']} ({username}) – {role_name} (ID: <code>{u['id']}</code>)\n"

    await message.answer(text, parse_mode="HTML", reply_markup=get_main_keyboard(user_id))


@router.message(Command('adduser'))
async def cmd_adduser(message: Message):
    user_id = message.from_user.id

    if not is_admin(user_id):
        await message.answer("⛔ Доступ запрещён.")
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("❌ Используйте: /adduser <id>")
        return

    try:
        new_user_id = int(parts[1])
    except ValueError:
        await message.answer("❌ Неверный ID. Введите число.")
        return

    users = load_users()
    for u in users:
        if u['id'] == new_user_id:
            await message.answer(f"ℹ️ Пользователь с ID {new_user_id} уже есть.")
            return

    if add_user(new_user_id, None, f"User {new_user_id}"):
        await message.answer(
            f"✅ Пользователь с ID {new_user_id} добавлен.",
            reply_markup=get_main_keyboard(user_id)
        )
        logger.info(f"Админ {user_id} добавил участника {new_user_id}")
    else:
        await message.answer("❌ Ошибка при добавлении.")


@router.message(Command('removeuser'))
async def cmd_removeuser(message: Message):
    user_id = message.from_user.id

    if not is_admin(user_id):
        await message.answer("⛔ Доступ запрещён.")
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("❌ Используйте: /removeuser <id>")
        return

    try:
        remove_user_id = int(parts[1])
    except ValueError:
        await message.answer("❌ Неверный ID. Введите число.")
        return

    if remove_user(remove_user_id):
        await message.answer(
            f"✅ Пользователь с ID {remove_user_id} удалён.",
            reply_markup=get_main_keyboard(user_id)
        )
        logger.info(f"Админ {user_id} удалил участника {remove_user_id}")
    else:
        await message.answer(f"❌ Пользователь с ID {remove_user_id} не найден.")


@router.message(Command('refresh'))
async def cmd_refresh(message: Message):
    user_id = message.from_user.id

    if not is_admin(user_id):
        await message.answer("⛔ Доступ запрещён.")
        return

    count = get_users_count()
    await message.answer(
        f"🔄 Список участников обновлён. Всего: {count} человек.",
        reply_markup=get_main_keyboard(user_id)
    )


# ============================================================
# 📝 КОМАНДЫ ДЛЯ РАБОТЫ С ЗАЯВКАМИ (только для админов)
# ============================================================

@router.message(Command('requests'))
async def cmd_requests(message: Message):
    user_id = message.from_user.id

    if not is_admin(user_id):
        await message.answer("⛔ Доступ запрещён.")
        return

    pending = get_pending_requests()
    if not pending:
        await message.answer("📭 Нет заявок в ожидании.")
        return

    buttons = []
    for req in pending:
        button_text = f"{req['full_name']} (@{req['username']}) - {req['role']}"
        callback_data = f"view_req_{req['user_id']}"
        buttons.append([InlineKeyboardButton(text=button_text, callback_data=callback_data)])

    buttons.append([InlineKeyboardButton(text="🔄 Обновить список", callback_data="refresh_requests")])

    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await message.answer(
        f"📝 <b>Заявки в ожидании ({len(pending)})</b>\n\n"
        f"Нажмите на заявку, чтобы управлять ею:",
        parse_mode="HTML",
        reply_markup=keyboard
    )


@router.callback_query(F.data == "refresh_requests")
async def refresh_requests(callback: CallbackQuery):
    await callback.answer()
    await cmd_requests(callback.message)
    await callback.message.delete()


@router.callback_query(F.data.startswith("view_req_"))
async def view_request(callback: CallbackQuery):
    await callback.answer()

    user_id = int(callback.data.split("_")[2])
    request = get_request_by_user_id(user_id)

    if not request or request['status'] != 'pending':
        await callback.message.edit_text(
            "❌ Заявка уже обработана или не существует.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_requests")]
            ])
        )
        return

    text = (
        f"📝 <b>Заявка</b>\n\n"
        f"👤 <b>Пользователь:</b> {request['full_name']}\n"
        f"🔖 <b>Юзернейм:</b> @{request['username'] if request['username'] else 'не указан'}\n"
        f"🆔 <b>ID:</b> <code>{request['user_id']}</code>\n"
        f"📌 <b>Роль:</b> {request['role']}\n"
        f"🏷️ <b>Должность:</b> {request['position']}\n"
        f"📊 <b>Статус:</b> ⏳ Ожидает рассмотрения"
    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Одобрить", callback_data=f"approve_req_{user_id}"),
            InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject_req_{user_id}")
        ],
        [InlineKeyboardButton(text="🔙 Назад к списку", callback_data="back_to_requests")]
    ])

    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)


@router.callback_query(F.data == "back_to_requests")
async def back_to_requests(callback: CallbackQuery):
    await callback.answer()
    await cmd_requests(callback.message)
    await callback.message.delete()


@router.callback_query(F.data.startswith("approve_req_"))
async def approve_request_button(callback: CallbackQuery):
    await callback.answer()

    user_id = int(callback.data.split("_")[2])
    request = get_request_by_user_id(user_id)

    if not request or request['status'] != 'pending':
        await callback.message.edit_text(
            "❌ Заявка уже обработана.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_requests")]
            ])
        )
        return

    if approve_request(user_id):
        try:
            await callback.bot.send_message(
                chat_id=user_id,
                text=f"✅ <b>Ваша заявка одобрена!</b>\n\n"
                     f"📌 Роль: {request['role']}\n"
                     f"📌 Должность: {request['position']}\n"
                     f"🎉 Добро пожаловать! Теперь вы можете использовать все возможности бота.",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.error(f"❌ Не удалось уведомить пользователя {user_id}: {e}")

        await callback.message.edit_text(
            f"✅ <b>Заявка одобрена!</b>\n\n"
            f"👤 Пользователь: {request['full_name']}\n"
            f"📌 Роль: {request['role']}\n"
            f"📌 Должность: {request['position']}",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="📋 К списку заявок", callback_data="back_to_requests")]
            ])
        )
        logger.info(f"✅ Админ {callback.from_user.id} одобрил заявку {user_id}")
    else:
        await callback.message.edit_text(
            "❌ Ошибка при одобрении заявки.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_requests")]
            ])
        )


@router.callback_query(F.data.startswith("reject_req_"))
async def reject_request_button(callback: CallbackQuery):
    await callback.answer()

    user_id = int(callback.data.split("_")[2])
    request = get_request_by_user_id(user_id)

    if not request or request['status'] != 'pending':
        await callback.message.edit_text(
            "❌ Заявка уже обработана.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_requests")]
            ])
        )
        return

    if reject_request(user_id):
        try:
            await callback.bot.send_message(
                chat_id=user_id,
                text=f"❌ <b>Ваша заявка отклонена.</b>\n\n"
                     f"📌 Роль: {request['role']}\n"
                     f"📌 Должность: {request['position']}\n"
                     f"💡 Попробуйте подать заявку ещё раз. Возможно, вы указали неверные данные.",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.error(f"❌ Не удалось уведомить пользователя {user_id}: {e}")

        await callback.message.edit_text(
            f"❌ <b>Заявка отклонена!</b>\n\n"
            f"👤 Пользователь: {request['full_name']}\n"
            f"📌 Роль: {request['role']}\n"
            f"📌 Должность: {request['position']}",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="📋 К списку заявок", callback_data="back_to_requests")]
            ])
        )
        logger.info(f"❌ Админ {callback.from_user.id} отклонил заявку {user_id}")
    else:
        await callback.message.edit_text(
            "❌ Ошибка при отклонении заявки.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_requests")]
            ])
        )


# ============================================================
# 📢 РАССЫЛКА ВСЕМ УЧАСТНИКАМ
# ============================================================

@router.message(Command('broadcast'))
async def cmd_broadcast(message: Message):
    user_id = message.from_user.id

    if not is_admin(user_id):
        await message.answer("⛔ Доступ запрещён. Только для администраторов.")
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer(
            "❌ Используйте: /broadcast <текст сообщения>\n\n"
            "📌 Пример: /broadcast Всем привет! Завтра встреча в 18:00"
        )
        return

    text = parts[1]
    users = load_users()

    if not users:
        await message.answer("📭 Нет зарегистрированных участников для рассылки.")
        return

    status_msg = await message.answer(f"📤 Начинаю рассылку {len(users)} участникам...")

    success_count = 0
    fail_count = 0
    failed_users = []

    for user in users:
        try:
            await message.bot.send_message(
                chat_id=user['id'],
                text=f"📢 <b>Объявление от администрации:</b>\n\n{text}",
                parse_mode="HTML"
            )
            success_count += 1
            await asyncio.sleep(0.05)
        except Exception as e:
            fail_count += 1
            failed_users.append(f"{user['id']} ({user['full_name']})")
            logger.error(f"❌ Не удалось отправить пользователю {user['id']}: {e}")

    report = (
        f"✅ <b>Рассылка завершена!</b>\n\n"
        f"📨 Отправлено: {success_count}\n"
        f"❌ Не доставлено: {fail_count}\n"
        f"👥 Всего участников: {len(users)}"
    )

    if failed_users and len(failed_users) <= 10:
        report += f"\n\n⚠️ Не доставлено:\n" + "\n".join(failed_users[:10])
    elif failed_users:
        report += f"\n\n⚠️ Не доставлено: {len(failed_users)} пользователей"

    await status_msg.edit_text(report, parse_mode="HTML")
    logger.info(f"📢 Админ {user_id} отправил рассылку. Успешно: {success_count}, Ошибок: {fail_count}")


# ============================================================
# 👑 КОМАНДЫ ТОЛЬКО ДЛЯ ВЛАДЕЛЬЦА
# ============================================================

@router.message(Command('setrank'))
async def cmd_setrank(message: Message):
    user_id = message.from_user.id

    if not is_owner(user_id):
        await message.answer("⛔ Только владелец может назначать ранги.")
        return

    parts = message.text.split(maxsplit=2)
    if len(parts) < 3:
        await message.answer("❌ Используйте: /setrank <id> <ранг>\nРанг: 1-владелец, 2-админ, 3-модер")
        return

    try:
        target_id = int(parts[1])
        rank = int(parts[2])
        if rank not in (1, 2, 3):
            await message.answer("❌ Ранг должен быть 1, 2 или 3.")
            return
        if set_rank(target_id, rank):
            await message.answer(
                f"✅ Ранг пользователя {target_id} изменён на {rank}.",
                reply_markup=get_main_keyboard(user_id)
            )
            logger.info(f"Владелец {user_id} изменил ранг {target_id} на {rank}")
        else:
            await message.answer(f"❌ Пользователь {target_id} не найден в списке админов.")
    except ValueError:
        await message.answer("❌ Неверный ID или ранг.")


@router.message(Command('close'))
async def cmd_close(message: Message):
    user_id = message.from_user.id

    if not is_owner(user_id):
        await message.answer("⛔ Только владелец может закрыть набор.")
        return

    global closed_mode
    closed_mode = True
    await message.answer(
        "🔒 Режим «набор закрыт» включён.",
        reply_markup=get_main_keyboard(user_id)
    )
    logger.info("Владелец включил режим закрытого набора")


@router.message(Command('open'))
async def cmd_open(message: Message):
    user_id = message.from_user.id

    if not is_owner(user_id):
        await message.answer("⛔ Только владелец может открыть набор.")
        return

    global closed_mode
    closed_mode = False
    await message.answer(
        "🔓 Режим «набор закрыт» выключен.",
        reply_markup=get_main_keyboard(user_id)
    )
    logger.info("Владелец выключил режим закрытого набора")


# ============================================================
# 📨 ОБРАБОТЧИКИ ОБЫЧНОЙ КЛАВИАТУРЫ (кнопки внизу)
# ============================================================

@router.message(F.text == "📚 Помощь")
async def btn_help(message: Message):
    await cmd_help(message)


@router.message(F.text == "ℹ️ О боте")
async def btn_about(message: Message):
    await cmd_about(message)


@router.message(F.text == "👤 Мои данные")
async def btn_aboutme(message: Message):
    await cmd_aboutme(message)


@router.message(F.text == "👥 Список админов")
async def btn_admins(message: Message):
    await cmd_admins(message)


@router.message(F.text == "👥 Список участников")
async def btn_users(message: Message):
    await cmd_users(message)


@router.message(F.text == "🔒 Закрыть набор")
async def btn_close(message: Message):
    await cmd_close(message)


@router.message(F.text == "🔓 Открыть набор")
async def btn_open(message: Message):
    await cmd_open(message)


@router.message(F.text == "📢 Рассылка")
async def btn_broadcast(message: Message):
    await message.answer(
        "📢 Чтобы отправить рассылку, используйте команду:\n"
        "/broadcast <текст сообщения>\n\n"
        "📌 Пример: /broadcast Всем привет!"
    )


@router.message(F.text == "📝 Подать заявку")
async def btn_apply(message: Message):
    await message.answer(
        "📝 Чтобы подать заявку, используйте команду:\n"
        "/apply [роль] [должность]\n\n"
        "📌 Пример: /apply Джон Участник\n"
        "📌 Пример: /apply Лололошка Модер\n"
        "📌 Пример: /apply Джон Админ\n\n"
        "🏷️ Должности: Участник, Модер, Админ"
    )


# ============================================================
# 🖱️ ОБРАБОТЧИКИ ИНЛАЙН-КЛАВИАТУРЫ (кнопки под сообщением)
# ============================================================

@router.callback_query(F.data == "help")
async def inline_help(callback):
    await callback.answer()
    await cmd_help(callback.message)
    await callback.message.delete()


@router.callback_query(F.data == "about")
async def inline_about(callback):
    await callback.answer()
    await cmd_about(callback.message)
    await callback.message.delete()


@router.callback_query(F.data == "aboutme")
async def inline_aboutme(callback):
    await callback.answer()
    await cmd_aboutme(callback.message)
    await callback.message.delete()


@router.callback_query(F.data == "admins")
async def inline_admins(callback):
    await callback.answer()
    await cmd_admins(callback.message)
    await callback.message.delete()


@router.callback_query(F.data == "users")
async def inline_users(callback):
    await callback.answer()
    await cmd_users(callback.message)
    await callback.message.delete()


@router.callback_query(F.data == "close")
async def inline_close(callback):
    await callback.answer()
    await cmd_close(callback.message)
    await callback.message.delete()


@router.callback_query(F.data == "open")
async def inline_open(callback):
    await callback.answer()
    await cmd_open(callback.message)
    await callback.message.delete()


# ============================================================
# 📨 ПЕРЕСЫЛКА СООБЩЕНИЙ УЧАСТНИКОВ В ГРУППУ АДМИНОВ
# ============================================================

from .forward import forward_to_admin_group, reply_from_admin_group


# ============================================================
# 🔇 ОБРАБОТЧИК ВСЕХ ОСТАЛЬНЫХ СООБЩЕНИЙ (МОЛЧИТ!!!)
# ============================================================

@router.message()
async def handle_any_message(message: Message):
    global closed_mode
    user_id = message.from_user.id

    if closed_mode and not is_admin(user_id):
        await message.answer("Извините, набор закрыт.")
        return

    logger.info(f"💬 Сообщение от {message.from_user.full_name} (ID: {user_id}): {message.text[:100]}...")
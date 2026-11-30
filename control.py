import logging
import asyncio
import re
import random
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton, ChatPermissions
from aiogram.utils import executor
from database import Database

API_TOKEN = '9278253085:AAEtM14ZAWRtogPRVs2qpu9vnF-JBgC_bXQ'
ADMIN_LOGIN = 'shaxriy177'
ADMIN_PASSWORD = 'shaxriy177'

logging.basicConfig(level=logging.INFO)
bot = Bot(token=API_TOKEN, parse_mode=types.ParseMode.HTML)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)
db = Database()

PENDING_CAPTCHAS = {}

class AdminState(StatesGroup):
    login = State()
    password = State()
    menu = State()
    add_word = State()
    del_word = State()
    broadcast = State()
    set_channel = State()
    add_trigger = State()
    edit_welcome = State()
    edit_goodbye = State()

def admin_main_keyboard():
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(
        KeyboardButton("📊 Guruhlar va Statistika"),
        KeyboardButton("📢 Barcha guruhlarga xabar"),
        KeyboardButton("🚫 Taqiqlangan so'zlar"),
        KeyboardButton("⚙️ Guruh sozlamalari"),
        KeyboardButton("📢 Majburiy kanal"),
        KeyboardButton("🤖 Avto-javob qo'shish"),
        KeyboardButton("📝 Kutib olish matni"),
        KeyboardButton("👋 Xayrlashish matni"),
        KeyboardButton("🚪 Paneldan chiqish")
    )
    return kb

def back_keyboard():
    return ReplyKeyboardMarkup(resize_keyboard=True).add(KeyboardButton("🔙 Bekor qilish"))

# Yordamchi: Foydalanuvchi adminmi yoki yo'qligini xatosiz tekshirish
async def is_admin(chat_id, user_id):
    if user_id == 1087968824: # Telegram Anonymous Admin bot ID
        return True
    try:
        member = await bot.get_chat_member(chat_id, user_id)
        return member.is_chat_admin()
    except:
        return False

# ================= ADMIN PANEL =================
@dp.message_handler(commands=['start'], state="*")
async def cmd_start(message: types.Message, state: FSMContext):
    await state.finish()
    if message.chat.type == 'private':
        ikb = InlineKeyboardMarkup()
        ikb.add(InlineKeyboardButton("🔐 Admin Panelga kirish", callback_data="admin_login"))
        await message.answer(
            f"Assalomu alaykum, <b>{message.from_user.full_name}</b>!\n"
            f"Men guruhlarni to'liq boshqaruvchi va himoya qiluvchi botman.\n\n"
            f"<b>Guruh ichidagi buyruqlar:</b>\n"
            f"• <code>/mute</code> — 2 soatga yozishdan cheklash\n"
            f"• <code>/unmute</code> — cheklovni yechish\n"
            f"• <code>/ban</code> — guruhdan haydash\n"
            f"• <code>/warn</code> — ogohlantirish berish\n"
            f"• <code>/clear</code> — oxirgi 50 ta xabarni tozalash\n"
            f"• <code>/top</code> — eng faol a'zolar reytingi\n"
            f"• <code>/info</code> — foydalanuvchi ma'lumoti\n"
            f"• <code>/report</code> — adminlarga shikoyat qilish",
            reply_markup=ikb
        )

@dp.callback_query_handler(text="admin_login", state="*")
async def start_login(call: types.CallbackQuery):
    await call.message.edit_text("👤 Admin <b>loginini</b> kiriting:")
    await AdminState.login.set()

@dp.message_handler(state=AdminState.login)
async def check_login(message: types.Message, state: FSMContext):
    if message.text == ADMIN_LOGIN:
        await message.answer("🔑 Endi <b>parolni</b> kiriting:")
        await AdminState.password.set()
    else:
        await message.answer("❌ Login xato! Qaytadan urinib ko'ring:")

@dp.message_handler(state=AdminState.password)
async def check_password(message: types.Message, state: FSMContext):
    try:
        await message.delete()
    except:
        pass
    if message.text == ADMIN_PASSWORD:
        await message.answer("✅ <b>Xush kelibsiz, Bosh Admin!</b>", reply_markup=admin_main_keyboard())
        await AdminState.menu.set()
    else:
        await message.answer("❌ Parol xato! Qaytadan kiriting:")

@dp.message_handler(text="🔙 Bekor qilish", state="*")
async def cancel_action(message: types.Message, state: FSMContext):
    await message.answer("Amal bekor qilindi.", reply_markup=admin_main_keyboard())
    await AdminState.menu.set()

@dp.message_handler(text="🚪 Paneldan chiqish", state=AdminState.menu)
async def logout_admin(message: types.Message, state: FSMContext):
    await state.finish()
    await message.answer("🔒 Admin paneldan chiqdingiz.", reply_markup=types.ReplyKeyboardRemove())

# 1. Statistika
@dp.message_handler(text="📊 Guruhlar va Statistika", state=AdminState.menu)
async def show_stats(message: types.Message):
    groups = db.get_all_groups()
    words = db.get_bad_words()
    text = f"📊 <b>Bot Statistikasi:</b>\n\n👥 Ulangan guruhlar: <b>{len(groups)} ta</b>\n🚫 Taqiqlangan so'zlar: <b>{len(words)} ta</b>\n\n"
    for i, g in enumerate(groups, 1):
        text += f"{i}. {g[1]} (<code>{g[0]}</code>)\n"
    await message.answer(text)

# 2. Taqiqlangan so'zlar
@dp.message_handler(text="🚫 Taqiqlangan so'zlar", state=AdminState.menu)
async def manage_bad_words(message: types.Message):
    words = db.get_bad_words()
    ikb = InlineKeyboardMarkup(row_width=2)
    ikb.add(
        InlineKeyboardButton("➕ So'z qo'shish", callback_data="add_bad_word"),
        InlineKeyboardButton("➖ So'z o'chirish", callback_data="del_bad_word")
    )
    words_str = ", ".join(words) if words else "Ro'yxat bo'sh"
    await message.answer(f"🚫 <b>Taqiqlangan so'zlar:</b>\n\n<code>{words_str}</code>", reply_markup=ikb)

@dp.callback_query_handler(text="add_bad_word", state=AdminState.menu)
async def ask_add_word(call: types.CallbackQuery):
    await call.message.answer("Qo'shmoqchi bo'lgan so'zni yozing:", reply_markup=back_keyboard())
    await AdminState.add_word.set()

@dp.message_handler(state=AdminState.add_word)
async def save_bad_word(message: types.Message, state: FSMContext):
    db.add_bad_word(message.text.strip())
    await message.answer(f"✅ '<b>{message.text}</b>' qo'shildi!", reply_markup=admin_main_keyboard())
    await AdminState.menu.set()

@dp.callback_query_handler(text="del_bad_word", state=AdminState.menu)
async def ask_del_word(call: types.CallbackQuery):
    await call.message.answer("O'chirmoqchi bo'lgan so'zni yozing:", reply_markup=back_keyboard())
    await AdminState.del_word.set()

@dp.message_handler(state=AdminState.del_word)
async def delete_bad_word(message: types.Message, state: FSMContext):
    db.remove_bad_word(message.text.strip())
    await message.answer(f"🗑 '<b>{message.text}</b>' o'chirildi!", reply_markup=admin_main_keyboard())
    await AdminState.menu.set()

# 3. Rassilka
@dp.message_handler(text="📢 Barcha guruhlarga xabar", state=AdminState.menu)
async def ask_broadcast(message: types.Message):
    await message.answer("Barcha guruhlarga yuboriladigan xabarni yuboring:", reply_markup=back_keyboard())
    await AdminState.broadcast.set()

@dp.message_handler(content_types=types.ContentTypes.ANY, state=AdminState.broadcast)
async def send_broadcast(message: types.Message, state: FSMContext):
    count = 0
    for g in db.get_all_groups():
        try:
            await message.copy_to(g[0])
            count += 1
            await asyncio.sleep(0.1)
        except:
            pass
    await message.answer(f"✅ Xabar <b>{count} ta</b> guruhga yuborildi!", reply_markup=admin_main_keyboard())
    await AdminState.menu.set()

# 4. Majburiy obuna kanali sozlash
@dp.message_handler(text="📢 Majburiy kanal", state=AdminState.menu)
async def ask_channel(message: types.Message):
    await message.answer(
        "Majburiy obuna uchun kanal usernamesini kiriting (masalan: <code>@mening_kanalim</code>).\n\n"
        "<i>Eslatma: Bot o'sha kanalda ADMIN bo'lishi shart! O'chirish uchun <code>off</code> deb yozing.</i>",
        reply_markup=back_keyboard()
    )
    await AdminState.set_channel.set()

@dp.message_handler(state=AdminState.set_channel)
async def save_channel(message: types.Message, state: FSMContext):
    text = message.text.strip()
    if text.lower() == 'off':
        db.set_global_channel('')
        await message.answer("❌ Majburiy obuna o'chirildi!", reply_markup=admin_main_keyboard())
    else:
        if not text.startswith('@'):
            text = '@' + text
        db.set_global_channel(text)
        await message.answer(f"✅ Majburiy obuna kanali <b>{text}</b> etib belgilandi!", reply_markup=admin_main_keyboard())
    await AdminState.menu.set()

# 5. Avto-javoblar qo'shish
@dp.message_handler(text="🤖 Avto-javob qo'shish", state=AdminState.menu)
async def ask_trigger(message: types.Message):
    replies = db.get_auto_replies()
    cur = "\n".join([f"• <code>{r[0]}</code> ➔ {r[1]}" for r in replies]) if replies else "Hozircha yo'q"
    await message.answer(
        f"<b>Mavjud avto-javoblar:</b>\n{cur}\n\n"
        f"Yangi qo'shish uchun <code>kalit so'z = javob matni</code> shaklida yozing.\n"
        f"<i>Masalan: <code>admin = Admin bilan bog'lanish: @username</code></i>\n"
        f"<i>Hammasini o'chirish uchun <code>clear</code> deb yozing.</i>",
        reply_markup=back_keyboard()
    )
    await AdminState.add_trigger.set()

@dp.message_handler(state=AdminState.add_trigger)
async def save_trigger(message: types.Message, state: FSMContext):
    if message.text.strip().lower() == 'clear':
        db.clear_auto_replies()
        await message.answer("🗑 Barcha avto-javoblar o'chirildi!", reply_markup=admin_main_keyboard())
        return await AdminState.menu.set()

    if '=' not in message.text:
        return await message.answer("❌ Xato format! <code>so'z = javob</code> ko'rinishida yozing:")
    
    trig, rep = message.text.split('=', 1)
    db.add_auto_reply(trig, rep)
    await message.answer(f"✅ Avto-javob saqlandi: <b>{trig.strip()}</b>", reply_markup=admin_main_keyboard())
    await AdminState.menu.set()

# 6. Kutib olish va Xayrlashish matnlari
@dp.message_handler(text="📝 Kutib olish matni", state=AdminState.menu)
async def ask_welcome(message: types.Message):
    await message.answer("Yangi kutib olish matnini yozing (<code>{name}</code> - ism):", reply_markup=back_keyboard())
    await AdminState.edit_welcome.set()

@dp.message_handler(state=AdminState.edit_welcome)
async def save_welcome(message: types.Message, state: FSMContext):
    for g in db.get_all_groups():
        db.update_setting(g[0], "welcome_text", message.text)
    await message.answer("✅ Kutib olish matni yangilandi!", reply_markup=admin_main_keyboard())
    await AdminState.menu.set()

@dp.message_handler(text="👋 Xayrlashish matni", state=AdminState.menu)
async def ask_goodbye(message: types.Message):
    await message.answer("Yangi xayrlashish matnini yozing (<code>{name}</code> - ism):", reply_markup=back_keyboard())
    await AdminState.edit_goodbye.set()

@dp.message_handler(state=AdminState.edit_goodbye)
async def save_goodbye(message: types.Message, state: FSMContext):
    for g in db.get_all_groups():
        db.update_setting(g[0], "goodbye_text", message.text)
    await message.answer("✅ Xayrlashish matni yangilandi!", reply_markup=admin_main_keyboard())
    await AdminState.menu.set()

# 7. Guruh sozlamalari
@dp.message_handler(text="⚙️ Guruh sozlamalari", state=AdminState.menu)
async def group_settings_list(message: types.Message):
    groups = db.get_all_groups()
    if not groups:
        return await message.answer("Hozircha bot birorta guruhga qo'shilmagan.")
    ikb = InlineKeyboardMarkup(row_width=1)
    for g in groups:
        ikb.add(InlineKeyboardButton(f"⚙️ {g[1]}", callback_data=f"cfg_{g[0]}"))
    await message.answer("Guruhni tanlang:", reply_markup=ikb)

@dp.callback_query_handler(lambda c: c.data.startswith("cfg_"), state=AdminState.menu)
async def configure_group(call: types.CallbackQuery):
    chat_id = int(call.data.split("_")[1])
    s = db.get_group_settings(chat_id)
    ikb = InlineKeyboardMarkup(row_width=1)
    ikb.add(
        InlineKeyboardButton(f"🤬 So'kinishga qarshi: {'✅' if s[4] else '❌'}", callback_data=f"tog_antimat_{chat_id}_{int(not s[4])}"),
        InlineKeyboardButton(f"🔗 Reklama taqiqi: {'✅' if s[5] else '❌'}", callback_data=f"tog_antilink_{chat_id}_{int(not s[5])}"),
        InlineKeyboardButton(f"👋 Kutib olish/Xayrlashish: {'✅' if s[6] else '❌'}", callback_data=f"tog_welcome_status_{chat_id}_{int(not s[6])}"),
        InlineKeyboardButton(f"🤖 Interaktiv Captcha: {'✅' if s[7] else '❌'}", callback_data=f"tog_captcha_status_{chat_id}_{int(not s[7])}"),
        InlineKeyboardButton(f"📢 Kanal nomidan yozish: {'✅ Bloklash' if s[8] else '❌ Ochiq'}", callback_data=f"tog_antilink_channel_{chat_id}_{int(not s[8])}"),
        InlineKeyboardButton(f"🖼 Stiker/GIF taqiqi: {'✅' if s[9] else '❌'}", callback_data=f"tog_antisticker_{chat_id}_{int(not s[9])}")
    )
    await call.message.edit_text(f"<b>{s[1]}</b> guruhi sozlamalari:", reply_markup=ikb)

@dp.callback_query_handler(lambda c: c.data.startswith("tog_"), state=AdminState.menu)
async def toggle_setting(call: types.CallbackQuery):
    parts = call.data.split("_")
    col = "_".join(parts[1:-2])
    chat_id = int(parts[-2])
    val = int(parts[-1])
    db.update_setting(chat_id, col, val)
    call.data = f"cfg_{chat_id}"
    await configure_group(call)

# ================= GURUH HODISALARI VA CAPTCHA =================
@dp.message_handler(content_types=types.ContentTypes.NEW_CHAT_MEMBERS)
async def on_user_join(message: types.Message):
    db.add_group(message.chat.id, message.chat.title)
    s = db.get_group_settings(message.chat.id)
    try:
        await message.delete()
    except:
        pass

    for member in message.new_chat_members:
        if member.is_bot:
            continue
        
        if s and s[7] == 1:
            try:
                await bot.restrict_chat_member(message.chat.id, member.id, ChatPermissions(can_send_messages=False))
                num1 = random.randint(1, 9)
                num2 = random.randint(1, 9)
                correct_ans = num1 + num2
                
                options = [correct_ans, correct_ans + 1, abs(correct_ans - 2)]
                if correct_ans in [0, 1]: options[2] = correct_ans + 3
                random.shuffle(options)
                
                PENDING_CAPTCHAS[member.id] = correct_ans
                
                ikb = InlineKeyboardMarkup(row_width=3)
                ikb.add(
                    InlineKeyboardButton(str(options[0]), callback_data=f"cap_{member.id}_{options[0]}"),
                    InlineKeyboardButton(str(options[1]), callback_data=f"cap_{member.id}_{options[1]}"),
                    InlineKeyboardButton(str(options[2]), callback_data=f"cap_{member.id}_{options[2]}")
                )
                
                msg = await message.answer(
                    f"Salom, <b>{member.full_name}</b>! Guruhimizga xush kelibsiz.\n"
                    f"Robot emasligingizni tasdiqlash uchun to'g'ri javobni tanlang:\n\n"
                    f"🧮 <b>{num1} + {num2} = ?</b>",
                    reply_markup=ikb
                )
                
                async def timeout_kick(u_id, c_id, m_id):
                    await asyncio.sleep(60)
                    if u_id in PENDING_CAPTCHAS:
                        PENDING_CAPTCHAS.pop(u_id, None)
                        try:
                            await bot.delete_message(c_id, m_id)
                            await bot.kick_chat_member(c_id, u_id)
                        except:
                            pass

                asyncio.create_task(timeout_kick(member.id, message.chat.id, msg.message_id))
            except Exception as e:
                logging.error(f"Captcha restrict error: {e}")
        elif s and s[6] == 1:
            text = s[2].replace("{name}", f"<b>{member.full_name}</b>")
            await message.answer(text)

@dp.callback_query_handler(lambda c: c.data.startswith("cap_"))
async def verify_interactive_captcha(call: types.CallbackQuery):
    parts = call.data.split("_")
    user_id = int(parts[1])
    selected_ans = int(parts[2])
    
    if call.from_user.id != user_id:
        return await call.answer("Bu test siz uchun emas!", show_alert=True)
    
    correct_ans = PENDING_CAPTCHAS.get(user_id)
    if selected_ans == correct_ans:
        try:
            await bot.restrict_chat_member(
                call.message.chat.id, user_id, 
                ChatPermissions(can_send_messages=True, can_send_media_messages=True, can_send_other_messages=True, can_add_web_page_previews=True)
            )
            PENDING_CAPTCHAS.pop(user_id, None)
            await call.message.edit_text(f"✅ <b>{call.from_user.full_name}</b> tasdiqlandi! Xush kelibsiz!")
        except Exception as e:
            logging.error(f"Captcha unrestrict error: {e}")
    else:
        await call.answer("❌ Noto'g'ri javob! Qaytadan urinib ko'ring.", show_alert=True)

@dp.message_handler(content_types=types.ContentTypes.LEFT_CHAT_MEMBER)
async def on_user_left(message: types.Message):
    s = db.get_group_settings(message.chat.id)
    try:
        await message.delete()
    except:
        pass
    if s and s[6] == 1 and not message.left_chat_member.is_bot:
        text = s[3].replace("{name}", f"<b>{message.left_chat_member.full_name}</b>")
        await message.answer(text)

# ================= GURUH BUYRUQLARI =================
@dp.message_handler(commands=['top'], chat_type=['group', 'supergroup'])
async def cmd_top_users(message: types.Message):
    top = db.get_top_users(message.chat.id)
    if not top:
        return await message.reply("Hozircha statistika shakllanmagan.")
    text = "🏆 <b>Guruhning eng faol 10 a'zosi:</b>\n\n"
    for i, u in enumerate(top, 1):
        text += f"{i}. <b>{u[0]}</b> — {u[1]} ta xabar\n"
    await message.reply(text)

@dp.message_handler(commands=['info'], chat_type=['group', 'supergroup'])
async def cmd_user_info(message: types.Message):
    target = message.reply_to_message.from_user if message.reply_to_message else message.from_user
    warns = db.get_warns(target.id, message.chat.id)
    msgs = db.get_user_stat(target.id, message.chat.id)
    await message.reply(
        f"👤 <b>Foydalanuvchi ma'lumotlari:</b>\n\n"
        f"• Ism: <b>{target.full_name}</b>\n"
        f"• ID: <code>{target.id}</code>\n"
        f"• Yozgan xabarlari: <b>{msgs} ta</b>\n"
        f"• Ogohlantirishlar (Warn): <b>{warns}/3</b>"
    )

@dp.message_handler(commands=['report'], chat_type=['group', 'supergroup'])
async def report_user(message: types.Message):
    if not message.reply_to_message:
        return await message.reply("Shikoyat qilish uchun qoida buzgan odamning xabariga <b>Reply</b> qilib <code>/report</code> yozing.")
    chat_admins = await bot.get_chat_administrators(message.chat.id)
    mentions = " ".join([f"@{a.user.username}" for a in chat_admins if not a.user.is_bot and a.user.username])
    await message.reply(f"🚨 <b>Adminlar diqqatiga!</b> Shikoyat kelib tushdi.\n{mentions}")

@dp.message_handler(commands=['mute', 'unmute', 'ban', 'warn', 'clear'], chat_type=['group', 'supergroup'])
async def group_admin_commands(message: types.Message):
    if not await is_admin(message.chat.id, message.from_user.id):
        try:
            await message.delete()
        except:
            pass
        return

    # Buyruq nomini xatosiz ajratib olish ('/mute' -> 'mute')
    cmd = message.text.split()[0].lstrip('/').split('@')[0].lower()

    if cmd == 'clear':
        msg_id = message.message_id
        for i in range(0, 50):
            try:
                await bot.delete_message(message.chat.id, msg_id - i)
            except:
                pass
        info_msg = await message.answer("🧹 Oxirgi 50 ta xabar tozalandi!")
        await asyncio.sleep(3)
        try:
            await info_msg.delete()
        except:
            pass
        return

    if not message.reply_to_message:
        return await message.reply("Ushbu buyruqni ishlatish uchun foydalanuvchi xabariga <b>Reply</b> qiling!")

    target = message.reply_to_message.from_user
    if await is_admin(message.chat.id, target.id):
        return await message.reply("❌ Guruh adminiga chora ko'rib bo'lmaydi!")

    try:
        if cmd == 'mute':
            until = datetime.now() + timedelta(hours=2)
            await bot.restrict_chat_member(message.chat.id, target.id, ChatPermissions(can_send_messages=False), until_date=until)
            await message.answer(f"🔇 <b>{target.full_name}</b> 2 soatga yozishdan cheklandi!")
        elif cmd == 'unmute':
            await bot.restrict_chat_member(message.chat.id, target.id, ChatPermissions(can_send_messages=True, can_send_media_messages=True, can_send_other_messages=True, can_add_web_page_previews=True))
            db.reset_warns(target.id, message.chat.id)
            await message.answer(f"🔊 <b>{target.full_name}</b> cheklovdan chiqarildi!")
        elif cmd == 'ban':
            await bot.kick_chat_member(message.chat.id, target.id)
            await message.answer(f"🚫 <b>{target.full_name}</b> guruhdan haydaldi!")
        elif cmd == 'warn':
            warns = db.add_warn(target.id, message.chat.id)
            if warns >= 3:
                await bot.kick_chat_member(message.chat.id, target.id)
                db.reset_warns(target.id, message.chat.id)
                await message.answer(f"🚫 <b>{target.full_name}</b> 3 ta ogohlantirish olgani uchun haydaldi!")
            else:
                await message.answer(f"⚠️ <b>{target.full_name}</b> ga ogohlantirish berildi ({warns}/3)")
    except Exception as e:
        await message.answer(f"❌ Xatolik yuz berdi! Menda kerakli admin huquqlari borligini tekshiring.")

# ================= ASOSIY XABAR FILTRI =================
@dp.message_handler(content_types=types.ContentTypes.ANY, chat_type=['group', 'supergroup'])
async def filter_group_messages(message: types.Message):
    db.add_group(message.chat.id, message.chat.title)
    s = db.get_group_settings(message.chat.id)
    
    # Statistika yozish
    if message.from_user and not message.from_user.is_bot:
        db.add_msg_stat(message.from_user.id, message.chat.id, message.from_user.full_name)

    # Adminlarni tekshirmaymiz
    if await is_admin(message.chat.id, message.from_user.id):
        return

    # 1. Kanal nomidan yozishni bloklash
    if s and s[8] == 1 and message.sender_chat and message.sender_chat.type == 'channel':
        try:
            await message.delete()
            return
        except:
            pass

    # 2. Majburiy obuna tekshiruvi
    if s and s[10]:
        channel = s[10]
        try:
            sub = await bot.get_chat_member(channel, message.from_user.id)
            if sub.status in ['left', 'kicked']:
                await message.delete()
                ikb = InlineKeyboardMarkup()
                ikb.add(InlineKeyboardButton("📢 Kanalga obuna bo'lish", url=f"https://t.me/{channel.lstrip('@')}"))
                warn_msg = await message.answer(
                    f"⚠️ <b>{message.from_user.full_name}</b>, guruhda yozish uchun avval {channel} kanaliga obuna bo'ling!",
                    reply_markup=ikb
                )
                await asyncio.sleep(15)
                await warn_msg.delete()
                return
        except Exception as e:
            logging.error(f"Majburiy obuna xatosi: {e}")

    # 3. Stiker va GIF taqiqi
    if s and s[9] == 1 and (message.sticker or message.animation):
        try:
            await message.delete()
            return
        except:
            pass

    text = (message.text or message.caption or "").lower()

    # 4. Avto-javoblar
    for trig, rep in db.get_auto_replies():
        if trig in text:
            await message.reply(rep)
            break

    violated = False
    reason = ""

    # 5. Reklama va silka tekshiruvi
    if s and s[5] == 1:
        if re.search(r'(https?://|t\.me/|@\w+)', text) or message.forward_from_chat:
            violated = True
            reason = "reklama/silka tarqatish"

    # 6. So'kinish tekshiruvi
    if not violated and s and s[4] == 1:
        for word in db.get_bad_words():
            if word in text:
                violated = True
                reason = "so'kinish"
                break

    if violated:
        try:
            await message.delete()
            warns = db.add_warn(message.from_user.id, message.chat.id)
            if warns >= 3:
                await bot.kick_chat_member(message.chat.id, message.from_user.id)
                db.reset_warns(message.from_user.id, message.chat.id)
                await message.answer(f"🚫 <b>{message.from_user.full_name}</b> 3 marta qoida buzgani ({reason}) uchun guruhdan haydaldi!")
            else:
                await message.answer(f"⚠️ <b>{message.from_user.full_name}</b>, {reason} taqiqlangan! Ogohlantirish: <b>{warns}/3</b>")
        except Exception as e:
            logging.error(f"Filter delete error: {e}")

if __name__ == '__main__':
    print("Bot muvaffaqiyatli ishga tushdi!")
    executor.start_polling(dp, skip_updates=True)

import asyncio
import logging
import sqlite3
import random
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

# ==========================================
# 1. BOT SOZLAMALARI VA TOKEN
# ==========================================
BOT_TOKEN = "8777882992:AAGOq_nTu0f5uYvsVIr-M4Up2tgkxOGzlNY" \
"8777882992:AAGOq_nTu0f5uYvsVIr-M4Up2tgkxOGzlNY"  # <--- Tokenni shu yerga qo'ying
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# ==========================================
# 2. FINITE STATE MACHINE (RO'YXATDAN O'TISH BOSQICHLARI)
# ==========================================
class RegisterStates(StatesGroup):
    language = State()
    name = State()
    age = State()
    gender = State()
    photo = State()

class SettingsStates(StatesGroup):
    change_lang = State()

# ==========================================
# 3. MA'LUMOTLAR BAZASI (SQLITE) FUNKSIYALARI
# ==========================================
def init_db():
    conn = sqlite3.connect("max_tanishuv_single.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            name TEXT,
            age INTEGER,
            gender TEXT,
            photo_id TEXT,
            lang TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS actions (
            from_id INTEGER,
            to_id INTEGER,
            action_type TEXT,
            PRIMARY KEY (from_id, to_id)
        )
    """)
    conn.commit()
    conn.close()

def add_user(user_id, username, name, age, gender, photo_id, lang):
    conn = sqlite3.connect("max_tanishuv_single.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO users (user_id, username, name, age, gender, photo_id, lang)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (user_id, username, name, age, gender, photo_id, lang))
    conn.commit()
    conn.close()

def get_user(user_id):
    conn = sqlite3.connect("max_tanishuv_single.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    return user

def delete_user(user_id):
    conn = sqlite3.connect("max_tanishuv_single.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM actions WHERE from_id = ? OR to_id = ?", (user_id, user_id))
    conn.commit()
    conn.close()

def update_lang(user_id, lang):
    conn = sqlite3.connect("max_tanishuv_single.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET lang = ? WHERE user_id = ?", (lang, user_id))
    conn.commit()
    conn.close()

def get_candidate(user_id, gender):
    conn = sqlite3.connect("max_tanishuv_single.db")
    cursor = conn.cursor()
    target_gender = "female" if gender == "male" else "male"
    cursor.execute("""
        SELECT * FROM users 
        WHERE gender = ? AND user_id != ? 
        AND user_id NOT IN (SELECT to_id FROM actions WHERE from_id = ?)
    """, (target_gender, user_id, user_id))
    candidates = cursor.fetchall()
    conn.close()
    if candidates:
        return random.choice(candidates)
    return None

def add_action(from_id, to_id, action_type):
    conn = sqlite3.connect("max_tanishuv_single.db")
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO actions (from_id, to_id, action_type) VALUES (?, ?, ?)", (from_id, to_id, action_type))
        conn.commit()
    except sqlite3.IntegrityError:
        pass
    is_match = False
    if action_type == 'like':
        cursor.execute("SELECT * FROM actions WHERE from_id = ? AND to_id = ? AND action_type = 'like'", (to_id, from_id))
        if cursor.fetchone():
            is_match = True
    conn.close()
    return is_match

def get_likers(user_id):
    conn = sqlite3.connect("max_tanishuv_single.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT users.* FROM users 
        JOIN actions ON users.user_id = actions.from_id 
        WHERE actions.to_id = ? AND actions.action_type = 'like'
    """, (user_id,))
    likers = cursor.fetchall()
    conn.close()
    return likers

# ==========================================
# 4. BOT MATNLARI LUG'ATI
# ==========================================
TEXTS = {
    "uz": {
        "start": "Xush kelibsiz! Botdan foydalanish uchun ro'yxatdan o'ting. Ismingizni kiriting:",
        "age": "Yoshingizni kiriting:",
        "gender": "Jinsingizni tanlang:",
        "photo": "Bitta aniq tushgan rasmingizni yuboring:",
        "menu": "Asosiy menyu",
        "search": "🔍 Qidirish",
        "likes": "❤️ Meni yoqtirganlar",
        "settings": "⚙️ Sozlamalar",
        "male": "O'g'il bola 👦",
        "female": "Qiz bola 👧",
        "profile_get": "👤 Profilini olish",
        "no_candidates": "Hozircha yangi profillar topilmadi. Keyinroq urinib ko'ring! 😔",
        "del_profile": "❌ Profilni o'chirish",
        "lang_change": "🌐 Tilni o'zgartirish",
        "profile_deleted": "Profiliz o'chirildi. Qayta start bosing."
    },
    "ru": {
        "start": "Добро пожаловать! Зарегистрируйтесь, чтобы продолжить. Введите ваше имя:",
        "age": "Введите ваш возраст:",
        "gender": "Выберите ваш пол:",
        "photo": "Отправьте одно четкое фото:",
        "menu": "Главное меню",
        "search": "🔍 Поиск",
        "likes": "❤️ Лайки",
        "settings": "⚙️ Настройки",
        "male": "Парень 👦",
        "female": "Девушка 👧",
        "profile_get": "👤 Получить профиль",
        "no_candidates": "Новых профилей пока нет. Попробуйте позже! 😔",
        "del_profile": "❌ Удалить профиль",
        "lang_change": "🌐 Изменить язык",
        "profile_deleted": "Ваш профиль удален. Нажмите /start снова."
    },
    "en": {
        "start": "Welcome! Please register to use the bot. Enter your name:",
        "age": "Enter your age:",
        "gender": "Select your gender:",
        "photo": "Send one clear photo of yourself:",
        "menu": "Main menu",
        "search": "🔍 Search",
        "likes": "❤️ Likes",
        "settings": "⚙️ Settings",
        "male": "Male 👦",
        "female": "Female 👧",
        "profile_get": "👤 Get profile",
        "no_candidates": "No new profiles found yet. Try again later! 😔",
        "del_profile": "❌ Delete Profile",
        "lang_change": "🌐 Change Language",
        "profile_deleted": "Profile deleted. Press /start again."
    }
}

def get_main_menu(lang):
    t = TEXTS[lang]
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text=t["search"])],
        [KeyboardButton(text=t["likes"]), KeyboardButton(text=t["settings"])]
    ], resize_keyboard=True)

# ==========================================
# 5. HANDLERLAR (BOT LOGIKASI)
# ==========================================
@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    user = get_user(message.from_user.id)
    if user:
        await message.answer(TEXTS[user[6]]["menu"], reply_markup=get_main_menu(user[6]))
    else:
        kb = ReplyKeyboardMarkup(keyboard=[
            [KeyboardButton(text="🇺🇿 O'zbekcha"), KeyboardButton(text="🇷🇺 Русский"), KeyboardButton(text="🇬🇧 English")]
        ], resize_keyboard=True)
        await message.answer("Tilni tanlang / Выберите язык / Choose language:", reply_markup=kb)
        await state.set_state(RegisterStates.language)

@dp.message(RegisterStates.language)
async def reg_lang(message: Message, state: FSMContext):
    lang_map = {"🇺🇿 O'zbekcha": "uz", "🇷🇺 Русский": "ru", "🇬🇧 English": "en"}
    lang = lang_map.get(message.text, "uz")
    await state.update_data(lang=lang)
    await message.answer(TEXTS[lang]["start"])
    await state.set_state(RegisterStates.name)

@dp.message(RegisterStates.name)
async def reg_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    data = await state.get_data()
    await message.answer(TEXTS[data['lang']]["age"])
    await state.set_state(RegisterStates.age)

@dp.message(RegisterStates.age)
async def reg_age(message: Message, state: FSMContext):
    data = await state.get_data()
    if not message.text.isdigit():
        await message.answer(TEXTS[data['lang']]["age"])
        return
    await state.update_data(age=int(message.text))
    lang = data['lang']
    kb = ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text=TEXTS[lang]["male"]), KeyboardButton(text=TEXTS[lang]["female"])]
    ], resize_keyboard=True)
    await message.answer(TEXTS[lang]["gender"], reply_markup=kb)
    await state.set_state(RegisterStates.gender)

@dp.message(RegisterStates.gender)
async def reg_gender(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data['lang']
    gender = "male" if message.text in [TEXTS["uz"]["male"], TEXTS["ru"]["male"], TEXTS["en"]["male"]] else "female"
    await state.update_data(gender=gender)
    await message.answer(TEXTS[lang]["photo"])
    await state.set_state(RegisterStates.photo)

@dp.message(RegisterStates.photo, F.photo)
async def reg_photo(message: Message, state: FSMContext):
    photo_id = message.photo[-1].file_id
    data = await state.get_data()
    
    add_user(
        user_id=message.from_user.id,
        username=message.from_user.username or "No_Username",
        name=data['name'],
        age=data['age'],
        gender=data['gender'],
        photo_id=photo_id,
        lang=data['lang']
    )
    await message.answer("🎉 Muvaffaqiyatli ro'yxatdan o'tdingiz!", reply_markup=get_main_menu(data['lang']))
    await state.clear()

# --- QIDIRISH (SEARCH) ---
@dp.message(F.text.in_([TEXTS["uz"]["search"], TEXTS["ru"]["search"], TEXTS["en"]["search"]]))
async def search_profiles(message: Message):
    user = get_user(message.from_user.id)
    if not user: return
    
    cand = get_candidate(user[0], user[4])
    if not cand:
        await message.answer(TEXTS[user[6]]["no_candidates"])
        return
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❤️ Like", callback_data=f"act_like_{cand[0]}"), InlineKeyboardButton(text="👎 Dislike", callback_data=f"act_dis_{cand[0]}")],
        [InlineKeyboardButton(text=TEXTS[user[6]]["profile_get"], callback_data=f"view_{cand[0]}")]
    ])
    await message.answer_photo(photo=cand[5], caption=f"👤 {cand[2]}, {cand[3]}", reply_markup=kb)

# --- HOMLIK VA BOSILADIGAN PROFIL LINKI FUNKSIYASI ---
@dp.callback_query(F.data.startswith("view_"))
async def handle_view(callback: CallbackQuery):
    target_id = int(callback.data.split("_")[1])
    target = get_user(target_id)
    
    me = get_user(callback.from_user.id)
    lang = me[6] if me else "uz"
    
    if target[1] != "No_Username":
        link_text = {
            "uz": f"👤 **{target[2]}** ning profili: [Telegramda ochish](https://t.me/{target[1]})",
            "ru": f"👤 Профиль **{target[2]}**: [Открыть в Telegram](https://t.me/{target[1]})",
            "en": f"👤 **{target[2]}**'s profile: [Open in Telegram](https://t.me/{target[1]})"
        }
        await callback.message.answer(link_text[lang], parse_mode="Markdown", disable_web_page_preview=True)
        await callback.answer()
    else:
        error_text = {
            "uz": "😔 Afsuski, bu foydalanuvchi Telegram sozlamalarida 'username' o'rnatmagan. Shuning uchun profilini berib bo'lmaydi.",
            "ru": "😔 К сожалению, этот пользователь не установил 'username' в настройках Telegram.",
            "en": "😔 Unfortunately, this user has not set a 'username' in Telegram settings."
        }
        await callback.answer(error_text[lang], show_alert=True)

# --- LIKE VA DISLIKE CHORALARI ---
@dp.callback_query(F.data.startswith("act_"))
async def handle_action(callback: CallbackQuery):
    _, action, target_id = callback.data.split("_")
    target_id = int(target_id)
    is_match = add_action(callback.from_user.id, target_id, action)
    await callback.answer()
    await callback.message.delete()
    
    if is_match and action == "like":
        me = get_user(callback.from_user.id)
        other = get_user(target_id)
        
        # O'zaro moslik (Match) topilganda ikkala tomonga ham chiroyli link yuborish
        await callback.message.answer(f"🎉 **Moslik topildi!** U ham sizni yoqtiradi!\n👤 Profili: [Telegramda ochish](https://t.me/{other[1]})", parse_mode="Markdown")
        try:
            await bot.send_message(target_id, f"🎉 **Moslik topildi!** U ham sizni yoqtiradi!\n👤 Profili: [Telegramda ochish](https://t.me/{me[1]})", parse_mode="Markdown")
        except: pass

# --- SIZNI YOQTIRGANLAR BO'LIMI ---
@dp.message(F.text.in_([TEXTS["uz"]["likes"], TEXTS["ru"]["likes"], TEXTS["en"]["likes"]]))
async def show_likes(message: Message):
    user = get_user(message.from_user.id)
    likers = get_likers(message.from_user.id)
    if not likers:
        await message.answer("Sizga hali hech kim layk bosmadi 🥺")
        return
    for cand in likers[:5]:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❤️ Like back", callback_data=f"act_like_{cand[0]}")],
            [InlineKeyboardButton(text=TEXTS[user[6]]["profile_get"], callback_data=f"view_{cand[0]}")]
        ])
        await message.answer_photo(photo=cand[5], caption=f"❤️ {cand[2]}, {cand[3]}", reply_markup=kb)

# --- SOZLAMALAR ---
@dp.message(F.text.in_([TEXTS["uz"]["settings"], TEXTS["ru"]["settings"], TEXTS["en"]["settings"]]))
async def open_settings(message: Message):
    user = get_user(message.from_user.id)
    kb = ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text=TEXTS[user[6]]["lang_change"])],
        [KeyboardButton(text=TEXTS[user[6]]["del_profile"])],
        [KeyboardButton(text=TEXTS[user[6]]["menu"])]
    ], resize_keyboard=True)
    await message.answer(TEXTS[user[6]]["settings"], reply_markup=kb)

@dp.message(F.text.in_([TEXTS["uz"]["del_profile"], TEXTS["ru"]["del_profile"], TEXTS["en"]["del_profile"]]))
async def handle_delete(message: Message):
    user = get_user(message.from_user.id)
    delete_user(message.from_user.id)
    await message.answer(TEXTS[user[6]]["profile_deleted"], reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="/start")]], resize_keyboard=True))

@dp.message(F.text.in_([TEXTS["uz"]["lang_change"], TEXTS["ru"]["lang_change"], TEXTS["en"]["lang_change"]]))
async def handle_lang_change(message: Message, state: FSMContext):
    kb = ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="🇺🇿 O'zbekcha"), KeyboardButton(text="🇷🇺 Русский"), KeyboardButton(text="🇬🇧 English")]
    ], resize_keyboard=True)
    await message.answer("Tanlang / Choose:", reply_markup=kb)
    await state.set_state(SettingsStates.change_lang)

@dp.message(SettingsStates.change_lang)
async def process_change_lang(message: Message, state: FSMContext):
    lang_map = {"🇺🇿 O'zbekcha": "uz", "🇷🇺 Русский": "ru", "🇬🇧 English": "en"}
    lang = lang_map.get(message.text, "uz")
    update_lang(message.from_user.id, lang)
    await state.clear()
    await message.answer(TEXTS[lang]["menu"], reply_markup=get_main_menu(lang))

# ==========================================
# 6. ISHGA TUSHIRISH (MAIN)
# ==========================================
async def main():
    logging.basicConfig(level=logging.INFO)
    init_db()
    print("Bot muvaffaqiyatli ishga tushdi...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
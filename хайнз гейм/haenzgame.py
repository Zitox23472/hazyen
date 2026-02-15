import logging
import random
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, ConversationHandler, MessageHandler, filters
import json
import os
import sys
import tempfile

# ========== СОСТОЯНИЯ ДЛЯ ВЫДАЧИ ДЕНЕГ И КАЗИНО ==========
WAITING_FOR_USER_ID, WAITING_FOR_AMOUNT, WAITING_FOR_CASINO_BET = range(3)

# ========== ПРОВЕРКА ВЕРСИИ PYTHON ==========
print(f"🔍 Python version: {sys.version}")
print(f"📁 Текущая папка: {os.getcwd()}")

# ========== НАСТРОЙКА ==========
# !!! ВСТАВЬТЕ СЮДА СВОИ ДАННЫЕ !!!
TOKEN = "8537217521:AAE6Ylb4VOPrU7cdUnXookHSAUrufkmM8_0"  # ВАШ ТОКЕН
ADMIN_ID = 1038948302  # ВАШ ID (который получили у @userinfobot)

# ========== ПРОВЕРКА ТОКЕНА ==========
if TOKEN == "YOUR_BOT_TOKEN_HERE" or len(TOKEN) < 10:
    print("❌ ОШИБКА: Токен не введен или слишком короткий!")
    print("📝 Как получить токен:")
    print("1. Напишите @BotFather в Telegram")
    print("2. Отправьте /newbot")
    print("3. Придумайте имя боту")
    print("4. Скопируйте токен (выглядит как: 1234567890:ABCdefGHIjklMNOpqrsTUVwxyz)")
    input("Нажмите Enter для выхода...")
    exit()

# ========== ПРОВЕРКА ADMING ID ==========
if ADMIN_ID == 123456789:
    print("❌ ОШИБКА: Не введен ваш Telegram ID!")
    print("📝 Как узнать свой ID:")
    print("1. Напишите @userinfobot в Telegram")
    print("2. Отправьте ему любое сообщение")
    print("3. Он пришлет ваш ID (число)")
    print("4. Вставьте это число в переменную ADMIN_ID")
    input("Нажмите Enter для выхода...")
    exit()

print("✅ Токен и ID проверены!")

# ========== ПРОВЕРКА УСТАНОВКИ БИБЛИОТЕК ==========
try:
    import telegram
    print(f"✅ Библиотека python-telegram-bot установлена (версия: {telegram.__version__})")
except ImportError:
    print("❌ ОШИБКА: Библиотека python-telegram-bot не установлена!")
    print("📝 Установите её командой:")
    print("pip install python-telegram-bot")
    input("Нажмите Enter для выхода...")
    exit()

print("🚀 Запуск бота...")

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ========== ОПРЕДЕЛЕНИЕ ПАПКИ ДЛЯ БАЗЫ ДАННЫХ ==========
# Пробуем разные варианты для сохранения файла
POSSIBLE_PATHS = [
    os.getcwd(),  # Текущая папка
    os.path.dirname(os.path.abspath(__file__)),  # Папка со скриптом
    tempfile.gettempdir(),  # Временная папка системы
    os.path.expanduser("~"),  # Домашняя папка пользователя
]

DATA_FILE = None
for path in POSSIBLE_PATHS:
    try:
        test_file = os.path.join(path, 'test_write.tmp')
        with open(test_file, 'w') as f:
            f.write('test')
        os.remove(test_file)
        DATA_FILE = os.path.join(path, 'game_data.json')
        print(f"✅ Найдена папка для записи: {path}")
        break
    except:
        continue

if DATA_FILE is None:
    # Если ни одна папка не подходит, используем временную
    DATA_FILE = os.path.join(tempfile.gettempdir(), 'game_data.json')
    print(f"⚠️ Использую временную папку: {tempfile.gettempdir()}")

print(f"📁 Файл базы данных: {DATA_FILE}")

class GameData:
    def __init__(self):
        self.users = {}
        self.load_data()
    
    def load_data(self):
        """Загрузка данных из файла с проверкой целостности"""
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, 'r', encoding='utf-8') as f:
                    file_content = f.read().strip()
                    if not file_content:  # Файл пустой
                        print(f"⚠️ Файл {DATA_FILE} пуст. Создаем новую базу данных.")
                        self.users = {}
                        self.save_data()
                        return
                    
                    self.users = json.loads(file_content)
                    if not isinstance(self.users, dict):
                        raise ValueError("Данные не являются словарем")
                    
                print(f"✅ База данных загружена из {DATA_FILE}. Найдено пользователей: {len(self.users)}")
                
            except (json.JSONDecodeError, ValueError) as e:
                print(f"❌ Ошибка: Файл {DATA_FILE} поврежден ({e}).")
                backup_file = f"{DATA_FILE}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                try:
                    if os.path.exists(DATA_FILE):
                        os.rename(DATA_FILE, backup_file)
                        print(f"💾 Создана резервная копия: {backup_file}")
                except:
                    pass
                
                print("📁 Создаем новую базу данных...")
                self.users = {}
                self.save_data()
                
            except Exception as e:
                print(f"❌ Ошибка при загрузке: {e}")
                self.users = {}
        else:
            print(f"📁 Файл {DATA_FILE} не найден. Будет создан новый.")
            self.users = {}
            self.save_data()
    
    def save_data(self):
        """Сохранение данных в файл"""
        try:
            # Создаем папку, если её нет
            os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
            
            with open(DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.users, f, ensure_ascii=False, indent=2)
            print(f"💾 Данные сохранены в {DATA_FILE}")
            return True
        except Exception as e:
            print(f"❌ Ошибка сохранения: {e}")
            # Пробуем сохранить во временную папку
            try:
                temp_file = os.path.join(tempfile.gettempdir(), 'game_data.json')
                with open(temp_file, 'w', encoding='utf-8') as f:
                    json.dump(self.users, f, ensure_ascii=False, indent=2)
                print(f"💾 Данные сохранены во временную папку: {temp_file}")
                return True
            except:
                return False
    
    def get_user(self, user_id):
        """Получение данных пользователя"""
        user_id = str(user_id)
        if user_id not in self.users:
            self.users[user_id] = {
                'balance': 0,
                'damage': 10,
                'crit_chance': 5,
                'multishot': 1,
                'total_damage_dealt': 0,
                'total_hits': 0,
                'last_hit': None,
                'username': None,
                'first_name': None,
                'last_seen': None,
                'has_strapon': False,
                'has_arthur': False,
                'has_slobody': False,
                'has_water_gun': False,
                'has_okak': False,
                'boss_hp': 100000,
                'last_boss_time': None,
                'rebirth_count': 0,
                'rebirth_damage_bonus': 0,
                'rebirth_coin_bonus': 0,
                'rebirth_price': 20000
            }
            self.save_data()
            print(f"👤 Создан новый пользователь: {user_id}")
        return self.users[user_id]
    
    def save_user(self, user_id, data):
        """Сохранение данных конкретного пользователя"""
        self.users[str(user_id)] = data
        return self.save_data()

# Создаем экземпляр класса
game_data = GameData()

# ========== МАГАЗИН ==========
SHOP_ITEMS = {
    'strapon': {
        'name': '🍆 СТРАПОН',
        'description': 'МОЩНОЕ ОРУЖИЕ! +20 урона к каждому удару, +2 монеты за удар',
        'price': 100,
        'emoji': '🍆',
        'damage_bonus': 20,
        'coin_bonus': 2
    },
    'arthur': {
        'name': '👑 АРТУР',
        'description': 'ЛЕГЕНДАРНОЕ ОРУЖИЕ! Артур говорит "Привет" после каждого удара! +50 урона, +5 монет за удар',
        'price': 500,
        'emoji': '👑',
        'damage_bonus': 50,
        'coin_bonus': 5,
        'greeting': 'Привет!'
    },
    'slobody': {
        'name': '📖 СЛОВО СЛАБОДЫ',
        'description': 'БОЖЕСТВЕННОЕ ОРУЖИЕ! Слово настолько сильное, что может убить! +100 урона к каждому удару, +10 монет за удар',
        'price': 1500,
        'emoji': '📖',
        'damage_bonus': 100,
        'coin_bonus': 10,
        'quote': 'Слово - это великая сила!'
    },
    'water_gun': {
        'name': '💧 ВОДНЫЙ ПИСТОЛЕТ',
        'description': 'СТРЕЛЯЕТ ЧЕМ-ТО ЖЕЛТЫМ... ХЗ ЧТО ЭТО! +299 урона к каждому удару, +29 монет за удар',
        'price': 2999,
        'emoji': '💧',
        'damage_bonus': 299,
        'coin_bonus': 29,
        'quote': 'ПШИК! ЧТО-ТО ЖЕЛТОЕ ВЫЛЕТЕЛО...'
    },
    'okak': {
        'name': '🦍 ОКАК',
        'description': 'ЫЫЫЫЫ ОКАК ЫЫЫЫЫ Я ДАУН! +1000 урона к каждому удару, +750 монет за удар',
        'price': 10000,
        'emoji': '🦍',
        'damage_bonus': 1000,
        'coin_bonus': 750,
        'quote': 'ЫЫЫЫЫ ОКАК ЫЫЫЫЫ Я ДАУН!'
    }
}

async def notify_admin(context, message):
    """Отправка уведомления админу"""
    try:
        await context.bot.send_message(chat_id=ADMIN_ID, text=message, parse_mode='HTML')
    except Exception as e:
        print(f"❌ Не удалось отправить уведомление админу: {e}")

# ========== ФУНКЦИЯ ГЛАВНОГО МЕНЮ ==========
async def show_main_menu(update_or_query, context, user, user_data, edit=False):
    """Показывает главное меню"""
    weapons = []
    if user_data['has_strapon']:
        weapons.append("🍆")
    if user_data['has_arthur']:
        weapons.append("👑")
    if user_data['has_slobody']:
        weapons.append("📖")
    if user_data['has_water_gun']:
        weapons.append("💧")
    if user_data['has_okak']:
        weapons.append("🦍")
    
    weapons_text = f" | Оружие: {' '.join(weapons)}" if weapons else ""
    
    menu_text = (
        f"<b>ГЛАВНОЕ МЕНЮ</b>\n\n"
        f"💰 Баланс: {user_data['balance']} 🪙{weapons_text}\n"
        f"🌀 Перерождений: {user_data['rebirth_count']} | +{user_data['rebirth_damage_bonus']}💪 +{user_data['rebirth_coin_bonus']}🪙\n"
    )
    
    keyboard = [
        [InlineKeyboardButton("🥊 УДАРИТЬ ХАЕНЗА", callback_data='hit')],
        [InlineKeyboardButton("👹 БИТВА С БОССОМ", callback_data='boss')],
        [InlineKeyboardButton("🛒 МАГАЗИН", callback_data='shop')],
        [InlineKeyboardButton("👤 ПРОФИЛЬ", callback_data='profile')],
        [InlineKeyboardButton("🌀 REBIRTH", callback_data='rebirth_menu')]
    ]
    
    if user.id == ADMIN_ID:
        keyboard.append([InlineKeyboardButton("👑 АДМИН ПАНЕЛЬ", callback_data='admin_panel')])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if edit:
        await update_or_query.edit_message_text(menu_text, parse_mode='HTML', reply_markup=reply_markup)
    else:
        await update_or_query.message.reply_text(menu_text, parse_mode='HTML', reply_markup=reply_markup)

# ========== СТАРТ ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user = update.effective_user
        user_data = game_data.get_user(user.id)
        
        user_data['username'] = user.username
        user_data['first_name'] = user.first_name
        user_data['last_seen'] = datetime.now().isoformat()
        game_data.save_user(user.id, user_data)
        
        await show_main_menu(update, context, user, user_data, edit=False)
        
        if user.id != ADMIN_ID:
            admin_msg = f"👤 Новый игрок: {user.first_name} (@{user.username})"
            await notify_admin(context, admin_msg)
        
        print(f"✅ Пользователь {user.first_name} (ID: {user.id}) запустил бота")
        
    except Exception as e:
        print(f"❌ Ошибка в start: {e}")
        await update.message.reply_text("Ошибка, попробуйте позже")

# ========== УДАР (ЧЕРЕЗ КОМАНДУ) ==========
async def hit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user = update.effective_user
        user_data = game_data.get_user(user.id)
        
        user_data['username'] = user.username
        user_data['first_name'] = user.first_name
        user_data['last_seen'] = datetime.now().isoformat()
        
        old_balance = user_data['balance']
        old_damage_total = user_data['total_damage_dealt']
        
        # Базовый урон + бонус от перерождений
        damage = user_data['damage'] + user_data['rebirth_damage_bonus'] + random.randint(-2, 3)
        damage = max(1, damage)
        
        hit_messages = []
        
        # Бонус от СТРАПОНА
        if user_data['has_strapon']:
            damage += SHOP_ITEMS['strapon']['damage_bonus']
        
        # Бонус от АРТУРА
        if user_data['has_arthur']:
            damage += SHOP_ITEMS['arthur']['damage_bonus']
            hit_messages.append(f"👑 АРТУР говорит: {SHOP_ITEMS['arthur']['greeting']}")
        
        # Бонус от СЛОВА СЛАБОДЫ
        if user_data['has_slobody']:
            damage += SHOP_ITEMS['slobody']['damage_bonus']
            hit_messages.append(f"📖 СЛОВО СЛАБОДЫ: {SHOP_ITEMS['slobody']['quote']}")
        
        # Бонус от ВОДНОГО ПИСТОЛЕТА
        if user_data['has_water_gun']:
            damage += SHOP_ITEMS['water_gun']['damage_bonus']
            hit_messages.append(f"💧 ВОДНЫЙ ПИСТОЛЕТ: {SHOP_ITEMS['water_gun']['quote']}")
        
        # Бонус от ОКАК
        if user_data['has_okak']:
            damage += SHOP_ITEMS['okak']['damage_bonus']
            hit_messages.append(f"🦍 ОКАК: {SHOP_ITEMS['okak']['quote']}")
        
        # Проверка на крит
        is_critical = random.randint(1, 100) <= user_data['crit_chance']
        if is_critical:
            damage = int(damage * 1.5)
            hit_messages.append(f"✨ КРИТИЧЕСКИЙ УДАР!")
        
        user_data['total_damage_dealt'] += damage
        user_data['total_hits'] += 1
        
        # Расчет монет + бонус от перерождений
        coins_earned = damage // 10 + user_data['rebirth_coin_bonus']
        if coins_earned < 1:
            coins_earned = 1
        
        # Бонусные монеты от оружия
        if user_data['has_strapon']:
            coins_earned += SHOP_ITEMS['strapon']['coin_bonus']
        
        if user_data['has_arthur']:
            coins_earned += SHOP_ITEMS['arthur']['coin_bonus']
        
        if user_data['has_slobody']:
            coins_earned += SHOP_ITEMS['slobody']['coin_bonus']
        
        if user_data['has_water_gun']:
            coins_earned += SHOP_ITEMS['water_gun']['coin_bonus']
        
        if user_data['has_okak']:
            coins_earned += SHOP_ITEMS['okak']['coin_bonus']
        
        user_data['balance'] += coins_earned
        user_data['last_hit'] = datetime.now().isoformat()
        
        game_data.save_user(user.id, user_data)
        
        main_hit_message = f"🥊 УДАР! +{damage} урона!"
        all_messages = [main_hit_message] + hit_messages
        
        response = (
            f"{chr(10).join(all_messages)}\n\n"
            f"💰 Урон: +{damage}\n"
            f"🪙 Монет: +{coins_earned}\n"
            f"━━━━━━━━━━━━━━\n"
            f"💵 Баланс: {old_balance} → {user_data['balance']} 🪙\n"
            f"📊 Общий урон: {old_damage_total} → {user_data['total_damage_dealt']}\n"
        )
        
        # КНОПКИ: ЕЩЁ УДАР и НАЗАД
        keyboard = [
            [InlineKeyboardButton("🥊 ЕЩЁ УДАР", callback_data='hit')],
            [InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(response, reply_markup=reply_markup)
        
        if user.id != ADMIN_ID:
            weapons = []
            if user_data['has_strapon']:
                weapons.append("🍆")
            if user_data['has_arthur']:
                weapons.append("👑")
            if user_data['has_slobody']:
                weapons.append("📖")
            if user_data['has_water_gun']:
                weapons.append("💧")
            if user_data['has_okak']:
                weapons.append("🦍")
            
            weapons_text = f" ({' '.join(weapons)})" if weapons else ""
            
            admin_msg = f"🥊 {user.first_name}{weapons_text}: +{damage} урона, +{coins_earned} монет"
            await notify_admin(context, admin_msg)
        
        print(f"✅ {user.first_name} нанес удар: {damage}")
        
    except Exception as e:
        print(f"❌ Ошибка в hit: {e}")
        await update.message.reply_text("Ошибка при ударе")

# ========== БИТВА С БОССОМ ==========
async def boss(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user = update.effective_user
        user_data = game_data.get_user(user.id)
        
        user_data['username'] = user.username
        user_data['first_name'] = user.first_name
        user_data['last_seen'] = datetime.now().isoformat()
        
        # Проверка КД
        if user_data['last_boss_time']:
            try:
                last_boss = datetime.fromisoformat(user_data['last_boss_time'])
                time_diff = datetime.now() - last_boss
                if time_diff < timedelta(minutes=15):
                    remaining = timedelta(minutes=15) - time_diff
                    minutes = remaining.seconds // 60
                    seconds = remaining.seconds % 60
                    
                    response = (
                        f"⏳ Босс еще не восстановился!\n"
                        f"Подожди {minutes} мин {seconds} сек"
                    )
                    
                    keyboard = [[InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]]
                    reply_markup = InlineKeyboardMarkup(keyboard)
                    
                    await update.message.reply_text(response, reply_markup=reply_markup)
                    return
            except:
                pass
        
        boss_hp = user_data.get('boss_hp', 100000)
        
        response = (
            f"👹 <b>БИТВА С БОССОМ ХАЕНЗОМ</b>\n\n"
            f"❤️ HP босса: {boss_hp}/100000\n\n"
            f"⚔️ Начинай атаковать!\n"
            f"💰 Награда за победу: 10000 🪙\n"
            f"⏳ Перезарядка: 15 минут"
        )
        
        keyboard = [
            [InlineKeyboardButton("⚔️ АТАКОВАТЬ БОССА", callback_data='boss_hit')],
            [InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(response, parse_mode='HTML', reply_markup=reply_markup)
        
    except Exception as e:
        print(f"❌ Ошибка в boss: {e}")

async def boss_hit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        query = update.callback_query
        await query.answer()
        
        user = query.from_user
        user_data = game_data.get_user(user.id)
        
        boss_hp = user_data.get('boss_hp', 100000)
        
        # Рассчитываем урон
        damage = user_data['damage'] + user_data['rebirth_damage_bonus'] + random.randint(-2, 3)
        damage = max(1, damage)
        
        hit_messages = []
        
        if user_data['has_strapon']:
            damage += SHOP_ITEMS['strapon']['damage_bonus']
        
        if user_data['has_arthur']:
            damage += SHOP_ITEMS['arthur']['damage_bonus']
            hit_messages.append(f"👑 {SHOP_ITEMS['arthur']['greeting']}")
        
        if user_data['has_slobody']:
            damage += SHOP_ITEMS['slobody']['damage_bonus']
            hit_messages.append(f"📖 {SHOP_ITEMS['slobody']['quote']}")
        
        if user_data['has_water_gun']:
            damage += SHOP_ITEMS['water_gun']['damage_bonus']
            hit_messages.append(f"💧 {SHOP_ITEMS['water_gun']['quote']}")
        
        if user_data['has_okak']:
            damage += SHOP_ITEMS['okak']['damage_bonus']
            hit_messages.append(f"🦍 {SHOP_ITEMS['okak']['quote']}")
        
        is_critical = random.randint(1, 100) <= user_data['crit_chance']
        if is_critical:
            damage = int(damage * 1.5)
            hit_messages.append(f"✨ КРИТ!")
        
        boss_hp -= damage
        
        user_data['total_damage_dealt'] += damage
        user_data['total_hits'] += 1
        
        if boss_hp <= 0:
            reward = 10000
            user_data['balance'] += reward
            user_data['boss_hp'] = 100000
            user_data['last_boss_time'] = datetime.now().isoformat()
            game_data.save_user(user.id, user_data)
            
            # Сообщение о победе
            victory_text = (
                f"👹 <b>ТЫ ПОБЕДИЛ БОССА ХАЕНЗА!</b>\n\n"
                f"{chr(10).join(hit_messages)}\n"
                f"💥 Финальный удар: {damage} урона\n"
                f"🏆 Босс повержен!\n\n"
                f"💰 Награда: +{reward} 🪙\n"
                f"💵 Баланс: {user_data['balance']} 🪙\n\n"
                f"⏳ Следующий босс через 15 минут"
            )
            
            # Отправляем сообщение о победе
            await query.edit_message_text(victory_text, parse_mode='HTML')
            
            # АВТОМАТИЧЕСКИ ВОЗВРАЩАЕМ В МЕНЮ
            await show_main_menu(query, context, user, user_data, edit=False)
            
        else:
            user_data['boss_hp'] = boss_hp
            game_data.save_user(user.id, user_data)
            
            hit_text = chr(10).join(hit_messages) + "\n" if hit_messages else ""
            
            response = (
                f"👹 <b>БИТВА С БОССОМ</b>\n\n"
                f"{hit_text}"
                f"💥 Ты нанес {damage} урона!\n"
                f"❤️ У босса осталось: {boss_hp}/100000 HP\n\n"
                f"⚔️ Продолжай атаковать!"
            )
            
            # КНОПКИ: ЕЩЁ УДАР и НАЗАД
            keyboard = [
                [InlineKeyboardButton("⚔️ ЕЩЁ УДАР", callback_data='boss_hit')],
                [InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(response, parse_mode='HTML', reply_markup=reply_markup)
        
        # Уведомление админу о победе
        if boss_hp <= 0 and user.id != ADMIN_ID:
            await notify_admin(context, f"👹 {user.first_name} победил БОССА и получил 10000 🪙")
        
    except Exception as e:
        print(f"❌ Ошибка в boss_hit: {e}")

# ========== МАГАЗИН ==========
async def shop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user = update.effective_user
        user_data = game_data.get_user(user.id)
        
        user_data['username'] = user.username
        user_data['first_name'] = user.first_name
        user_data['last_seen'] = datetime.now().isoformat()
        game_data.save_user(user.id, user_data)
        
        shop_message = (
            f"🏪 <b>МАГАЗИН И КАЗИНО</b>\n"
            f"💰 Твой баланс: {user_data['balance']} 🪙\n\n"
            f"━━━━━━━━━━━━━━\n"
            f"<b>🛒 ОРУЖИЕ:</b>\n\n"
        )
        
        keyboard = []
        
        # СТРАПОН
        if user_data['has_strapon']:
            shop_message += (
                f"{SHOP_ITEMS['strapon']['emoji']} <b>{SHOP_ITEMS['strapon']['name']}</b> ✅ КУПЛЕНО\n"
                f"Активно: +{SHOP_ITEMS['strapon']['damage_bonus']} урона, +{SHOP_ITEMS['strapon']['coin_bonus']} монеты\n\n"
            )
        else:
            shop_message += (
                f"{SHOP_ITEMS['strapon']['emoji']} <b>{SHOP_ITEMS['strapon']['name']}</b>\n"
                f"{SHOP_ITEMS['strapon']['description']}\n"
                f"💵 Цена: {SHOP_ITEMS['strapon']['price']} 🪙\n\n"
            )
            keyboard.append([
                InlineKeyboardButton(
                    f"{SHOP_ITEMS['strapon']['emoji']} Купить СТРАПОН за {SHOP_ITEMS['strapon']['price']} 🪙",
                    callback_data='buy_strapon'
                )
            ])
        
        # АРТУР
        if user_data['has_arthur']:
            shop_message += (
                f"{SHOP_ITEMS['arthur']['emoji']} <b>{SHOP_ITEMS['arthur']['name']}</b> ✅ КУПЛЕНО\n"
                f"Активно: +{SHOP_ITEMS['arthur']['damage_bonus']} урона, +{SHOP_ITEMS['arthur']['coin_bonus']} монет\n"
                f"👑 Артур говорит 'Привет' после каждого удара!\n\n"
            )
        else:
            shop_message += (
                f"{SHOP_ITEMS['arthur']['emoji']} <b>{SHOP_ITEMS['arthur']['name']}</b>\n"
                f"{SHOP_ITEMS['arthur']['description']}\n"
                f"💵 Цена: {SHOP_ITEMS['arthur']['price']} 🪙\n\n"
            )
            keyboard.append([
                InlineKeyboardButton(
                    f"{SHOP_ITEMS['arthur']['emoji']} Купить АРТУРА за {SHOP_ITEMS['arthur']['price']} 🪙",
                    callback_data='buy_arthur'
                )
            ])
        
        # СЛОВО СЛАБОДЫ
        if user_data['has_slobody']:
            shop_message += (
                f"{SHOP_ITEMS['slobody']['emoji']} <b>{SHOP_ITEMS['slobody']['name']}</b> ✅ КУПЛЕНО\n"
                f"Активно: +{SHOP_ITEMS['slobody']['damage_bonus']} урона, +{SHOP_ITEMS['slobody']['coin_bonus']} монет\n"
                f"📖 Слово настолько сильное, что может убить!\n\n"
            )
        else:
            shop_message += (
                f"{SHOP_ITEMS['slobody']['emoji']} <b>{SHOP_ITEMS['slobody']['name']}</b>\n"
                f"{SHOP_ITEMS['slobody']['description']}\n"
                f"💵 Цена: {SHOP_ITEMS['slobody']['price']} 🪙\n\n"
            )
            keyboard.append([
                InlineKeyboardButton(
                    f"{SHOP_ITEMS['slobody']['emoji']} Купить СЛОВО СЛАБОДЫ за {SHOP_ITEMS['slobody']['price']} 🪙",
                    callback_data='buy_slobody'
                )
            ])
        
        # ВОДНЫЙ ПИСТОЛЕТ
        if user_data['has_water_gun']:
            shop_message += (
                f"{SHOP_ITEMS['water_gun']['emoji']} <b>{SHOP_ITEMS['water_gun']['name']}</b> ✅ КУПЛЕНО\n"
                f"Активно: +{SHOP_ITEMS['water_gun']['damage_bonus']} урона, +{SHOP_ITEMS['water_gun']['coin_bonus']} монет\n"
                f"💧 Стреляет чем-то желтым... ХЗ ЧТО ЭТО!\n\n"
            )
        else:
            shop_message += (
                f"{SHOP_ITEMS['water_gun']['emoji']} <b>{SHOP_ITEMS['water_gun']['name']}</b>\n"
                f"{SHOP_ITEMS['water_gun']['description']}\n"
                f"💵 Цена: {SHOP_ITEMS['water_gun']['price']} 🪙\n\n"
            )
            keyboard.append([
                InlineKeyboardButton(
                    f"{SHOP_ITEMS['water_gun']['emoji']} Купить ВОДНЫЙ ПИСТОЛЕТ за {SHOP_ITEMS['water_gun']['price']} 🪙",
                    callback_data='buy_water_gun'
                )
            ])
        
        # ОКАК
        if user_data['has_okak']:
            shop_message += (
                f"{SHOP_ITEMS['okak']['emoji']} <b>{SHOP_ITEMS['okak']['name']}</b> ✅ КУПЛЕНО\n"
                f"Активно: +{SHOP_ITEMS['okak']['damage_bonus']} урона, +{SHOP_ITEMS['okak']['coin_bonus']} монет\n"
                f"🦍 ЫЫЫЫЫ ОКАК ЫЫЫЫЫ Я ДАУН!\n\n"
            )
        else:
            shop_message += (
                f"{SHOP_ITEMS['okak']['emoji']} <b>{SHOP_ITEMS['okak']['name']}</b>\n"
                f"{SHOP_ITEMS['okak']['description']}\n"
                f"💵 Цена: {SHOP_ITEMS['okak']['price']} 🪙\n\n"
            )
            keyboard.append([
                InlineKeyboardButton(
                    f"{SHOP_ITEMS['okak']['emoji']} Купить ОКАК за {SHOP_ITEMS['okak']['price']} 🪙",
                    callback_data='buy_okak'
                )
            ])
        
        # КАЗИНО
        shop_message += f"━━━━━━━━━━━━━━\n<b>🎰 КАЗИНО:</b>\n\n"
        keyboard.append([InlineKeyboardButton("🎰 MELLSTROY GAME", callback_data='mellstroy_casino')])
        
        keyboard.append([InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(shop_message, parse_mode='HTML', reply_markup=reply_markup)
        
    except Exception as e:
        print(f"❌ Ошибка в shop: {e}")

# ========== КАЗИНО MELLSTROY GAME ==========
async def mellstroy_casino(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Вход в казино Mellstroy Game"""
    try:
        if update.callback_query:
            query = update.callback_query
            await query.answer()
            user = query.from_user
            message = query.message
            is_callback = True
        else:
            user = update.effective_user
            message = update.message
            is_callback = False
        
        user_data = game_data.get_user(user.id)
        
        casino_message = (
            f"🎰 <b>MELLSTROY GAME</b> 🎰\n\n"
            f"💰 Твой баланс: {user_data['balance']} 🪙\n\n"
            f"Правила игры:\n"
            f"• Ты называешь сумму ставки\n"
            f"• Шанс 50/50 - либо удвоишь, либо проиграешь\n"
            f"• Баланс не может уйти в минус\n\n"
            f"<b>Введи число (ставку):</b>"
        )
        
        keyboard = [[InlineKeyboardButton("🔙 НАЗАД В МАГАЗИН", callback_data='shop')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if is_callback:
            await query.edit_message_text(casino_message, parse_mode='HTML', reply_markup=reply_markup)
        else:
            await message.reply_text(casino_message, parse_mode='HTML', reply_markup=reply_markup)
        
        context.user_data['awaiting_casino_bet'] = True
        
    except Exception as e:
        print(f"❌ Ошибка в mellstroy_casino: {e}")

# ========== REBIRTH (ПЕРЕРОЖДЕНИЕ) ==========
async def rebirth_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Меню перерождения"""
    try:
        if update.callback_query:
            query = update.callback_query
            await query.answer()
            user = query.from_user
            message = query.message
            is_callback = True
        else:
            user = update.effective_user
            message = update.message
            is_callback = False
        
        user_data = game_data.get_user(user.id)
        
        rebirth_message = (
            f"🌀 <b>REBIRTH (ПЕРЕРОЖДЕНИЕ)</b> 🌀\n\n"
            f"💰 Твой баланс: {user_data['balance']} 🪙\n"
            f"📊 Перерождений: {user_data['rebirth_count']}\n"
            f"💪 Текущий бонус урона: +{user_data['rebirth_damage_bonus']}\n"
            f"🪙 Текущий бонус монет: +{user_data['rebirth_coin_bonus']}\n\n"
            f"━━━━━━━━━━━━━━\n"
            f"<b>ЦЕНА СЛЕДУЮЩЕГО ПЕРЕРОЖДЕНИЯ:</b> {user_data['rebirth_price']} 🪙\n\n"
            f"<b>ЧТО ДАЕТ ПЕРЕРОЖДЕНИЕ:</b>\n"
            f"• Сбрасывает всю статистику (урон, монеты, оружие)\n"
            f"• Увеличивает базовый урон на +70\n"
            f"• Увеличивает бонус монет на +30\n"
            f"• Цена следующего перерождения увеличивается на 10000\n\n"
            f"<b>Ты готов начать новую жизнь?</b>"
        )
        
        keyboard = [
            [InlineKeyboardButton("✅ СОВЕРШИТЬ REBIRTH", callback_data='do_rebirth')],
            [InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if is_callback:
            await query.edit_message_text(rebirth_message, parse_mode='HTML', reply_markup=reply_markup)
        else:
            await message.reply_text(rebirth_message, parse_mode='HTML', reply_markup=reply_markup)
        
    except Exception as e:
        print(f"❌ Ошибка в rebirth_menu: {e}")

async def do_rebirth(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Совершение перерождения"""
    try:
        query = update.callback_query
        await query.answer()
        
        user = query.from_user
        user_data = game_data.get_user(user.id)
        
        # Проверяем, хватает ли монет
        if user_data['balance'] < user_data['rebirth_price']:
            await query.edit_message_text(
                f"❌ <b>Недостаточно монет для перерождения!</b>\n\n"
                f"💵 Нужно: {user_data['rebirth_price']} 🪙\n"
                f"💰 У тебя: {user_data['balance']} 🪙\n\n"
                f"🦍 Иди работай, неудачник!",
                parse_mode='HTML'
            )
            
            keyboard = [[InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text("Вернуться в меню?", reply_markup=reply_markup)
            return
        
        # Списываем монеты
        user_data['balance'] -= user_data['rebirth_price']
        
        # Увеличиваем счетчик перерождений
        user_data['rebirth_count'] += 1
        
        # Увеличиваем бонусы
        user_data['rebirth_damage_bonus'] += 70
        user_data['rebirth_coin_bonus'] += 30
        
        # Увеличиваем цену следующего перерождения
        user_data['rebirth_price'] += 10000
        
        # СБРАСЫВАЕМ ВСЮ СТАТИСТИКУ:
        # Сбрасываем оружие
        user_data['has_strapon'] = False
        user_data['has_arthur'] = False
        user_data['has_slobody'] = False
        user_data['has_water_gun'] = False
        user_data['has_okak'] = False
        
        # Сбрасываем базовый урон (НОВЫЙ базовый урон = 10 + бонус от перерождений)
        user_data['damage'] = 10
        
        # Сбрасываем статистику босса
        user_data['boss_hp'] = 100000
        user_data['last_boss_time'] = None
        
        # НЕ сбрасываем total_damage_dealt и total_hits - пусть остаются для истории
        
        game_data.save_user(user.id, user_data)
        
        # Сообщение о перерождении
        rebirth_text = (
            f"✨ <b>ТЫ СОВЕРШИЛ ПЕРЕРОЖДЕНИЕ!</b> ✨\n\n"
            f"🌀 Уровень перерождения: {user_data['rebirth_count']}\n\n"
            f"<b>НОВЫЕ БОНУСЫ:</b>\n"
            f"💪 +{user_data['rebirth_damage_bonus']} к базовому урону\n"
            f"🪙 +{user_data['rebirth_coin_bonus']} к монетам за удар\n\n"
            f"<b>ЧТО СБРОСИЛОСЬ:</b>\n"
            f"• Все оружие\n"
            f"• Баланс (было потрачено {user_data['rebirth_price'] - 10000} 🪙)\n"
            f"• HP босса\n\n"
            f"<b>ЦЕНА СЛЕДУЮЩЕГО ПЕРЕРОЖДЕНИЯ:</b> {user_data['rebirth_price']} 🪙\n\n"
            f"🦍 Ну ты и даун, снова все сначала!"
        )
        
        keyboard = [[InlineKeyboardButton("🔙 В ГЛАВНОЕ МЕНЮ", callback_data='back_to_main')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(rebirth_text, parse_mode='HTML', reply_markup=reply_markup)
        
        # Уведомление админу
        if user.id != ADMIN_ID:
            await notify_admin(context, f"🌀 {user.first_name} совершил {user_data['rebirth_count']}-е перерождение!")
        
    except Exception as e:
        print(f"❌ Ошибка в do_rebirth: {e}")

# ========== ПРОФИЛЬ ==========
async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user = update.effective_user
        user_data = game_data.get_user(user.id)
        
        user_data['username'] = user.username
        user_data['first_name'] = user.first_name
        user_data['last_seen'] = datetime.now().isoformat()
        game_data.save_user(user.id, user_data)
        
        # Статус оружия
        strapon_status = "✅ ЕСТЬ" if user_data['has_strapon'] else "❌ НЕТ"
        arthur_status = "✅ ЕСТЬ" if user_data['has_arthur'] else "❌ НЕТ"
        slobody_status = "✅ ЕСТЬ" if user_data['has_slobody'] else "❌ НЕТ"
        water_gun_status = "✅ ЕСТЬ" if user_data['has_water_gun'] else "❌ НЕТ"
        okak_status = "✅ ЕСТЬ" if user_data['has_okak'] else "❌ НЕТ"
        
        # Считаем общий бонус от оружия
        total_weapon_damage_bonus = 0
        total_weapon_coin_bonus = 0
        
        if user_data['has_strapon']:
            total_weapon_damage_bonus += SHOP_ITEMS['strapon']['damage_bonus']
            total_weapon_coin_bonus += SHOP_ITEMS['strapon']['coin_bonus']
        
        if user_data['has_arthur']:
            total_weapon_damage_bonus += SHOP_ITEMS['arthur']['damage_bonus']
            total_weapon_coin_bonus += SHOP_ITEMS['arthur']['coin_bonus']
        
        if user_data['has_slobody']:
            total_weapon_damage_bonus += SHOP_ITEMS['slobody']['damage_bonus']
            total_weapon_coin_bonus += SHOP_ITEMS['slobody']['coin_bonus']
        
        if user_data['has_water_gun']:
            total_weapon_damage_bonus += SHOP_ITEMS['water_gun']['damage_bonus']
            total_weapon_coin_bonus += SHOP_ITEMS['water_gun']['coin_bonus']
        
        if user_data['has_okak']:
            total_weapon_damage_bonus += SHOP_ITEMS['okak']['damage_bonus']
            total_weapon_coin_bonus += SHOP_ITEMS['okak']['coin_bonus']
        
        # Информация о боссе
        boss_hp = user_data.get('boss_hp', 100000)
        boss_status = f"{boss_hp}/100000 HP"
        if boss_hp <= 0:
            boss_status = "ПОВЕРЖЕН (ждет 15 мин)"
        
        profile_text = (
            f"👤 <b>ПРОФИЛЬ {user.first_name}</b>\n\n"
            f"━━━━━━━━━━━━━━\n"
            f"<b>ОСНОВНОЕ:</b>\n"
            f"💰 Баланс: {user_data['balance']} 🪙\n"
            f"💪 Базовый урон: {user_data['damage']}\n"
            f"⚡ Шанс крита: {user_data['crit_chance']}%\n"
            f"🌀 Перерождений: {user_data['rebirth_count']}\n"
            f"━━━━━━━━━━━━━━\n"
            f"<b>БОНУСЫ ОТ ПЕРЕРОЖДЕНИЙ:</b>\n"
            f"💪 +{user_data['rebirth_damage_bonus']} к урону\n"
            f"🪙 +{user_data['rebirth_coin_bonus']} к монетам\n"
            f"━━━━━━━━━━━━━━\n"
            f"<b>ОРУЖИЕ:</b>\n"
            f"🍆 Страпон: {strapon_status}\n"
            f"👑 Артур: {arthur_status}\n"
            f"📖 Слово Слабоды: {slobody_status}\n"
            f"💧 Водный Пистолет: {water_gun_status}\n"
            f"🦍 ОКАК: {okak_status}\n"
        )
        
        if total_weapon_damage_bonus > 0 or total_weapon_coin_bonus > 0:
            profile_text += (
                f"\n<b>БОНУСЫ ОТ ОРУЖИЯ:</b>\n"
                f"💪 +{total_weapon_damage_bonus} урона за удар\n"
                f"🪙 +{total_weapon_coin_bonus} монет за удар\n"
            )
        
        if user_data['has_arthur']:
            profile_text += f"\n👑 Артур всегда говорит тебе 'Привет' после удара!\n"
        
        if user_data['has_slobody']:
            profile_text += f"\n📖 Слово Слабоды дает тебе божественную силу!\n"
        
        if user_data['has_water_gun']:
            profile_text += f"\n💧 Водный пистолет стреляет чем-то желтым... ХЗ ЧТО ЭТО!\n"
        
        if user_data['has_okak']:
            profile_text += f"\n🦍 ОКАК: ЫЫЫЫЫ ОКАК ЫЫЫЫЫ Я ДАУН!\n"
        
        profile_text += (
            f"\n━━━━━━━━━━━━━━\n"
            f"<b>БОСС:</b>\n"
            f"👹 Хаенз: {boss_status}\n"
            f"━━━━━━━━━━━━━━\n"
            f"<b>СТАТИСТИКА:</b>\n"
            f"📊 Всего урона: {user_data['total_damage_dealt']}\n"
            f"🎯 Всего ударов: {user_data['total_hits']}\n"
        )
        
        keyboard = [[InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(profile_text, parse_mode='HTML', reply_markup=reply_markup)
        
    except Exception as e:
        print(f"❌ Ошибка в profile: {e}")

# ========== АДМИН ФУНКЦИИ ==========
async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Админ панель"""
    try:
        user = update.effective_user
        
        if user.id != ADMIN_ID:
            await update.message.reply_text("❌ У вас нет доступа к админ панели!")
            return
        
        admin_data = game_data.get_user(ADMIN_ID)
        
        admin_message = (
            f"👑 <b>АДМИН ПАНЕЛЬ</b>\n\n"
            f"Добро пожаловать, {user.first_name}!\n"
            f"ID: <code>{ADMIN_ID}</code>\n"
            f"💰 Твой баланс: {admin_data['balance']} 🪙\n"
            f"🌀 Твои перерождения: {admin_data['rebirth_count']}\n\n"
            f"<b>ДЕЙСТВИЯ:</b>\n"
        )
        
        keyboard = [
            [InlineKeyboardButton("💰 +1000 СЕБЕ", callback_data='admin_add_1000')],
            [InlineKeyboardButton("💰 +5000 СЕБЕ", callback_data='admin_add_5000')],
            [InlineKeyboardButton("💰 +10000 СЕБЕ", callback_data='admin_add_10000')],
            [InlineKeyboardButton("🎁 ВЫДАТЬ ИГРОКУ", callback_data='admin_give_to_user')],
            [InlineKeyboardButton("📊 СТАТИСТИКА", callback_data='admin_stats')],
            [InlineKeyboardButton("👥 СПИСОК ИГРОКОВ", callback_data='admin_users')],
            [InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(admin_message, parse_mode='HTML', reply_markup=reply_markup)
        
    except Exception as e:
        print(f"❌ Ошибка в admin_panel: {e}")

# ========== ФУНКЦИИ ДЛЯ ВЫДАЧИ ДЕНЕГ ИГРОКУ ==========
async def admin_give_to_user_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начало процесса выдачи денег игроку"""
    query = update.callback_query
    await query.answer()
    
    user = query.from_user
    if user.id != ADMIN_ID:
        await query.edit_message_text("❌ У вас нет доступа!")
        return
    
    await query.edit_message_text(
        "👤 <b>ВЫДАТЬ ДЕНЬГИ ИГРОКУ</b>\n\n"
        "Введи <b>ID игрока</b> (число):\n"
        "Пример: 123456789\n\n"
        "ID можно узнать в списке игроков /listusers",
        parse_mode='HTML'
    )
    
    return WAITING_FOR_USER_ID

async def admin_give_user_id_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получение ID игрока"""
    user = update.effective_user
    if user.id != ADMIN_ID:
        return ConversationHandler.END
    
    try:
        target_id = int(update.message.text.strip())
        context.user_data['target_user_id'] = str(target_id)
        
        if str(target_id) not in game_data.users:
            await update.message.reply_text(
                f"❌ Игрок с ID {target_id} не найден!\n"
                f"Проверь список игроков /listusers"
            )
            return ConversationHandler.END
        
        target_data = game_data.get_user(target_id)
        target_name = target_data.get('first_name', 'Неизвестно')
        
        await update.message.reply_text(
            f"✅ Игрок найден: {target_name}\n\n"
            f"💰 Его текущий баланс: {target_data['balance']} 🪙\n"
            f"🌀 Его перерождения: {target_data['rebirth_count']}\n\n"
            f"Введи <b>сумму</b> для выдачи:",
            parse_mode='HTML'
        )
        
        return WAITING_FOR_AMOUNT
        
    except ValueError:
        await update.message.reply_text("❌ ID должен быть числом! Попробуй снова /admin")
        return ConversationHandler.END

async def admin_give_amount_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получение суммы и выдача денег"""
    user = update.effective_user
    if user.id != ADMIN_ID:
        return ConversationHandler.END
    
    try:
        amount = int(update.message.text.strip())
        if amount <= 0 or amount > 1000000:
            await update.message.reply_text("❌ Сумма должна быть от 1 до 1,000,000!")
            return ConversationHandler.END
        
        target_id = context.user_data.get('target_user_id')
        if not target_id:
            await update.message.reply_text("❌ Ошибка! Начни заново /admin")
            return ConversationHandler.END
        
        target_data = game_data.get_user(target_id)
        old_balance = target_data['balance']
        target_name = target_data.get('first_name', 'Неизвестно')
        
        target_data['balance'] += amount
        game_data.save_user(target_id, target_data)
        
        await update.message.reply_text(
            f"✅ <b>Деньги выданы!</b>\n\n"
            f"👤 Игрок: {target_name}\n"
            f"🆔 ID: {target_id}\n"
            f"💰 Было: {old_balance} 🪙\n"
            f"➕ Выдано: +{amount} 🪙\n"
            f"💵 Стало: {target_data['balance']} 🪙",
            parse_mode='HTML'
        )
        
        if int(target_id) != ADMIN_ID:
            try:
                await context.bot.send_message(
                    chat_id=int(target_id),
                    text=f"🎁 <b>Админ выдал тебе {amount} 🪙!</b>\n\n"
                         f"💰 Твой баланс: {target_data['balance']} 🪙",
                    parse_mode='HTML'
                )
            except:
                pass
        
        keyboard = [[InlineKeyboardButton("🔙 В АДМИН ПАНЕЛЬ", callback_data='admin_panel')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text("Что делаем дальше?", reply_markup=reply_markup)
        
    except ValueError:
        await update.message.reply_text("❌ Сумма должна быть числом! Попробуй снова /admin")
    
    return ConversationHandler.END

async def admin_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отмена операции"""
    user = update.effective_user
    if user.id == ADMIN_ID:
        await update.message.reply_text("❌ Операция отменена")
    return ConversationHandler.END

async def add_coins(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Добавление монет админу"""
    try:
        user = update.effective_user
        
        if user.id != ADMIN_ID:
            return
        
        if not context.args:
            return
        
        try:
            amount = int(context.args[0])
            if amount <= 0 or amount > 1000000:
                return
        except ValueError:
            return
        
        admin_data = game_data.get_user(ADMIN_ID)
        old_balance = admin_data['balance']
        admin_data['balance'] += amount
        game_data.save_user(ADMIN_ID, admin_data)
        
        await update.message.reply_text(
            f"✅ <b>Монеты добавлены!</b>\n\n"
            f"💰 Было: {old_balance} 🪙\n"
            f"➕ Добавлено: +{amount} 🪙\n"
            f"💵 Стало: {admin_data['balance']} 🪙",
            parse_mode='HTML'
        )
        
        print(f"👑 Админ добавил себе {amount} монет")
        
    except Exception as e:
        print(f"❌ Ошибка в add_coins: {e}")

async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Статистика для админа"""
    try:
        user = update.effective_user
        
        if user.id != ADMIN_ID:
            return
        
        total_users = len(game_data.users)
        total_damage = sum(u['total_damage_dealt'] for u in game_data.users.values())
        total_coins = sum(u['balance'] for u in game_data.users.values())
        total_hits = sum(u['total_hits'] for u in game_data.users.values())
        total_rebirths = sum(u['rebirth_count'] for u in game_data.users.values())
        
        strapon_owners = sum(1 for u in game_data.users.values() if u.get('has_strapon', False))
        arthur_owners = sum(1 for u in game_data.users.values() if u.get('has_arthur', False))
        slobody_owners = sum(1 for u in game_data.users.values() if u.get('has_slobody', False))
        water_gun_owners = sum(1 for u in game_data.users.values() if u.get('has_water_gun', False))
        okak_owners = sum(1 for u in game_data.users.values() if u.get('has_okak', False))
        
        today = datetime.now().date()
        active_today = 0
        for u in game_data.users.values():
            if u.get('last_seen'):
                try:
                    last_seen = datetime.fromisoformat(u['last_seen']).date()
                    if last_seen == today:
                        active_today += 1
                except:
                    pass
        
        admin_data = game_data.get_user(ADMIN_ID)
        
        stats_message = (
            f"📊 <b>СТАТИСТИКА БОТА</b>\n\n"
            f"👑 <b>АДМИН:</b>\n"
            f"💰 Баланс: {admin_data['balance']} 🪙\n"
            f"🌀 Перерождений: {admin_data['rebirth_count']}\n"
            f"━━━━━━━━━━━━━━\n"
            f"👥 <b>ВСЕГО ПОЛЬЗОВАТЕЛЕЙ:</b> {total_users}\n"
            f"📱 Активных сегодня: {active_today}\n"
            f"🌀 Всего перерождений: {total_rebirths}\n"
            f"━━━━━━━━━━━━━━\n"
            f"💥 <b>ОБЩАЯ СТАТИСТИКА:</b>\n"
            f"📊 Всего урона: {total_damage}\n"
            f"🎯 Всего ударов: {total_hits}\n"
            f"💰 Всего монет: {total_coins}\n"
            f"━━━━━━━━━━━━━━\n"
            f"🍆 Страпон: {strapon_owners} чел.\n"
            f"👑 Артур: {arthur_owners} чел.\n"
            f"📖 Слово Слабоды: {slobody_owners} чел.\n"
            f"💧 Водный Пистолет: {water_gun_owners} чел.\n"
            f"🦍 ОКАК: {okak_owners} чел.\n"
        )
        
        await update.message.reply_text(stats_message, parse_mode='HTML')
        
    except Exception as e:
        print(f"❌ Ошибка в admin_stats: {e}")

async def list_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Список всех игроков для админа"""
    try:
        user = update.effective_user
        
        if user.id != ADMIN_ID:
            return
        
        if not game_data.users:
            await update.message.reply_text("📭 Пока нет ни одного игрока")
            return
        
        sorted_users = sorted(
            game_data.users.items(),
            key=lambda x: x[1]['rebirth_count'],
            reverse=True
        )
        
        users_message = "👥 <b>СПИСОК ИГРОКОВ (ПО ПЕРЕРОЖДЕНИЯМ)</b>\n\n"
        
        for i, (user_id, user_data) in enumerate(sorted_users[:20], 1):
            name = user_data.get('first_name', 'Неизвестно')
            username = user_data.get('username', 'нет')
            
            admin_star = " 👑" if int(user_id) == ADMIN_ID else ""
            
            weapons = []
            if user_data.get('has_strapon'):
                weapons.append("🍆")
            if user_data.get('has_arthur'):
                weapons.append("👑")
            if user_data.get('has_slobody'):
                weapons.append("📖")
            if user_data.get('has_water_gun'):
                weapons.append("💧")
            if user_data.get('has_okak'):
                weapons.append("🦍")
            
            weapons_text = f" {' '.join(weapons)}" if weapons else ""
            
            users_message += (
                f"{i}. {name}{admin_star}\n"
                f"   🆔 <code>{user_id}</code>\n"
                f"   📱 @{username}\n"
                f"   💰 {user_data['balance']} 🪙{weapons_text}\n"
                f"   📊 {user_data['total_damage_dealt']} урона\n"
                f"   🌀 {user_data['rebirth_count']} перерождений\n\n"
            )
        
        if len(game_data.users) > 20:
            users_message += f"... и еще {len(game_data.users) - 20} игроков"
        
        await update.message.reply_text(users_message, parse_mode='HTML')
        
    except Exception as e:
        print(f"❌ Ошибка в list_users: {e}")

# ========== ОБРАБОТЧИК КНОПОК ==========
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        query = update.callback_query
        await query.answer()
        
        user = query.from_user
        user_data = game_data.get_user(user.id)
        
        user_data['username'] = user.username
        user_data['first_name'] = user.first_name
        user_data['last_seen'] = datetime.now().isoformat()
        
        # ===== НАЗАД В ГЛАВНОЕ МЕНЮ =====
        if query.data == 'back_to_main':
            await show_main_menu(query, context, user, user_data, edit=True)
            return
        
        # ===== УДАР =====
        if query.data == 'hit':
            old_balance = user_data['balance']
            old_damage_total = user_data['total_damage_dealt']
            
            damage = user_data['damage'] + user_data['rebirth_damage_bonus'] + random.randint(-2, 3)
            damage = max(1, damage)
            
            hit_messages = []
            
            if user_data['has_strapon']:
                damage += SHOP_ITEMS['strapon']['damage_bonus']
            
            if user_data['has_arthur']:
                damage += SHOP_ITEMS['arthur']['damage_bonus']
                hit_messages.append(f"👑 АРТУР говорит: {SHOP_ITEMS['arthur']['greeting']}")
            
            if user_data['has_slobody']:
                damage += SHOP_ITEMS['slobody']['damage_bonus']
                hit_messages.append(f"📖 СЛОВО СЛАБОДЫ: {SHOP_ITEMS['slobody']['quote']}")
            
            if user_data['has_water_gun']:
                damage += SHOP_ITEMS['water_gun']['damage_bonus']
                hit_messages.append(f"💧 ВОДНЫЙ ПИСТОЛЕТ: {SHOP_ITEMS['water_gun']['quote']}")
            
            if user_data['has_okak']:
                damage += SHOP_ITEMS['okak']['damage_bonus']
                hit_messages.append(f"🦍 ОКАК: {SHOP_ITEMS['okak']['quote']}")
            
            is_critical = random.randint(1, 100) <= user_data['crit_chance']
            if is_critical:
                damage = int(damage * 1.5)
                hit_messages.append(f"✨ КРИТИЧЕСКИЙ УДАР!")
            
            user_data['total_damage_dealt'] += damage
            user_data['total_hits'] += 1
            
            coins_earned = damage // 10 + user_data['rebirth_coin_bonus']
            if coins_earned < 1:
                coins_earned = 1
            
            if user_data['has_strapon']:
                coins_earned += SHOP_ITEMS['strapon']['coin_bonus']
            
            if user_data['has_arthur']:
                coins_earned += SHOP_ITEMS['arthur']['coin_bonus']
            
            if user_data['has_slobody']:
                coins_earned += SHOP_ITEMS['slobody']['coin_bonus']
            
            if user_data['has_water_gun']:
                coins_earned += SHOP_ITEMS['water_gun']['coin_bonus']
            
            if user_data['has_okak']:
                coins_earned += SHOP_ITEMS['okak']['coin_bonus']
            
            user_data['balance'] += coins_earned
            user_data['last_hit'] = datetime.now().isoformat()
            
            game_data.save_user(user.id, user_data)
            
            main_hit_message = f"🥊 УДАР! +{damage} урона!"
            all_messages = [main_hit_message] + hit_messages
            
            response = (
                f"{chr(10).join(all_messages)}\n\n"
                f"💰 Урон: +{damage}\n"
                f"🪙 Монет: +{coins_earned}\n"
                f"━━━━━━━━━━━━━━\n"
                f"💵 Баланс: {old_balance} → {user_data['balance']} 🪙\n"
                f"📊 Общий урон: {old_damage_total} → {user_data['total_damage_dealt']}\n"
            )
            
            keyboard = [
                [InlineKeyboardButton("🥊 ЕЩЁ УДАР", callback_data='hit')],
                [InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(response, reply_markup=reply_markup)
            
            if user.id != ADMIN_ID:
                weapons = []
                if user_data['has_strapon']:
                    weapons.append("🍆")
                if user_data['has_arthur']:
                    weapons.append("👑")
                if user_data['has_slobody']:
                    weapons.append("📖")
                if user_data['has_water_gun']:
                    weapons.append("💧")
                if user_data['has_okak']:
                    weapons.append("🦍")
                
                weapons_text = f" ({' '.join(weapons)})" if weapons else ""
                
                admin_msg = f"🥊 {user.first_name}{weapons_text}: +{damage} урона, +{coins_earned} монет"
                await notify_admin(context, admin_msg)
            
            return
        
        # ===== БОСС =====
        if query.data == 'boss':
            if user_data['last_boss_time']:
                try:
                    last_boss = datetime.fromisoformat(user_data['last_boss_time'])
                    time_diff = datetime.now() - last_boss
                    if time_diff < timedelta(minutes=15):
                        remaining = timedelta(minutes=15) - time_diff
                        minutes = remaining.seconds // 60
                        seconds = remaining.seconds % 60
                        
                        response = (
                            f"⏳ Босс еще не восстановился!\n"
                            f"Подожди {minutes} мин {seconds} сек"
                        )
                        
                        keyboard = [[InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]]
                        reply_markup = InlineKeyboardMarkup(keyboard)
                        
                        await query.edit_message_text(response, reply_markup=reply_markup)
                        return
                except:
                    pass
            
            boss_hp = user_data.get('boss_hp', 100000)
            
            response = (
                f"👹 <b>БИТВА С БОССОМ ХАЕНЗОМ</b>\n\n"
                f"❤️ HP босса: {boss_hp}/100000\n\n"
                f"⚔️ Начинай атаковать!\n"
                f"💰 Награда за победу: 10000 🪙\n"
                f"⏳ Перезарядка: 15 минут"
            )
            
            keyboard = [
                [InlineKeyboardButton("⚔️ АТАКОВАТЬ БОССА", callback_data='boss_hit')],
                [InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(response, parse_mode='HTML', reply_markup=reply_markup)
            return
        
        # ===== УДАР ПО БОССУ =====
        if query.data == 'boss_hit':
            boss_hp = user_data.get('boss_hp', 100000)
            
            damage = user_data['damage'] + user_data['rebirth_damage_bonus'] + random.randint(-2, 3)
            damage = max(1, damage)
            
            hit_messages = []
            
            if user_data['has_strapon']:
                damage += SHOP_ITEMS['strapon']['damage_bonus']
            
            if user_data['has_arthur']:
                damage += SHOP_ITEMS['arthur']['damage_bonus']
                hit_messages.append(f"👑 {SHOP_ITEMS['arthur']['greeting']}")
            
            if user_data['has_slobody']:
                damage += SHOP_ITEMS['slobody']['damage_bonus']
                hit_messages.append(f"📖 {SHOP_ITEMS['slobody']['quote']}")
            
            if user_data['has_water_gun']:
                damage += SHOP_ITEMS['water_gun']['damage_bonus']
                hit_messages.append(f"💧 {SHOP_ITEMS['water_gun']['quote']}")
            
            if user_data['has_okak']:
                damage += SHOP_ITEMS['okak']['damage_bonus']
                hit_messages.append(f"🦍 {SHOP_ITEMS['okak']['quote']}")
            
            is_critical = random.randint(1, 100) <= user_data['crit_chance']
            if is_critical:
                damage = int(damage * 1.5)
                hit_messages.append(f"✨ КРИТ!")
            
            boss_hp -= damage
            
            user_data['total_damage_dealt'] += damage
            user_data['total_hits'] += 1
            
            if boss_hp <= 0:
                reward = 10000
                user_data['balance'] += reward
                user_data['boss_hp'] = 100000
                user_data['last_boss_time'] = datetime.now().isoformat()
                game_data.save_user(user.id, user_data)
                
                victory_text = (
                    f"👹 <b>ТЫ ПОБЕДИЛ БОССА ХАЕНЗА!</b>\n\n"
                    f"{chr(10).join(hit_messages)}\n"
                    f"💥 Финальный удар: {damage} урона\n"
                    f"🏆 Босс повержен!\n\n"
                    f"💰 Награда: +{reward} 🪙\n"
                    f"💵 Баланс: {user_data['balance']} 🪙\n\n"
                    f"⏳ Следующий босс через 15 минут"
                )
                
                await query.edit_message_text(victory_text, parse_mode='HTML')
                await show_main_menu(query, context, user, user_data, edit=False)
                
            else:
                user_data['boss_hp'] = boss_hp
                game_data.save_user(user.id, user_data)
                
                hit_text = chr(10).join(hit_messages) + "\n" if hit_messages else ""
                
                response = (
                    f"👹 <b>БИТВА С БОССОМ</b>\n\n"
                    f"{hit_text}"
                    f"💥 Ты нанес {damage} урона!\n"
                    f"❤️ У босса осталось: {boss_hp}/100000 HP\n\n"
                    f"⚔️ Продолжай атаковать!"
                )
                
                keyboard = [
                    [InlineKeyboardButton("⚔️ ЕЩЁ УДАР", callback_data='boss_hit')],
                    [InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await query.edit_message_text(response, parse_mode='HTML', reply_markup=reply_markup)
            
            if boss_hp <= 0 and user.id != ADMIN_ID:
                await notify_admin(context, f"👹 {user.first_name} победил БОССА и получил 10000 🪙")
            return
        
        # ===== МАГАЗИН =====
        if query.data == 'shop':
            shop_message = (
                f"🏪 <b>МАГАЗИН И КАЗИНО</b>\n"
                f"💰 Твой баланс: {user_data['balance']} 🪙\n\n"
                f"━━━━━━━━━━━━━━\n"
                f"<b>🛒 ОРУЖИЕ:</b>\n\n"
            )
            
            keyboard = []
            
            if user_data['has_strapon']:
                shop_message += f"{SHOP_ITEMS['strapon']['emoji']} {SHOP_ITEMS['strapon']['name']} ✅ КУПЛЕНО\n\n"
            else:
                shop_message += f"{SHOP_ITEMS['strapon']['emoji']} {SHOP_ITEMS['strapon']['name']}\n{SHOP_ITEMS['strapon']['description']}\n💵 {SHOP_ITEMS['strapon']['price']} 🪙\n\n"
                keyboard.append([InlineKeyboardButton(f"Купить СТРАПОН за {SHOP_ITEMS['strapon']['price']} 🪙", callback_data='buy_strapon')])
            
            if user_data['has_arthur']:
                shop_message += f"{SHOP_ITEMS['arthur']['emoji']} {SHOP_ITEMS['arthur']['name']} ✅ КУПЛЕНО\n\n"
            else:
                shop_message += f"{SHOP_ITEMS['arthur']['emoji']} {SHOP_ITEMS['arthur']['name']}\n{SHOP_ITEMS['arthur']['description']}\n💵 {SHOP_ITEMS['arthur']['price']} 🪙\n\n"
                keyboard.append([InlineKeyboardButton(f"Купить АРТУРА за {SHOP_ITEMS['arthur']['price']} 🪙", callback_data='buy_arthur')])
            
            if user_data['has_slobody']:
                shop_message += f"{SHOP_ITEMS['slobody']['emoji']} {SHOP_ITEMS['slobody']['name']} ✅ КУПЛЕНО\n\n"
            else:
                shop_message += f"{SHOP_ITEMS['slobody']['emoji']} {SHOP_ITEMS['slobody']['name']}\n{SHOP_ITEMS['slobody']['description']}\n💵 {SHOP_ITEMS['slobody']['price']} 🪙\n\n"
                keyboard.append([InlineKeyboardButton(f"Купить СЛОВО СЛАБОДЫ за {SHOP_ITEMS['slobody']['price']} 🪙", callback_data='buy_slobody')])
            
            if user_data['has_water_gun']:
                shop_message += f"{SHOP_ITEMS['water_gun']['emoji']} {SHOP_ITEMS['water_gun']['name']} ✅ КУПЛЕНО\n\n"
            else:
                shop_message += f"{SHOP_ITEMS['water_gun']['emoji']} {SHOP_ITEMS['water_gun']['name']}\n{SHOP_ITEMS['water_gun']['description']}\n💵 {SHOP_ITEMS['water_gun']['price']} 🪙\n\n"
                keyboard.append([InlineKeyboardButton(f"Купить ВОДНЫЙ ПИСТОЛЕТ за {SHOP_ITEMS['water_gun']['price']} 🪙", callback_data='buy_water_gun')])
            
            if user_data['has_okak']:
                shop_message += f"{SHOP_ITEMS['okak']['emoji']} {SHOP_ITEMS['okak']['name']} ✅ КУПЛЕНО\n\n"
            else:
                shop_message += f"{SHOP_ITEMS['okak']['emoji']} {SHOP_ITEMS['okak']['name']}\n{SHOP_ITEMS['okak']['description']}\n💵 {SHOP_ITEMS['okak']['price']} 🪙\n\n"
                keyboard.append([InlineKeyboardButton(f"Купить ОКАК за {SHOP_ITEMS['okak']['price']} 🪙", callback_data='buy_okak')])
            
            shop_message += f"━━━━━━━━━━━━━━\n<b>🎰 КАЗИНО:</b>\n\n"
            keyboard.append([InlineKeyboardButton("🎰 MELLSTROY GAME", callback_data='mellstroy_casino')])
            keyboard.append([InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')])
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(shop_message, parse_mode='HTML', reply_markup=reply_markup)
            return
        
        # ===== REBIRTH =====
        if query.data == 'rebirth_menu':
            rebirth_message = (
                f"🌀 <b>REBIRTH (ПЕРЕРОЖДЕНИЕ)</b> 🌀\n\n"
                f"💰 Твой баланс: {user_data['balance']} 🪙\n"
                f"📊 Перерождений: {user_data['rebirth_count']}\n"
                f"💪 Текущий бонус урона: +{user_data['rebirth_damage_bonus']}\n"
                f"🪙 Текущий бонус монет: +{user_data['rebirth_coin_bonus']}\n\n"
                f"━━━━━━━━━━━━━━\n"
                f"<b>ЦЕНА СЛЕДУЮЩЕГО ПЕРЕРОЖДЕНИЯ:</b> {user_data['rebirth_price']} 🪙\n\n"
                f"<b>ЧТО ДАЕТ ПЕРЕРОЖДЕНИЕ:</b>\n"
                f"• Сбрасывает всю статистику (урон, монеты, оружие)\n"
                f"• Увеличивает базовый урон на +70\n"
                f"• Увеличивает бонус монет на +30\n"
                f"• Цена следующего перерождения увеличивается на 10000\n\n"
                f"<b>Ты готов начать новую жизнь?</b>"
            )
            
            keyboard = [
                [InlineKeyboardButton("✅ СОВЕРШИТЬ REBIRTH", callback_data='do_rebirth')],
                [InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(rebirth_message, parse_mode='HTML', reply_markup=reply_markup)
            return
        
        # ===== СОВЕРШИТЬ REBIRTH =====
        if query.data == 'do_rebirth':
            if user_data['balance'] < user_data['rebirth_price']:
                await query.edit_message_text(
                    f"❌ <b>Недостаточно монет для перерождения!</b>\n\n"
                    f"💵 Нужно: {user_data['rebirth_price']} 🪙\n"
                    f"💰 У тебя: {user_data['balance']} 🪙\n\n"
                    f"🦍 Иди работай, неудачник!",
                    parse_mode='HTML'
                )
                
                keyboard = [[InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]]
                reply_markup = InlineKeyboardMarkup(keyboard)
                await query.message.reply_text("Вернуться в меню?", reply_markup=reply_markup)
                return
            
            user_data['balance'] -= user_data['rebirth_price']
            user_data['rebirth_count'] += 1
            user_data['rebirth_damage_bonus'] += 70
            user_data['rebirth_coin_bonus'] += 30
            user_data['rebirth_price'] += 10000
            
            user_data['has_strapon'] = False
            user_data['has_arthur'] = False
            user_data['has_slobody'] = False
            user_data['has_water_gun'] = False
            user_data['has_okak'] = False
            user_data['damage'] = 10
            user_data['boss_hp'] = 100000
            user_data['last_boss_time'] = None
            
            game_data.save_user(user.id, user_data)
            
            rebirth_text = (
                f"✨ <b>ТЫ СОВЕРШИЛ ПЕРЕРОЖДЕНИЕ!</b> ✨\n\n"
                f"🌀 Уровень перерождения: {user_data['rebirth_count']}\n\n"
                f"<b>НОВЫЕ БОНУСЫ:</b>\n"
                f"💪 +{user_data['rebirth_damage_bonus']} к базовому урону\n"
                f"🪙 +{user_data['rebirth_coin_bonus']} к монетам за удар\n\n"
                f"<b>ЧТО СБРОСИЛОСЬ:</b>\n"
                f"• Все оружие\n"
                f"• Баланс (было потрачено {user_data['rebirth_price'] - 10000} 🪙)\n"
                f"• HP босса\n\n"
                f"<b>ЦЕНА СЛЕДУЮЩЕГО ПЕРЕРОЖДЕНИЯ:</b> {user_data['rebirth_price']} 🪙\n\n"
                f"🦍 Ну ты и даун, снова все сначала!"
            )
            
            keyboard = [[InlineKeyboardButton("🔙 В ГЛАВНОЕ МЕНЮ", callback_data='back_to_main')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(rebirth_text, parse_mode='HTML', reply_markup=reply_markup)
            
            if user.id != ADMIN_ID:
                await notify_admin(context, f"🌀 {user.first_name} совершил {user_data['rebirth_count']}-е перерождение!")
            return
        
        # ===== КАЗИНО =====
        if query.data == 'mellstroy_casino':
            casino_message = (
                f"🎰 <b>MELLSTROY GAME</b> 🎰\n\n"
                f"💰 Твой баланс: {user_data['balance']} 🪙\n\n"
                f"Правила игры:\n"
                f"• Ты называешь сумму ставки\n"
                f"• Шанс 50/50 - либо удвоишь, либо проиграешь\n"
                f"• Баланс не может уйти в минус\n\n"
                f"<b>Введи число (ставку):</b>"
            )
            
            keyboard = [[InlineKeyboardButton("🔙 НАЗАД В МАГАЗИН", callback_data='shop')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(casino_message, parse_mode='HTML', reply_markup=reply_markup)
            
            context.user_data['awaiting_casino_bet'] = True
            return
        
        # ===== ПРОФИЛЬ =====
        if query.data == 'profile':
            strapon_status = "✅" if user_data['has_strapon'] else "❌"
            arthur_status = "✅" if user_data['has_arthur'] else "❌"
            slobody_status = "✅" if user_data['has_slobody'] else "❌"
            water_gun_status = "✅" if user_data['has_water_gun'] else "❌"
            okak_status = "✅" if user_data['has_okak'] else "❌"
            
            total_weapon_bonus = 0
            if user_data['has_strapon']:
                total_weapon_bonus += SHOP_ITEMS['strapon']['damage_bonus']
            if user_data['has_arthur']:
                total_weapon_bonus += SHOP_ITEMS['arthur']['damage_bonus']
            if user_data['has_slobody']:
                total_weapon_bonus += SHOP_ITEMS['slobody']['damage_bonus']
            if user_data['has_water_gun']:
                total_weapon_bonus += SHOP_ITEMS['water_gun']['damage_bonus']
            if user_data['has_okak']:
                total_weapon_bonus += SHOP_ITEMS['okak']['damage_bonus']
            
            total_bonus = user_data['rebirth_damage_bonus'] + total_weapon_bonus
            
            boss_hp = user_data.get('boss_hp', 100000)
            
            profile_text = (
                f"👤 <b>ПРОФИЛЬ {user.first_name}</b>\n\n"
                f"💰 Баланс: {user_data['balance']} 🪙\n"
                f"💪 Урон: {user_data['damage']}\n"
                f"⚡ Крит: {user_data['crit_chance']}%\n"
                f"🌀 Перерождений: {user_data['rebirth_count']}\n"
                f"━━━━━━━━━━━━━━\n"
                f"🍆 Страпон: {strapon_status}\n"
                f"👑 Артур: {arthur_status}\n"
                f"📖 Слово: {slobody_status}\n"
                f"💧 Водный: {water_gun_status}\n"
                f"🦍 ОКАК: {okak_status}\n"
                f"━━━━━━━━━━━━━━\n"
                f"💪 Бонус урона: +{total_bonus}\n"
                f"🌀 Бонус от перерождений: +{user_data['rebirth_damage_bonus']}\n"
                f"👹 Босс: {boss_hp}/100000 HP\n"
                f"📊 Всего урона: {user_data['total_damage_dealt']}\n"
            )
            
            keyboard = [[InlineKeyboardButton("🔙 НАЗАД", callback_data='back_to_main')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(profile_text, parse_mode='HTML', reply_markup=reply_markup)
            return
        
        # ===== ПОКУПКИ =====
        if query.data == 'buy_strapon':
            if user_data['has_strapon']:
                await query.edit_message_text("🍆 У тебя уже есть страпон!")
            elif user_data['balance'] >= SHOP_ITEMS['strapon']['price']:
                user_data['balance'] -= SHOP_ITEMS['strapon']['price']
                user_data['has_strapon'] = True
                game_data.save_user(user.id, user_data)
                
                await query.edit_message_text(
                    f"✅ <b>Ты купил {SHOP_ITEMS['strapon']['name']}!</b>\n\n"
                    f"💰 Осталось: {user_data['balance']} 🪙\n"
                    f"🍆 +20 урона к каждому удару\n"
                    f"🪙 +2 монеты за каждый удар"
                )
                
                if user.id != ADMIN_ID:
                    await notify_admin(context, f"🛒 {user.first_name} купил СТРАПОН")
            else:
                await query.edit_message_text(
                    f"❌ <b>Недостаточно монет!</b>\n\n"
                    f"💵 Нужно: {SHOP_ITEMS['strapon']['price']} 🪙\n"
                    f"💰 У тебя: {user_data['balance']} 🪙"
                )
            
            keyboard = [[InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text("Вернуться в меню?", reply_markup=reply_markup)
            return
        
        if query.data == 'buy_arthur':
            if user_data['has_arthur']:
                await query.edit_message_text("👑 У тебя уже есть Артур!")
            elif user_data['balance'] >= SHOP_ITEMS['arthur']['price']:
                user_data['balance'] -= SHOP_ITEMS['arthur']['price']
                user_data['has_arthur'] = True
                game_data.save_user(user.id, user_data)
                
                await query.edit_message_text(
                    f"✅ <b>Ты купил {SHOP_ITEMS['arthur']['name']}!</b>\n\n"
                    f"💰 Осталось: {user_data['balance']} 🪙\n"
                    f"👑 +50 урона к каждому удару\n"
                    f"🪙 +5 монет за каждый удар\n"
                    f"🗣️ Артур говорит 'Привет' после каждого удара!"
                )
                
                if user.id != ADMIN_ID:
                    await notify_admin(context, f"🛒 {user.first_name} купил АРТУРА")
            else:
                await query.edit_message_text(
                    f"❌ <b>Недостаточно монет!</b>\n\n"
                    f"💵 Нужно: {SHOP_ITEMS['arthur']['price']} 🪙\n"
                    f"💰 У тебя: {user_data['balance']} 🪙"
                )
            
            keyboard = [[InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text("Вернуться в меню?", reply_markup=reply_markup)
            return
        
        if query.data == 'buy_slobody':
            if user_data['has_slobody']:
                await query.edit_message_text("📖 У тебя уже есть Слово Слабоды!")
            elif user_data['balance'] >= SHOP_ITEMS['slobody']['price']:
                user_data['balance'] -= SHOP_ITEMS['slobody']['price']
                user_data['has_slobody'] = True
                game_data.save_user(user.id, user_data)
                
                await query.edit_message_text(
                    f"✅ <b>Ты купил {SHOP_ITEMS['slobody']['name']}!</b>\n\n"
                    f"💰 Осталось: {user_data['balance']} 🪙\n"
                    f"📖 +100 урона к каждому удару\n"
                    f"🪙 +10 монет за каждый удар\n"
                    f"✨ Слово - это великая сила!"
                )
                
                if user.id != ADMIN_ID:
                    await notify_admin(context, f"🛒 {user.first_name} купил СЛОВО СЛАБОДЫ")
            else:
                await query.edit_message_text(
                    f"❌ <b>Недостаточно монет для Слова Слабоды!</b>\n\n"
                    f"💵 Нужно: {SHOP_ITEMS['slobody']['price']} 🪙\n"
                    f"💰 У тебя: {user_data['balance']} 🪙"
                )
            
            keyboard = [[InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text("Вернуться в меню?", reply_markup=reply_markup)
            return
        
        if query.data == 'buy_water_gun':
            if user_data['has_water_gun']:
                await query.edit_message_text("💧 У тебя уже есть Водный Пистолет!")
            elif user_data['balance'] >= SHOP_ITEMS['water_gun']['price']:
                user_data['balance'] -= SHOP_ITEMS['water_gun']['price']
                user_data['has_water_gun'] = True
                game_data.save_user(user.id, user_data)
                
                await query.edit_message_text(
                    f"✅ <b>Ты купил {SHOP_ITEMS['water_gun']['name']}!</b>\n\n"
                    f"💰 Осталось: {user_data['balance']} 🪙\n"
                    f"💧 +299 урона к каждому удару\n"
                    f"🪙 +29 монет за каждый удар\n"
                    f"✨ ПШИК! ЧТО-ТО ЖЕЛТОЕ ВЫЛЕТЕЛО..."
                )
                
                if user.id != ADMIN_ID:
                    await notify_admin(context, f"🛒 {user.first_name} купил ВОДНЫЙ ПИСТОЛЕТ")
            else:
                await query.edit_message_text(
                    f"❌ <b>Недостаточно монет для Водного Пистолета!</b>\n\n"
                    f"💵 Нужно: {SHOP_ITEMS['water_gun']['price']} 🪙\n"
                    f"💰 У тебя: {user_data['balance']} 🪙"
                )
            
            keyboard = [[InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text("Вернуться в меню?", reply_markup=reply_markup)
            return
        
        if query.data == 'buy_okak':
            if user_data['has_okak']:
                await query.edit_message_text("🦍 У тебя уже есть ОКАК! ЫЫЫЫЫ!")
            elif user_data['balance'] >= SHOP_ITEMS['okak']['price']:
                user_data['balance'] -= SHOP_ITEMS['okak']['price']
                user_data['has_okak'] = True
                game_data.save_user(user.id, user_data)
                
                await query.edit_message_text(
                    f"✅ <b>Ты купил {SHOP_ITEMS['okak']['name']}!</b>\n\n"
                    f"💰 Осталось: {user_data['balance']} 🪙\n"
                    f"🦍 +1000 урона к каждому удару\n"
                    f"🪙 +750 монет за каждый удар\n"
                    f"✨ ЫЫЫЫЫ ОКАК ЫЫЫЫЫ Я ДАУН!"
                )
                
                if user.id != ADMIN_ID:
                    await notify_admin(context, f"🛒 {user.first_name} купил ОКАК за 10000 🪙")
            else:
                await query.edit_message_text(
                    f"❌ <b>Недостаточно монет для ОКАК!</b>\n\n"
                    f"💵 Нужно: {SHOP_ITEMS['okak']['price']} 🪙\n"
                    f"💰 У тебя: {user_data['balance']} 🪙\n\n"
                    f"🦍 ЫЫЫЫЫ НУЖНО БОЛЬШЕ МОНЕТ ЫЫЫЫЫ!"
                )
            
            keyboard = [[InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text("Вернуться в меню?", reply_markup=reply_markup)
            return
        
        # ===== АДМИН КНОПКИ =====
        if query.data == 'admin_panel':
            if user.id != ADMIN_ID:
                await query.edit_message_text("❌ У вас нет доступа!")
                return
            
            admin_data = game_data.get_user(ADMIN_ID)
            
            admin_message = (
                f"👑 <b>АДМИН ПАНЕЛЬ</b>\n\n"
                f"👤 {user.first_name}\n"
                f"💰 Баланс: {admin_data['balance']} 🪙\n"
                f"🌀 Перерождений: {admin_data['rebirth_count']}\n\n"
                f"<b>ДЕЙСТВИЯ:</b>\n"
            )
            
            keyboard = [
                [InlineKeyboardButton("💰 +1000 СЕБЕ", callback_data='admin_add_1000')],
                [InlineKeyboardButton("💰 +5000 СЕБЕ", callback_data='admin_add_5000')],
                [InlineKeyboardButton("💰 +10000 СЕБЕ", callback_data='admin_add_10000')],
                [InlineKeyboardButton("🎁 ВЫДАТЬ ИГРОКУ", callback_data='admin_give_to_user')],
                [InlineKeyboardButton("📊 СТАТИСТИКА", callback_data='admin_stats')],
                [InlineKeyboardButton("👥 СПИСОК ИГРОКОВ", callback_data='admin_users')],
                [InlineKeyboardButton("🔙 НАЗАД В МЕНЮ", callback_data='back_to_main')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(admin_message, parse_mode='HTML', reply_markup=reply_markup)
            return
        
        if query.data == 'admin_give_to_user':
            if user.id != ADMIN_ID:
                return
            
            await query.edit_message_text(
                "👤 <b>ВЫДАТЬ ДЕНЬГИ ИГРОКУ</b>\n\n"
                "Введи <b>ID игрока</b> (число):\n"
                "Пример: 123456789\n\n"
                "ID можно узнать в списке игроков /listusers",
                parse_mode='HTML'
            )
            
            context.user_data['awaiting_user_id'] = True
            return
        
        if query.data == 'admin_add_1000':
            if user.id != ADMIN_ID:
                return
            
            admin_data = game_data.get_user(ADMIN_ID)
            old_balance = admin_data['balance']
            admin_data['balance'] += 1000
            game_data.save_user(ADMIN_ID, admin_data)
            
            await query.edit_message_text(
                f"✅ <b>+1000 монет добавлено!</b>\n\n"
                f"💰 Было: {old_balance} 🪙\n"
                f"💵 Стало: {admin_data['balance']} 🪙"
            )
            
            keyboard = [[InlineKeyboardButton("🔙 В АДМИН ПАНЕЛЬ", callback_data='admin_panel')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text("Вернуться?", reply_markup=reply_markup)
            return
        
        if query.data == 'admin_add_5000':
            if user.id != ADMIN_ID:
                return
            
            admin_data = game_data.get_user(ADMIN_ID)
            old_balance = admin_data['balance']
            admin_data['balance'] += 5000
            game_data.save_user(ADMIN_ID, admin_data)
            
            await query.edit_message_text(
                f"✅ <b>+5000 монет добавлено!</b>\n\n"
                f"💰 Было: {old_balance} 🪙\n"
                f"💵 Стало: {admin_data['balance']} 🪙"
            )
            
            keyboard = [[InlineKeyboardButton("🔙 В АДМИН ПАНЕЛЬ", callback_data='admin_panel')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text("Вернуться?", reply_markup=reply_markup)
            return
        
        if query.data == 'admin_add_10000':
            if user.id != ADMIN_ID:
                return
            
            admin_data = game_data.get_user(ADMIN_ID)
            old_balance = admin_data['balance']
            admin_data['balance'] += 10000
            game_data.save_user(ADMIN_ID, admin_data)
            
            await query.edit_message_text(
                f"✅ <b>+10000 монет добавлено!</b>\n\n"
                f"💰 Было: {old_balance} 🪙\n"
                f"💵 Стало: {admin_data['balance']} 🪙"
            )
            
            keyboard = [[InlineKeyboardButton("🔙 В АДМИН ПАНЕЛЬ", callback_data='admin_panel')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text("Вернуться?", reply_markup=reply_markup)
            return
        
        if query.data == 'admin_stats':
            if user.id != ADMIN_ID:
                return
            
            total_users = len(game_data.users)
            total_damage = sum(u['total_damage_dealt'] for u in game_data.users.values())
            total_coins = sum(u['balance'] for u in game_data.users.values())
            total_rebirths = sum(u['rebirth_count'] for u in game_data.users.values())
            
            strapon = sum(1 for u in game_data.users.values() if u.get('has_strapon', False))
            arthur = sum(1 for u in game_data.users.values() if u.get('has_arthur', False))
            slobody = sum(1 for u in game_data.users.values() if u.get('has_slobody', False))
            water_gun = sum(1 for u in game_data.users.values() if u.get('has_water_gun', False))
            okak = sum(1 for u in game_data.users.values() if u.get('has_okak', False))
            
            admin_data = game_data.get_user(ADMIN_ID)
            
            stats_message = (
                f"📊 <b>СТАТИСТИКА</b>\n\n"
                f"👑 Админ: {admin_data['balance']} 🪙\n"
                f"━━━━━━━━━━━━━━\n"
                f"👥 Игроков: {total_users}\n"
                f"💥 Урона: {total_damage}\n"
                f"💰 Монет: {total_coins}\n"
                f"🌀 Перерождений: {total_rebirths}\n"
                f"━━━━━━━━━━━━━━\n"
                f"🍆 Страпон: {strapon}\n"
                f"👑 Артур: {arthur}\n"
                f"📖 Слово: {slobody}\n"
                f"💧 Водный: {water_gun}\n"
                f"🦍 ОКАК: {okak}\n"
            )
            
            await query.edit_message_text(stats_message, parse_mode='HTML')
            
            keyboard = [[InlineKeyboardButton("🔙 В АДМИН ПАНЕЛЬ", callback_data='admin_panel')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text("Вернуться?", reply_markup=reply_markup)
            return
        
        if query.data == 'admin_users':
            if user.id != ADMIN_ID:
                return
            
            if not game_data.users:
                await query.edit_message_text("📭 Нет игроков")
                return
            
            sorted_users = sorted(
                game_data.users.items(),
                key=lambda x: x[1]['rebirth_count'],
                reverse=True
            )[:15]
            
            users_message = "👥 <b>ИГРОКИ (ПО ПЕРЕРОЖДЕНИЯМ)</b>\n\n"
            
            for i, (uid, udata) in enumerate(sorted_users, 1):
                name = udata.get('first_name', '???')[:10]
                
                weapons = []
                if udata.get('has_strapon'):
                    weapons.append("🍆")
                if udata.get('has_arthur'):
                    weapons.append("👑")
                if udata.get('has_slobody'):
                    weapons.append("📖")
                if udata.get('has_water_gun'):
                    weapons.append("💧")
                if udata.get('has_okak'):
                    weapons.append("🦍")
                
                weapons_text = f" {' '.join(weapons)}" if weapons else ""
                admin_star = " 👑" if int(uid) == ADMIN_ID else ""
                
                users_message += (
                    f"{i}. {name}{admin_star}\n"
                    f"   🆔 <code>{uid}</code>\n"
                    f"   💰 {udata['balance']} 🪙{weapons_text}\n"
                    f"   🌀 {udata['rebirth_count']} перерождений\n\n"
                )
            
            await query.edit_message_text(users_message, parse_mode='HTML')
            
            keyboard = [[InlineKeyboardButton("🔙 В АДМИН ПАНЕЛЬ", callback_data='admin_panel')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text("Вернуться?", reply_markup=reply_markup)
            return
    
    except Exception as e:
        print(f"❌ Ошибка в кнопке: {e}")

# ========== ОБРАБОТЧИК СООБЩЕНИЙ ==========
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик сообщений для выдачи денег и казино"""
    user = update.effective_user
    user_data = game_data.get_user(user.id)
    
    # ===== ОБРАБОТКА КАЗИНО =====
    if context.user_data.get('awaiting_casino_bet'):
        try:
            bet = int(update.message.text.strip())
            
            if bet <= 0:
                await update.message.reply_text("❌ Ставка должна быть положительным числом!")
                return
            
            if bet > user_data['balance']:
                await update.message.reply_text(
                    f"❌ У тебя недостаточно монет!\n"
                    f"💰 Твой баланс: {user_data['balance']} 🪙\n"
                    f"💵 Ставка: {bet} 🪙"
                )
                return
            
            user_data['balance'] -= bet
            old_balance = user_data['balance']
            
            win = random.choice([True, False])
            
            if win:
                winnings = bet * 2
                user_data['balance'] += winnings
                result_message = (
                    f"🎰 <b>MELLSTROY GAME</b> 🎰\n\n"
                    f"✨ <b>ТЫ ВЫИГРАЛ!</b> ✨\n\n"
                    f"💰 Ставка: {bet} 🪙\n"
                    f"🎁 Выигрыш: +{winnings} 🪙\n"
                    f"💵 Баланс: {old_balance} → {user_data['balance']} 🪙\n\n"
                    f"Поздравляю! 🎉"
                )
                await notify_admin(context, f"🎰 {user.first_name} ВЫИГРАЛ в казино: +{winnings} 🪙")
            else:
                result_message = (
                    f"🎰 <b>MELLSTROY GAME</b> 🎰\n\n"
                    f"💔 <b>ТЫ ПРОИГРАЛ</b> 💔\n\n"
                    f"💰 Ставка: {bet} 🪙\n"
                    f"💵 Баланс: {old_balance} 🪙\n\n"
                    f"Повезет в следующий раз! 🍀"
                )
                await notify_admin(context, f"🎰 {user.first_name} проиграл в казино: {bet} 🪙")
            
            game_data.save_user(user.id, user_data)
            
            keyboard = [
                [InlineKeyboardButton("🎰 ИГРАТЬ ЕЩЁ", callback_data='mellstroy_casino')],
                [InlineKeyboardButton("🔙 НАЗАД В МАГАЗИН", callback_data='shop')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(result_message, parse_mode='HTML', reply_markup=reply_markup)
            
            context.user_data.pop('awaiting_casino_bet', None)
            
        except ValueError:
            await update.message.reply_text("❌ Пожалуйста, введи число (ставку)!")
        
        return
    
    # ===== ОБРАБОТКА ВЫДАЧИ ДЕНЕГ (ТОЛЬКО ДЛЯ АДМИНА) =====
    if user.id == ADMIN_ID:
        if context.user_data.get('awaiting_user_id'):
            try:
                target_id = int(update.message.text.strip())
                context.user_data['target_user_id'] = str(target_id)
                
                if str(target_id) not in game_data.users:
                    await update.message.reply_text(f"❌ Игрок {target_id} не найден!")
                    context.user_data.pop('awaiting_user_id', None)
                    return
                
                target_data = game_data.get_user(target_id)
                target_name = target_data.get('first_name', 'Неизвестно')
                
                await update.message.reply_text(
                    f"✅ Игрок: {target_name}\n"
                    f"💰 Баланс: {target_data['balance']} 🪙\n"
                    f"🌀 Перерождений: {target_data['rebirth_count']}\n\n"
                    f"Введи сумму:"
                )
                
                context.user_data.pop('awaiting_user_id')
                context.user_data['awaiting_amount'] = True
                
            except ValueError:
                await update.message.reply_text("❌ ID должен быть числом!")
                context.user_data.pop('awaiting_user_id', None)
            
            return
        
        if context.user_data.get('awaiting_amount'):
            try:
                amount = int(update.message.text.strip())
                if amount <= 0 or amount > 1000000:
                    await update.message.reply_text("❌ Сумма от 1 до 1,000,000!")
                    context.user_data.pop('awaiting_amount', None)
                    return
                
                target_id = context.user_data.get('target_user_id')
                target_data = game_data.get_user(target_id)
                target_name = target_data.get('first_name', 'Неизвестно')
                old_balance = target_data['balance']
                
                target_data['balance'] += amount
                game_data.save_user(target_id, target_data)
                
                await update.message.reply_text(
                    f"✅ Выдано {amount} 🪙\n"
                    f"👤 {target_name}\n"
                    f"💰 {old_balance} → {target_data['balance']} 🪙"
                )
                
                if int(target_id) != ADMIN_ID:
                    try:
                        await context.bot.send_message(
                            chat_id=int(target_id),
                            text=f"🎁 Админ выдал тебе {amount} 🪙!\n💰 Баланс: {target_data['balance']} 🪙"
                        )
                    except:
                        pass
                
            except ValueError:
                await update.message.reply_text("❌ Сумма должна быть числом!")
            
            context.user_data.pop('awaiting_amount', None)
            context.user_data.pop('target_user_id', None)
            return

# ========== ЗАПУСК ==========
def main():
    print("=" * 50)
    print("🚀 ЗАПУСК БОТА С REBIRTH")
    print("=" * 50)
    print(f"👑 Админ ID: {ADMIN_ID}")
    print(f"📁 Файл БД: {DATA_FILE}")
    print("=" * 50)
    
    try:
        application = Application.builder().token(TOKEN).build()
        
        # Основные команды
        application.add_handler(CommandHandler("start", start))
        application.add_handler(CommandHandler("hit", hit))
        
        # Админ команды
        application.add_handler(CommandHandler("addcoins", add_coins))
        application.add_handler(CommandHandler("stats", admin_stats))
        application.add_handler(CommandHandler("listusers", list_users))
        
        # Обработчик кнопок
        application.add_handler(CallbackQueryHandler(button_callback))
        
        # Обработчик сообщений
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        
        print("✅ Бот запущен!")
        print("=" * 50)
        print("👹 БОСС: 100000 HP, награда 10000 🪙")
        print("🌀 REBIRTH: цена 20000 🪙 +70 урона +30 монет")
        print("🦍 ОКАК: +1000 урона, +750 монет")
        print("💧 ВОДНЫЙ ПИСТОЛЕТ: +299 урона, +29 монет")
        print("🎰 КАЗИНО: рискни монетами!")
        print("=" * 50)
        
        application.run_polling()
        
    except Exception as e:
        print(f"❌ ОШИБКА: {e}")
        input("Нажмите Enter...")

if __name__ == '__main__':
    main()
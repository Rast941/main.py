import asyncio
import random
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

# ==========================================
# 1. НАСТРОЙКИ БОТА И ДАННЫЕ
# ==========================================
TOKEN = '8948744579:AAEQeX1fEGjbh_QSBtS2cxUhGK9-8ICsxek'
RATMIR_USERNAME = 'pilkka_tg'
MIRA_USERNAME = 'finiyr'

bot = Bot(token=TOKEN)
dp = Dispatcher()

games_connect4 = {}
games_memory = {}
pending_wordle = {} 
games_wordle = {}   

# Умная генерация вызова на игру
def get_challenge_text(username, game_name):
    username = (username or '').lower()
    if username == RATMIR_USERNAME:
        return f"🔥 **Ратмир вызывает Миру на {game_name}!**"
    elif username == MIRA_USERNAME:
        return f"🔥 **Мира вызывает Ратмира на {game_name}!**"
    else:
        return f"🔥 **Игрок вызывает соперника на {game_name}!**"

# ==========================================
# 2. БАЗОВЫЕ ФУНКЦИИ (Кубик, Монетка)
# ==========================================
@dp.message(F.text.lower() == "монетка")
async def flip_coin(message: types.Message):
    result = random.choice(['Орёл 🦅', 'Решка 🪙'])
    await message.answer(f"🪙 {message.from_user.first_name} подбрасывает монетку...\nВыпадает: {result}!")

@dp.message(F.text.lower() == "кубик")
async def roll_dice(message: types.Message):
    await message.answer_dice(emoji="🎲")

# ==========================================
# 3. ИГРА: 4 В РЯД
# ==========================================
def check_win_c4(board, piece):
    for c in range(4):
        for r in range(6):
            if board[r][c] == piece and board[r][c+1] == piece and board[r][c+2] == piece and board[r][c+3] == piece: return True
    for c in range(7):
        for r in range(3):
            if board[r][c] == piece and board[r+1][c] == piece and board[r+2][c] == piece and board[r+3][c] == piece: return True
    for c in range(4):
        for r in range(3):
            if board[r][c] == piece and board[r+1][c+1] == piece and board[r+2][c+2] == piece and board[r+3][c+3] == piece: return True
    for c in range(4):
        for r in range(3, 6):
            if board[r][c] == piece and board[r-1][c+1] == piece and board[r-2][c+2] == piece and board[r-3][c+3] == piece: return True
    return False

def get_c4_keyboard(board):
    builder = InlineKeyboardBuilder()
    for col in range(7):
        builder.button(text=str(col + 1), callback_data=f"c4_drop_{col}")
    for row in board:
        for cell in row:
            builder.button(text=cell, callback_data="c4_ignore")
    builder.adjust(7)
    return builder.as_markup()

@dp.message(F.text.lower() == "4 в ряд")
async def start_connect4(message: types.Message):
    chat_id = message.chat.id
    board = [['⚪' for _ in range(7)] for _ in range(6)]
    games_connect4[chat_id] = {'board': board, 'turn': '🔴'}
    
    challenge = get_challenge_text(message.from_user.username, "бой умов в '4 в ряд'")
    await message.answer(f"{challenge}\n\n🔴 ИГРА НАЧАЛАСЬ!\nХодит: 🔴", reply_markup=get_c4_keyboard(board))

@dp.callback_query(F.data.startswith("c4_drop_"))
async def process_c4_drop(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    if chat_id not in games_connect4:
        await callback.answer("Игра уже закончена!", show_alert=True)
        return
        
    col = int(callback.data.split('_')[2])
    game = games_connect4[chat_id]
    board = game['board']
    turn = game['turn']
    
    placed = False
    for r in range(5, -1, -1):
        if board[r][col] == '⚪':
            board[r][col] = turn
            placed = True
            break
            
    if not placed:
        await callback.answer("Колонка заполнена!", show_alert=True)
        return

    if check_win_c4(board, turn):
        await callback.message.edit_text(f"🏆 ИГРА ОКОНЧЕНА!\n\nПобедил игрок: {turn} 🥳", reply_markup=get_c4_keyboard(board))
        del games_connect4[chat_id]
        return
        
    if all(board[0][c] != '⚪' for c in range(7)):
        await callback.message.edit_text("🤝 Ничья! Все поле заполнено.", reply_markup=get_c4_keyboard(board))
        del games_connect4[chat_id]
        return

    next_turn = '🟡' if turn == '🔴' else '🔴'
    games_connect4[chat_id]['turn'] = next_turn
    await callback.message.edit_text(f"ИГРА 4 В РЯД\nСледующий ход: {next_turn}", reply_markup=get_c4_keyboard(board))

@dp.callback_query(F.data == "c4_ignore")
async def process_ignore(callback: CallbackQuery):
    await callback.answer("Нажимай на цифры сверху, чтобы бросить фишку!")

# ==========================================
# 4. ИГРА: МЕМОРИ
# ==========================================
def get_memory_keyboard(game_state):
    builder = InlineKeyboardBuilder()
    board, revealed = game_state['board'], game_state['revealed']
    for i in range(16):
        if revealed[i]:
            builder.button(text=board[i], callback_data="mem_ignore")
        else:
            builder.button(text="❓", callback_data=f"mem_{i}")
    builder.adjust(4)
    return builder.as_markup()

@dp.message(F.text.lower() == "мемори")
async def start_memory(message: types.Message):
    chat_id = message.chat.id
    deck = ['🍎', '🍕', '🚀', '🎸', '🐶', '⚽', '🚗', '💎'] * 2
    random.shuffle(deck)

    games_memory[chat_id] = {'board': deck, 'revealed': [False] * 16, 'first_pick': None, 'locked': False, 'matches': 0}
    challenge = get_challenge_text(message.from_user.username, "поиск пар в Мемори")
    
    await message.answer(f"{challenge}\n\n🧠 Открывай карточки и ищи пары:", reply_markup=get_memory_keyboard(games_memory[chat_id]))

@dp.callback_query(F.data.startswith("mem_"))
async def process_memory_click(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    if chat_id not in games_memory:
        await callback.answer("Игра уже закончена!", show_alert=True)
        return

    game = games_memory[chat_id]
    if callback.data == "mem_ignore":
        await callback.answer("Эта карточка уже открыта!")
        return

    await callback.answer()
    if game['locked']: return

    try: idx = int(callback.data.split('_')[1])
    except: return
    if idx < 0 or idx >= 16 or game['revealed'][idx]: return

    if game['first_pick'] is None:
        game['first_pick'] = idx
        game['revealed'][idx] = True
        try: await callback.message.edit_reply_markup(reply_markup=get_memory_keyboard(game))
        except: pass
        return

    first_idx = game['first_pick']
    game['locked'] = True
    game['revealed'][idx] = True
    game['first_pick'] = None

    try: await callback.message.edit_reply_markup(reply_markup=get_memory_keyboard(game))
    except: 
        game['locked'] = False
        return

    if game['board'][first_idx] == game['board'][idx]:
        game['matches'] += 1
        game['locked'] = False
        if game['matches'] == 8:
            try: await callback.message.edit_text("🎉 ПОБЕДА!\n\n🧠 Все пары найдены!\n🏆 Отличная память!")
            except: pass
            del games_memory[chat_id]
            return
        try: await callback.message.edit_reply_markup(reply_markup=get_memory_keyboard(game))
        except: pass
        return

    await asyncio.sleep(1.5)
    if chat_id not in games_memory: return
    game = games_memory[chat_id]
    game['revealed'][first_idx] = False
    game['revealed'][idx] = False
    game['locked'] = False

    try: await callback.message.edit_reply_markup(reply_markup=get_memory_keyboard(game))
    except: pass

@dp.callback_query(F.data == "mem_ignore")
async def memory_ignore(callback: CallbackQuery):
    await callback.answer("Эта карточка уже открыта!")

# ==========================================
# 5. ИГРА: СЛОВА (Вордли)
# ==========================================
@dp.message(F.text.lower() == "слова")
async def start_wordle_menu(message: types.Message):
    if message.chat.type != 'private':
        await message.answer("🤫 Загадывать слово нужно в личных сообщениях со мной!\n\nПерейди ко мне в личку, напиши `слова`, загадай слово, а потом возвращайся сюда и напиши `старт слова`.")
        return

    webapp_url = "https://stunning-valkyrie-0dcabc.netlify.app" 
    markup = types.ReplyKeyboardMarkup(keyboard=[[types.KeyboardButton(text="✍️ Загадать слово тайком", web_app=WebAppInfo(url=webapp_url))]], resize_keyboard=True)
    await message.answer("🤫 Нажми на **БОЛЬШУЮ КНОПКУ ВНИЗУ**, чтобы загадать слово:", reply_markup=markup)

@dp.message(F.content_type == types.ContentType.WEB_APP_DATA)
async def receive_wordle_word(message: types.Message):
    user_id = message.from_user.id
    secret_word = message.web_app_data.data.lower()
    pending_wordle[user_id] = secret_word
    await message.answer(f"✅ Отлично! Я запомнил слово.\n\nТеперь перейди в вашу общую группу и напиши команду: `старт слова`", reply_markup=types.ReplyKeyboardRemove())

@dp.message(F.text.lower() == "старт слова")
async def start_wordle_group(message: types.Message):
    if message.chat.type == 'private':
        await message.answer("Эту команду нужно писать в вашей общей группе!")
        return
        
    user_id, chat_id = message.from_user.id, message.chat.id
    
    if user_id not in pending_wordle:
        await message.answer("⚠️ Сначала загадай слово! Перейди ко мне в личку и напиши `слова`.")
        return
        
    secret_word = pending_wordle.pop(user_id)
    games_wordle[chat_id] = {'word': secret_word, 'guesses': [], 'length': len(secret_word)}
    empty_grid = '\n'.join(['⬛' * len(secret_word) for _ in range(6)])
    
    challenge = get_challenge_text(message.from_user.username, "игру в Слова")
    await message.answer(f"{challenge}\n\n🤫 Загадано слово из **{len(secret_word)} букв**.\nУ второго игрока 6 попыток! Просто пиши слова в чат:\n\n{empty_grid}")

@dp.message()
async def check_wordle_guess(message: types.Message):
    chat_id = message.chat.id
    if chat_id not in games_wordle or not message.text: return 
        
    text = message.text.strip().lower()
    game = games_wordle[chat_id]
    
    if len(text) != game['length'] or not text.isalpha(): return 
        
    target = game['word']
    target_list, guess_list, result_array = list(target), list(text), ['⬛'] * game['length']
    
    for i in range(game['length']):
        if guess_list[i] == target_list[i]:
            result_array[i], target_list[i], guess_list[i] = '🟩', None, None
            
    for i in range(game['length']):
        if guess_list[i] is not None and guess_list[i] in target_list:
            result_array[i] = '🟨'
            target_list[target_list.index(guess_list[i])] = None
                
    row_str = "".join(result_array) + " — " + text.upper()
    game['guesses'].append(row_str)
    grid_display = "\n".join(game['guesses'])
    
    if text == target:
        await message.answer(f"🎉 **ПОБЕДА!** Слово угадано:\n\n{grid_display}")
        del games_wordle[chat_id]
    elif len(game['guesses']) >= 6:
        await message.answer(f"😢 **Попытки кончились!** Загаданное слово было: **{target.upper()}**\n\n{grid_display}")
        del games_wordle[chat_id]
    else:
        await message.answer(f"Попытка {len(game['guesses'])}/6 (Осталось {6 - len(game['guesses'])}):\n\n{grid_display}")

# ==========================================
# 6. ЗАПУСК БОТА
# ==========================================
async def main():
    print("1. Подключаюсь к серверам Telegram...")
    await bot.delete_webhook(drop_pending_updates=True) 
    print("🚀 2. БОТ УСПЕШНО ЗАПУЩЕН И ЖДЕТ КОМАНД!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
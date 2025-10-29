from datetime import datetime
import gspread
from google.oauth2.service_account import Credentials
import telebot
from telebot import types
from PERSDATA import GGLID, TOKEN

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
client = gspread.authorize(creds)

SPREADSHEET_ID = GGLID
sheet = client.open_by_key(SPREADSHEET_ID).sheet1


bot = telebot.TeleBot(TOKEN)

namesfromnick ={
    'naveselov': 'Никита',
    'antsibor1': 'Артем',
    'vvld_sv': 'Влад',
    'naumov_ila': 'Илья',
    'Makar_Kovalev': 'Макар',
    'cryme_river': 'Антон',
    'bettytend': 'Лиза',
}
purchase_changes= {
    'changename': "A",
    'changecategorie': "B",
    'changesum': "C",
    'changetime': "D",
}
apartment_occupancy = 5

@bot.message_handler(commands=['boss_clear'])
def boss_clear(message):
    clear_len = len(sheet.col_values(1))
    print(clear_len)
    sheet.update(values=[['', '', '', ''] for _ in range(clear_len - 1)], range_name=f'A2:D{clear_len}')
    bot.send_message(message.chat.id, "лист успешно очищен")

@bot.message_handler(commands=['start'])
def starts(message):
    bot.send_message(message.chat.id, 'привет, этот бот был создан для регистрации покупок в нашей квартире\nнажми /menu чтобы попасть в меню или /ap для регистрации покупки')

@bot.message_handler(commands=['menu'])
def menu(message):
    # try:
    #     bot.delete_message(message.chat.id, message.message_id-1)
    # except Exception:
    #     pass
    markup = types.InlineKeyboardMarkup()
    btn1 = types.InlineKeyboardButton('зарегистрировать покупку', callback_data= 'regist_purchase')
    btn2 = types.InlineKeyboardButton("редактировать покупку", callback_data= 'choose_edit_purchase')
    btn3 = types.InlineKeyboardButton("удалить последнюю покупку", callback_data= 'delete_purchase')
    markup.add(btn1)
    markup.add(btn2)
    markup.add(btn3)
    bot.send_message(message.chat.id, 'это раздел меню, выбери нужное действие', reply_markup=markup)
    # bot.delete_message(message.chat.id, message.message_id)

@bot.message_handler(commands=['add_purchase', 'ap'])
def add_purchase(message, name = ''):
    # bot.delete_message(message.chat.id, message.message_id-1)
    nick = message.from_user.username
    if name == '':
        try:
            name = namesfromnick[nick]
        except Exception as e:
            bot.send_message(message.chat.id, f'похоже случилась ошибка{e}, напиши @Makar_Kovalev')
            return None
    categories = sheet.col_values(12)[1:]
    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True)
    butns = [types.KeyboardButton(i) for i in categories]
    for k in range(0, len(categories) + 1, 3):
        markup.row(*butns[k:k+3])
    bot.send_message(message.chat.id, f'как я понимаю, ты {name}, если это не так, напиши @Makar_Kovalev\nвыбери категорию покупки', reply_markup=markup)
    bot.register_next_step_handler(message, lambda m: add_sum(m, name, categories, markup))
    # bot.delete_message(message.chat.id, message.message_id)

@bot.message_handler(commands=['delete_purchase'])
def delete_purchase(message, name=''):
    if name == '':
        nick = message.from_user.username
        name = namesfromnick[nick]
    names = sheet.col_values(1)[1:]
    ind = len(names) - 1 - names[::-1].index(name) + 2
    if ind == len(names) + 1:
        data = sheet.get(f"A{ind}:D{ind}")[0]
        data = ' | '.join(data)
        sheet.update(range_name=f"A{ind}:D{ind}", values=[[''] * 4])
        bot.send_message(message.chat.id, f"удалил твою покупку:\n{data}\nможешь заполнять заново")
    else:
        bot.reply_to(message, 'похоже, последняя покупка - не твоя. Если произошла ошибка, напиши @Makar_Kovalev')

@bot.message_handler(commands=['choose_edit_purchase','cep'])
def choose_edit_purchase(message, name ='', buttns_len = 0):
    nick = message.from_user.username
    name = namesfromnick[nick] if name == '' else name
    data = sheet.get('A2:D')
    operation_pers = []
    for buy in range(1, len(data)+1):
        if data[buy-1][0] == name: operation_pers.append((' | '.join(data[buy-1]), f'${buy + 1}'))
    markup = types.InlineKeyboardMarkup()
    len_opp = len(operation_pers)
    operation_pers = operation_pers[-1-buttns_len: -4-buttns_len: -1]
    for operat, ind in operation_pers:
        markup.add(types.InlineKeyboardButton(operat, callback_data=ind))
    buttns_len += len(operation_pers)
    if buttns_len < len_opp: markup.add(types.InlineKeyboardButton("другая", callback_data='next_editing' + f"${buttns_len}"))
    if buttns_len == len_opp: markup.add(types.InlineKeyboardButton("в начало", callback_data='next_editing' + f"$0"))
    bot.send_message(message.chat.id, 'выбери какую покупку ты хочешь редактировать', reply_markup=markup)

@bot.message_handler(commands=['count_this_month'])
def count_previous_month(message):
    month = str(datetime.now())[:7]
    data = sheet.get('A2:D')
    pers_costs = {}
    suma = 0
    for operation in data:
        if operation[-1].startswith(month): pers_costs[operation[0]] = pers_costs.get(operation[0], 0) + int(operation[2])
        suma += int(operation[2])
    averag = suma/apartment_occupancy
    res_mes = ''
    for name in namesfromnick.keys():
        if int(averag - pers_costs.get(namesfromnick[name], 0)) > 0:
            mes = f'@{name} должен {(averag - pers_costs.get(namesfromnick[name], 0)):.1f} рублей\n'
        else:
            mes = f'@{name} должны {(pers_costs.get(namesfromnick[name], 0) - averag):.1f} рублей\n'
        res_mes += mes
    bot.reply_to(message, res_mes)

@bot.message_handler(commands=['count_previous_month'])
def count_this_month(message):
    if int(str(datetime.now()).split('-')[1]) == 1:
        year, mounth, day = str(datetime.now()).split('-')
        month = str(int(year)-1) + '-' + '1'
    else:
        month = str(datetime.now())[:7]
    data = sheet.get('A2:D')
    pers_costs = {}
    suma = 0
    for operation in data:
        if operation[-1].startswith(month):
            pers_costs[operation[0]] = pers_costs.get(operation[0], 0) + int(operation[2])
            suma += int(operation[2])
    averag = suma / apartment_occupancy
    res_mes = ''
    for name in namesfromnick.keys():
        if int(averag - pers_costs.get(namesfromnick[name], 0)) > 0:
            mes = f'@{name} должен {(averag - pers_costs.get(namesfromnick[name], 0)):.1f} рублей\n'
        else:
            mes = f'@{name} должны {(pers_costs.get(namesfromnick[name], 0) - averag):.1f} рублей\n'
        res_mes += mes
    bot.reply_to(message, res_mes)

@bot.callback_query_handler(func=lambda call: True)
def callback_menu(call):
    cd = call.data
    nick = call.from_user.username
    name = namesfromnick[nick]
    msgchid = call.from_user.id

    # КНОПКИ ИЗМЕНЕНИЯ ПОКУПКИ
    if cd.startswith('delete_row#'):
        row = cd.split("#")[1]
        delete_rows_in_columns(sheet,row, msgchid)
    if cd.split('#')[0] in purchase_changes:
        key, row = cd.split("#")
        rename_columns(call.message, row, purchase_changes[key])

    # КНОПКИ ВЫБОРА ПОКУПКИ ДЛЯ ИЗМЕНЕНИЯ
    if cd.startswith('$'):
        edit_purchase(call.message, int(cd[1:]))
    if cd.startswith('next_editing'):
        ln = cd.split('$')[1]
        choose_edit_purchase(call.message, name, int(ln))

    # КНОПКИ МЕНЮ
    elif cd == 'regist_purchase':
        add_purchase(call.message, name)
    elif cd == 'choose_edit_purchase':
        choose_edit_purchase(call.message, name)
    elif cd == 'delete_purchase':
        delete_purchase(call.message, name)

    # КНОПКИ ИЗМЕНЕНИЯ ЯЧЕЙКИ
    elif cd.startswith('CN'):
        name, row, column = cd.split("CN")[1].split()
        change_field(name, row, column, msgchid)
    elif cd.startswith('CK'):
        categorie, row, column = cd.split("CK")[1].split()
        change_field(categorie, row, column, msgchid)

def add_sum(message, name, categories, markup):
    # bot.delete_message(message.chat.id, message.message_id - 1)
    if message.text.startswith('/'):
        globals()[message.text[1:]](message)
        return None
    elif message.text in categories:
        categorie = message.text
    else:
        bot.send_message(message.chat.id, 'похоже, ты выбрал несуществующую категорию, выбери снова', reply_markup=markup)
        bot.register_next_step_handler(message, lambda m: add_sum(m, name, categories, markup))
        return None
    bot.send_message(message.chat.id, 'отлично! укажи сумму покупки')
    bot.register_next_step_handler(message, lambda m: end_register_purchase(m, name, categorie))
    # bot.delete_message(message.chat.id, message.message_id)

def end_register_purchase(message, name, categorie):
    try:
        sum = float(message.text)
    except ValueError as e:
        bot.send_message(message.chat.id, 'пожалуйста, укажи число')
        bot.register_next_step_handler(message, lambda m: end_register_purchase(m, name, categorie))
        return None
    next_row = len(sheet.col_values(1)) + 1
    time = datetime.now().strftime("%Y-%m-%d")
    row_data = [name, categorie, sum, time]
    sheet.update(range_name= f"A{next_row}", values= [row_data])
    bot.send_message(message.chat.id,
                      f'зарегистрировал твою покупку, получилось так:\n{name} | {categorie} | {sum} | {time}\nесли что-то не верно, нажми\n/cep чтобы редактировать покупку или\n/delete_purchase чтобы удалить последнюю')

def edit_purchase(message, row):
    markup = types.InlineKeyboardMarkup()
    btnname = types.InlineKeyboardButton("изменить покупателя", callback_data=f'changename#{row}')
    btncategorie = types.InlineKeyboardButton("изменить категорию", callback_data=f'changecategorie#{row}')
    markup.row(btnname, btncategorie)
    btnsum = types.InlineKeyboardButton("изменить сумму", callback_data=f'changesum#{row}')
    btntime = types.InlineKeyboardButton("изменить дату", callback_data=f'changetime#{row}')
    markup.row(btnsum, btntime)
    markup.add(types.InlineKeyboardButton("удалить покупку", callback_data=f'delete_row#{row}'))
    bot.send_message(message.chat.id, 'выбери, что ты хочешь поменять', reply_markup = markup)

def rename_columns(message, row, column):
    if column == "A":
        c = 0
        markup = types.InlineKeyboardMarkup()
        for name in namesfromnick.values():
            if c % 2:
                b = a
                a = types.InlineKeyboardButton(name, callback_data=f'CN{name} {row} {column}')
                markup.row(a, b)
            else:
                a = types.InlineKeyboardButton(name, callback_data=f'CN{name} {row} {column}')
            c += 1
        if c % 2 == 0:
            markup.add(a)
        bot.send_message(message.chat.id, "выбери покупателя", reply_markup=markup)
    elif column == "B":
        categories = sheet.col_values(12)[1:]
        markup = types.InlineKeyboardMarkup()
        butns = [types.InlineKeyboardButton(i, callback_data=f'CK{i} {row} {column}') for i in categories]
        for k in range(0, len(categories) + 1, 3):
            markup.row(*butns[k:k + 3])
        bot.send_message(message.chat.id, "выбери категорию", reply_markup=markup)
    elif column == "C":
        bot.send_message(message.chat.id, "введи сумму")
        bot.register_next_step_handler(message, lambda m: change_field(m, row, column))
    elif column == "D":
        bot.send_message(message.chat.id, "введи дату в формате YYYY-MM-DD, типа 2025-10-23")
        bot.register_next_step_handler(message, lambda m: change_field(m, row, column))

def delete_rows_in_columns(worksheet, start_row: int, msg ='', num_rows = 1, col_start: str = "A", col_end: str = "D"):
    range_cols = f"{col_start}:{col_end}"
    deleted_data = sheet.get(f'A{start_row}:D{start_row}')[0]
    deleted_data = ' | '.join(deleted_data)
    all_data = worksheet.get(range_cols)
    start_row = int(start_row)
    if len(all_data) < start_row:
        return
    top = all_data[:start_row - 1]
    bottom = all_data[start_row - 1 + num_rows:]
    new_data = top + bottom
    worksheet.update(values=new_data, range_name=f"{col_start}1")
    bot.send_message(msg, f'удалил твою строку\n{deleted_data}')

def change_field(value, row, column, msg = ''):
    data_first = sheet.get(f'A{row}:D{row}')[0]
    data_first = ' | '.join(data_first)
    if column == "C":
        try:
            message = value
            value = float(value.text)
        except Exception:
            bot.send_message(value.chat.id, "введи корректную сумму")
            bot.register_next_step_handler(value, lambda m: change_field(m, row, column))
    elif column =="D":
        message = value
        value = value.text
        i = -1
        if len(value) == 10:
            i = 0
            while i < len(value):
                if i in[0,1,2,3,5,6,8,9]:
                    if value[i] not in '1234567890':
                        i = -1
                        break
                else:
                    if value[i] != '-':
                        i = -1
                        break
                i += 1
        if i == -1:
            bot.send_message(message.chat.id, "введи корректную дату")
            bot.register_next_step_handler(message, lambda m: change_field(m, row, column))
    sheet.update(range_name=f'{column}{row}', values= [[value]])
    data_sec = sheet.get(f'A{row}:D{row}')[0]
    data_sec = ' | '.join(data_sec)
    if msg == '':
        msg = message.chat.id
    bot.send_message(msg, f"отлично, зарегистрировал твое изменение:\n{data_first} -->\n{data_sec}")

bot.polling()

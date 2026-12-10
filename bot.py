import asyncio
import logging
import os
from aiohttp import web, ClientSession
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    FSInputFile,
)

import excel_manager as db

BOT_TOKEN = os.getenv("BOT_TOKEN", "9288775065:AAEwMggk9IhHGLVmpeOxlDVO29g7TJ8BWdQ")
ADMIN_IDS = {5500054763, 541568444}

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

BTN_USKUNALAR = "🏭 Uskunalar va Qoliplar"
BTN_ZAPCHASTLAR = "🔩 Zapchastlar qoldig'i"
BTN_MINUS = "➖ Detal ayirish"
BTN_PLUS = "➕ Kirim qilish"
BTN_NEW_PART = "🆕 Yangi detal qo'shish"
BTN_NEW_MACHINE = "⚙️ Yangi uskuna qo'shish"
BTN_SEARCH = "🔍 Qidiruv"
BTN_DOWNLOAD = "📥 Excel yuklash"
BTN_CONTACT_ADMIN = "✉️ Adminga murojaat"
BTN_MAIN = "🏠 Bosh menyu"
BTN_PREV = "⬅️ Oldingi sahifa"
BTN_NEXT = "Keyingi sahifa ➡️"


def is_admin(user_id: int | None) -> bool:
    return user_id in ADMIN_IDS


class BotStates(StatesGroup):
    selecting_uskuna_for_minus = State()
    selecting_part_for_minus = State()
    waiting_for_minus_qty = State()
    selecting_part_for_plus = State()
    waiting_for_plus_qty = State()
    new_detal_nom = State()
    new_detal_bolim = State()
    new_detal_sap = State()
    new_detal_soni = State()
    new_uskuna_nom = State()
    new_uskuna_qolip = State()
    search_query = State()
    waiting_for_admin_message = State()


def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_USKUNALAR), KeyboardButton(text=BTN_ZAPCHASTLAR)],
            [KeyboardButton(text=BTN_MINUS), KeyboardButton(text=BTN_PLUS)],
            [KeyboardButton(text=BTN_NEW_PART), KeyboardButton(text=BTN_NEW_MACHINE)],
            [KeyboardButton(text=BTN_SEARCH), KeyboardButton(text=BTN_DOWNLOAD)],
            [KeyboardButton(text=BTN_CONTACT_ADMIN)],
        ],
        resize_keyboard=True,
    )


def cancel_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_MAIN)]],
        resize_keyboard=True,
    )


def build_uskuna_kb(page: int = 0) -> tuple[ReplyKeyboardMarkup, int]:
    uskunalar = db.get_uskunalar()
    per_page = 6
    total_pages = max(1, (len(uskunalar) + per_page - 1) // per_page)
    page = max(0, min(page, total_pages - 1))
    start = page * per_page
    end = start + per_page
    chunk = uskunalar[start:end]

    rows = [[KeyboardButton(text=f"{item['n']}. {item['uskuna']} | {item['qolip']}")] for item in chunk]
    nav = []
    if page > 0:
        nav.append(KeyboardButton(text=BTN_PREV))
    if page < total_pages - 1:
        nav.append(KeyboardButton(text=BTN_NEXT))
    if nav:
        rows.append(nav)
    rows.append([KeyboardButton(text=BTN_MAIN)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True), page


def build_zapchast_kb(page: int = 0) -> tuple[ReplyKeyboardMarkup, int]:
    zapchastlar = db.get_zapchastlar()
    per_page = 6
    total_pages = max(1, (len(zapchastlar) + per_page - 1) // per_page)
    page = max(0, min(page, total_pages - 1))
    start = page * per_page
    end = start + per_page
    chunk = zapchastlar[start:end]

    rows = [
        [KeyboardButton(text=f"{item['nom']} [{item['sap_cod']}] ({item['soni']} ta)")]
        for item in chunk
    ]
    nav = []
    if page > 0:
        nav.append(KeyboardButton(text=BTN_PREV))
    if page < total_pages - 1:
        nav.append(KeyboardButton(text=BTN_NEXT))
    if nav:
        rows.append(nav)
    rows.append([KeyboardButton(text=BTN_MAIN)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True), page


def find_zapchast_by_button_text(text: str):
    for item in db.get_zapchastlar():
        label = f"{item['nom']} [{item['sap_cod']}] ({item['soni']} ta)"
        if text == label or text.startswith(f"{item['nom']} [{item['sap_cod']}]"):
            return item
    return None


def find_uskuna_by_button_text(text: str):
    for item in db.get_uskunalar():
        if text == f"{item['n']}. {item['uskuna']} | {item['qolip']}":
            return item
    return None


@dp.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    role_text = "\n👑 Siz **Admin** huquqidasiz." if is_admin(message.from_user.id if message.from_user else None) else ""
    await message.answer(
        f"👋 **Assalomu alaykum!**{role_text}\nPastdagi menyu tugmalari orqali ishlashingiz mumkin:",
        reply_markup=main_menu_kb(),
        parse_mode="Markdown",
    )


@dp.message(F.text == BTN_MAIN)
async def cmd_main_menu(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("🏠 **Bosh menyu.** Kerakli tugmani bosing:", reply_markup=main_menu_kb(), parse_mode="Markdown")


@dp.message(F.text == BTN_CONTACT_ADMIN)
async def start_contact_admin(message: types.Message, state: FSMContext):
    await state.set_state(BotStates.waiting_for_admin_message)
    await message.answer(
        "✉️ **Adminga murojaat**\n\nMurojaat matnini yozing. Xabaringiz faqat bot adminlariga yuboriladi:",
        reply_markup=cancel_kb(),
        parse_mode="Markdown",
    )


@dp.message(BotStates.waiting_for_admin_message)
async def handle_admin_message(message: types.Message, state: FSMContext):
    text = (message.text or "").strip()
    if not text:
        await message.answer("⚠️ Iltimos, bo'sh bo'lmagan murojaat matnini kiriting:")
        return

    sender = message.from_user
    admin_notice = (
        "📩 **Yangi murojaat kelib tushdi!**\n\n"
        f"👤 **Foydalanuvchi:** {sender.full_name if sender else 'Noma’lum'}\n"
        f"🔗 **Username:** {f'@{sender.username}' if sender and sender.username else 'yo’q'}\n"
        f"🆔 **ID:** `{sender.id if sender else 0}`\n"
        f"📝 **Murojaat:**\n{text}"
    )

    delivered = 0
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(chat_id=admin_id, text=admin_notice, parse_mode="Markdown")
            delivered += 1
        except Exception as e:
            logging.warning(f"Admin {admin_id} ga murojaat yuborilmadi: {e}")

    await state.clear()
    await message.answer(
        "✅ **Murojaatingiz adminlarga yuborildi!**" if delivered > 0 else "⚠️ Murojaat yuborishda xatolik yuz berdi.",
        reply_markup=main_menu_kb(),
        parse_mode="Markdown",
    )


@dp.message(F.text == BTN_USKUNALAR)
async def show_uskunalar(message: types.Message):
    uskunalar = db.get_uskunalar()
    if not uskunalar:
        await message.answer("📭 `tsikl_vaqti.xlsx` bo'sh.", reply_markup=main_menu_kb(), parse_mode="Markdown")
        return
    lines = ["🏭 **Uskunalar va Qoliplar (`tsikl_vaqti.xlsx`):**\n"]
    for item in uskunalar:
        lines.append(f"**{item['n']}.** {item['uskuna']} — *{item['qolip']}*")
    await message.answer("\n".join(lines), reply_markup=main_menu_kb(), parse_mode="Markdown")


@dp.message(F.text == BTN_ZAPCHASTLAR)
async def show_zapchastlar(message: types.Message):
    zapchastlar = db.get_zapchastlar()
    if not zapchastlar:
        await message.answer("📭 `zapchast_ostat.xlsx` bo'sh.", reply_markup=main_menu_kb(), parse_mode="Markdown")
        return
    lines = ["🔩 **Ombordagi zapchastlar (`zapchast_ostat.xlsx`):**\n"]
    for idx, item in enumerate(zapchastlar, start=1):
        holat = "❌ Tugagan" if item["soni"] <= 0 else ("⚠️ Kam" if item["soni"] <= 5 else "✅")
        lines.append(f"**{idx}. {item['nom']}** (`{item['sap_cod']}`)\n   Bo'lim: {item['bolim']} | Qoldiq: **{item['soni']} dona** {holat}")
    await message.answer("\n".join(lines), reply_markup=main_menu_kb(), parse_mode="Markdown")


@dp.message(F.text == BTN_MINUS)
async def start_minus(message: types.Message, state: FSMContext):
    kb, page = build_uskuna_kb(page=0)
    await state.set_state(BotStates.selecting_uskuna_for_minus)
    await state.update_data(uskuna_page=page)
    await message.answer("🏭 **Qaysi uskuna/qolip uchun detal ishlatildi?**", reply_markup=kb, parse_mode="Markdown")


@dp.message(BotStates.selecting_uskuna_for_minus)
async def handle_uskuna_for_minus(message: types.Message, state: FSMContext):
    data = await state.get_data()
    page = data.get("uskuna_page", 0)
    if message.text in (BTN_PREV, BTN_NEXT):
        new_page = page - 1 if message.text == BTN_PREV else page + 1
        kb, page = build_uskuna_kb(page=new_page)
        await state.update_data(uskuna_page=page)
        await message.answer(f"📄 Sahifa {page + 1}:", reply_markup=kb)
        return
    uskuna = find_uskuna_by_button_text(message.text or "")
    if not uskuna:
        await message.answer("⚠️ Iltimos, menyudagi uskuna tugmasini bosing.")
        return
    kb_z, z_page = build_zapchast_kb(page=0)
    await state.update_data(selected_uskuna=f"{uskuna['uskuna']} | {uskuna['qolip']}", zap_page=z_page)
    await state.set_state(BotStates.selecting_part_for_minus)
    await message.answer(f"✅ Tanlandi: **{uskuna['uskuna']} | {uskuna['qolip']}**\n\n🔩 Ishlatilgan detalni tanlang:", reply_markup=kb_z, parse_mode="Markdown")


@dp.message(BotStates.selecting_part_for_minus)
async def handle_part_for_minus(message: types.Message, state: FSMContext):
    data = await state.get_data()
    page = data.get("zap_page", 0)
    if message.text in (BTN_PREV, BTN_NEXT):
        new_page = page - 1 if message.text == BTN_PREV else page + 1
        kb_z, page = build_zapchast_kb(page=new_page)
        await state.update_data(zap_page=page)
        await message.answer(f"📄 Sahifa {page + 1}:", reply_markup=kb_z)
        return
    item = find_zapchast_by_button_text(message.text or "")
    if not item:
        await message.answer("⚠️ Iltimos, ro'yxatdagi detal tugmasini bosing.")
        return
    await state.update_data(target_row=item["row_idx"], part_name=item["nom"], sap_cod=item["sap_cod"])
    await state.set_state(BotStates.waiting_for_minus_qty)
    await message.answer(f"➖ **Detal:** {item['nom']} (`{item['sap_cod']}`)\n📦 **Qoldiq:** {item['soni']} dona\n\n✍️ Nechta ishlatilganini kiriting:", reply_markup=cancel_kb(), parse_mode="Markdown")


@dp.message(BotStates.waiting_for_minus_qty)
async def handle_minus_qty(message: types.Message, state: FSMContext):
    if not message.text or not message.text.isdigit() or int(message.text) <= 0:
        await message.answer("⚠️ 0 dan katta butun son kiriting:")
        return
    qty = int(message.text)
    data = await state.get_data()
    success, new_qty = db.update_zapchast_soni(data["target_row"], -qty)
    if not success:
        await message.answer(f"❌ Qoldiq yetarli emas! Omborda **{new_qty} dona** bor.", parse_mode="Markdown")
        return
    await state.clear()
    await message.answer(
        f"✅ **Ayirildi!**\n\n🏭 **Uskuna/Qolip:** {data.get('selected_uskuna', '-')}\n🔩 **Detal:** {data['part_name']} (`{data['sap_cod']}`)\n➖ **Ishlatildi:** {qty} dona\n📊 **Qoldi:** **{new_qty} dona**",
        reply_markup=main_menu_kb(),
        parse_mode="Markdown",
    )


@dp.message(F.text == BTN_PLUS)
async def start_plus(message: types.Message, state: FSMContext):
    kb_z, page = build_zapchast_kb(page=0)
    await state.set_state(BotStates.selecting_part_for_plus)
    await state.update_data(zap_page=page)
    await message.answer("➕ **Qaysi detalga kirim qo'shmoqchisiz?**", reply_markup=kb_z, parse_mode="Markdown")


@dp.message(BotStates.selecting_part_for_plus)
async def handle_part_for_plus(message: types.Message, state: FSMContext):
    data = await state.get_data()
    page = data.get("zap_page", 0)
    if message.text in (BTN_PREV, BTN_NEXT):
        new_page = page - 1 if message.text == BTN_PREV else page + 1
        kb_z, page = build_zapchast_kb(page=new_page)
        await state.update_data(zap_page=page)
        await message.answer(f"📄 Sahifa {page + 1}:", reply_markup=kb_z)
        return
    item = find_zapchast_by_button_text(message.text or "")
    if not item:
        await message.answer("⚠️ Iltimos, ro'yxatdagi detal tugmasini bosing.")
        return
    await state.update_data(target_row=item["row_idx"], part_name=item["nom"])
    await state.set_state(BotStates.waiting_for_plus_qty)
    await message.answer(f"➕ **Kirim:** {item['nom']}\n📦 **Qoldiq:** {item['soni']} dona\n\n✍️ Nechta qo'shmoqchisiz?", reply_markup=cancel_kb(), parse_mode="Markdown")


@dp.message(BotStates.waiting_for_plus_qty)
async def handle_plus_qty(message: types.Message, state: FSMContext):
    if not message.text or not message.text.isdigit() or int(message.text) <= 0:
        await message.answer("⚠️ 0 dan katta butun son kiriting:")
        return
    qty = int(message.text)
    data = await state.get_data()
    _, new_qty = db.update_zapchast_soni(data["target_row"], qty)
    await state.clear()
    await message.answer(f"✅ **Kirim qilindi!**\n\n🔩 **Detal:** {data['part_name']}\n➕ **Qo'shildi:** {qty} dona\n📊 **Yangi qoldiq:** **{new_qty} dona**", reply_markup=main_menu_kb(), parse_mode="Markdown")


@dp.message(F.text == BTN_NEW_PART)
async def start_new_part(message: types.Message, state: FSMContext):
    await state.set_state(BotStates.new_detal_nom)
    await message.answer("🆕 **Yangi detal qo'shish (1/4)**\n\nDetal **nomini** yozing:", reply_markup=cancel_kb(), parse_mode="Markdown")


@dp.message(BotStates.new_detal_nom)
async def step_new_part_nom(message: types.Message, state: FSMContext):
    await state.update_data(nom=message.text.strip())
    await state.set_state(BotStates.new_detal_bolim)
    await message.answer("**2/4.** **Bo'limni** yozing:", reply_markup=cancel_kb(), parse_mode="Markdown")


@dp.message(BotStates.new_detal_bolim)
async def step_new_part_bolim(message: types.Message, state: FSMContext):
    await state.update_data(bolim=message.text.strip())
    await state.set_state(BotStates.new_detal_sap)
    await message.answer("**3/4.** **SAP kodini** yozing:", reply_markup=cancel_kb(), parse_mode="Markdown")


@dp.message(BotStates.new_detal_sap)
async def step_new_part_sap(message: types.Message, state: FSMContext):
    await state.update_data(sap_cod=message.text.strip())
    await state.set_state(BotStates.new_detal_soni)
    await message.answer("**4/4.** Boshlang'ich **sonini** yozing:", reply_markup=cancel_kb(), parse_mode="Markdown")


@dp.message(BotStates.new_detal_soni)
async def step_new_part_soni(message: types.Message, state: FSMContext):
    if not message.text or not message.text.isdigit():
        await message.answer("⚠️ Faqat butun son kiriting:")
        return
    data = await state.get_data()
    soni = int(message.text)
    db.add_new_zapchast(data["nom"], data["bolim"], data["sap_cod"], soni)
    await state.clear()
    await message.answer(f"✅ **Yangi detal qo'shildi!**\n\n📌 {data['nom']} | 🏢 {data['bolim']} | 🏷 `{data['sap_cod']}` | 📦 {soni} dona", reply_markup=main_menu_kb(), parse_mode="Markdown")


@dp.message(F.text == BTN_NEW_MACHINE)
async def start_new_machine(message: types.Message, state: FSMContext):
    await state.set_state(BotStates.new_uskuna_nom)
    await message.answer("⚙️ **Yangi uskuna qo'shish (1/2)**\n\n**Uskuna nomini** yozing:", reply_markup=cancel_kb(), parse_mode="Markdown")


@dp.message(BotStates.new_uskuna_nom)
async def step_new_machine_nom(message: types.Message, state: FSMContext):
    await state.update_data(uskuna=message.text.strip())
    await state.set_state(BotStates.new_uskuna_qolip)
    await message.answer("**2/2.** **Qolip nomini** yozing:", reply_markup=cancel_kb(), parse_mode="Markdown")


@dp.message(BotStates.new_uskuna_qolip)
async def step_new_machine_qolip(message: types.Message, state: FSMContext):
    data = await state.get_data()
    qolip = message.text.strip()
    db.add_new_uskuna(data["uskuna"], qolip)
    await state.clear()
    await message.answer(f"✅ **Yangi uskuna va qolip qo'shildi!**\n\n🏭 {data['uskuna']} | 🗜 {qolip}", reply_markup=main_menu_kb(), parse_mode="Markdown")


@dp.message(F.text == BTN_SEARCH)
async def start_search(message: types.Message, state: FSMContext):
    await state.set_state(BotStates.search_query)
    await message.answer("🔍 **Qidiruv**\n\nDetal nomi, bo'limi yoki SAP kodini yozing:", reply_markup=cancel_kb(), parse_mode="Markdown")


@dp.message(BotStates.search_query)
async def handle_search_query(message: types.Message, state: FSMContext):
    query = (message.text or "").strip().lower()
    matches = [
        z for z in db.get_zapchastlar()
        if query in z["nom"].lower() or query in z["sap_cod"].lower() or query in z["bolim"].lower()
    ]
    await state.clear()
    if not matches:
        await message.answer("❌ Hech narsa topilmadi.", reply_markup=main_menu_kb())
        return
    lines = [f"🔍 **Topilgan natijalar ({len(matches)} ta):**\n"]
    for idx, item in enumerate(matches, start=1):
        lines.append(f"**{idx}. {item['nom']}** (`{item['sap_cod']}`)\n   Bo'lim: {item['bolim']} | Qoldiq: **{item['soni']} dona**")
    await message.answer("\n".join(lines), reply_markup=main_menu_kb(), parse_mode="Markdown")


@dp.message(F.text == BTN_DOWNLOAD)
async def download_files(message: types.Message):
    await message.answer_document(FSInputFile(db.TSIKL_FILE), caption="📊 tsikl_vaqti.xlsx")
    await message.answer_document(FSInputFile(db.ZAPCHAST_FILE), caption="📦 zapchast_ostat.xlsx")


# --- RENDER UCHUN WEB SERVER + KEEP-ALIVE SKRIPTI ---
async def health_check(request: web.Request) -> web.Response:
    return web.Response(text="OK - Bot is alive")


async def start_web_server() -> web.AppRunner:
    app = web.Application()
    app.router.add_get("/", health_check)
    app.router.add_get("/health", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logging.info(f"HTTP server {port}-portda ishga tushdi")
    return runner


async def keep_alive_loop():
    url = os.getenv("RENDER_EXTERNAL_URL")
    if not url:
        logging.warning("RENDER_EXTERNAL_URL topilmadi; ichki self-ping o'tkazib yuborildi.")
        return
    ping_url = f"{url.rstrip('/')}/health"
    while True:
        await asyncio.sleep(300)  # har 5 daqiqada
        try:
            async with ClientSession() as session:
                async with session.get(ping_url, timeout=15) as resp:
                    logging.info(f"Keep-alive ping: {ping_url} -> {resp.status}")
        except Exception as e:
            logging.warning(f"Keep-alive ping xatosi: {e}")


async def main():
    db.init_files()
    runner = await start_web_server()
    ping_task = asyncio.create_task(keep_alive_loop())
    try:
        await dp.start_polling(bot)
    finally:
        ping_task.cancel()
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())

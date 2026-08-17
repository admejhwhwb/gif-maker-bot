import os
import uuid
import shutil
import asyncio
import subprocess

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# =========================================================
# CONFIG
# =========================================================

TOKEN = os.getenv("BOT_TOKEN")

BASE_DIR = "downloads"
os.makedirs(BASE_DIR, exist_ok=True)

MAX_VIDEO_SECONDS = 30
MAX_FILE_SIZE = 50 * 1024 * 1024


# =========================================================
# UTILITIES
# =========================================================

def new_file(ext):
    return os.path.join(
        BASE_DIR,
        f"{uuid.uuid4().hex}{ext}"
    )


def cleanup(*files):
    for file in files:
        try:
            if file and os.path.exists(file):
                os.remove(file)
        except Exception:
            pass


async def run_ffmpeg(args):
    process = await asyncio.create_subprocess_exec(
        "ffmpeg",
        "-y",
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    stdout, stderr = await process.communicate()

    if process.returncode != 0:
        error = stderr.decode(errors="ignore")
        print(error[-3000:])
        raise RuntimeError("FFmpeg error")


async def download_telegram_file(
    update,
    context,
    file_id,
    extension
):
    tg_file = await context.bot.get_file(file_id)

    path = new_file(extension)

    await tg_file.download_to_drive(path)

    return path


# =========================================================
# MENUS
# =========================================================

def main_menu():

    keyboard = [
        [
            InlineKeyboardButton(
                "🎥 ویدیو ➜ GIF",
                callback_data="video_gif"
            ),
            InlineKeyboardButton(
                "🖼️ عکس ➜ GIF",
                callback_data="photo_gif"
            ),
        ],

        [
            InlineKeyboardButton(
                "✂️ برش ویدیو",
                callback_data="cut_video"
            ),
            InlineKeyboardButton(
                "⚡ تغییر سرعت",
                callback_data="speed"
            ),
        ],

        [
            InlineKeyboardButton(
                "📝 متن روی GIF",
                callback_data="text_gif"
            ),
            InlineKeyboardButton(
                "🔄 تکرار GIF",
                callback_data="repeat_gif"
            ),
        ],

        [
            InlineKeyboardButton(
                "🎞️ چند عکس ➜ GIF",
                callback_data="photos_gif"
            ),
            InlineKeyboardButton(
                "📐 تغییر اندازه",
                callback_data="resize"
            ),
        ],

        [
            InlineKeyboardButton(
                "🎨 افکت‌ها",
                callback_data="effects"
            ),
            InlineKeyboardButton(
                "ℹ️ راهنما",
                callback_data="help"
            ),
        ],
    ]

    return InlineKeyboardMarkup(keyboard)


def back_button():

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🔙 بازگشت",
                callback_data="back"
            )
        ]
    ])


def speed_menu():

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🐌 0.5x",
                callback_data="speed_05"
            ),
            InlineKeyboardButton(
                "▶️ 1x",
                callback_data="speed_1"
            ),
        ],
        [
            InlineKeyboardButton(
                "⚡ 1.5x",
                callback_data="speed_15"
            ),
            InlineKeyboardButton(
                "🚀 2x",
                callback_data="speed_2"
            ),
        ],
        [
            InlineKeyboardButton(
                "🔙 بازگشت",
                callback_data="back"
            )
        ]
    ])


def resize_menu():

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "📱 320px",
                callback_data="resize_320"
            ),
            InlineKeyboardButton(
                "📱 480px",
                callback_data="resize_480"
            ),
        ],
        [
            InlineKeyboardButton(
                "🖥️ 640px",
                callback_data="resize_640"
            ),
            InlineKeyboardButton(
                "🖥️ 720px",
                callback_data="resize_720"
            ),
        ],
        [
            InlineKeyboardButton(
                "🔙 بازگشت",
                callback_data="back"
            )
        ]
    ])


def effects_menu():

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "⚫ سیاه و سفید",
                callback_data="effect_gray"
            ),
            InlineKeyboardButton(
                "🔄 نگاتیو",
                callback_data="effect_negate"
            ),
        ],
        [
            InlineKeyboardButton(
                "↔️ آینه‌ای",
                callback_data="effect_hflip"
            ),
            InlineKeyboardButton(
                "↕️ برعکس عمودی",
                callback_data="effect_vflip"
            ),
        ],
        [
            InlineKeyboardButton(
                "🌫️ محو",
                callback_data="effect_blur"
            ),
        ],
        [
            InlineKeyboardButton(
                "🔙 بازگشت",
                callback_data="back"
            )
        ]
    ])


# =========================================================
# START
# =========================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    context.user_data.clear()

    await update.message.reply_text(
        "🎬 <b>GIF Maker</b>\n\n"
        "یک قابلیت را انتخاب کن 👇",
        parse_mode="HTML",
        reply_markup=main_menu()
    )


# =========================================================
# CALLBACKS
# =========================================================

async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query

    await query.answer()

    data = query.data

    # -----------------------------------------------------
    # BACK
    # -----------------------------------------------------

    if data == "back":

        context.user_data.clear()

        await query.edit_message_text(
            "🎬 <b>GIF Maker</b>\n\n"
            "یک قابلیت را انتخاب کن 👇",
            parse_mode="HTML",
            reply_markup=main_menu()
        )

        return

    # -----------------------------------------------------
    # VIDEO TO GIF
    # -----------------------------------------------------

    if data == "video_gif":

        context.user_data.clear()
        context.user_data["mode"] = "video_gif"

        await query.edit_message_text(
            "🎥 <b>ویدیو ➜ GIF</b>\n\n"
            "ویدیو را ارسال کن.\n\n"
            f"⏱ حداکثر زمان: {MAX_VIDEO_SECONDS} ثانیه",
            parse_mode="HTML",
            reply_markup=back_button()
        )

        return

    # -----------------------------------------------------
    # PHOTO TO GIF
    # -----------------------------------------------------

    if data == "photo_gif":

        context.user_data.clear()
        context.user_data["mode"] = "photo_gif"

        await query.edit_message_text(
            "🖼️ <b>عکس ➜ GIF</b>\n\n"
            "عکس را ارسال کن.",
            parse_mode="HTML",
            reply_markup=back_button()
        )

        return

    # -----------------------------------------------------
    # CUT VIDEO
    # -----------------------------------------------------

    if data == "cut_video":

        context.user_data.clear()
        context.user_data["mode"] = "cut_video"

        await query.edit_message_text(
            "✂️ <b>برش ویدیو</b>\n\n"
            "ویدیو را ارسال کن.\n\n"
            "بعد زمان شروع و پایان را می‌پرسم.",
            parse_mode="HTML",
            reply_markup=back_button()
        )

        return

    # -----------------------------------------------------
    # SPEED
    # -----------------------------------------------------

    if data == "speed":

        await query.edit_message_text(
            "⚡ سرعت موردنظر را انتخاب کن:",
            reply_markup=speed_menu()
        )

        return

    # -----------------------------------------------------
    # SPEED SELECTION
    # -----------------------------------------------------

    if data.startswith("speed_"):

        speed_value = data.replace("speed_", "")

        speeds = {
            "05": 0.5,
            "1": 1,
            "15": 1.5,
            "2": 2,
        }

        speed = speeds[speed_value]

        context.user_data.clear()
        context.user_data["mode"] = "speed"
        context.user_data["speed"] = speed

        await query.edit_message_text(
            f"⚡ سرعت انتخابی: <b>{speed}x</b>\n\n"
            "حالا ویدیو را ارسال کن.",
            parse_mode="HTML",
            reply_markup=back_button()
        )

        return

    # -----------------------------------------------------
    # TEXT
    # -----------------------------------------------------

    if data == "text_gif":

        context.user_data.clear()
        context.user_data["mode"] = "text_gif"

        await query.edit_message_text(
            "📝 <b>متن روی GIF</b>\n\n"
            "اول GIF یا ویدیو را ارسال کن.\n\n"
            "بعد متن موردنظر را ازت می‌گیرم.",
            parse_mode="HTML",
            reply_markup=back_button()
        )

        return

    # -----------------------------------------------------
    # REPEAT
    # -----------------------------------------------------

    if data == "repeat_gif":

        context.user_data.clear()
        context.user_data["mode"] = "repeat_gif"

        await query.edit_message_text(
            "🔄 <b>تکرار GIF</b>\n\n"
            "GIF را ارسال کن.",
            parse_mode="HTML",
            reply_markup=back_button()
        )

        return

    # -----------------------------------------------------
    # MULTI PHOTO
    # -----------------------------------------------------

    if data == "photos_gif":

        context.user_data.clear()
        context.user_data["mode"] = "photos_gif"
        context.user_data["photos"] = []

        await query.edit_message_text(
            "🎞️ <b>چند عکس ➜ GIF</b>\n\n"
            "عکس‌ها را یکی‌یکی بفرست.\n"
            "وقتی تمام شد روی ساخت GIF بزن.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "🎬 ساخت GIF",
                        callback_data="make_photos"
                    )
                ],
                [
                    InlineKeyboardButton(
                        "🔙 بازگشت",
                        callback_data="back"
                    )
                ]
            ])
        )

        return

    # -----------------------------------------------------
    # MAKE MULTI PHOTO GIF
    # -----------------------------------------------------

    if data == "make_photos":

        photos = context.user_data.get("photos", [])

        if len(photos) < 2:

            await query.answer(
                "حداقل ۲ عکس لازم است!",
                show_alert=True
            )

            return

        await query.edit_message_text(
            "⏳ در حال ساخت GIF..."
        )

        output = new_file(".gif")

        try:

            await create_multi_photo_gif(
                photos,
                output
            )

            await send_file(
                query.message,
                output,
                "🎞️ GIF ساخته شد!"
            )

        except Exception as e:

            print(e)

            await query.message.reply_text(
                "❌ ساخت GIF ناموفق بود."
            )

        finally:

            cleanup(*photos, output)

            context.user_data.clear()

            await query.message.reply_text(
                "🎬 منوی اصلی:",
                reply_markup=main_menu()
            )

        return

    # -----------------------------------------------------
    # RESIZE
    # -----------------------------------------------------

    if data == "resize":

        await query.edit_message_text(
            "📐 اندازه خروجی را انتخاب کن:",
            reply_markup=resize_menu()
        )

        return

    if data.startswith("resize_"):

        width = int(
            data.replace("resize_", "")
        )

        context.user_data.clear()
        context.user_data["mode"] = "resize"
        context.user_data["width"] = width

        await query.edit_message_text(
            f"📐 اندازه انتخابی: <b>{width}px</b>\n\n"
            "ویدیو یا GIF را ارسال کن.",
            parse_mode="HTML",
            reply_markup=back_button()
        )

        return

    # -----------------------------------------------------
    # EFFECTS
    # -----------------------------------------------------

    if data == "effects":

        await query.edit_message_text(
            "🎨 افکت موردنظر را انتخاب کن:",
            reply_markup=effects_menu()
        )

        return

    if data.startswith("effect_"):

        effect = data.replace(
            "effect_",
            ""
        )

        context.user_data.clear()
        context.user_data["mode"] = "effect"
        context.user_data["effect"] = effect

        await query.edit_message_text(
            "🎨 افکت انتخاب شد.\n\n"
            "حالا ویدیو یا GIF را ارسال کن.",
            reply_markup=back_button()
        )

        return

    # -----------------------------------------------------
    # HELP
    # -----------------------------------------------------

    if data == "help":

        await query.edit_message_text(
            "ℹ️ <b>راهنمای GIF Maker</b>\n\n"
            "🎥 ویدیو ➜ GIF\n"
            "🖼️ عکس ➜ GIF\n"
            "✂️ برش ویدیو\n"
            "⚡ تغییر سرعت\n"
            "📝 متن روی GIF\n"
            "🔄 تکرار GIF\n"
            "🎞️ چند عکس ➜ GIF\n"
            "📐 تغییر اندازه\n"
            "🎨 افکت‌ها",
            parse_mode="HTML",
            reply_markup=back_button()
        )


# =========================================================
# VIDEO HANDLER
# =========================================================

async def handle_video(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    mode = context.user_data.get("mode")

    if not mode:
        return

    video = update.message.video

    if video.file_size and video.file_size > MAX_FILE_SIZE:

        await update.message.reply_text(
            "❌ حجم فایل بیش از حد مجاز است."
        )

        return

    input_file = None
    output_file = None

    try:

        await update.message.reply_text(
            "⏳ ویدیو دریافت شد..."
        )

        input_file = await download_telegram_file(
            update,
            context,
            video.file_id,
            ".mp4"
        )

        # -------------------------------------------------
        # VIDEO TO GIF
        # -------------------------------------------------

        if mode == "video_gif":

            output_file = new_file(".gif")

            await video_to_gif(
                input_file,
                output_file
            )

            await send_file(
                update.message,
                output_file,
                "🎬 GIF آماده شد!"
            )

        # -------------------------------------------------
        # CUT VIDEO
        # -------------------------------------------------

        elif mode == "cut_video":

            context.user_data["input"] = input_file
            context.user_data["awaiting"] = "cut_start"

            await update.message.reply_text(
                "✂️ زمان شروع را به صورت ثانیه بفرست.\n\n"
                "مثال:\n"
                "5"
            )

            return

        # -------------------------------------------------
        # SPEED
        # -------------------------------------------------

        elif mode == "speed":

            speed = context.user_data["speed"]

            output_file = new_file(".mp4")

            await change_speed(
                input_file,
                output_file,
                speed
            )

            await send_file(
                update.message,
                output_file,
                f"⚡ سرعت به {speed}x تغییر کرد."
            )

        # -------------------------------------------------
        # TEXT
        # -------------------------------------------------

        elif mode == "text_gif":

            context.user_data["input"] = input_file
            context.user_data["awaiting"] = "text"

            await update.message.reply_text(
                "📝 متن موردنظر را بفرست."
            )

            return

        # -------------------------------------------------
        # RESIZE
        # -------------------------------------------------

        elif mode == "resize":

            width = context.user_data["width"]

            output_file = new_file(".gif")

            await resize_media(
                input_file,
                output_file,
                width
            )

            await send_file(
                update.message,
                output_file,
                f"📐 اندازه به {width}px تغییر کرد."
            )

        # -------------------------------------------------
        # EFFECT
        # -------------------------------------------------

        elif mode == "effect":

            effect = context.user_data["effect"]

            output_file = new_file(".gif")

            await apply_effect(
                input_file,
                output_file,
                effect
            )

            await send_file(
                update.message,
                output_file,
                "🎨 افکت اعمال شد!"
            )

        else:

            await update.message.reply_text(
                "❌ حالت نامعتبر."
            )

    except Exception as e:

        print("VIDEO ERROR:", e)

        await update.message.reply_text(
            "❌ پردازش ویدیو ناموفق بود."
        )

    finally:

        if mode != "cut_video" and mode != "text_gif":
            cleanup(input_file, output_file)

            context.user_data.clear()

            await update.message.reply_text(
                "🎬 منوی اصلی:",
                reply_markup=main_menu()
            )


# =========================================================
# PHOTO HANDLER
# =========================================================

async def handle_photo(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    mode = context.user_data.get("mode")

    if not mode:
        return

    photo = update.message.photo[-1]

    input_file = None
    output_file = None

    try:

        input_file = await download_telegram_file(
            update,
            context,
            photo.file_id,
            ".jpg"
        )

        # -------------------------------------------------
        # PHOTO TO GIF
        # -------------------------------------------------

        if mode == "photo_gif":

            output_file = new_file(".gif")

            await photo_to_gif(
                input_file,
                output_file
            )

            await send_file(
                update.message,
                output_file,
                "🖼️ GIF ساخته شد!"
            )

        # -------------------------------------------------
        # MULTI PHOTO
        # -------------------------------------------------

        elif mode == "photos_gif":

            photos = context.user_data.setdefault(
                "photos",
                []
            )

            photos.append(input_file)

            await update.message.reply_text(
                f"✅ عکس {len(photos)} دریافت شد.\n\n"
                "عکس بعدی را بفرست یا روی ساخت GIF بزن.",
                reply_markup=InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton(
                            "🎬 ساخت GIF",
                            callback_data="make_photos"
                        )
                    ],
                    [
                        InlineKeyboardButton(
                            "🔙 بازگشت",
                            callback_data="back"
                        )
                    ]
                ])
            )

            return

    except Exception as e:

        print("PHOTO ERROR:", e)

        cleanup(input_file, output_file)

        await update.message.reply_text(
            "❌ پردازش عکس ناموفق بود."
        )

        return

    cleanup(input_file, output_file)

    context.user_data.clear()

    await update.message.reply_text(
        "🎬 منوی اصلی:",
        reply_markup=main_menu()
    )


# =========================================================
# GIF HANDLER
# =========================================================

async def handle_animation(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    mode = context.user_data.get("mode")

    if mode not in [
        "repeat_gif",
        "text_gif",
        "resize",
        "effect"
    ]:
        return

    animation = update.message.animation

    input_file = await download_telegram_file(
        update,
        context,
        animation.file_id,
        ".gif"
    )

    output_file = None

    try:

        # -------------------------------------------------
        # REPEAT
        # -------------------------------------------------

        if mode == "repeat_gif":

            output_file = new_file(".gif")

            await repeat_gif(
                input_file,
                output_file,
                2
            )

            await send_file(
                update.message,
                output_file,
                "🔄 GIF دو بار تکرار شد!"
            )

        # -------------------------------------------------
        # TEXT
        # -------------------------------------------------

        elif mode == "text_gif":

            context.user_data["input"] = input_file
            context.user_data["awaiting"] = "text"

            await update.message.reply_text(
                "📝 متن موردنظر را بفرست."
            )

            return

        # -------------------------------------------------
        # RESIZE
        # -------------------------------------------------

        elif mode == "resize":

            width = context.user_data["width"]

            output_file = new_file(".gif")

            await resize_media(
                input_file,
                output_file,
                width
            )

            await send_file(
                update.message,
                output_file,
                "📐 اندازه GIF تغییر کرد."
            )

        # -------------------------------------------------
        # EFFECT
        # -------------------------------------------------

        elif mode == "effect":

            effect = context.user_data["effect"]

            output_file = new_file(".gif")

            await apply_effect(
                input_file,
                output_file,
                effect
            )

            await send_file(
                update.message,
                output_file,
                "🎨 افکت اعمال شد!"
            )

    except Exception as e:

        print("GIF ERROR:", e)

        await update.message.reply_text(
            "❌ پردازش GIF ناموفق بود."
        )

    finally:

        if mode != "text_gif":
            cleanup(input_file, output_file)

            context.user_data.clear()

            await update.message.reply_text(
                "🎬 منوی اصلی:",
                reply_markup=main_menu()
            )


# =========================================================
# TEXT / NUMBER INPUT
# =========================================================

async def handle_text(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    mode = context.user_data.get("mode")
    awaiting = context.user_data.get("awaiting")

    text = update.message.text.strip()

    # -----------------------------------------------------
    # CUT START
    # -----------------------------------------------------

    if mode == "cut_video" and awaiting == "cut_start":

        try:
            start = float(text)

            context.user_data["start"] = start
            context.user_data["awaiting"] = "cut_end"

            await update.message.reply_text(
                "✂️ زمان پایان را به ثانیه بفرست.\n\n"
                "مثال:\n"
                "15"
            )

        except ValueError:

            await update.message.reply_text(
                "❌ فقط عدد وارد کن.\nمثال: 5"
            )

        return

    # -----------------------------------------------------
    # CUT END
    # -----------------------------------------------------

    if mode == "cut_video" and awaiting == "cut_end":

        try:

            end = float(text)

            start = context.user_data["start"]

            if end <= start:

                await update.message.reply_text(
                    "❌ زمان پایان باید بیشتر از شروع باشد."
                )

                return

            input_file = context.user_data["input"]

            output_file = new_file(".mp4")

            await cut_video(
                input_file,
                output_file,
                start,
                end
            )

            await send_file(
                update.message,
                output_file,
                "✂️ ویدیو با موفقیت برش خورد!"
            )

            cleanup(
                input_file,
                output_file
            )

            context.user_data.clear()

            await update.message.reply_text(
                "🎬 منوی اصلی:",
                reply_markup=main_menu()
            )

        except ValueError:

            await update.message.reply_text(
                "❌ فقط عدد وارد کن."
            )

        except Exception as e:

            print(e)

            await update.message.reply_text(
                "❌ برش ویدیو ناموفق بود."
            )

        return

    # -----------------------------------------------------
    # TEXT ON GIF
    # -----------------------------------------------------

    if mode == "text_gif" and awaiting == "text":

        input_file = context.user_data.get("input")

        if not input_file:
            await update.message.reply_text(
                "❌ فایل پیدا نشد."
            )
            return

        output_file = new_file(".gif")

        try:

            await add_text(
                input_file,
                output_file,
                text
            )

            await send_file(
                update.message,
                output_file,
                "📝 متن روی GIF قرار گرفت!"
            )

        except Exception as e:

            print(e)

            await update.message.reply_text(
                "❌ افزودن متن ناموفق بود.\n\n"
                "اگر متن فارسی است، ممکن است FFmpeg "
                "نسخه Termux فونت/پشتیبانی لازم را نداشته باشد."
            )

        finally:

            cleanup(
                input_file,
                output_file
            )

            context.user_data.clear()

            await update.message.reply_text(
                "🎬 منوی اصلی:",
                reply_markup=main_menu()
            )

        return


# =========================================================
# SEND OUTPUT
# =========================================================

async def send_file(
    message,
    file_path,
    caption
):

    extension = os.path.splitext(
        file_path
    )[1].lower()

    with open(file_path, "rb") as file:

        if extension == ".gif":

            await message.reply_animation(
                animation=file,
                caption=caption
            )

        else:

            await message.reply_document(
                document=file,
                caption=caption
            )


# =========================================================
# FFMPEG FUNCTIONS
# =========================================================

async def video_to_gif(
    input_file,
    output_file
):

    args = [
        "-i",
        input_file,

        "-t",
        str(MAX_VIDEO_SECONDS),

        "-filter_complex",
        "[0:v]fps=12,scale=480:-1:flags=lanczos,split[a][b];"
        "[a]palettegen=max_colors=256[p];"
        "[b][p]paletteuse=dither=sierra2_4a",

        output_file
    ]

    await run_ffmpeg(args)


async def photo_to_gif(
    input_file,
    output_file
):

    args = [
        "-loop",
        "1",
        "-i",
        input_file,

        "-t",
        "3",

        "-vf",
        "fps=10,scale=480:-1:flags=lanczos",

        output_file
    ]

    await run_ffmpeg(args)


async def create_multi_photo_gif(
    photos,
    output_file
):

    list_file = new_file(".txt")

    try:

        with open(
            list_file,
            "w",
            encoding="utf-8"
        ) as f:

            for photo in photos:

                f.write(
                    f"file '{os.path.abspath(photo)}'\n"
                )

                f.write("duration 1\n")

            f.write(
                f"file '{os.path.abspath(photos[-1])}'\n"
            )

        args = [
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            list_file,

            "-vf",
            "fps=10,scale=480:-1:flags=lanczos",

            output_file
        ]

        await run_ffmpeg(args)

    finally:

        cleanup(list_file)


async def cut_video(
    input_file,
    output_file,
    start,
    end
):

    duration = end - start

    args = [
        "-ss",
        str(start),

        "-i",
        input_file,

        "-t",
        str(duration),

        "-c",
        "libx264",

        "-preset",
        "veryfast",

        "-c:a",
        "aac",

        output_file
    ]

    await run_ffmpeg(args)


async def change_speed(
    input_file,
    output_file,
    speed
):

    # Video speed
    video_filter = f"setpts={1 / speed}*PTS"

    # Audio speed must be between 0.5 and 2
    audio_filter = f"atempo={speed}"

    args = [
        "-i",
        input_file,

        "-filter:v",
        video_filter,

        "-filter:a",
        audio_filter,

        "-c:v",
        "libx264",

        "-preset",
        "veryfast",

        "-c:a",
        "aac",

        output_file
    ]

    await run_ffmpeg(args)


async def repeat_gif(
    input_file,
    output_file,
    loops
):

    args = [
        "-stream_loop",
        str(loops - 1),

        "-i",
        input_file,

        "-c",
        "copy",

        output_file
    ]

    await run_ffmpeg(args)


async def resize_media(
    input_file,
    output_file,
    width
):

    args = [
        "-i",
        input_file,

        "-vf",
        f"scale={width}:-1:flags=lanczos",

        output_file
    ]

    await run_ffmpeg(args)


async def apply_effect(
    input_file,
    output_file,
    effect
):

    filters = {

        "gray":
            "hue=s=0",

        "negate":
            "negate",

        "hflip":
            "hflip",

        "vflip":
            "vflip",

        "blur":
            "boxblur=5:1",
    }

    video_filter = filters.get(effect)

    if not video_filter:
        raise RuntimeError(
            "Unknown effect"
        )

    args = [
        "-i",
        input_file,

        "-vf",
        video_filter,

        output_file
    ]

    await run_ffmpeg(args)


async def add_text(
    input_file,
    output_file,
    text
):

    # متن را از فایل جداگانه به FFmpeg می‌دهیم
    text_file = new_file(".txt")

    try:

        with open(
            text_file,
            "w",
            encoding="utf-8"
        ) as f:

            f.write(text)

        # textfile باعث می‌شود کاراکترهای خاص
        # کمتر باعث خراب شدن filter شوند.
        filter_text = (
            "drawtext="
            f"textfile='{text_file}':"
            "fontcolor=white:"
            "fontsize=32:"
            "borderw=3:"
            "bordercolor=black:"
            "x=(w-text_w)/2:"
            "y=h-text_h-20"
        )

        args = [
            "-i",
            input_file,

            "-vf",
            filter_text,

            output_file
        ]

        await run_ffmpeg(args)

    finally:

        cleanup(text_file)


# =========================================================
# ERROR HANDLER
# =========================================================

async def error_handler(
    update,
    context
):

    print(
        "ERROR:",
        context.error
    )


# =========================================================
# MAIN
# =========================================================

def main():

    app = (
        Application
        .builder()
        .token(TOKEN)
        .build()
    )

    app.add_handler(
        CommandHandler(
            "start",
            start
        )
    )

    app.add_handler(
        CallbackQueryHandler(
            callbacks
        )
    )

    app.add_handler(
        MessageHandler(
            filters.VIDEO,
            handle_video
        )
    )

    app.add_handler(
        MessageHandler(
            filters.PHOTO,
            handle_photo
        )
    )

    app.add_handler(
        MessageHandler(
            filters.ANIMATION,
            handle_animation
        )
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_text
        )
    )

    app.add_error_handler(
        error_handler
    )

    print(
        "🤖 GIF Maker Bot is running..."
    )

    app.run_polling()


if __name__ == "__main__":
    main()

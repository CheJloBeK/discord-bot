import discord
from discord.ext import commands
import os
import threading
from dotenv import load_dotenv
from flask import Flask

load_dotenv()
app = Flask(__name__)


@app.route('/')
def home():
    return "Bot alive"


threading.Thread(target=lambda: app.run('0.0.0.0', 8080), daemon=True).start()

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.guild_messages = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents)


@bot.event
async def on_ready():
    print(f'✅ Бот запущен как {bot.user}')
    print(f'✅ Боты на {len(bot.guilds)} серверах:')
    for guild in bot.guilds:
        print(f'   - {guild.name} (ID: {guild.id})')


@bot.command(name="form", description="Заполнить форму заявки")
async def form(ctx):
    """Команда доступна для всех - пиши !form"""
    form_guild_id = int(os.getenv('FORM_GUILD_ID'))
    if ctx.guild.id != form_guild_id:
        await ctx.send(
            f"❌ Эта команда доступна только на сервере MixerGrief - Дискорд Сервер"
        )
        return

    view = FormView()
    embed = discord.Embed(
        title="📋 Форма заявки на проект",
        description="Нажми кнопку ниже чтобы заполнить заявку",
        color=discord.Color.blue())
    await ctx.send(embed=embed, view=view)


class FormView(discord.ui.View):

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="ЗАПОЛНИТЬ 📝", style=discord.ButtonStyle.primary)
    async def fill_form(self, interaction: discord.Interaction,
                        button: discord.ui.Button):
        await interaction.response.send_modal(ApplicationModal())


class ApplicationModal(discord.ui.Modal, title="Заявка - Все данные"):
    full_name = discord.ui.TextInput(label="1️⃣ Как вас зовут?",
                                     placeholder="Ваше полное имя",
                                     required=True,
                                     min_length=3,
                                     max_length=100)
    age = discord.ui.TextInput(label="2️⃣ Ваш возраст?",
                               placeholder="Например: 18",
                               required=True,
                               min_length=1,
                               max_length=3)
    game_nickname = discord.ui.TextInput(label="3️⃣ Внутриигровой никнейм?",
                                         placeholder="Никнейм в игре",
                                         required=True,
                                         min_length=3,
                                         max_length=50)
    game_mode = discord.ui.TextInput(
        label="4️⃣ Режим сервера?",
        placeholder="Anarchy / HolyWorld / MixerGrief",
        required=True,
        min_length=3,
        max_length=50)
    vk_link = discord.ui.TextInput(label="5️⃣ Ваш ВКонтакте",
                                   placeholder="https://vk.com/...",
                                   required=True,
                                   min_length=5,
                                   max_length=200)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            user_embed = discord.Embed(
                title="✅ Спасибо за заявку!",
                color=discord.Color.green(),
                description=
                "Твоя заявка получена и будет рассмотрена в течение 2-ух суток"
            )
            await interaction.response.send_message(embed=user_embed,
                                                    ephemeral=True)

            target_guild_id = int(os.getenv('TARGET_GUILD_ID'))
            channel_id = int(os.getenv('FORMS_CHANNEL_ID'))

            target_guild = bot.get_guild(target_guild_id)
            if not target_guild:
                try:
                    target_guild = await bot.fetch_guild(target_guild_id)
                except Exception as e:
                    print(
                        f"❌ ОШИБКА: Не могу найти сервер {target_guild_id} - {e}"
                    )
                    return

            if not target_guild:
                print(f"❌ ОШИБКА: Сервер {target_guild_id} не найден")
                return

            channel = target_guild.get_channel(channel_id)
            if not channel:
                print(
                    f"❌ ОШИБКА: Канал {channel_id} не найден на сервере {target_guild.name}"
                )
                return

            role_id_1 = os.getenv('ROLE_ID_1')
            role_id_2 = os.getenv('ROLE_ID_2')

            mention_text = ""
            if role_id_1:
                role_1 = target_guild.get_role(int(role_id_1))
                if role_1:
                    mention_text += f"{role_1.mention} "
            if role_id_2:
                role_2 = target_guild.get_role(int(role_id_2))
                if role_2:
                    mention_text += f"{role_2.mention}"

            mod_embed = discord.Embed(
                title="📋 НОВАЯ ЗАЯВКА",
                color=discord.Color.gold(),
                description=
                f"От: {interaction.user.mention} ({interaction.user.id})")
            mod_embed.add_field(name="1️⃣ Никнейм",
                                value=self.game_nickname.value,
                                inline=False)
            mod_embed.add_field(name="2️⃣ Режим",
                                value=self.game_mode.value,
                                inline=False)
            mod_embed.add_field(name="3️⃣ Возраст",
                                value=self.age.value,
                                inline=False)
            mod_embed.add_field(name="4️⃣ ВКонтакте",
                                value=self.vk_link.value,
                                inline=False)
            mod_embed.add_field(name="5️⃣ Имя",
                                value=self.full_name.value,
                                inline=False)
            mod_embed.add_field(name="Discord ID",
                                value=f"`{interaction.user.id}`",
                                inline=False)
            mod_embed.set_footer(text="Нажми кнопку ниже для обработки")

            view = ModeratorView(user_id=interaction.user.id,
                                 full_name=self.full_name.value,
                                 game_nickname=self.game_nickname.value,
                                 age=self.age.value,
                                 game_mode=self.game_mode.value,
                                 vk_link=self.vk_link.value,
                                 role_id_1=role_id_1,
                                 role_id_2=role_id_2)

            if mention_text.strip():
                await channel.send(f"{mention_text}",
                                   embed=mod_embed,
                                   view=view)
            else:
                await channel.send(embed=mod_embed, view=view)

            print(
                f"✅ Заявка от {interaction.user} отправлена в {target_guild.name}"
            )

        except Exception as e:
            print(f"❌ Ошибка: {e}")


class ModeratorView(discord.ui.View):

    def __init__(self, user_id: int, full_name: str, game_nickname: str,
                 age: str, game_mode: str, vk_link: str, role_id_1: str,
                 role_id_2: str):
        super().__init__(timeout=None)
        self.user_id = user_id
        self.full_name = full_name
        self.game_nickname = game_nickname
        self.age = age
        self.game_mode = game_mode
        self.vk_link = vk_link
        self.role_id_1 = role_id_1
        self.role_id_2 = role_id_2

    def has_permission(self, user: discord.Member) -> bool:
        """Проверка есть ли у пользователя нужные роли"""
        if user.guild_permissions.administrator:
            return True

        role_ids = []
        if self.role_id_1:
            role_ids.append(int(self.role_id_1))
        if self.role_id_2:
            role_ids.append(int(self.role_id_2))

        user_role_ids = [role.id for role in user.roles]

        for role_id in role_ids:
            if role_id in user_role_ids:
                return True

        return False

    @discord.ui.button(label="✅ ОДОБРИТЬ", style=discord.ButtonStyle.green)
    async def approve(self, interaction: discord.Interaction,
                      button: discord.ui.Button):
        if not self.has_permission(interaction.user):
            await interaction.response.send_message(
                "❌ У тебя нет прав модератора!", ephemeral=True)
            return

        await interaction.response.send_message(f"✅ Одобрено!", ephemeral=True)

        try:
            user = await bot.fetch_user(self.user_id)
            invite_link = os.getenv('INVITE_LINK')

            dm_embed = discord.Embed(title="✅ ЗАЯВКА ОДОБРЕНА",
                                     color=discord.Color.green())
            dm_embed.add_field(name="1️⃣ Никнейм",
                               value=self.game_nickname,
                               inline=False)
            dm_embed.add_field(name="2️⃣ Режим",
                               value=self.game_mode,
                               inline=False)
            dm_embed.add_field(name="3️⃣ Возраст",
                               value=self.age,
                               inline=False)
            dm_embed.add_field(name="4️⃣ ВКонтакте",
                               value=self.vk_link,
                               inline=False)
            dm_embed.add_field(name="5️⃣ Имя",
                               value=self.full_name,
                               inline=False)
            dm_embed.add_field(
                name="🔗 Ссылка приглашения",
                value=f"[Присоединиться к серверу]({invite_link})",
                inline=False)
            dm_embed.set_footer(text="Добро пожаловать на сервер! 🎉")
            await user.send(embed=dm_embed)
            print(f"✅ ДМ отправлено пользователю {self.full_name}")
        except Exception as e:
            print(f"❌ ДМ не отправлено: {e}")

        approve_embed = discord.Embed(title="📋 ЗАЯВКА ОДОБРЕНА ✅",
                                      color=discord.Color.green(),
                                      description=f"От: <@{self.user_id}>")
        approve_embed.add_field(name="1️⃣ Никнейм",
                                value=self.game_nickname,
                                inline=False)
        approve_embed.add_field(name="2️⃣ Режим",
                                value=self.game_mode,
                                inline=False)
        approve_embed.add_field(name="Статус",
                                value="✅ ОДОБРЕНО",
                                inline=False)
        await interaction.message.edit(embed=approve_embed, view=None)

    @discord.ui.button(label="❌ ОТКЛОНИТЬ", style=discord.ButtonStyle.red)
    async def reject(self, interaction: discord.Interaction,
                     button: discord.ui.Button):
        if not self.has_permission(interaction.user):
            await interaction.response.send_message(
                "❌ У тебя нет прав модератора!", ephemeral=True)
            return

        await interaction.response.send_modal(
            RejectModal(user_id=self.user_id,
                        full_name=self.full_name,
                        game_nickname=self.game_nickname,
                        age=self.age,
                        game_mode=self.game_mode,
                        vk_link=self.vk_link,
                        message=interaction.message,
                        moderator_user=interaction.user))


class RejectModal(discord.ui.Modal, title="Указать причину отказа"):
    reason = discord.ui.TextInput(label="Причина отказа",
                                  placeholder="Напишите причину...",
                                  required=True,
                                  min_length=5,
                                  max_length=500,
                                  style=discord.TextStyle.long)

    def __init__(self, user_id: int, full_name: str, game_nickname: str,
                 age: str, game_mode: str, vk_link: str, message,
                 moderator_user: discord.User):
        super().__init__(title="Указать причину отказа")
        self.user_id = user_id
        self.full_name = full_name
        self.game_nickname = game_nickname
        self.age = age
        self.game_mode = game_mode
        self.vk_link = vk_link
        self.message = message
        self.moderator_user = moderator_user

    async def on_submit(self, interaction: discord.Interaction):
        try:
            await interaction.response.send_message(
                f"❌ Отклонено! Причина: {self.reason.value}", ephemeral=True)

            try:
                user = await bot.fetch_user(self.user_id)
                dm_embed = discord.Embed(title="❌ ЗАЯВКА ОТКЛОНЕНА",
                                         color=discord.Color.red())
                dm_embed.add_field(name="1️⃣ Никнейм",
                                   value=self.game_nickname,
                                   inline=False)
                dm_embed.add_field(name="2️⃣ Режим",
                                   value=self.game_mode,
                                   inline=False)
                dm_embed.add_field(name="❌ Причина",
                                   value=self.reason.value,
                                   inline=False)
                await user.send(embed=dm_embed)
                print(f"✅ ДМ отказа отправлено пользователю {self.full_name}")
            except Exception as e:
                print(f"❌ ДМ не отправлено: {e}")

            reject_embed = discord.Embed(title="📋 ЗАЯВКА ОТКЛОНЕНА ❌",
                                         color=discord.Color.red(),
                                         description=f"От: <@{self.user_id}>")
            reject_embed.add_field(name="1️⃣ Никнейм",
                                   value=self.game_nickname,
                                   inline=False)
            reject_embed.add_field(name="2️⃣ Режим",
                                   value=self.game_mode,
                                   inline=False)
            reject_embed.add_field(name="❌ Причина отказа",
                                   value=self.reason.value,
                                   inline=False)
            reject_embed.add_field(name="👤 Кто отказал",
                                   value=f"@{self.moderator_user.name}",
                                   inline=False)
            reject_embed.add_field(name="Статус",
                                   value="❌ ОТКЛОНЕНО",
                                   inline=False)
            await self.message.edit(embed=reject_embed, view=None)

        except Exception as e:
            print(f"❌ Ошибка в RejectModal: {e}")


bot.run(os.getenv('DISCORD_TOKEN'))

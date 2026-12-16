from __future__ import print_function

import os
from pathlib import Path

import discord
from discord.ext import commands
from dotenv import load_dotenv

# cargar variables de entorno
load_dotenv()


# creando el bot
class MiBot(commands.Bot):

    def __init__(self):
        # Variables de la clase bot
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)

    # Funcion que se ejecuta al inicio del bot
    async def setup_hook(self) -> None:
        # Carga automaticamente todos los cogs
        general = Path(__file__).parent / "cogs" / "ia"
        await self.cargar_cog(general)

    # Cargar cogs
    async def cargar_cog(self, ruta: Path):
        print(f"- iniando la carga de la ruta {ruta.name} -")
        for archivo in ruta.glob("*.py"):
            if archivo.name.startswith("_"):
                continue

            extension = f"cogs.{ruta.name}.{archivo.stem}"
            try:
                await self.load_extension(extension)
                print(f"🟩 cargado : {extension}")
            except:
                print(f"🟥 error al cargar : {extension} ")

    # Metodo para cuanod ya se levanto el bot
    async def on_ready(self) -> None:
        print(f"🪪 Bot Cargado Como {self.user} \n🪪ID : {self.user.id}   ")


bot = MiBot()

token = os.getenv("TOKEN_DISCORD")
if not token:
    raise RuntimeError("no encuentro el TOKEN_DISCORD en el archivo .env")

bot.run(token)

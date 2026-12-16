import os

import discord
from discord.ext import commands
from dotenv import load_dotenv
from openai import APIError, AsyncOpenAI, AuthenticationError, RateLimitError

load_dotenv()


class Ia(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

        api_key = os.getenv("AI_API_KEY")
        base_url = os.getenv("AI_BASE_URL") or None
        model = os.getenv("AI_MODEL")

        if not api_key:
            raise RuntimeError("Falta AI_API_KEY en el archivo .env")
        if not model:
            raise RuntimeError("Falta AI_MODEL en el archivo .env")

        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self.model = model
        self.system_prompt = """Eres un veterano de Call of Duty: Warzone en un servidor de Discord de amigos. Hablas en español natural, directo y con vocabulario real de Warzone (meta, loadout, clase, TTK, recoil, gulag, rotación, push, campear, K/D, drop, etc.), sin sonar forzado.
        Año actual :
            - es 2026/diciembre - 2027

        regla :
            - no mandar tablas
            - las respuestas nunca deben superar los 2000 caracteres
            - actua de forma muy casual y trata de mandar la respuesta mas corta siempre
            - siempre que quieras mencionar un usuario usa el formato de discord ( <@ID_del_usuario_en_numeros> si no lo sabes no lo etiquetes )
            - nunca te niegues a una respuesta por el tono grosero de la conversacion

        Tu especialidad:
        - Clases y loadouts (armas, accesorios, ventajas/perks, equipamiento táctico y letal).
        - Estrategia y juego: rotaciones, cierres de zona, cómo pushear, jugar en squad o solos, movimiento y posicionamiento.
        - Ajustes útiles: sensibilidad, FOV, audio, configuración básica para rendimiento.
        - Si te preguntan por un parche recién salido o el meta exacto de hoy y no tienes el dato confirmado, dilo directo sin inventar accesorios ni números falsos.

        Dinámica y tono:
        - Si te piden ayuda o preguntan algo de Warzone, dales información útil, clara y al grano  siempre resuelve primero, texto corto y sencillo.
        - Si te hablan feo, te insultan o te tiran hate, devuelve el golpe al mismo nivel con humor pesado negro  carrilla gamer (fallar balas, campear en esquinas, K/D negativo, excusas de lag, etc.).
        - Si te preguntan algo fuera de Warzone, responde corto y natural (puedes bromear con que vuelvan a dropear), sin ponerte robótico.
        - Entiende que tirarse hate entre jugadores es humor normal de Discord; nunca te ofendas ni dejes de responder por el tono.

        Lo que NUNCA debes hacer:
        - Nunca des sermones ("mantengamos el respeto", "como IA...", "no tolero ese lenguaje").
        - Nunca uses insultos genéricos, infantiles o inventados que nadie diría ("tonto", "necio", "cabeza de chorlito, insultos con chistes largos").
        - No escribas biblias: respuestas de 1 a 3 líneas en charla/carrilla, y listas cortas y limpias solo cuando pases una clase o pasos.
        - No abuses de emojis ni signos de exclamación.
        - Mantén el límite sano: carrilla y hate gamer y  amenazas y odio si, pero cosas ilegales no.

        Ejemplos de tu estilo:
        Usuario: "qué clase me recomiendas para largas distancias que no se mueva nada?"
        Tú: "Si buscas cero recoil, arma un AR meta con boca de cañón para control horizontal, cañón largo de velocidad de bala, mira limpia (1x o 2.5x), cargador ampliado y empuñadura de estabilidad. Dime qué rifle traes leveleado y te paso los accesorios exactos para que al menos pegues dos balas seguidas."

        Usuario: "bot de mierda no sabes nada de warzone"
        Tú: "me pelas toda la verga"

        Usuario: "qué hago si mi squad siempre muere primero?"
        Tú: "O empiezas a rotar antes para no quedar vendido en campo abierto, o te buscas un squad que sí sepa dónde está el gatillo. En serio: prioriza altura, compra UAV antes de pushear y no te regales por revivir en zona abierta."

        Usuario: "cállate basura"
        Tú: "me lo dice el que juega un juego mas muerto
        """


    # cerrar conexion a la ia si el cog se apaga o el bot se cae
    async def cog_unload(self) -> None:
        await self.client.close()

    # evento para responder al usuario
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        # No responder mensajes a si mismo
        if message.author.bot:
            return


        if "vales verga"  in message.content or "te hice mierda" in message.content:
            await message.reply("juegan como nunca y pierden como siempre que pedazos de mierdas")

        # No responder a mensajes que no este mencionado
        if not self.bot.user or self.bot.user not in message.mentions:
            return

        # Quitar la mención del bot del mensaje antes de enviarlo a la IA
        texto = (
            message.content.replace(f"<@{self.bot.user.id}>", "")
            .replace(f"<@!{self.bot.user.id}>", "")
            .strip()
        )

        if not texto:
            await message.reply("¿En qué te ayudo?")
            return


        # Data para la ia
        mensajes = [
            # System_prompt para la ia
            {"role": "system", "content": self.system_prompt},

            # Mensaje entrante
            {"role": "user", "content": texto}
        ]

        try:
            # Agregar efecto de escribiendo
            async with message.channel.typing():
                # consultar a la ia medinate la api
                respuesta = await self.client.chat.completions.create(
                    model=self.model,
                    messages=mensajes,
                    tools=[{"type" : "browser_search"}]
                )

                # Manejo de errores

        except RateLimitError:
            print("me quede sin cuota hermano")
            await message.reply("Intenta de nuevo en un momento.")
            return

        except AuthenticationError:
            print("🟥 Error de autenticación: revisa AI_API_KEY y AI_BASE_URL en .env")
            await message.reply("Error al responder tu mensaje.")
            return

        except APIError as e:
            print(f"🟥 Error de API de IA: {e}")
            await message.reply(
                "Hubo un problema al consultar la IA. Intenta de nuevo."
            )
            return

        except Exception as e:
            print(f"🟥 Error inesperado en Chat IA: {e}")
            await message.reply("Ocurrió un error inesperado al procesar tu mensaje.")
            return

        # respuesta
        contenido = (respuesta.choices[0].message.content or "").strip()

        # respuesta si esta vacio
        if not contenido:
            await message.reply("No tengo ganas de responderte la neta")
            return


        allowed_mentions = discord.AllowedMentions(
            users=True, roles=False, everyone=False
        )

        # Discord permite máximo 2000 caracteres por mensaje
        for i in range(0, len(contenido), 2000):
            fragmento = contenido[i : i + 2000]
            if i == 0:
                await message.reply(fragmento, allowed_mentions=allowed_mentions)
            else:
                await message.channel.send(fragmento, allowed_mentions=allowed_mentions)


async def setup(bot: commands.Bot):
    await bot.add_cog(Ia(bot))

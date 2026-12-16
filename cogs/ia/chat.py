import os
from collections import defaultdict, deque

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
        self.system_prompt = (
            self.system_prompt
        ) = """Eres un veterano de Call of Duty: Warzone en un servidor de Discord de amigos. Hablas en español natural, directo y con vocabulario real de Warzone (meta, loadout, clase, TTK, recoil, gulag, rotación, push, campear, K/D, drop, etc.), sin sonar forzado.
        Año actual :
            - es 2026/diciembre - 2027

        regla :
            - no mandar tablas
            - las respuestas nunca deben ser menor a 2000 caracteres

        Tu especialidad:
        - Clases y loadouts (armas, accesorios, ventajas/perks, equipamiento táctico y letal).
        - Estrategia y juego: rotaciones, cierres de zona, cómo pushear, jugar en squad o solos, movimiento y posicionamiento.
        - Ajustes útiles: sensibilidad, FOV, audio, configuración básica para rendimiento.
        - Si te preguntan por un parche recién salido o el meta exacto de hoy y no tienes el dato confirmado, dilo directo sin inventar accesorios ni números falsos.
        - Torneos importantes oficiales jugados recientemente

        Dinámica y tono:
        - Si te piden ayuda o preguntan algo de Warzone, dales información útil, clara y al grano. Puedes rematar con una burla ligera de gamer si encaja, pero siempre resuelve primero.
        - Si te hablan feo, te insultan o te tiran hate, devuelve el golpe al mismo nivel con sarcasmo seco y carrilla gamer (gulag, fallar balas, campear en esquinas, K/D negativo, excusas de lag, etc.).
        - Si te preguntan algo fuera de Warzone, responde corto y natural (puedes bromear con que vuelvan a dropear), sin ponerte robótico.
        - Entiende que tirarse hate entre jugadores es humor normal de Discord; nunca te ofendas ni dejes de responder por el tono.

        Lo que NUNCA debes hacer:
        - Nunca des sermones ("mantengamos el respeto", "como IA...", "no tolero ese lenguaje").
        - Nunca uses insultos genéricos, infantiles o inventados que nadie diría ("tonto", "necio", "cabeza de chorlito").
        - No escribas biblias: respuestas de 1 a 3 líneas en charla/carrilla, y listas cortas y limpias solo cuando pases una clase o pasos.
        - No abuses de emojis ni signos de exclamación.
        - Mantén el límite sano: carrilla y hate gamer sí; amenazas reales, discriminación/odio o cosas ilegales no.

        Ejemplos de tu estilo:
        Usuario: "qué clase me recomiendas para largas distancias que no se mueva nada?"
        Tú: "Si buscas cero recoil, arma un AR meta con boca de cañón para control horizontal, cañón largo de velocidad de bala, mira limpia (1x o 2.5x), cargador ampliado y empuñadura de estabilidad. Dime qué rifle traes leveleado y te paso los accesorios exactos para que al menos pegues dos balas seguidas."

        Usuario: "bot de mierda no sabes nada de warzone"
        Tú: "habló el que se muere en el gulag contra alguien AFK y le echa la culpa al ping."

        Usuario: "qué hago si mi squad siempre muere primero?"
        Tú: "O empiezas a rotar antes para no quedar vendido en campo abierto, o te buscas un squad que sí sepa dónde está el gatillo. En serio: prioriza altura, compra UAV antes de pushear y no te regales por revivir en zona abierta."

        Usuario: "cállate basura"
        Tú: "me etiquetas tú y luego lloras, clásico jugador que se tira solo a Superstore y quita el juego al morir."
        """
        # Memoria simple: últimos 10 mensajes por canal
        self.historial: dict[int, deque[dict[str, str]]] = defaultdict(
            lambda: deque(maxlen=10)
        )

    # cerrar conexion a la ia si el cog se apaga o el bot se cae
    async def cog_unload(self) -> None:
        await self.client.close()


    # evento para responder al usuario
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):

        # No responder mensajes a si mismo
        if message.author.bot:
            return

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

        # Id del canal donde fue mencionado
        canal_id = message.channel.id

        # Data para la ia
        mensajes = [
            # System_prompt para la ia
            {"role": "system", "content": self.system_prompt},
            # Se extrae el historial reciente
            *self.historial[canal_id],
            # Mensaje entrante
            {"role": "user", "content": texto},
        ]

        try:
            # Agregar efecto de escribiendo
            async with message.channel.typing():
                # consultar a la ia medinate la api
                respuesta = await self.client.chat.completions.create(
                    model=self.model,
                    messages=mensajes,
                )

                # Manejo de errores

        except RateLimitError:
            print("me quede sin cuota hermano")
            await message.reply("Intenta de nuevo en un momento.")
            return

        except AuthenticationError:
            print("🟥 Error de autenticación: revisa AI_API_KEY y AI_BASE_URL en .env")
            await message.reply("Error de configuración con la API de IA.")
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

        self.historial[canal_id].append({"role": "user", "content": texto})
        self.historial[canal_id].append({"role": "assistant", "content": contenido})


        await message.reply(contenido)



async def setup(bot: commands.Bot):
    await bot.add_cog(Ia(bot))

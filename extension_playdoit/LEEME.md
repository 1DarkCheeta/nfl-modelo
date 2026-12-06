# Extensión de Chrome: líneas de Playdoit para el «Mejor prop»

Qué hace: mientras tienes Playdoit abierto, guarda **en tu navegador** las líneas de props de jugador NFL que Playdoit ya te muestra
(solo nombres de mercado, línea y cuota). La página de tu modelo las lee y, debajo de cada «Mejor prop», dice si ese prop aparece en
Playdoit, con qué línea y cuota, y si la proyección del modelo sigue del mismo lado de esa línea.

No hace consultas a Playdoit por su cuenta, no lee tu sesión, cookies ni saldo, y no manda nada a ningún servidor.

## Instalar (una vez, Chrome de escritorio)
1. Descomprime `nfl_playdoit_extension.zip` en una carpeta fija (por ejemplo `Documentos\nfl_playdoit_extension`). No la borres.
2. En Chrome abre `chrome://extensions`, activa **Modo de desarrollador** (arriba a la derecha).
3. Pulsa **Cargar descomprimida** y elige esa carpeta.
4. Abre Playdoit, entra a la NFL y a los props de jugador de un partido (haz clic en las categorías de yardas/acarreos/pases completos).
5. Abre la página del modelo en el mismo Chrome. Cada «Mejor prop» muestra su renglón «Playdoit».

## Si algo no sale
Clic en el icono de la extensión: ahí ves cuántas líneas guardó. Si dice que leyó respuestas pero 0 líneas de jugador NFL,
pulsa **Copiar diagnóstico** y pégalo en el chat: con eso se ajusta el lector al formato real de Playdoit.

Solo funciona en el Chrome donde la instalaste (no en el celular).

# Respaldo de partidas de Joust

`partidas.tar.xz` guarda las partidas descargadas de smite2.live. La página solo muestra las más
recientes de cada dios, así que lo viejo no se puede volver a bajar: este archivo es la única copia.

- `joust/`: partidas que usa `tools/gen_joust.py` (resultado, objetos y parche; sin ids).
- `joust_bak_ob47/`: las partidas originales del OB47 (sin ids), para no contarlas dos veces.
- `joust_new*/` (hasta `joust_new7`, 16 de diciembre): cada descarga con `tools/recrawl.py`. El id es `partida|jugador`, con el jugador
  cifrado (sha256 recortado): sirve para no repetir partidas sin guardar quién jugó.

Para usarlo: `tar -xJf datos/partidas.tar.xz -C <carpeta_de_trabajo>`, luego
`tools/recrawl.py`, `tools/merge_ids.py` y `tools/gen_joust.py` (ver la cabecera de cada uno).

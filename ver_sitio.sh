#!/usr/bin/env bash
# Abre el sitio del proyecto en el navegador, en vivo: mientras esté corriendo, cada vez que
# guardás un dibujo en CADCraft (o cambia un render o el modelo) la página se actualiza sola.
#   ./ver_sitio.sh           lo abre
#   ./ver_sitio.sh armar     primero lo vuelve a armar entero desde el repositorio
cd "$(dirname "$0")" || exit 1
[ "$1" = armar ] && python3 herramientas/armar_sitio.py
PUERTO=$(python3 -c "import sys; sys.path.insert(0,'herramientas'); import servidor_vivo; print(servidor_vivo.puerto_libre())")
(sleep 1; xdg-open "http://localhost:$PUERTO/#dibujos" >/dev/null 2>&1) &
exec python3 herramientas/servidor_vivo.py "$PUERTO"

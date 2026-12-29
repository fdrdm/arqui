#!/usr/bin/env python3
"""Le habla a la ventana abierta de CADCraft (abierta con `cadcraft --control 7979 archivo.dwg`).

    herramientas/cad.py command_line '{"text": "zoom e"}'
    herramientas/cad.py execute '{"command": "line", "params": {"points": [[0,0],[1,0]]}}'
    herramientas/cad.py screenshot '{"path": "/ruta/captura.png"}'

Usa el puente MCP de cadcraft-cli; las herramientas disponibles salen con `cad.py --lista`."""
import json, subprocess, sys

def llamar(pedidos, puerto=7979):
    msgs = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "cad.py", "version": "1"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"}] + pedidos
    p = subprocess.Popen(['cadcraft-cli', 'mcp', '--connect', f'127.0.0.1:{puerto}'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    faltan = {m['id'] for m in pedidos}; out = {}
    for m in msgs: p.stdin.write(json.dumps(m) + '\n')
    p.stdin.flush()
    for linea in p.stdout:
        try: d = json.loads(linea)
        except ValueError: continue
        if d.get('id') in faltan:
            out[d['id']] = d; faltan.discard(d['id'])
            if not faltan: break
    p.stdin.close(); p.terminate()
    return out

def _ex(c, params):
    r = llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "execute", "arguments": {"command": c, "params": params}}}])[1]
    return json.loads(r['result']['content'][0]['text'])

def asegurar_grilla(modulo=0.30):
    """Bloque GRILLA-30 (o GRILLA-15): un cuadrado del módulo en la capa 0. Toda grilla del dibujo (plantas, vistas, cortes) es un arreglo
    (MINSERT) de este mismo bloque, en la capa que le da el color (pedido del usuario del 2026-12-13). Si ya existe no se toca."""
    nombre = f"GRILLA-{round(modulo*100)}"
    r = llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "inspect_drawing", "arguments": {}}}])[1]
    if nombre not in json.loads(r['result']['content'][0]['text'])['blocks']:
        actual = json.loads(llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "inspect_drawing", "arguments": {}}}])[1]['result']['content'][0]['text'])['currentLayer']
        _ex("layer.current", {"name": "0"}); h = _ex("rectang", {"p1": [2000, 2000], "p2": [2000+modulo, 2000+modulo]})['handle']
        _ex("block", {"name": nombre, "base": [2000, 2000], "handles": [h], "keep": "delete"}); _ex("layer.current", {"name": actual})
    return nombre

def grilla(p0, p1, modulo=0.30):
    """Comando MINSERT de la grilla entre dos esquinas (coordenadas del modelo, múltiplos del módulo)."""
    x0, x1 = sorted((p0[0], p1[0])); y0, y1 = sorted((p0[1], p1[1]))
    return ("minsert", {"name": f"GRILLA-{round(modulo*100)}", "at": [x0, y0], "columns": max(1, round((x1-x0)/modulo)), "rows": max(1, round((y1-y0)/modulo)),
                        "columnSpacing": modulo, "rowSpacing": modulo})

if __name__ == '__main__':
    if sys.argv[1] == '--lista':
        r = llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}])[1]
        for t in r['result']['tools']: print(t['name'], '-', t['description'].split('\n')[0][:150])
        sys.exit()
    r = llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": sys.argv[1], "arguments": json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}}}])[1]
    if 'error' in r: print('ERROR', r['error']); sys.exit(1)
    for c in r['result'].get('content', []):
        print(c['text'] if c.get('type') == 'text' else f"[{c.get('type')} {len(c.get('data', ''))} bytes]")
    if r['result'].get('isError'): sys.exit(1)
